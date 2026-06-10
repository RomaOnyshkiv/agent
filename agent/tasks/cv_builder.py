import re
from pathlib import Path

import anthropic

from agent.config.config_reader import ConfigReader
from agent.core.prompt_builder import PromptBuilder
from agent.core.response_parser import ResponseParser, JDAnalysis
from agent.tools.drive_tool import DriveTool
from agent.tools.file_tool import FileTool
from agent.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_TEMPLATE = "base_cv.md"


class CVBuilderTask:
  
    def __init__(self) -> None:
        self._drive = DriveTool()
        self._files = FileTool()
        self._client = anthropic.Anthropic(
            api_key=ConfigReader.get("anthropic_api_key")
        )

    def run(
        self,
        job_description: str,
        template_name: str = DEFAULT_TEMPLATE,
        company_slug: str = "",
    ) -> tuple[JDAnalysis, Path]:
        """Build a tailored CV for the given job description.

        Returns:
            jd_analysis: structured breakdown of the JD
            output_path: path to the generated CV markdown file
        """
        # Arrange
        logger.info("Starting CV build (template: %s)", template_name)
        template = self._files.read_template(template_name)
        source_cv = self._fetch_source_cv()

        # Act — step 1: analyse the JD
        logger.info("Step 1: analysing job description")
        jd_analysis = self._analyse_jd(job_description)

        # Act — step 2: build the CV
        logger.info("Step 2: generating tailored CV")
        cv_markdown = self._generate_cv(job_description, jd_analysis, source_cv, template)

        # Result
        slug = company_slug or self._slug(job_description)
        output_path = self._files.write_output(f"cv_{slug}.md", cv_markdown)
        logger.info("CV written to %s", output_path)

        return jd_analysis, output_path

    def analyse_jd_only(self, job_description: str) -> JDAnalysis:
        """Run only the JD analysis step without building a CV."""
        return self._analyse_jd(job_description)

    # ── private helpers ────────────────────────────────────────────────────

    def _fetch_source_cv(self) -> str:
        cv_file = self._drive.find_cv()
        if not cv_file:
            logger.warning("No CV found in Google Drive — proceeding without source CV")
            return "(No source CV found in Google Drive)"
        logger.info("Using source CV: %s", cv_file.name)
        return self._drive.read_text(cv_file)

    def _analyse_jd(self, job_description: str) -> JDAnalysis:
        prompt = PromptBuilder.jd_analysis(job_description)
        response = self._client.messages.create(
            model=ConfigReader.get("model"),
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return ResponseParser.parse_jd_analysis(response.content[0].text)

    def _generate_cv(
        self,
        job_description: str,
        jd_analysis: JDAnalysis,
        source_cv: str,
        template: str,
    ) -> str:
        prompt = PromptBuilder.cv_builder(
            job_description=job_description,
            jd_analysis=jd_analysis.raw,
            source_cv=source_cv,
            template=template,
        )
        response = self._client.messages.create(
            model=ConfigReader.get("model"),
            max_tokens=int(ConfigReader.get("max_tokens")),
            messages=[{"role": "user", "content": prompt}],
        )
        return ResponseParser.extract_plain_text(response.content[0].text)

    @staticmethod
    def _slug(text: str) -> str:
        clean = re.sub(r"[^a-z0-9\s]", "", text.lower())
        words = clean.split()[:5]
        return "_".join(words)
