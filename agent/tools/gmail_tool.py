import base64
import email as email_lib
from dataclasses import dataclass

from googleapiclient.discovery import build

from agent.config.config_reader import ConfigReader
from agent.tools.auth_manager import AuthManager
from agent.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class MailMessage:
    message_id: str
    subject: str
    sender: str
    date: str
    body: str
    snippet: str


class GmailTool:

    def __init__(self) -> None:
        scopes = [ConfigReader.get("gmail_scopes")]
        creds = AuthManager.get_credentials("gmail", scopes)
        self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)

    def list_unread_ids(self, max_results: int = 30) -> list[str]:
        logger.debug("Fetching up to %d unread message IDs", max_results)
        result = (
            self._service.users()
            .messages()
            .list(userId="me", labelIds=["INBOX", "UNREAD"], maxResults=max_results)
            .execute()
        )
        messages = result.get("messages", [])
        return [m["id"] for m in messages]

    def get_message(self, message_id: str) -> MailMessage:
        raw = (
            self._service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        return self._parse_message(raw)

    def fetch_unread(self, max_results: int = 30) -> list[MailMessage]:
        ids = self.list_unread_ids(max_results)
        messages = []
        for mid in ids:
            try:
                messages.append(self.get_message(mid))
            except Exception as exc:
                logger.warning("Could not fetch message %s: %s", mid, exc)
        logger.info("Fetched %d messages", len(messages))
        return messages

    @staticmethod
    def _parse_message(raw: dict) -> MailMessage:
        headers = {
            h["name"].lower(): h["value"]
            for h in raw.get("payload", {}).get("headers", [])
        }
        body = GmailTool._extract_body(raw.get("payload", {}))
        return MailMessage(
            message_id=raw["id"],
            subject=headers.get("subject", "(no subject)"),
            sender=headers.get("from", "unknown"),
            date=headers.get("date", ""),
            body=body,
            snippet=raw.get("snippet", ""),
        )

    @staticmethod
    def _extract_body(payload: dict) -> str:
        mime = payload.get("mimeType", "")
        body_data = payload.get("body", {}).get("data", "")

        if mime == "text/plain" and body_data:
            return base64.urlsafe_b64decode(body_data).decode("utf-8", errors="replace")

        for part in payload.get("parts", []):
            text = GmailTool._extract_body(part)
            if text:
                return text

        if body_data:
            return base64.urlsafe_b64decode(body_data).decode("utf-8", errors="replace")

        return payload.get("snippet", "")
