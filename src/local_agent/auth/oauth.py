"""OAuth2 authentication with Google Workspace."""
import structlog
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

logger = structlog.get_logger()

SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/documents.readonly',
    'https://www.googleapis.com/auth/calendar.readonly',
    'https://www.googleapis.com/auth/userinfo.profile',
]

CALENDAR_SCOPE = 'https://www.googleapis.com/auth/calendar.readonly'
PROFILE_SCOPE = 'https://www.googleapis.com/auth/userinfo.profile'


def has_valid_credentials(token_path: Path) -> bool:
    """Check if a valid (or refreshable) token exists without triggering browser flow.

    Args:
        token_path: Path to token.json

    Returns:
        True if valid or refreshable credentials exist on disk
    """
    if not token_path.exists():
        return False
    try:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if creds.valid:
            return True
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json())
            return True
    except Exception:
        pass
    return False


def clear_credentials(token_path: Path) -> None:
    """Remove stored credentials to log the user out.

    Args:
        token_path: Path to token.json
    """
    if token_path.exists():
        token_path.unlink()


def get_credentials(
    client_secrets_path: Path,
    token_path: Path,
) -> Credentials:
    """Get valid OAuth2 credentials. Loads from disk, refreshes if expired, or opens browser flow.

    Args:
        client_secrets_path: Path to OAuth client secrets JSON file
        token_path: Path to store/load token.json

    Returns:
        Valid Google OAuth2 credentials

    Raises:
        FileNotFoundError: If client_secrets_path does not exist
    """
    creds = None

    if not client_secrets_path.exists():
        raise FileNotFoundError(
            f"OAuth client secrets not found at {client_secrets_path}. "
            "Download from GCP Console -> APIs & Services -> Credentials."
        )

    # Load existing token
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        logger.info("loaded_existing_token", token_path=str(token_path))

    # Refresh or initiate new flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                logger.info("token_refreshed")
            except Exception as e:
                logger.warning("token_refresh_failed", error=str(e))
                creds = None  # Fall through to browser flow

        if not creds:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(client_secrets_path), SCOPES
            )
            creds = flow.run_local_server(port=0)
            logger.info("browser_auth_completed")

        # Save credentials
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())
        logger.info("token_saved", token_path=str(token_path))

        # Verify refresh_token was persisted
        if not creds.refresh_token:
            logger.warning("no_refresh_token",
                hint="Delete token.json and re-authenticate to get a refresh token")

    return creds


def check_calendar_scope(credentials) -> bool:
    """Check if credentials include calendar.readonly scope."""
    return CALENDAR_SCOPE in (credentials.scopes or [])


def get_user_profile(credentials) -> dict:
    """Fetch Google user profile (name, photo URL).
    Returns dict with 'name', 'given_name', 'picture' keys, or empty dict on failure.
    """
    try:
        from googleapiclient.discovery import build
        service = build('oauth2', 'v2', credentials=credentials)
        info = service.userinfo().get().execute()
        return {
            'name': info.get('name', ''),
            'given_name': info.get('given_name', ''),
            'email': info.get('email', ''),
            'picture': info.get('picture', ''),
        }
    except Exception as e:
        logger.warning("user_profile_fetch_failed", error=str(e))
        return {}
