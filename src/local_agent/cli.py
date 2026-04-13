"""CLI entry point for local-agent setup."""
import argparse
from pathlib import Path
from dotenv import load_dotenv
import os


def get_config():
    """Load configuration from environment variables."""
    load_dotenv()
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    return data_dir, secrets_path


def cmd_auth(args):
    """Authenticate with Google Workspace."""
    from local_agent.auth.oauth import get_credentials

    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    token_path = data_dir / 'token.json'
    creds = get_credentials(secrets_path, token_path)
    print(f"Authenticated successfully. Token saved to {token_path}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(prog='local-agent', description='Local AI Personal Knowledge Agent')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # auth command
    auth_parser = subparsers.add_parser('auth', help='Authenticate with Google Workspace')
    auth_parser.set_defaults(func=cmd_auth)

    args = parser.parse_args()
    if hasattr(args, 'func'):
        args.func(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
