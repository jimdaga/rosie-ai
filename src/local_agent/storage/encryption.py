"""Encryption utilities for storing sensitive credentials."""
import os
from pathlib import Path
from cryptography.fernet import Fernet


def get_fernet_key() -> bytes:
    """Get Fernet encryption key from env var or file, generating if needed.

    Checks in order:
    1. ROSIE_ENCRYPTION_KEY environment variable
    2. ~/.rosie/encryption.key file
    3. Generates new key and saves to file if neither exists

    Returns:
        Fernet key as bytes
    """
    # Check environment variable first
    env_key = os.getenv("ROSIE_ENCRYPTION_KEY") or os.getenv("LOCAL_AGENT_ENCRYPTION_KEY")
    if env_key:
        return env_key.encode()

    # Check file-based key
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
    key_file = data_dir.parent / 'encryption.key'

    if key_file.exists():
        return key_file.read_bytes()

    # Generate new key and save
    key = Fernet.generate_key()
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key_file.write_bytes(key)
    # Set file permissions to user-only read/write (0o600)
    key_file.chmod(0o600)

    return key


def encrypt_token(plaintext: str) -> str:
    """Encrypt a plaintext token using Fernet.

    Args:
        plaintext: The plaintext string to encrypt

    Returns:
        Encrypted ciphertext as string

    Raises:
        ValueError: If plaintext is empty
    """
    if not plaintext:
        raise ValueError("Cannot encrypt empty string")

    f = Fernet(get_fernet_key())
    return f.encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    """Decrypt a Fernet ciphertext back to plaintext.

    Args:
        ciphertext: The encrypted string

    Returns:
        Decrypted plaintext as string

    Raises:
        InvalidToken: If ciphertext is invalid or corrupted
    """
    f = Fernet(get_fernet_key())
    return f.decrypt(ciphertext.encode()).decode()
