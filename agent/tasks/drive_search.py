import anthropic

from agent.config.config_reader import ConfigReader
from agent.core.prompt_builder import PromptBuilder
from agent.tools.drive_tool import DriveTool, DriveFile
from agent.utils.logger import get_logger

logger = get_logger(__name__)


class DriveSearchTask:
   
    def __init__(self) -> None:
        self._drive = DriveTool()
        self._client = anthropic.Anthropic(
            api_key=ConfigReader.get("anthropic_api_key")
        )

    def run(self, natural_query: str, max_results: int = 10) -> list[DriveFile]:
        # Arrange
        logger.info("Drive search: %s", natural_query)
        drive_query = self._build_drive_query(natural_query)
        logger.debug("Translated Drive query: %s", drive_query)

        # Act
        results = self._drive.search(drive_query, max_results=max_results)
        logger.info("Found %d files", len(results))
        return results

    def run_direct(self, drive_query: str, max_results: int = 10) -> list[DriveFile]:
        """Search using a raw Drive API query string (skip the model translation)."""
        return self._drive.search(drive_query, max_results=max_results)

    # ── private helpers ────────────────────────────────────────────────────

    def _build_drive_query(self, natural_query: str) -> str:
        prompt = PromptBuilder.drive_search_query(natural_query)
        response = self._client.messages.create(
            model=ConfigReader.get("model"),
            max_tokens=128,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip().strip("'\"")
