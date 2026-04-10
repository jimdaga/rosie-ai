import pytest
from local_agent.config import (
    get_personality_text,
    set_personality_text,
    get_integration_enabled,
    set_integration_enabled,
)
from local_agent.storage.models import (
    save_credential,
    get_credential,
    delete_credential,
)


@pytest.fixture
def clean_config(monkeypatch, tmp_path):
    """Clean config environment for each test."""
    import local_agent.config as config_module

    # Set LOCAL_AGENT_DATA_DIR to tmp_path/data
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("LOCAL_AGENT_DATA_DIR", str(data_dir))

    # Reset config path to force re-resolution
    config_module._CONFIG_PATH = None

    return tmp_path


# Personality text tests


def test_get_personality_text_default(clean_config):
    """Test that get_personality_text returns default when not set."""
    text = get_personality_text()
    assert text == "Friendly and helpful. Keep responses concise but thorough."


def test_set_and_get_personality_text(clean_config):
    """Test that set_personality_text persists and get_personality_text retrieves."""
    set_personality_text("Be sarcastic")
    text = get_personality_text()
    assert text == "Be sarcastic"


# Integration toggle tests


def test_get_integration_enabled_default_false(clean_config):
    """Test that get_integration_enabled returns False when not configured."""
    enabled = get_integration_enabled("jira")
    assert enabled is False


def test_set_integration_enabled_jira_true(clean_config):
    """Test that set_integration_enabled persists and get_integration_enabled retrieves."""
    set_integration_enabled("jira", True)
    enabled = get_integration_enabled("jira")
    assert enabled is True


def test_set_integration_enabled_github_false(clean_config):
    """Test that set_integration_enabled can set to False."""
    set_integration_enabled("github", True)
    set_integration_enabled("github", False)
    enabled = get_integration_enabled("github")
    assert enabled is False


# Credential CRUD tests


def test_save_credential_stores_encrypted(db_conn, mock_encryption_key):
    """Test that save_credential stores encrypted data."""
    data = {"email": "a@b.com", "token": "tok123"}
    save_credential(db_conn, "jira", data)

    # Verify via raw SQL that encrypted_data is NOT plaintext
    cursor = db_conn.execute(
        "SELECT encrypted_data FROM credentials WHERE service = 'jira'"
    )
    row = cursor.fetchone()
    assert row is not None
    encrypted_data = row[0] if isinstance(row[0], str) else row['encrypted_data']
    # Should not contain plaintext token
    assert "tok123" not in encrypted_data


def test_get_credential_returns_decrypted(db_conn, mock_encryption_key):
    """Test that get_credential returns decrypted data after save."""
    data = {"email": "a@b.com", "token": "tok123"}
    save_credential(db_conn, "jira", data)

    retrieved = get_credential(db_conn, "jira")
    assert retrieved == data


def test_get_credential_not_found(db_conn, mock_encryption_key):
    """Test that get_credential returns None when no credential saved."""
    retrieved = get_credential(db_conn, "github")
    assert retrieved is None


def test_save_credential_upserts(db_conn, mock_encryption_key):
    """Test that save_credential twice for same service updates (upsert)."""
    data1 = {"email": "first@example.com", "token": "token1"}
    data2 = {"email": "second@example.com", "token": "token2"}

    save_credential(db_conn, "jira", data1)
    save_credential(db_conn, "jira", data2)

    # Verify only one row exists
    cursor = db_conn.execute("SELECT COUNT(*) FROM credentials WHERE service = 'jira'")
    count = cursor.fetchone()[0]
    assert count == 1

    # Verify data is updated
    retrieved = get_credential(db_conn, "jira")
    assert retrieved == data2


def test_delete_credential_removes(db_conn, mock_encryption_key):
    """Test that delete_credential removes credential."""
    data = {"email": "a@b.com", "token": "tok123"}
    save_credential(db_conn, "jira", data)

    result = delete_credential(db_conn, "jira")
    assert result is True

    # Verify get_credential returns None after delete
    retrieved = get_credential(db_conn, "jira")
    assert retrieved is None


def test_delete_credential_not_found(db_conn, mock_encryption_key):
    """Test that delete_credential returns False when service not found."""
    result = delete_credential(db_conn, "nonexistent")
    assert result is False
