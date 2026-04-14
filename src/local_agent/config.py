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


_DEFAULT_QUICK_PROMPTS = [
    {"summary": "Team discussions", "text": "Team discussions this week", "source": "default"},
    {"summary": "Deadline emails", "text": "Recent emails about deadlines", "source": "default"},
    {"summary": "Meeting action items", "text": "Action items from meetings", "source": "default"},
]


def get_quick_prompts() -> list[dict]:
    """Get Quick Ask prompts. Each entry has 'text' and 'source' (default/user/ai).

    Returns:
        List of prompt dicts with 'text' and 'source' keys
    """
    config = _load_config()
    prompts = config.get("quick_prompts")
    if prompts is None:
        return list(_DEFAULT_QUICK_PROMPTS)
    return prompts


def set_quick_prompts(prompts: list[dict]):
    """Save Quick Ask prompts.

    Args:
        prompts: List of dicts with 'text' and 'source' keys
    """
    config = _load_config()
    config["quick_prompts"] = prompts
    _save_config(config)


def add_quick_prompt(text: str, source: str = "user", summary: str = ""):
    """Add a new Quick Ask prompt.

    Args:
        text: Full prompt text sent to chat
        source: Origin — 'user', 'ai', or 'default'
        summary: Short label shown on the dashboard (defaults to text if empty)
    """
    prompts = get_quick_prompts()
    prompts.append({"summary": summary or text, "text": text, "source": source})
    set_quick_prompts(prompts)


def update_quick_prompt(index: int, summary: str, text: str):
    """Update an existing Quick Ask prompt.

    Args:
        index: Prompt index to update
        summary: New summary label
        text: New full prompt text
    """
    prompts = get_quick_prompts()
    if 0 <= index < len(prompts):
        prompts[index]["summary"] = summary
        prompts[index]["text"] = text
        set_quick_prompts(prompts)


def remove_quick_prompt(index: int):
    """Remove a Quick Ask prompt by index."""
    prompts = get_quick_prompts()
    if 0 <= index < len(prompts):
        prompts.pop(index)
        set_quick_prompts(prompts)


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
