import anthropic

from agent.config.config_reader import ConfigReader
from agent.core.prompt_builder import PromptBuilder
from agent.core.response_parser import ResponseParser
from agent.tools.gmail_tool import GmailTool, MailMessage
from agent.utils.logger import get_logger

logger = get_logger(__name__)


class MailSummaryTask:

    def __init__(self) -> None:
        self._gmail = GmailTool()
        self._client = anthropic.Anthropic(
            api_key=ConfigReader.get("anthropic_api_key")
        )

    def run(self) -> str:
        max_results = int(ConfigReader.get_or_default("mail_max_results", "30"))

        # Arrange
        messages: list[MailMessage] = self._gmail.fetch_unread(max_results=max_results)
        if not messages:
            logger.info("No unread messages found")
            return "📭 No unread messages."

        logger.info("Summarising %d messages", len(messages))

        # Act
        prompt = PromptBuilder.mail_summary(messages)
        response = self._client.messages.create(
            model=ConfigReader.get("model"),
            max_tokens=int(ConfigReader.get("max_tokens")),
            messages=[{"role": "user", "content": prompt}],
        )

        # Result
        summary = ResponseParser.extract_plain_text(response.content[0].text)
        logger.info("Mail summary complete (%d chars)", len(summary))
        return summary
