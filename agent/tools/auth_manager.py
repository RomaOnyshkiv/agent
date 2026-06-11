import json
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from agent.config.config_reader import ConfigReader
from agent.utils.logger import get_logger

logger = get_logger(__name__)

CREDENTIALS_FILE = Path("credentials.json")


class AuthManager:
    """Creates, refreshes, and persists Google OAuth2 credentials.

    Tokens are cached as JSON in the token_store directory defined in
    config.yaml, readable only by the current user.
    On first run call get_credentials() — it opens a browser for consent.
    On subsequent runs the cached token is refreshed automatically.
    """

    @staticmethod
    def get_credentials(service: str, scopes: list[str]) -> Credentials:
        token_dir = Path(ConfigReader.get("token_store"))
        token_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        token_path = token_dir / f"{service}.json"

        creds: Credentials | None = None

        if token_path.exists():
            try:
                creds = Credentials.from_authorized_user_info(
                    json.loads(token_path.read_text(encoding="utf-8")), scopes
                )
                logger.debug("Loaded cached token for %s", service)
            except (ValueError, json.JSONDecodeError):
                logger.warning("Cached token for %s is invalid — re-authenticating", service)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                logger.info("Refreshing expired token for %s", service)
                creds.refresh(Request())
            else:
                if not CREDENTIALS_FILE.exists():
                    raise FileNotFoundError(
                        "credentials.json not found. "
                        "Download it from Google Cloud Console → APIs & Services → Credentials."
                    )
                logger.info("Starting OAuth flow for %s (browser will open)", service)
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(CREDENTIALS_FILE), scopes
                )
                creds = flow.run_local_server(port=0)

            AuthManager._save_token(token_path, creds)
            logger.info("Token saved for %s", service)

        return creds

    @staticmethod
    def _save_token(token_path: Path, creds: Credentials) -> None:
        fd = os.open(token_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
