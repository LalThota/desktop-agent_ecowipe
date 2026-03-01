"""
Application constants, enums, and configuration values.

Defines wipe algorithms, device types, operation types, status codes,
and cryptographic parameters used throughout the application.
"""

from __future__ import annotations

from enum import Enum, IntEnum


# ---------------------------------------------------------------------------
# Device Enums
# ---------------------------------------------------------------------------

class DeviceType(str, Enum):
    """Physical storage device types."""
    USB = "USB"
    HDD = "HDD"
    SSD = "SSD"
    NVME = "NVMe"
    SD_CARD = "SD Card"
    UNKNOWN = "Unknown"


class DeviceStatus(str, Enum):
    """Current state of a detected device."""
    IDLE = "IDLE"
    BACKED_UP = "BACKED UP"
    IN_PROGRESS = "IN PROGRESS"
    WIPED = "WIPED"
    LOCKED = "LOCKED"
    SYSTEM_DISK = "SYSTEM DISK"


# ---------------------------------------------------------------------------
# Wipe Algorithms
# ---------------------------------------------------------------------------

class WipeAlgorithm(str, Enum):
    """Supported secure-wipe algorithms."""
    DOD_5220_22M = "DoD 5220.22-M"
    GUTMANN = "Gutmann"
    SINGLE_PASS_RANDOM = "Single-Pass Random"
    SECURE_ERASE_HARDWARE = "Secure Erase (Hardware / ADB)"
    MDM_ENTERPRISE_WIPE = "MDM Enterprise Remote Wipe"


class WipeAlgorithmPasses(IntEnum):
    """Number of passes for each wipe algorithm."""
    DOD_5220_22M = 3
    GUTMANN = 35
    SINGLE_PASS_RANDOM = 1


# ---------------------------------------------------------------------------
# Operation Enums
# ---------------------------------------------------------------------------

class OperationType(str, Enum):
    """Types of auditable operations."""
    BACKUP = "BACKUP"
    WIPE = "WIPE"
    LOGIN = "LOGIN"
    LOGOUT = "LOGOUT"
    DEVICE_DETECTED = "DEVICE_DETECTED"
    ERROR = "ERROR"


class OperationResult(str, Enum):
    """Possible outcomes of an operation."""
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    INTERRUPTED = "INTERRUPTED"
    CANCELLED = "CANCELLED"
    IN_PROGRESS = "IN_PROGRESS"


class BackupStatus(str, Enum):
    """Status of a backup record."""
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"
    IN_PROGRESS = "in_progress"


# ---------------------------------------------------------------------------
# Cryptographic Constants
# ---------------------------------------------------------------------------

ARGON2_TIME_COST: int = 3
ARGON2_MEMORY_COST: int = 65536  # 64 MiB
ARGON2_PARALLELISM: int = 2
ARGON2_HASH_LEN: int = 32  # 256-bit key
ARGON2_SALT_LEN: int = 16  # 128-bit salt

AES_KEY_LEN: int = 32       # 256-bit
AES_NONCE_LEN: int = 12     # 96-bit nonce for GCM
AES_TAG_LEN: int = 16       # 128-bit auth tag

# Encrypted file format:  [salt 16B][nonce 12B][ciphertext][tag 16B]
ENCRYPTED_HEADER_LEN: int = ARGON2_SALT_LEN + AES_NONCE_LEN  # 28 bytes

# ---------------------------------------------------------------------------
# Streaming Encryption
# ---------------------------------------------------------------------------

ENCRYPTION_CHUNK_SIZE: int = 64 * 1024  # 64 KiB chunks for streaming

# ---------------------------------------------------------------------------
# Network / Upload
# ---------------------------------------------------------------------------

UPLOAD_RETRY_COUNT: int = 3
UPLOAD_RETRY_BASE_DELAY: float = 1.0  # seconds; doubled each retry

# ---------------------------------------------------------------------------
# Password Strength
# ---------------------------------------------------------------------------

MIN_PASSWORD_STRENGTH: int = 3  # zxcvbn score 0-4

# ---------------------------------------------------------------------------
# Device Detection
# ---------------------------------------------------------------------------

DEVICE_SCAN_INTERVAL_MS: int = 5_000  # 5 seconds

# ---------------------------------------------------------------------------
# Wipe Verification
# ---------------------------------------------------------------------------

WIPE_VERIFY_SAMPLE_SIZE: int = 1024 * 1024  # 1 MiB sample for verification

# ---------------------------------------------------------------------------
# Enterprise Defaults
# ---------------------------------------------------------------------------

DEFAULT_BACKUP_MAX_AGE_HOURS: int = 24

# ---------------------------------------------------------------------------
# Application Metadata
# ---------------------------------------------------------------------------

APP_NAME: str = "Secure Device Manager"
APP_VERSION: str = "1.0.0"
APP_ORG: str = "SecureDeviceManager"

# ---------------------------------------------------------------------------
# File Paths (relative to app data directory)
# ---------------------------------------------------------------------------

CERTIFICATES_DIR: str = "certificates"
DATABASE_FILE: str = "secure_device_manager.db"
LOG_FILE: str = "app.log"
