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
    return {
        "rosie-tools": {
            "command": sys.executable,
            "args": ["-m", "local_agent.mcp_layer.rosie_server"],
            "env": {}
        }
    }


def load_mcp_config(config_path: Path | str | None = None) -> dict:
    """Load MCP server configuration from JSON file.

    Args:
        config_path: Path to JSON config file. If None, derives from
                     LOCAL_AGENT_DATA_DIR env var's parent directory,
                     defaulting to ~/.local-agent/mcp_servers.json

    Returns:
        Dict mapping server name to server config (command, args, env).
        Falls back to default config if file doesn't exist or is invalid.
    """
    # Determine config path
    if config_path is None:
        data_dir = Path(
            os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')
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
