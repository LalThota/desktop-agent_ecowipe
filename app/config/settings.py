"""
Application settings and enterprise configuration.

Loads configuration from environment variables with sensible defaults.
Supports enterprise toggle for mandatory backup-before-wipe policy.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from app.config.constants import (
    APP_NAME,
    APP_VERSION,
    CERTIFICATES_DIR,
    DATABASE_FILE,
    DEFAULT_BACKUP_MAX_AGE_HOURS,
)

# Load .env file if present
load_dotenv()


def _get_app_data_dir() -> Path:
    """Resolve platform-appropriate app data directory."""
    base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    return base / APP_NAME


@dataclass(frozen=False)
class AppSettings:
    """Centralised application configuration.

    Values are loaded from environment variables at construction time,
    falling back to safe defaults when not set.
    """

    # ── Supabase ─────────────────────────────────────────────────────────
    supabase_url: str = field(
        default_factory=lambda: os.environ.get("SUPABASE_URL", "")
    )
    supabase_key: str = field(
        default_factory=lambda: os.environ.get("SUPABASE_KEY", "")
    )

    # ── Paths ────────────────────────────────────────────────────────────
    app_data_dir: Path = field(default_factory=_get_app_data_dir)

    @property
    def database_path(self) -> Path:
        return self.app_data_dir / DATABASE_FILE

    @property
    def database_url(self) -> str:
        import sys
        if "pytest" in sys.modules:
            return "sqlite:///:memory:"
            
        url = os.environ.get("SUPABASE_DB_URL", "")
        if url:
            if url.startswith("postgres://"):
                url = url.replace("postgres://", "postgresql://", 1)
            return url
        return f"sqlite:///{self.database_path}"

    @property
    def certificates_dir(self) -> Path:
        return self.app_data_dir / CERTIFICATES_DIR

    # ── Enterprise toggles ───────────────────────────────────────────────
    require_backup_before_wipe: bool = field(
        default_factory=lambda: os.environ.get(
            "REQUIRE_BACKUP_BEFORE_WIPE", "false"
        ).lower() == "true"
    )
    backup_max_age_hours: int = field(
        default_factory=lambda: int(
            os.environ.get("BACKUP_MAX_AGE_HOURS", str(DEFAULT_BACKUP_MAX_AGE_HOURS))
        )
    )

    # ── Development / Safety ─────────────────────────────────────────────
    wipe_simulation_mode: bool = field(
        default_factory=lambda: os.environ.get(
            "WIPE_SIMULATION", "true"
        ).lower() != "false"
    )

    # ── Application metadata ─────────────────────────────────────────────
    app_name: str = APP_NAME
    app_version: str = APP_VERSION

    # ── Runtime state (not persisted) ────────────────────────────────────
    current_user_id: str | None = None

    def ensure_directories(self) -> None:
        """Create required application directories and generate keys if missing."""
        self.app_data_dir.mkdir(parents=True, exist_ok=True)
        self.certificates_dir.mkdir(parents=True, exist_ok=True)
        
        # Ensure Enterprise Master Key exists for PKI testing
        priv_path = self.app_data_dir / "enterprise_master_priv.pem"
        pub_path = self.app_data_dir / "enterprise_master_pub.pem"
        
        if not priv_path.exists() or not pub_path.exists():
            from app.core.crypto_engine import generate_master_keypair
            priv, pub = generate_master_keypair()
            priv_path.write_bytes(priv)
            pub_path.write_bytes(pub)

    @property
    def has_supabase_config(self) -> bool:
        """Return *True* when both Supabase URL and key are configured."""
        return bool(self.supabase_url and self.supabase_key)


# Singleton instance — import and use across modules
settings = AppSettings()
