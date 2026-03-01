"""
Tests for DeviceDetector — device scanning and system disk detection.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config.constants import DeviceStatus, DeviceType
from app.core.device_detector import _is_system_mount, _detect_device_type, scan_devices
from app.models.device import Device


class TestSystemDiskDetection:
    """Tests for system disk identification."""

    @patch("app.core.device_detector.platform.system", return_value="Windows")
    @patch("app.core.device_detector.psutil.disk_partitions")
    def test_windows_system_drive(self, mock_parts, mock_sys):
        """C: drive should be flagged as system disk on Windows."""
        mock_part = MagicMock()
        mock_part.mountpoint = "C:\\"
        mock_parts.return_value = [mock_part]
        assert _is_system_mount("C:\\") is True

    @patch("app.core.device_detector.platform.system", return_value="Windows")
    @patch("app.core.device_detector.psutil.disk_partitions")
    def test_windows_non_system_drive(self, mock_parts, mock_sys):
        """D: drive should NOT be flagged as system disk (when C: is system)."""
        mock_part = MagicMock()
        mock_part.mountpoint = "C:\\"
        mock_parts.return_value = [mock_part]
        assert _is_system_mount("D:\\") is False

    @patch("app.core.device_detector.platform.system", return_value="Linux")
    def test_linux_root_is_system(self, mock_sys):
        """/ should be system disk on Linux."""
        assert _is_system_mount("/") is True

    @patch("app.core.device_detector.platform.system", return_value="Linux")
    def test_linux_media_not_system(self, mock_sys):
        """Mounted USB on /media should not be system disk."""
        assert _is_system_mount("/media/usb") is False


class TestDeviceTypeDetection:
    """Tests for device type heuristics."""

    def test_usb_from_opts(self):
        assert _detect_device_type("removable", "/dev/sdb1") == DeviceType.USB

    def test_nvme_from_device(self):
        assert _detect_device_type("rw", "/dev/nvme0n1p1") == DeviceType.NVME

    def test_ssd_from_device(self):
        assert _detect_device_type("rw", "/dev/ssd0") == DeviceType.SSD

    def test_default_hdd(self):
        assert _detect_device_type("rw", "/dev/sda1") == DeviceType.HDD


class TestDeviceModel:
    """Tests for the Device dataclass."""

    def test_system_disk_auto_status(self):
        """System disk should automatically get SYSTEM_DISK status."""
        dev = Device(
            name="System",
            serial_number="SYS123",
            capacity_bytes=500_000_000_000,
            device_type=DeviceType.SSD,
            mount_path="C:\\",
            is_system_disk=True,
        )
        assert dev.status == DeviceStatus.SYSTEM_DISK

    def test_normal_device_idle(self):
        """Non-system device should default to IDLE."""
        dev = Device(
            name="USB",
            serial_number="USB123",
            capacity_bytes=32_000_000_000,
            device_type=DeviceType.USB,
            mount_path="D:\\",
        )
        assert dev.status == DeviceStatus.IDLE

    def test_capacity_gb(self):
        """capacity_gb should convert bytes to GiB."""
        dev = Device(
            name="Test",
            serial_number="T123",
            capacity_bytes=1_073_741_824,  # Exactly 1 GiB
            device_type=DeviceType.USB,
            mount_path="E:\\",
        )
        assert dev.capacity_gb == 1.0

    def test_display_name(self):
        dev = Device(
            name="Kingston",
            serial_number="K001",
            capacity_bytes=0,
            device_type=DeviceType.USB,
            mount_path="F:\\",
        )
        assert dev.display_name == "Kingston (F:\\)"


class TestScanDevices:
    """Tests for the scan_devices function."""

    @patch("app.core.device_detector._get_serial_number", return_value="SER123")
    @patch("app.core.device_detector._get_disk_type_wmi", return_value=None)
    @patch("app.core.device_detector.psutil.disk_usage")
    @patch("app.core.device_detector.psutil.disk_partitions")
    def test_returns_device_list(self, mock_parts, mock_usage, mock_wmi, mock_serial):
        mock_part = MagicMock()
        mock_part.mountpoint = "D:\\"
        mock_part.device = "D:"
        mock_part.opts = "removable"
        mock_parts.return_value = [mock_part]

        mock_usage_result = MagicMock()
        mock_usage_result.total = 32_000_000_000
        mock_usage.return_value = mock_usage_result

        devices = scan_devices()
        assert len(devices) >= 1
        assert isinstance(devices[0], Device)
