from pathlib import Path

from agent.config.config_reader import ConfigReader
from agent.utils.logger import get_logger

logger = get_logger(__name__)


class FileTool:

    def __init__(self) -> None:
        self._templates_dir = Path(ConfigReader.get("templates_dir"))
        self._output_dir = Path(ConfigReader.get("output_dir"))
        self._templates_dir.mkdir(parents=True, exist_ok=True)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _safe_join(directory: Path, name: str) -> Path:
        # Reject names that would escape the directory (path traversal)
        if Path(name).name != name or name in (".", ".."):
            raise ValueError(f"Invalid filename: {name!r}")
        return directory / name

    def read_template(self, name: str) -> str:
        path = self._safe_join(self._templates_dir, name)
        if not path.exists():
            raise FileNotFoundError(
                f"Template '{name}' not found in {self._templates_dir}. "
                f"Available: {self.list_templates()}"
            )
        logger.debug("Reading template: %s", name)
        return path.read_text(encoding="utf-8")

    def list_templates(self) -> list[str]:
        return [p.name for p in self._templates_dir.glob("*.md")]

    def write_output(self, filename: str, content: str) -> Path:
        path = self._safe_join(self._output_dir, filename)
        path.write_text(content, encoding="utf-8")
        logger.info("Output written: %s", path)
        return path

    def read_output(self, filename: str) -> str:
        path = self._safe_join(self._output_dir, filename)
        if not path.exists():
            raise FileNotFoundError(f"Output file not found: {path}")
        return path.read_text(encoding="utf-8")

    def list_outputs(self) -> list[str]:
        return sorted(
            p.name for p in self._output_dir.glob("*") if p.is_file()
        )
