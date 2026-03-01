"""
Tests for BackupManager — pre-validation and backup pipeline.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from pydantic import SecretStr

import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.backup_manager import _check_password_strength, _sha256_file


class TestPasswordStrength:
    """Tests for password strength validation."""

    def test_weak_password(self):
        """Short simple password should fail."""
        assert _check_password_strength("abc") is False

    def test_strong_password(self):
        """Complex password should pass."""
        # With zxcvbn fallback (length >= 12)
        assert _check_password_strength("MyStr0ng!P@ssw0rd2024") is True

    def test_empty_password(self):
        assert _check_password_strength("") is False


class TestSha256File:
    """Tests for file checksum computation."""

    def test_known_hash(self):
        """SHA-256 of known content should match expected hash."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            f.write(b"hello world")
            f.flush()
            path = Path(f.name)

        try:
            digest = _sha256_file(path)
            # SHA-256 of "hello world"
            expected = "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9"
            assert digest == expected
        finally:
            path.unlink()

    def test_empty_file(self):
        """SHA-256 of empty file should match expected hash."""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            path = Path(f.name)

        try:
            digest = _sha256_file(path)
            expected = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
            assert digest == expected
        finally:
            path.unlink()
