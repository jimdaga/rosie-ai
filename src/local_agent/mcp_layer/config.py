"""MCP server configuration loader."""
import json
import os
import sys
from pathlib import Path
import structlog

logger = structlog.get_logger(__name__)


def get_default_config() -> dict:
    """Return default MCP server configuration.

    Returns:
        Dict with rosie-tools server config
    """
    config = {
        "rosie-tools": {
            "command": sys.executable,
            "args": ["-m", "local_agent.mcp_layer.rosie_server"],
            "env": {}
        },
    }

    # Add Google Workspace MCP if OAuth credentials are available
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "")

    if not client_id or not client_secret:
        # Try to extract from credentials.json
        secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
        if secrets_path.exists():
            try:
                import json
                creds = json.loads(secrets_path.read_text())
                key = next(iter(creds))  # "installed" or "web"
                client_id = creds[key].get("client_id", "")
                client_secret = creds[key].get("client_secret", "")
            except Exception:
                pass

    if client_id and client_secret:
        config["google-workspace"] = {
            "command": "uvx",
            "args": [
                "workspace-mcp@latest",
                "--read-only",
                "--tools", "gmail", "calendar", "docs",
                "--single-user",
            ],
            "env": {
                "GOOGLE_OAUTH_CLIENT_ID": client_id,
                "GOOGLE_OAUTH_CLIENT_SECRET": client_secret,
            }
        }

    return config


def load_mcp_config(config_path: Path | str | None = None) -> dict:
    """Load MCP server configuration from JSON file.

    Args:
        config_path: Path to JSON config file. If None, derives from
                     ROSIE_DATA_DIR env var's parent directory,
                     defaulting to ~/.local-agent/mcp_servers.json

    Returns:
        Dict mapping server name to server config (command, args, env).
        Falls back to default config if file doesn't exist or is invalid.
    """
    # Determine config path
    if config_path is None:
        data_dir = Path(
            os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))
        ).expanduser()
        config_path = data_dir.parent / "mcp_servers.json"
    else:
        config_path = Path(config_path)

    # Try to load from file
    if not config_path.exists():
        logger.info(
            "mcp_config_not_found",
            path=str(config_path),
            using_default=True
        )
        return get_default_config()

    try:
        with open(config_path, 'r') as f:
            config = json.load(f)
        logger.info("mcp_config_loaded", path=str(config_path), servers=list(config.keys()))
        return config
    except (json.JSONDecodeError, OSError) as e:
        logger.error(
            "mcp_config_load_failed",
            path=str(config_path),
            error=str(e),
            using_default=True
        )
        return get_default_config()
