"""
Tests for encryption module.
"""

import os
import tempfile
from pathlib import Path

import pytest

from diary.crypto import (
    decrypt_data,
    derive_key,
    encrypt_data,
    encrypt_file,
    decrypt_file,
    generate_key_file,
    load_key_file,
    secure_delete,
)


class TestCrypto:
    """Test encryption functionality."""

    def test_derive_key(self):
        """Test key derivation."""
        key_file_data = b"test_key_file_data_32bytes_long!!"
        password = "test_password"
        
        key1, salt1 = derive_key(key_file_data, password)
        key2, salt2 = derive_key(key_file_data, password, salt=salt1)
        
        assert len(key1) == 32
        assert key1 == key2
        assert salt1 == salt2

    def test_encrypt_decrypt(self):
        """Test encryption and decryption."""
        key = os.urandom(32)
        plaintext = b"Hello, World!"
        
        encrypted = encrypt_data(plaintext, key)
        decrypted = decrypt_data(encrypted, key)
        
        assert decrypted == plaintext

    def test_encrypt_decrypt_with_associated_data(self):
        """Test encryption with associated data."""
        key = os.urandom(32)
        plaintext = b"Hello, World!"
        associated_data = b"additional_data"
        
        encrypted = encrypt_data(plaintext, key, associated_data)
        decrypted = decrypt_data(encrypted, key, associated_data)
        
        assert decrypted == plaintext

    def test_encrypt_decrypt_string(self):
        """Test encryption and decryption of string."""
        key = os.urandom(32)
        plaintext = "Hello, 世界! 🌍"
        
        encrypted = encrypt_data(plaintext.encode("utf-8"), key)
        decrypted = decrypt_data(encrypted, key).decode("utf-8")
        
        assert decrypted == plaintext

    def test_key_file_generation(self):
        """Test key file generation."""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            key_path = Path(f.name)
        
        try:
            generate_key_file(key_path)
            
            assert key_path.exists()
            assert key_path.stat().st_size == 32
            
            key_data = load_key_file(key_path)
            assert len(key_data) == 32
        finally:
            key_path.unlink(missing_ok=True)

    def test_file_encryption(self):
        """Test file encryption."""
        key = os.urandom(32)
        
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
            f.write("Secret content")
            input_path = Path(f.name)
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".enc") as f:
            output_path = Path(f.name)
        
        try:
            encrypt_file(input_path, output_path, key)
            
            assert output_path.exists()
            
            # Decrypt
            with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".txt") as f:
                decrypt_path = Path(f.name)
            
            try:
                decrypt_file(output_path, decrypt_path, key)
                
                with open(decrypt_path, "r") as f:
                    content = f.read()
                
                assert content == "Secret content"
            finally:
                decrypt_path.unlink(missing_ok=True)
        finally:
            input_path.unlink(missing_ok=True)
            output_path.unlink(missing_ok=True)

    def test_secure_delete(self):
        """Test secure file deletion."""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test content")
            file_path = Path(f.name)
        
        assert file_path.exists()
        
        secure_delete(file_path)
        
        assert not file_path.exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
