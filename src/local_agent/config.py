"""User preferences stored as a JSON file."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

_CONFIG_PATH = None


def _get_config_path() -> Path:
    global _CONFIG_PATH
    if _CONFIG_PATH is None:
        data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
        _CONFIG_PATH = data_dir.parent / 'config.json'
    return _CONFIG_PATH


def _load_config() -> dict:
    path = _get_config_path()
    if path.exists():
        try:
            return json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return {}


def _save_config(config: dict):
    path = _get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(config, indent=2))


def get_user_timezone() -> ZoneInfo:
    """Get the user's configured timezone.

    Falls back to the system's local timezone if not configured.
    """
    config = _load_config()
    tz_name = config.get("timezone")
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except (KeyError, ValueError):
            pass
    # Default: system local timezone
    return datetime.now().astimezone().tzinfo


def set_user_timezone(tz_name: str):
    """Set the user's timezone preference.

    Args:
        tz_name: IANA timezone name (e.g., 'America/New_York', 'US/Eastern')
    """
    # Validate
    ZoneInfo(tz_name)
    config = _load_config()
    config["timezone"] = tz_name
    _save_config(config)


def now_local() -> datetime:
    """Get current time in the user's configured timezone."""
    tz = get_user_timezone()
    return datetime.now(tz)


def start_of_day_local() -> datetime:
    """Get start of today (midnight) in the user's timezone, as UTC."""
    tz = get_user_timezone()
    local_now = datetime.now(tz)
    local_midnight = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    return local_midnight.astimezone(timezone.utc)


def end_of_day_local() -> datetime:
    """Get end of today (23:59:59) in the user's timezone, as UTC."""
    tz = get_user_timezone()
    local_now = datetime.now(tz)
    local_end = local_now.replace(hour=23, minute=59, second=59, microsecond=0)
    return local_end.astimezone(timezone.utc)


def get_personality_text() -> str:
    """Get user's chat personality customization text."""
    config = _load_config()
    return config.get("personality", "Friendly and helpful. Keep responses concise but thorough.")


def set_personality_text(text: str):
    """Set user's chat personality customization text."""
    config = _load_config()
    config["personality"] = text
    _save_config(config)


def get_integration_enabled(service: str) -> bool:
    """Check if integration is enabled. Returns False if not configured.

    Args:
        service: Integration name ('jira', 'github')
    """
    config = _load_config()
    integrations = config.get("integrations", {})
    return integrations.get(service, {}).get("enabled", False)


def set_integration_enabled(service: str, enabled: bool):
    """Enable/disable an integration.

    Args:
        service: Integration name ('jira', 'github')
        enabled: Whether integration is enabled
    """
    config = _load_config()
    if "integrations" not in config:
        config["integrations"] = {}
    if service not in config["integrations"]:
        config["integrations"][service] = {}
    config["integrations"][service]["enabled"] = enabled
    _save_config(config)
