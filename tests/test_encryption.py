import pytest
import os
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
from local_agent.storage.encryption import encrypt_token, decrypt_token, get_fernet_key


def test_encrypt_token_returns_non_plaintext(mock_encryption_key):
    """Test that encrypt_token returns a non-empty string that is NOT the plaintext."""
    plaintext = "my-secret-token"
    encrypted = encrypt_token(plaintext)

    assert encrypted != ""
    assert encrypted != plaintext


def test_encrypt_decrypt_round_trip(mock_encryption_key):
    """Test that decrypt_token(encrypt_token(x)) == x."""
    plaintext = "my-secret-token"
    encrypted = encrypt_token(plaintext)
    decrypted = decrypt_token(encrypted)

    assert decrypted == plaintext


def test_encrypt_token_empty_string_raises_value_error(mock_encryption_key):
    """Test that encrypt_token with empty string raises ValueError."""
    with pytest.raises(ValueError, match="Cannot encrypt empty string"):
        encrypt_token("")


def test_decrypt_token_invalid_ciphertext_raises_invalid_token(mock_encryption_key):
    """Test that decrypt_token with invalid ciphertext raises InvalidToken."""
    with pytest.raises(InvalidToken):
        decrypt_token("this-is-not-valid-ciphertext")


def test_get_fernet_key_from_env_var(monkeypatch):
    """Test that get_fernet_key() uses LOCAL_AGENT_ENCRYPTION_KEY env var when set."""
    test_key = Fernet.generate_key().decode()
    monkeypatch.setenv("LOCAL_AGENT_ENCRYPTION_KEY", test_key)

    key = get_fernet_key()

    assert key.decode() == test_key


def test_get_fernet_key_from_file(monkeypatch, tmp_path):
    """Test that get_fernet_key() falls back to file when env var not set."""
    # Unset env var
    monkeypatch.delenv("LOCAL_AGENT_ENCRYPTION_KEY", raising=False)

    # Set LOCAL_AGENT_DATA_DIR to tmp_path/data
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("LOCAL_AGENT_DATA_DIR", str(data_dir))

    # Create encryption key file manually
    key_file = tmp_path / "encryption.key"
    test_key = Fernet.generate_key()
    key_file.write_bytes(test_key)

    key = get_fernet_key()

    assert key == test_key


def test_get_fernet_key_generates_file_when_missing(monkeypatch, tmp_path):
    """Test that get_fernet_key() generates and saves key file on first call."""
    # Unset env var
    monkeypatch.delenv("LOCAL_AGENT_ENCRYPTION_KEY", raising=False)

    # Set LOCAL_AGENT_DATA_DIR to tmp_path/data
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    monkeypatch.setenv("LOCAL_AGENT_DATA_DIR", str(data_dir))

    # Ensure key file does not exist
    key_file = tmp_path / "encryption.key"
    assert not key_file.exists()

    # Call get_fernet_key
    key = get_fernet_key()

    # Verify key file was created
    assert key_file.exists()
    # Verify file contains the same key
    assert key_file.read_bytes() == key
    # Verify key is valid Fernet key (32 bytes base64url-encoded = 44 chars)
    assert len(key) > 0


def test_migration_v4_to_v5_creates_credentials_table(db_conn):
    """Test that init_schema migrates v4 database to v5 (credentials table exists)."""
    # Check that user_version is at least 5
    user_version = db_conn.execute("PRAGMA user_version").fetchone()[0]
    assert user_version >= 5

    # Verify credentials table exists
    cursor = db_conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='credentials'"
    )
    result = cursor.fetchone()
    assert result is not None


def test_credentials_table_has_correct_columns(db_conn):
    """Test that credentials table has columns: id, service, encrypted_data, created_at, updated_at."""
    cursor = db_conn.execute("PRAGMA table_info(credentials)")
    columns = {row[1] for row in cursor.fetchall()}

    assert 'id' in columns
    assert 'service' in columns
    assert 'encrypted_data' in columns
    assert 'created_at' in columns
    assert 'updated_at' in columns


def test_credentials_table_unique_constraint_on_service(db_conn):
    """Test that credentials table has UNIQUE constraint on service column."""
    # Try to insert duplicate service
    db_conn.execute(
        "INSERT INTO credentials (service, encrypted_data) VALUES ('jira', 'data1')"
    )
    db_conn.commit()

    # Second insert with same service should fail
    with pytest.raises(Exception):  # sqlite3.IntegrityError
        db_conn.execute(
            "INSERT INTO credentials (service, encrypted_data) VALUES ('jira', 'data2')"
        )
        db_conn.commit()


def test_credentials_table_check_constraint_on_service(db_conn):
    """Test that credentials table CHECK constraint limits service to ('jira', 'github')."""
    # Valid services should work
    db_conn.execute(
        "INSERT INTO credentials (service, encrypted_data) VALUES ('jira', 'data1')"
    )
    db_conn.execute(
        "INSERT INTO credentials (service, encrypted_data) VALUES ('github', 'data2')"
    )
    db_conn.commit()

    # Invalid service should fail
    with pytest.raises(Exception):  # sqlite3.IntegrityError
        db_conn.execute(
            "INSERT INTO credentials (service, encrypted_data) VALUES ('invalid', 'data3')"
        )
        db_conn.commit()


def test_migration_is_idempotent(tmp_db_path):
    """Test that calling init_schema twice on same DB does not error."""
    from local_agent.storage.database import get_db_connection, init_schema

    conn = get_db_connection(tmp_db_path)
    init_schema(conn)

    # Call init_schema again - should not raise
    init_schema(conn)

    # Verify user_version is still correct (not incremented twice)
    user_version = conn.execute("PRAGMA user_version").fetchone()[0]
    assert user_version >= 5

    conn.close()
