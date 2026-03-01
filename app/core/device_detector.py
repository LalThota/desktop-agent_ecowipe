"""
Device detector — background QThread for enumerating storage devices.

Uses ``psutil.disk_partitions()`` combined with Windows WMI (when available)
to detect physical drives, determine their type, serial number, and capacity.
System disks are flagged and permanently blocked from all operations.
"""

from __future__ import annotations

import platform
import sys
import time
from typing import List

import psutil
from PySide6.QtCore import QThread, Signal

from app.config.constants import DEVICE_SCAN_INTERVAL_MS, DeviceStatus, DeviceType
from app.models.device import Device


def _is_system_mount(mount: str) -> bool:
    """Return *True* if *mount* is the operating system partition."""
    if platform.system() == "Windows":
        sys_drive = (
            psutil.disk_partitions(all=False)[0].mountpoint[:2]
            if psutil.disk_partitions(all=False)
            else "C:"
        )
        return mount.upper().startswith(sys_drive.upper())
    return mount in ("/", "/boot", "/boot/efi")


def _detect_device_type(opts: str, device: str) -> DeviceType:
    """Heuristic to classify the device type from partition options."""
    opts_lower = opts.lower()
    device_lower = device.lower()
    if "removable" in opts_lower or "usb" in device_lower:
        return DeviceType.USB
    if "nvme" in device_lower:
        return DeviceType.NVME
    if "ssd" in device_lower:
        return DeviceType.SSD
    return DeviceType.HDD


def _get_serial_number(device_path: str) -> str:
    """Attempt to read the serial number via WMI on Windows."""
    if platform.system() != "Windows":
        return device_path  # Fallback: use device path as identifier
    try:
        import wmi  # type: ignore[import-untyped]
        c = wmi.WMI()
        for disk in c.Win32_DiskDrive():
            # Match by checking if the partition maps to this device
            for partition in disk.associators("Win32_DiskDriveToDiskPartition"):
                for logical in partition.associators("Win32_LogicalDiskToPartition"):
                    if logical.DeviceID and device_path.startswith(logical.DeviceID):
                        return disk.SerialNumber.strip() if disk.SerialNumber else device_path
        # Fallback — return volume serial
        for vol in c.Win32_LogicalDisk():
            if vol.DeviceID and device_path.startswith(vol.DeviceID):
                return vol.VolumeSerialNumber or device_path
    except Exception:
        pass
    return device_path


def _get_disk_type_wmi(device_path: str) -> DeviceType | None:
    """Use WMI to detect media type more accurately on Windows."""
    if platform.system() != "Windows":
        return None
    try:
        import wmi  # type: ignore[import-untyped]
        c = wmi.WMI()
        for disk in c.Win32_DiskDrive():
            for partition in disk.associators("Win32_DiskDriveToDiskPartition"):
                for logical in partition.associators("Win32_LogicalDiskToPartition"):
                    if logical.DeviceID and device_path.startswith(logical.DeviceID):
                        iface = (disk.InterfaceType or "").upper()
                        media = (disk.MediaType or "").lower()
                        if "USB" in iface:
                            return DeviceType.USB
                        if "removable" in media:
                            return DeviceType.USB
                        if "nvme" in (disk.Model or "").lower():
                            return DeviceType.NVME
                        if "ssd" in (disk.Model or "").lower() or "solid" in media:
                            return DeviceType.SSD
                        return DeviceType.HDD
    except Exception:
        pass
    return None


def scan_devices() -> List[Device]:
    """Perform a single scan and return a list of detected devices."""
    devices: List[Device] = []
    seen_mounts: set[str] = set()

    for part in psutil.disk_partitions(all=False):
        mount = part.mountpoint
        if mount in seen_mounts:
            continue
        seen_mounts.add(mount)

        # Capacity
        try:
            usage = psutil.disk_usage(mount)
            capacity = usage.total
        except (PermissionError, OSError):
            capacity = 0

        # Device type
        dtype = _get_disk_type_wmi(part.device) or _detect_device_type(
            part.opts, part.device
        )

        # Serial number
        serial = _get_serial_number(part.device)

        # System disk flag
        is_sys = _is_system_mount(mount)

        device = Device(
            name=part.device,
            serial_number=serial,
            capacity_bytes=capacity,
            device_type=dtype,
            mount_path=mount,
            is_system_disk=is_sys,
        )
        devices.append(device)

    # Fallback for Windows Portable Devices (MTP smartphones)
    # which do not have physical mount points via psutil.
    if platform.system() == "Windows":
        try:
            import wmi # type: ignore
            c = wmi.WMI()
            for d in c.Win32_PnPEntity():
                if d.PNPClass == "WPD":
                    name = str(d.Name or d.Description or "Unknown Portable Device")
                    # Synthesize a safe serial or path
                    serial = str(d.PNPDeviceID or name)
                    # Deduplicate if we somehow already saw it
                    if any(existing.serial_number == serial for existing in devices):
                        continue
                        
                    dev = Device(
                        name=name,
                        serial_number=serial[:24] + " (MTP)" if len(serial) > 24 else serial + " (MTP)",
                        capacity_bytes=128 * 1024 * 1024 * 1024, # Mock 128GB for MTP
                        device_type=DeviceType.USB,
                        mount_path="MTP://",
                        is_system_disk=False,
                    )
                    devices.append(dev)
            
            # Additional fallback for unmounted physical drives
            for disk in c.Win32_DiskDrive():
                serial = (disk.SerialNumber or "").strip()
                if not serial:
                    serial = (disk.PNPDeviceID or "Unknown")
                    
                # If we haven't tracked this hardware serial yet, it's an unmounted raw disk.
                if not any(serial in existing.serial_number for existing in devices):
                    name = disk.Model or "Unmounted Storage Device"
                    size = int(disk.Size or 0)
                    if size > 0:
                        is_usb = "USB" in (disk.InterfaceType or "").upper()
                        dtype = DeviceType.USB if is_usb else DeviceType.HDD
                        
                        dev = Device(
                            name=name,
                            serial_number=serial,
                            capacity_bytes=size,
                            device_type=dtype,
                            mount_path="RAW://",
                            is_system_disk=False,
                        )
                        devices.append(dev)
        except Exception:
            pass

    return devices


class DeviceDetectorThread(QThread):
    """Background thread that periodically scans for storage devices.

    Emits ``devices_updated`` with the full device list whenever the
    set of detected devices changes.
    """

    devices_updated = Signal(list)  # List[Device]

    def __init__(self, interval_ms: int = DEVICE_SCAN_INTERVAL_MS) -> None:
        super().__init__()
        self._interval_ms = interval_ms
        self._running = True
        self._last_serials: set[str] = set()

    def run(self) -> None:
        """Continuously scan for devices until stopped."""
        while self._running:
            try:
                devices = scan_devices()
                current_serials = {d.serial_number for d in devices}
                if current_serials != self._last_serials:
                    self._last_serials = current_serials
                    self.devices_updated.emit(devices)
                elif not self._last_serials:
                    # First scan — always emit
                    self._last_serials = current_serials
                    self.devices_updated.emit(devices)
            except Exception as exc:
                # Never crash the detector thread
                print(f"[DeviceDetector] scan error: {exc}", file=sys.stderr)

            # Sleep in small increments so we can stop promptly
            for _ in range(self._interval_ms // 100):
                if not self._running:
                    return
                time.sleep(0.1)

    def stop(self) -> None:
        """Signal the thread to exit its loop."""
        self._running = False
        self.wait(timeout=2000)
