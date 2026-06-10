from unittest.mock import MagicMock, patch

import pytest

from agent.tasks.mail_summary import MailSummaryTask
from agent.tools.gmail_tool import MailMessage


def _make_message(i: int) -> MailMessage:
    return MailMessage(
        message_id=str(i),
        subject=f"Test subject {i}",
        sender=f"sender{i}@example.com",
        date="Mon, 01 Jan 2024 09:00:00 +0000",
        body=f"Body content for message {i}",
        snippet=f"Snippet {i}",
    )


@pytest.fixture()
def mock_messages() -> list[MailMessage]:
    return [_make_message(i) for i in range(3)]


def _config_get(key: str) -> str:
    values = {
        "anthropic_api_key": "sk-test",
        "model": "claude-test",
        "max_tokens": "1000",
        "mail_max_results": "5",
    }
    return values.get(key, "test-value")


@pytest.fixture()
def task_with_mocks(mock_messages):
    with (
        patch("agent.tasks.mail_summary.GmailTool") as mock_gmail_cls,
        patch("agent.tasks.mail_summary.anthropic.Anthropic") as mock_anthropic_cls,
        patch("agent.tasks.mail_summary.ConfigReader.get", side_effect=_config_get),
        patch("agent.tasks.mail_summary.ConfigReader.get_or_default", side_effect=lambda k, d: _config_get(k) if k in ("mail_max_results",) else d),
    ):
        mock_gmail = MagicMock()
        mock_gmail.fetch_unread.return_value = mock_messages
        mock_gmail_cls.return_value = mock_gmail

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="Mocked summary response")]
        mock_client.messages.create.return_value = mock_response
        mock_anthropic_cls.return_value = mock_client

        yield MailSummaryTask(), mock_gmail, mock_client


class TestMailSummaryTask:

    def test_returns_summary_string(self, task_with_mocks):
        task, _, _ = task_with_mocks

        result = task.run()

        assert isinstance(result, str), "run() should return a string"
        assert len(result) > 0, "Summary should not be empty"

    def test_calls_gmail_tool(self, task_with_mocks):
        task, mock_gmail, _ = task_with_mocks

        task.run()

        mock_gmail.fetch_unread.assert_called_once()

    def test_calls_anthropic_api(self, task_with_mocks):
        task, _, mock_client = task_with_mocks

        task.run()

        mock_client.messages.create.assert_called_once()

    def test_returns_empty_message_when_no_mail(self):
        with (
            patch("agent.tasks.mail_summary.GmailTool") as mock_gmail_cls,
            patch("agent.tasks.mail_summary.anthropic.Anthropic"),
            patch("agent.tasks.mail_summary.ConfigReader.get", side_effect=_config_get),
            patch("agent.tasks.mail_summary.ConfigReader.get_or_default", return_value="5"),
        ):
            mock_gmail = MagicMock()
            mock_gmail.fetch_unread.return_value = []
            mock_gmail_cls.return_value = mock_gmail

            task = MailSummaryTask()

            result = task.run()

            assert "No unread" in result, "Should report empty inbox"
