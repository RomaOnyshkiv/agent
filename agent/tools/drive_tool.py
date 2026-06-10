import io
from dataclasses import dataclass

from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from agent.config.config_reader import ConfigReader
from agent.tools.auth_manager import AuthManager
from agent.utils.logger import get_logger

logger = get_logger(__name__)

EXPORTABLE_TYPES = {
    "application/vnd.google-apps.document": "text/plain",
    "application/vnd.google-apps.spreadsheet": "text/csv",
    "application/vnd.google-apps.presentation": "text/plain",
}


@dataclass
class DriveFile:
    file_id: str
    name: str
    mime_type: str
    modified_time: str


class DriveTool:

    def __init__(self) -> None:
        scopes = [ConfigReader.get("drive_scopes")]
        creds = AuthManager.get_credentials("drive", scopes)
        self._service = build("drive", "v3", credentials=creds, cache_discovery=False)

    def search(self, query: str, max_results: int = 10) -> list[DriveFile]:
        logger.debug("Drive search: %s", query)
        result = (
            self._service.files()
            .list(
                q=query,
                pageSize=max_results,
                fields="files(id, name, mimeType, modifiedTime)",
                orderBy="modifiedTime desc",
            )
            .execute()
        )
        files = result.get("files", [])
        logger.info("Drive search returned %d files", len(files))
        return [
            DriveFile(
                file_id=f["id"],
                name=f["name"],
                mime_type=f["mimeType"],
                modified_time=f.get("modifiedTime", ""),
            )
            for f in files
        ]

    def read_text(self, file: DriveFile) -> str:
        if file.mime_type in EXPORTABLE_TYPES:
            return self._export_google_doc(file)
        if file.mime_type.startswith("text/"):
            return self._download_raw(file)
        raise ValueError(
            f"Cannot read '{file.name}' as text (mimeType: {file.mime_type})"
        )

    def find_cv(self) -> DriveFile | None:
        results = self.search(
            "mimeType='application/vnd.google-apps.document' "
            "and (name contains 'CV' or name contains 'Resume' or name contains 'resume')",
            max_results=5,
        )
        return results[0] if results else None

    def _export_google_doc(self, file: DriveFile) -> str:
        export_mime = EXPORTABLE_TYPES[file.mime_type]
        logger.debug("Exporting %s as %s", file.name, export_mime)
        request = self._service.files().export_media(
            fileId=file.file_id, mimeType=export_mime
        )
        return self._download_to_string(request)

    def _download_raw(self, file: DriveFile) -> str:
        logger.debug("Downloading raw text file: %s", file.name)
        request = self._service.files().get_media(fileId=file.file_id)
        return self._download_to_string(request)

    @staticmethod
    def _download_to_string(request) -> str:
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        return buffer.getvalue().decode("utf-8", errors="replace")
