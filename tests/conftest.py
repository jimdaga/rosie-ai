import pytest
from pathlib import Path
from local_agent.storage.database import get_db_connection, init_schema


@pytest.fixture
def tmp_db_path(tmp_path):
    return tmp_path / "test_emails.db"


@pytest.fixture
def db_conn(tmp_db_path):
    conn = get_db_connection(tmp_db_path)
    init_schema(conn)
    yield conn
    conn.close()
