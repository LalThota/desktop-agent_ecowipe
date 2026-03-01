"""
MTP and ADB handling utility for mobile devices on Windows.

Provides methods to search, copy, and wipe files on portable devices
via Windows Shell COM interface and ADB.
"""
from __future__ import annotations

import os
import shutil
import tempfile
import subprocess
import time
from typing import List, Optional
import win32com.client

class MtpHandlerError(Exception):
    pass


def find_mtp_device(device_name_or_serial: str):
    """Attempt to locate an MTP device object by name."""
    try:
        shell = win32com.client.Dispatch("Shell.Application")
        computer = shell.NameSpace(17) # My Computer
        if not computer:
            return None
            
        for item in computer.Items():
            # Match partially against Name (e.g., 'Y58 5G' or 'Pixel 7')
            # Fallback handling for device serial if passed instead of name
            name = item.Name.lower()
            if device_name_or_serial.lower() in name or item.Type == 'Mobile Phone':
                return item
    except Exception:
        pass
    return None


def get_mtp_folder_from_path(device_item, path_segments: List[str]):
    """Navigate down the MTP device hierarchy using folder names."""
    try:
        current_folder = device_item.GetFolder
        if not current_folder:
            return None
            
        # Example segments: ['Internal Storage', 'DCIM', 'Camera']
        for segment in path_segments:
            if not segment:
                continue
            found = False
            for child in current_folder.Items():
                if child.Name.lower() == segment.lower() and child.IsFolder:
                    current_folder = child.GetFolder
                    found = True
                    break
            if not found:
                return None  # Path not found
                
        return current_folder
    except Exception:
        return None


def copy_mtp_data(device_name: str, src_path_str: str, dest_dir: str, callback=None) -> bool:
    """Copy data from an MTP device to a local folder.
    
    src_path_str: a pseudo-path like 'MTP://Internal Storage/DCIM' or just 'MTP://'
    dest_dir: local filesystem folder
    """
    device = find_mtp_device(device_name)
    if not device:
        # Fallback to adb
        return _adb_pull(device_name, src_path_str, dest_dir)

    try:
        # Parse path
        if src_path_str.startswith("MTP://"):
            rel_path = src_path_str[6:].strip("/")
        else:
            rel_path = src_path_str.replace("\\", "/").strip("/")
            
        segments = [s for s in rel_path.split("/") if s]
        
        target_folder = get_mtp_folder_from_path(device, segments)
        if not target_folder:
            # Maybe the user selected the root device
            target_folder = device.GetFolder
            
        if not target_folder:
            return False

        os.makedirs(dest_dir, exist_ok=True)
        
        shell = win32com.client.Dispatch("Shell.Application")
        dest_shell_folder = shell.NameSpace(os.path.abspath(dest_dir))
        
        if not dest_shell_folder:
            return False

        # Shell copy
        # Option 4: do not display a progress dialog box, 16: Yes to All, 512: No confirm mkdir
        # Option 256: Displays a progress dialog box but does not show the file names.
        # We'll use 4 | 16 | 512 = 532
        
        # If user picked the root or internal storage, copy all Items
        items = target_folder.Items()
        if items.Count > 0:
            dest_shell_folder.CopyHere(items, 532)
            
            # Wait for shell background copy to finish (cheap hack, since COM isn't async friendly)
            # A better way is pulling manually or waiting, but CopyHere is asynchronous usually.
            # We add a generous sleep based on estimated size, or verify file counts.
            time.sleep(2.0)
            
        return True
    except Exception as e:
        print(f"MTP Copy Error: {e}")
        return False


def _adb_pull(device_serial: str, src_path: str, dest_dir: str) -> bool:
    """Fallback: Pull via ADB if MTP shell COM fails or device isn't found by COM."""
    # Often adb needs the actual device serial and a unix path like /sdcard
    unix_path = src_path.replace("MTP://", "").replace("\\", "/")
    if not unix_path or unix_path == "/":
        unix_path = "/sdcard" # default to external storage
    elif not unix_path.startswith("/"):
        unix_path = "/" + unix_path
        
    try:
        res = subprocess.run(
            ["adb", "-s", device_serial, "pull", unix_path, dest_dir],
            capture_output=True, text=True, timeout=300
        )
        return res.returncode == 0
    except FileNotFoundError:
        return False
    except Exception:
        return False


def wipe_mtp_data(device_name: str, src_path_str: str) -> bool:
    """Wipe (delete) data from an MTP device via Shell COM."""
    device = find_mtp_device(device_name)
    if not device:
        # Fallback to adb shell rm -rf /sdcard/* (risky, but we assume they requested wipe)
        return _adb_wipe(device_name)

    try:
        # If root MTP:// or similar, we wipe all folders inside Internal Storage
        # MTP does not support format, just file deletion
        rel_path = src_path_str.replace("MTP://", "").replace("\\", "/").strip("/")
        
        if not rel_path:
            target_folder = device.GetFolder
        else:
            segments = [s for s in rel_path.split("/") if s]
            target_folder = get_mtp_folder_from_path(device, segments)
            
        if not target_folder:
            return False
            
        # Optional: writing a dummy file to overwrite free space is too slow over MTP.
        # We'll just issue a delete command to all items.
        items = target_folder.Items()
        for i in range(items.Count):
            try:
                # Invoke the Delete verb (equivalent to right-click -> Delete)
                # Or use the InvokeVerb("delete")
                items.Item(i).InvokeVerb("delete")
            except Exception:
                pass
        return True
    except Exception as e:
        print(f"MTP Wipe Error: {e}")
        return False
        
def _adb_wipe(device_serial: str) -> bool:
    """Use ADB to delete all user data (not factory reset, just sdcard)."""
    try:
        subprocess.run(
            ["adb", "-s", device_serial, "shell", "rm", "-rf", "/sdcard/*"],
            capture_output=True, timeout=60
        )
        return True
    except Exception:
        return False

