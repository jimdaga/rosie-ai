"""CLI entry point for local-agent setup and sync."""
import argparse
import structlog
from pathlib import Path
from dotenv import load_dotenv
import os
import time

from rich.console import Console
from local_agent.auth.oauth import get_credentials
from local_agent.gmail.client import build_gmail_service
from local_agent.gmail.sync import sync_messages
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.storage.models import update_sync_state
from local_agent.gdocs.client import build_docs_service
from local_agent.indexing.orchestrator import run_indexing
from local_agent.embeddings.vectorstore import VectorStore
from local_agent.query import QueryEngine
from local_agent.sync.daemon import SyncDaemon

logger = structlog.get_logger()


def get_config():
    """Load configuration from environment variables."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    return data_dir, secrets_path


def cmd_auth(args):
    """Authenticate with Google Workspace."""
    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    token_path = data_dir / 'token.json'
    creds = get_credentials(secrets_path, token_path)
    print(f"Authenticated successfully. Token saved to {token_path}")


def cmd_sync(args):
    """Sync Gmail messages to local database."""
    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'

    creds = get_credentials(secrets_path, token_path)
    service = build_gmail_service(creds)
    conn = get_db_connection(db_path)
    init_schema(conn)

    count = sync_messages(service, conn, days_back=args.days)
    print(f"Synced {count} messages to {db_path}")
    conn.close()


def cmd_index(args):
    """Index synced content into the knowledge base."""
    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'
    chroma_path = str(data_dir / 'chroma_db')

    creds = get_credentials(secrets_path, token_path)
    gmail_service = build_gmail_service(creds)
    docs_service = build_docs_service(creds)
    conn = get_db_connection(db_path)
    init_schema(conn)
    vector_store = VectorStore(persist_path=chroma_path)

    result = run_indexing(conn, gmail_service, docs_service, vector_store)
    print(f"Rosie indexed {result['email_chunks']} email chunks and {result['doc_chunks']} doc chunks.")
    print(f"Total vectors in knowledge base: {result['total_vectors']}")
    conn.close()


def cmd_chat(args, input_fn=input):
    """Start interactive chat with Rosie."""
    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    chroma_path = str(data_dir / 'chroma_db')

    # Initialize VectorStore and check if empty
    vector_store = VectorStore(persist_path=chroma_path)
    if vector_store.count() == 0:
        console = Console()
        console.print("[yellow]No indexed data found. Run \"local-agent index\" to build the knowledge base before chatting.[/yellow]")
        return

    # Initialize QueryEngine (uses ADC for auth, no API key needed)
    engine = QueryEngine(vector_store=vector_store)
    console = Console()

    # REPL loop
    while True:
        try:
            question = input_fn("rosie> ")
            if question.strip().lower() in ('exit', 'quit'):
                console.print("[dim]Goodbye.[/dim]")
                break
            if not question.strip():
                continue

            console.print()
            console.print("[bold steel_blue1]Rosie:[/bold steel_blue1]")
            for chunk in engine.query(question):
                console.print(chunk, end="", highlight=False)
            console.print()
            console.print()

        except KeyboardInterrupt:
            console.print("\n[dim]Goodbye.[/dim]")
            break
        except Exception as e:
            console.print(f"\n[red]{e}[/red]")
            console.print()


def cmd_run(args, input_fn=input):
    """Start background sync and interactive chat."""
    data_dir, secrets_path = get_config()
    data_dir.mkdir(parents=True, exist_ok=True)
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'
    chroma_path = str(data_dir / 'chroma_db')

    # Build services for sync
    creds = get_credentials(secrets_path, token_path)
    gmail_service = build_gmail_service(creds)
    docs_service = build_docs_service(creds)
    conn = get_db_connection(db_path)
    init_schema(conn)
    vector_store = VectorStore(persist_path=chroma_path)

    def do_sync():
        """Full sync pipeline: Gmail sync + indexing."""
        count = sync_messages(gmail_service, conn)
        if count > 0:
            run_indexing(conn, gmail_service, docs_service, vector_store)
        logger.info("sync_cycle_complete", new_messages=count)

    # Start background sync daemon
    daemon = SyncDaemon(sync_fn=do_sync, sync_interval=600)
    daemon.start()

    console = Console()
    console.print("[dim]Background sync started (every 10 minutes). Starting chat...[/dim]")
    console.print()

    try:
        # Reuse cmd_chat logic but with existing vector_store
        engine = QueryEngine(vector_store=vector_store)

        while True:
            try:
                question = input_fn("rosie> ")
                if question.strip().lower() in ('exit', 'quit'):
                    console.print("[dim]Goodbye.[/dim]")
                    break
                if not question.strip():
                    continue

                console.print()
                console.print("[bold steel_blue1]Rosie:[/bold steel_blue1]")
                for chunk in engine.query(question):
                    console.print(chunk, end="", highlight=False)
                console.print()
                console.print()
            except KeyboardInterrupt:
                console.print("\n[dim]Goodbye.[/dim]")
                break
            except Exception as e:
                console.print(f"\n[red]{e}[/red]")
                console.print()
    finally:
        daemon.stop(timeout=10)
        conn.close()
        console.print("[dim]Background sync stopped.[/dim]")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(prog='local-agent', description='Local AI Personal Knowledge Agent')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # auth command
    auth_parser = subparsers.add_parser('auth', help='Authenticate with Google Workspace')
    auth_parser.set_defaults(func=cmd_auth)

    # sync command
    sync_parser = subparsers.add_parser('sync', help='Sync Gmail messages to local database')
    sync_parser.add_argument('--days', type=int, default=30, help='Number of days to sync (default: 30)')
    sync_parser.set_defaults(func=cmd_sync)

    # index command
    index_parser = subparsers.add_parser('index', help='Index synced content into the knowledge base')
    index_parser.set_defaults(func=cmd_index)

    # chat command
    chat_parser = subparsers.add_parser('chat', help='Start interactive chat with Rosie')
    chat_parser.set_defaults(func=cmd_chat)

    # run command
    run_parser = subparsers.add_parser('run', help='Start background sync and interactive chat')
    run_parser.set_defaults(func=cmd_run)

    args = parser.parse_args()
    if hasattr(args, 'func'):
        args.func(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
