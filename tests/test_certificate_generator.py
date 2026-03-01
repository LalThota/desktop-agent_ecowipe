"""
Tests for CertificateGenerator — PDF generation and certificate records.
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.certificate_generator import generate_certificate, _build_certificate_hash
from app.models.wipe_certificate import WipeCertificate


class TestCertificateHash:
    """Tests for digital fingerprint generation."""

    def test_hash_is_hex(self):
        """Certificate hash should be a valid hex string."""
        cert = WipeCertificate(
            device_serial="SER001",
            device_name="Test Drive",
            capacity_bytes=32_000_000_000,
            algorithm="DoD 5220.22-M",
            passes=3,
            started_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
            completed_at=datetime(2025, 1, 1, 0, 5, tzinfo=timezone.utc),
            verification_result=True,
        )
        h = _build_certificate_hash(cert)
        assert len(h) == 64  # SHA-256 hex
        assert all(c in "0123456789abcdef" for c in h)

    def test_different_data_different_hash(self):
        """Different certificate data should produce different hashes."""
        cert1 = WipeCertificate(
            device_serial="SER001",
            device_name="Drive A",
            capacity_bytes=32_000_000_000,
            algorithm="DoD 5220.22-M",
            passes=3,
        )
        cert2 = WipeCertificate(
            device_serial="SER002",
            device_name="Drive B",
            capacity_bytes=64_000_000_000,
            algorithm="Gutmann",
            passes=35,
        )
        assert _build_certificate_hash(cert1) != _build_certificate_hash(cert2)


class TestCertificateGeneration:
    """Tests for PDF certificate generation."""

    def test_generates_pdf(self):
        """Should create a PDF file and return a certificate record."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("app.core.certificate_generator.settings") as mock_settings:
                mock_settings.certificates_dir = Path(tmpdir)
                mock_settings.current_user_id = "test-user"
                mock_settings.ensure_directories = lambda: None

                cert = generate_certificate(
                    device_serial="SER001",
                    device_name="Test USB Drive",
                    capacity_bytes=32_000_000_000,
                    algorithm="DoD 5220.22-M",
                    passes=3,
                    started_at=datetime(2025, 6, 1, 10, 0, tzinfo=timezone.utc),
                    completed_at=datetime(2025, 6, 1, 10, 15, tzinfo=timezone.utc),
                    verification_result=True,
                    user_id="test-user",
                )

                assert cert.device_serial == "SER001"
                assert cert.algorithm == "DoD 5220.22-M"
                assert cert.passes == 3
                assert cert.verification_result is True
                assert cert.certificate_hash  # Non-empty
                assert cert.pdf_path  # Non-empty
                assert Path(cert.pdf_path).exists()
                assert Path(cert.pdf_path).suffix == ".pdf"

    def test_failed_verification_certificate(self):
        """Should also generate PDF for failed verification (with different text)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("app.core.certificate_generator.settings") as mock_settings:
                mock_settings.certificates_dir = Path(tmpdir)
                mock_settings.current_user_id = "test-user"
                mock_settings.ensure_directories = lambda: None

                cert = generate_certificate(
                    device_serial="SER002",
                    device_name="Failed Drive",
                    capacity_bytes=16_000_000_000,
                    algorithm="Gutmann",
                    passes=35,
                    started_at=datetime(2025, 6, 1, 10, 0, tzinfo=timezone.utc),
                    completed_at=datetime(2025, 6, 1, 12, 0, tzinfo=timezone.utc),
                    verification_result=False,
                    user_id="test-user",
                )

                assert cert.verification_result is False
                assert Path(cert.pdf_path).exists()
