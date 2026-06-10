from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from agent.core.response_parser import ResponseParser
from agent.tasks.cv_builder import CVBuilderTask
from agent.tools.drive_tool import DriveFile


SAMPLE_JD = """
We are looking for a Senior QA Automation Engineer to join our team.
Requirements: Python, Selenium, Jenkins, Docker, 5+ years experience.
Nice to have: Playwright, Kubernetes, Go.
"""

SAMPLE_JD_ANALYSIS_RESPONSE = """
1. ROLE SUMMARY
Senior QA automation role in a scale-up environment. Python and Selenium are central.

2. MUST-HAVE SKILLS
- Python
- Selenium
- Jenkins
- Docker
- 5+ years QA experience

3. NICE-TO-HAVE SKILLS
- Playwright
- Kubernetes
- Go

4. KEY WORDS & PHRASES
Python, Selenium, Jenkins, Docker, automation, CI/CD, test framework

5. TONE
Scale-up, informal but professional.

6. RED FLAGS
None identified.
"""

SAMPLE_CV_FILE = DriveFile(
    file_id="abc123",
    name="My CV",
    mime_type="application/vnd.google-apps.document",
    modified_time="2024-06-01T00:00:00Z",
)


def _config_get(key: str) -> str:
    values = {
        "anthropic_api_key": "sk-test",
        "model": "claude-test",
        "max_tokens": "1000",
        "templates_dir": "templates",
        "output_dir": "output",
        "token_store": ".tokens",
        "drive_scopes": "https://www.googleapis.com/auth/drive.readonly",
    }
    return values.get(key, "test-value")


@pytest.fixture()
def task_with_mocks():
    with (
        patch("agent.tasks.cv_builder.DriveTool") as mock_drive_cls,
        patch("agent.tasks.cv_builder.FileTool") as mock_files_cls,
        patch("agent.tasks.cv_builder.anthropic.Anthropic") as mock_anthropic_cls,
        patch("agent.tasks.cv_builder.ConfigReader.get", side_effect=_config_get),
    ):
        mock_drive = MagicMock()
        mock_drive.find_cv.return_value = SAMPLE_CV_FILE
        mock_drive.read_text.return_value = "Experienced QA engineer with Python skills."
        mock_drive_cls.return_value = mock_drive

        mock_files = MagicMock()
        mock_files.read_template.return_value = "# [NAME]\n## Experience\n[bullets]"
        mock_files.write_output.return_value = Path("output/cv_test.md")
        mock_files_cls.return_value = mock_files

        mock_client = MagicMock()

        def side_effect(**kwargs):
            prompt_text = kwargs["messages"][0]["content"]
            response = MagicMock()
            if "ROLE SUMMARY" in prompt_text or "Analyse the following job description" in prompt_text:
                response.content = [MagicMock(text=SAMPLE_JD_ANALYSIS_RESPONSE)]
            else:
                response.content = [MagicMock(text="# Generated CV\n## Experience\n- Built frameworks")]
            return response

        mock_client.messages.create.side_effect = side_effect
        mock_anthropic_cls.return_value = mock_client

        yield CVBuilderTask(), mock_drive, mock_files, mock_client


class TestCVBuilderTask:

    def test_run_returns_analysis_and_path(self, task_with_mocks):
        task, _, _, _ = task_with_mocks

        analysis, output_path = task.run(SAMPLE_JD)

        assert analysis is not None, "JD analysis should be returned"
        assert isinstance(output_path, Path), "Output path should be a Path"

    def test_fetches_cv_from_drive(self, task_with_mocks):
        task, mock_drive, _, _ = task_with_mocks

        task.run(SAMPLE_JD)

        mock_drive.find_cv.assert_called_once()
        mock_drive.read_text.assert_called_once_with(SAMPLE_CV_FILE)

    def test_reads_template(self, task_with_mocks):
        task, _, mock_files, _ = task_with_mocks

        task.run(SAMPLE_JD, template_name="base_cv.md")

        mock_files.read_template.assert_called_once_with("base_cv.md")

    def test_makes_two_api_calls(self, task_with_mocks):
        task, _, _, mock_client = task_with_mocks

        task.run(SAMPLE_JD)

        assert mock_client.messages.create.call_count == 2, (
            "Should call the API twice: once for JD analysis, once for CV generation"
        )

    def test_writes_output_file(self, task_with_mocks):
        task, _, mock_files, _ = task_with_mocks

        task.run(SAMPLE_JD)

        mock_files.write_output.assert_called_once()


class TestResponseParser:

    def test_parse_jd_analysis_extracts_keywords(self):
        analysis = ResponseParser.parse_jd_analysis(SAMPLE_JD_ANALYSIS_RESPONSE)

        assert "Python" in analysis.keywords, "Keywords should contain Python"
        assert len(analysis.must_have) > 0, "Must-have skills should be populated"

    def test_parse_jd_analysis_extracts_role_summary(self):
        analysis = ResponseParser.parse_jd_analysis(SAMPLE_JD_ANALYSIS_RESPONSE)

        assert len(analysis.role_summary) > 0, "Role summary should not be empty"

    def test_parse_jd_analysis_raw_preserved(self):
        analysis = ResponseParser.parse_jd_analysis(SAMPLE_JD_ANALYSIS_RESPONSE)

        assert analysis.raw == SAMPLE_JD_ANALYSIS_RESPONSE.strip(), (
            "Raw response should be preserved unchanged"
        )
