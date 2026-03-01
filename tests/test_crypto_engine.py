"""
Tests for CryptoEngine — AES-256-GCM encryption with Argon2id key derivation.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from pydantic import SecretStr


# Add project root to path
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.crypto_engine import derive_key, encrypt, decrypt, encrypt_file, decrypt_file
from app.config.constants import ARGON2_HASH_LEN, ARGON2_SALT_LEN, AES_NONCE_LEN


class TestKeyDerivation:
    """Tests for Argon2id key derivation."""

    def test_key_length(self):
        """Derived key should be 32 bytes (256-bit)."""
        password = SecretStr("test-password-123!")
        salt = os.urandom(ARGON2_SALT_LEN)
        key = derive_key(password, salt)
        assert len(key) == ARGON2_HASH_LEN

    def test_deterministic(self):
        """Same password + salt should produce the same key."""
        password = SecretStr("deterministic-test")
        salt = os.urandom(ARGON2_SALT_LEN)
        key1 = derive_key(password, salt)
        key2 = derive_key(SecretStr("deterministic-test"), salt)
        assert key1 == key2

    def test_different_salt(self):
        """Different salts should produce different keys."""
        password = SecretStr("same-password")
        key1 = derive_key(password, os.urandom(ARGON2_SALT_LEN))
        key2 = derive_key(SecretStr("same-password"), os.urandom(ARGON2_SALT_LEN))
        assert key1 != key2

    def test_different_password(self):
        """Different passwords should produce different keys."""
        salt = os.urandom(ARGON2_SALT_LEN)
        key1 = derive_key(SecretStr("password-one"), salt)
        key2 = derive_key(SecretStr("password-two"), salt)
        assert key1 != key2


class TestEncryptDecrypt:
    """Tests for in-memory AES-256-GCM encrypt/decrypt."""

    def test_round_trip(self):
        """Encrypted data should decrypt back to original."""
        password = SecretStr("strong-test-password!")
        plaintext = b"Hello, World! This is a test message for encryption."
        ciphertext = encrypt(plaintext, password)
        decrypted = decrypt(ciphertext, SecretStr("strong-test-password!"))
        assert decrypted == plaintext

    def test_output_format(self):
        """Output should be [salt 16B][nonce 12B][ciphertext + tag]."""
        password = SecretStr("format-test-password!")
        plaintext = b"test data"
        ciphertext = encrypt(plaintext, password)
        # Minimum length: salt(16) + nonce(12) + data + tag(16)
        assert len(ciphertext) >= ARGON2_SALT_LEN + AES_NONCE_LEN + len(plaintext) + 16

    def test_wrong_password(self):
        """Decrypting with wrong password should raise an error."""
        password = SecretStr("correct-password")
        ciphertext = encrypt(b"secret data", password)
        with pytest.raises(Exception):
            decrypt(ciphertext, SecretStr("wrong-password"))

    def test_tampered_data(self):
        """Tampered ciphertext should fail authentication."""
        password = SecretStr("tamper-test")
        ciphertext = bytearray(encrypt(b"important data", password))
        # Tamper with the last byte (the GCM authentication tag)
        ciphertext[-1] ^= 0xFF
        with pytest.raises(Exception):
            decrypt(bytes(ciphertext), SecretStr("tamper-test"))

    def test_empty_data(self):
        """Empty plaintext should encrypt and decrypt correctly."""
        password = SecretStr("empty-test-pwd!")
        ciphertext = encrypt(b"", password)
        decrypted = decrypt(ciphertext, SecretStr("empty-test-pwd!"))
        assert decrypted == b""

    def test_large_data(self):
        """Should handle larger data correctly."""
        password = SecretStr("large-data-test!")
        plaintext = os.urandom(1024 * 100)  # 100 KB
        ciphertext = encrypt(plaintext, password)
        decrypted = decrypt(ciphertext, SecretStr("large-data-test!"))
        assert decrypted == plaintext


class TestFileEncryption:
    """Tests for file-level encrypt/decrypt."""

    def test_file_round_trip(self):
        """File encryption should produce a valid encrypted file that decrypts."""
        password = SecretStr("file-test-password!")
        plaintext = b"File content for encryption test.\n" * 100

        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "test.txt"
            enc = Path(tmpdir) / "test.enc"
            dec = Path(tmpdir) / "test_dec.txt"

            src.write_bytes(plaintext)
            encrypt_file(src, enc, password)

            assert enc.exists()
            assert enc.read_bytes() != plaintext  # Not plaintext

            decrypt_file(enc, dec, SecretStr("file-test-password!"))
            assert dec.read_bytes() == plaintext
