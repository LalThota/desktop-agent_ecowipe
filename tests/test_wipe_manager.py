"""
Tests for WipeManager — algorithm selection, pass patterns, and simulation.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config.constants import DeviceType, WipeAlgorithm, WipeAlgorithmPasses
from app.core.wipe_manager import GUTMANN_PATTERNS, WipeWorker
from app.models.device import Device


class TestWipeAlgorithms:
    """Tests for algorithm pass counts and patterns."""

    def test_dod_passes(self):
        assert WipeAlgorithmPasses.DOD_5220_22M == 3

    def test_gutmann_passes(self):
        assert WipeAlgorithmPasses.GUTMANN == 35

    def test_single_pass(self):
        assert WipeAlgorithmPasses.SINGLE_PASS_RANDOM == 1

    def test_gutmann_pattern_count(self):
        """Gutmann should have exactly 35 patterns."""
        assert len(GUTMANN_PATTERNS) == 35


class TestWipeWorkerInit:
    """Tests for WipeWorker initialization."""

    def _make_device(self) -> Device:
        return Device(
            name="TestDrive",
            serial_number="TEST_SER_001",
            capacity_bytes=32_000_000_000,
            device_type=DeviceType.USB,
            mount_path="D:\\",
        )

    def test_dod_total_passes(self):
        worker = WipeWorker(self._make_device(), WipeAlgorithm.DOD_5220_22M)
        assert worker._total_passes == 3

    def test_gutmann_total_passes(self):
        worker = WipeWorker(self._make_device(), WipeAlgorithm.GUTMANN)
        assert worker._total_passes == 35

    def test_single_pass_total(self):
        worker = WipeWorker(self._make_device(), WipeAlgorithm.SINGLE_PASS_RANDOM)
        assert worker._total_passes == 1


class TestPassPatterns:
    """Tests for pass pattern generation."""

    def _make_worker(self, algo: WipeAlgorithm) -> WipeWorker:
        device = Device(
            name="TestDrive",
            serial_number="TEST_SER_001",
            capacity_bytes=32_000_000_000,
            device_type=DeviceType.USB,
            mount_path="D:\\",
        )
        return WipeWorker(device, algo)

    def test_dod_pass1_zeros(self):
        worker = self._make_worker(WipeAlgorithm.DOD_5220_22M)
        pattern = worker._get_pass_pattern(1)
        assert pattern == b"\x00"

    def test_dod_pass2_ones(self):
        worker = self._make_worker(WipeAlgorithm.DOD_5220_22M)
        pattern = worker._get_pass_pattern(2)
        assert pattern == b"\xff"

    def test_dod_pass3_random(self):
        worker = self._make_worker(WipeAlgorithm.DOD_5220_22M)
        pattern = worker._get_pass_pattern(3)
        assert len(pattern) == 1  # Single random byte

    def test_single_pass_random_byte(self):
        worker = self._make_worker(WipeAlgorithm.SINGLE_PASS_RANDOM)
        pattern = worker._get_pass_pattern(1)
        assert len(pattern) == 1
