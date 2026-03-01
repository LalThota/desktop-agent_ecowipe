"""
Storage validator — pre-flight checks for local and cloud storage.

Validates device accessibility, local disk space, network reachability,
and cloud bucket quota before backup/wipe operations proceed.
"""

from __future__ import annotations

import os
import shutil
import socket
from pathlib import Path


def check_device_readable(mount_path: str) -> bool:
    """Return *True* if the mount path exists and is accessible."""
    try:
        return os.path.exists(mount_path) and os.access(mount_path, os.R_OK)
    except Exception:
        return False


def check_device_writable(mount_path: str) -> bool:
    """Return *True* if the mount path is writable."""
    try:
        return os.path.exists(mount_path) and os.access(mount_path, os.W_OK)
    except Exception:
        return False


def check_local_space(path: str | Path, required_bytes: int) -> bool:
    """Return *True* if at least *required_bytes* are free at *path*."""
    try:
        usage = shutil.disk_usage(str(path))
        return usage.free >= required_bytes
    except Exception:
        return False


def check_network_reachable(
    host: str = "8.8.8.8", port: int = 53, timeout: float = 3.0
) -> bool:
    """Return *True* if the network is reachable (DNS check)."""
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        return True
    except (OSError, socket.timeout):
        return False


def check_cloud_quota(
    supabase_client: object | None, required_bytes: int
) -> bool:
    """Return *True* if the Supabase bucket has enough available space."""
    if supabase_client is None:
        return False
    try:
        available = supabase_client.check_quota()  # type: ignore[attr-defined]
        return available >= required_bytes
    except Exception:
        return False


def get_local_free_space(path: str | Path) -> int:
    """Return free space in bytes at *path*."""
    try:
        return shutil.disk_usage(str(path)).free
    except Exception:
        return 0
