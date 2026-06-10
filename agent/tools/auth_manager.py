import pickle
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

    Tokens are cached in the token_store directory defined in config.yaml.
    On first run call get_credentials() — it opens a browser for consent.
    On subsequent runs the cached token is refreshed automatically.
    """

    @staticmethod
    def get_credentials(service: str, scopes: list[str]) -> Credentials:
        token_dir = Path(ConfigReader.get("token_store"))
        token_dir.mkdir(parents=True, exist_ok=True)
        token_path = token_dir / f"{service}.pickle"

        creds: Credentials | None = None

        if token_path.exists():
            with open(token_path, "rb") as f:
                creds = pickle.load(f)
            logger.debug("Loaded cached token for %s", service)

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

            with open(token_path, "wb") as f:
                pickle.dump(creds, f)
            logger.info("Token saved for %s", service)

        return creds
