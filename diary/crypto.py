"""
Encryption module for Diary CLI using AES-256-GCM.
"""

import base64
import getpass
import hashlib
import os
import secrets
from pathlib import Path
from typing import Optional, Tuple

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes


class EncryptionError(Exception):
    """Encryption-related error."""
    pass


class DecryptionError(Exception):
    """Decryption-related error."""
    pass


def generate_key_file(output_path: Path, key_size: int = 32) -> None:
    """
    Generate a random key file.
    
    Args:
        output_path: Path to save the key file
        key_size: Size of the key in bytes (default 32 for AES-256)
    """
    key = secrets.token_bytes(key_size)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(key)
    
    # Set restrictive permissions (readable only by owner)
    os.chmod(output_path, 0o600)


def load_key_file(key_path: Path) -> bytes:
    """Load key from file."""
    with open(key_path, "rb") as f:
        return f.read()


def derive_key(key_file_data: bytes, password: str, 
               salt: Optional[bytes] = None,
               iterations: int = 100000) -> Tuple[bytes, bytes]:
    """
    Derive encryption key from key file and password.
    
    Args:
        key_file_data: Raw key file content
        password: User password
        salt: Optional salt (generated if not provided)
        iterations: PBKDF2 iterations
    
    Returns:
        Tuple of (derived_key, salt)
    """
    if salt is None:
        salt = secrets.token_bytes(16)
    
    # Combine key file data with password
    combined = key_file_data + password.encode("utf-8")
    
    # Use PBKDF2 to derive key
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,  # 256 bits for AES-256
        salt=salt,
        iterations=iterations,
    )
    derived_key = kdf.derive(combined)
    
    return derived_key, salt


def encrypt_data(plaintext: bytes, key: bytes, 
                 associated_data: Optional[bytes] = None) -> bytes:
    """
    Encrypt data using AES-256-GCM.
    
    Args:
        plaintext: Data to encrypt
        key: 32-byte encryption key
        associated_data: Optional associated data for authentication
    
    Returns:
        Encrypted data with nonce prepended (nonce + ciphertext + tag)
    """
    if len(key) != 32:
        raise EncryptionError("Key must be 32 bytes for AES-256")
    
    # Generate random nonce
    nonce = secrets.token_bytes(12)  # 96 bits for GCM
    
    # Encrypt
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data)
    
    # Return nonce + ciphertext
    return nonce + ciphertext


def decrypt_data(encrypted_data: bytes, key: bytes,
                 associated_data: Optional[bytes] = None) -> bytes:
    """
    Decrypt data using AES-256-GCM.
    
    Args:
        encrypted_data: Encrypted data (nonce + ciphertext + tag)
        key: 32-byte encryption key
        associated_data: Optional associated data for authentication
    
    Returns:
        Decrypted plaintext
    """
    if len(key) != 32:
        raise DecryptionError("Key must be 32 bytes for AES-256")
    
    if len(encrypted_data) < 28:  # 12 (nonce) + 16 (tag) minimum
        raise DecryptionError("Invalid encrypted data")
    
    # Extract nonce and ciphertext
    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]
    
    # Decrypt
    aesgcm = AESGCM(key)
    try:
        plaintext = aesgcm.decrypt(nonce, ciphertext, associated_data)
        return plaintext
    except Exception as e:
        raise DecryptionError(f"Decryption failed: {e}")


def encrypt_file(input_path: Path, output_path: Path, key: bytes,
                 associated_data: Optional[bytes] = None) -> None:
    """
    Encrypt a file.
    
    Args:
        input_path: Path to input file
        output_path: Path to output encrypted file
        key: Encryption key
        associated_data: Optional associated data
    """
    with open(input_path, "rb") as f:
        plaintext = f.read()
    
    encrypted = encrypt_data(plaintext, key, associated_data)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(encrypted)


def decrypt_file(input_path: Path, output_path: Path, key: bytes,
                 associated_data: Optional[bytes] = None) -> None:
    """
    Decrypt a file.
    
    Args:
        input_path: Path to encrypted file
        output_path: Path to output decrypted file
        key: Encryption key
        associated_data: Optional associated data
    """
    with open(input_path, "rb") as f:
        encrypted_data = f.read()
    
    plaintext = decrypt_data(encrypted_data, key, associated_data)
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(plaintext)


class EncryptedSession:
    """Manages encrypted session for a repository."""

    def __init__(self, repo_name: str, key_file_path: Path, password: str):
        """
        Initialize encrypted session.
        
        Args:
            repo_name: Repository name
            key_file_path: Path to key file
            password: User password
        """
        self.repo_name = repo_name
        self.key_file_path = key_file_path
        
        # Load key file
        key_file_data = load_key_file(key_file_path)
        
        # Derive encryption key
        self._key, _ = derive_key(key_file_data, password)

    def get_key(self) -> bytes:
        """Get the derived encryption key."""
        return self._key

    def encrypt_content(self, content: str) -> bytes:
        """Encrypt text content."""
        return encrypt_data(content.encode("utf-8"), self._key)

    def decrypt_content(self, encrypted_data: bytes) -> str:
        """Decrypt to text content."""
        plaintext = decrypt_data(encrypted_data, self._key)
        return plaintext.decode("utf-8")


def prompt_password(confirm: bool = False) -> str:
    """Prompt for password."""
    while True:
        password = getpass.getpass("Password: ")
        if not password:
            print("Password cannot be empty.")
            continue
        
        if confirm:
            confirm_password = getpass.getpass("Confirm password: ")
            if password != confirm_password:
                print("Passwords do not match. Please try again.")
                continue
        
        return password


def secure_delete(path: Path, passes: int = 3) -> None:
    """
    Securely delete a file by overwriting before removal.
    
    Args:
        path: Path to file
        passes: Number of overwrite passes
    """
    if not path.exists():
        return
    
    try:
        # Get file size
        size = path.stat().st_size
        
        # Overwrite with random data
        with open(path, "r+b") as f:
            for _ in range(passes):
                f.seek(0)
                f.write(secrets.token_bytes(size))
                f.flush()
                os.fsync(f.fileno())
        
        # Delete
        path.unlink()
    except Exception:
        # Fallback to simple delete
        path.unlink(missing_ok=True)
