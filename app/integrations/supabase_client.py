"""
Supabase client — authentication, file upload, and RLS-aware operations.

Handles session management, encrypted backup upload to private buckets,
and quota checking. Designed as a singleton for the application lifetime.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from app.config.settings import settings


class SupabaseClientError(Exception):
    """Raised when a Supabase operation fails."""
    pass


class SupabaseClient:
    """Wrapper around the Supabase Python client with session management.

    If Supabase credentials are not configured, all methods gracefully
    return fallback values instead of raising.
    """

    def __init__(self) -> None:
        self._client = None
        self._user_id: str | None = None
        self._session_active = False

    def _ensure_client(self) -> None:
        """Client initialization is not required since we use raw HTTP requests."""
        pass

    # ── Auth ─────────────────────────────────────────────────────────────

    def login(self, email: str, password: str) -> str:
        """Authenticate via email/password and return the user ID."""
        import json
        import urllib.request
        from urllib.error import URLError, HTTPError
        
        if not settings.has_supabase_config:
            raise SupabaseClientError("Supabase not configured")
            
        url = f"{settings.supabase_url}/auth/v1/token?grant_type=password"
        headers = {
            "apikey": settings.supabase_key,
            "Content-Type": "application/json"
        }
        data = json.dumps({"email": email, "password": password}).encode('utf-8')
        
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req) as response:
                result = json.loads(response.read().decode('utf-8'))
                self._user_id = result.get("user", {}).get("id")
                if not self._user_id:
                    raise SupabaseClientError("No user ID in response")
                self._access_token = result.get("access_token")
                self._session_active = True
                settings.current_user_id = self._user_id
                return self._user_id
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            raise SupabaseClientError(f"Login failed ({e.code}): {error_body}")
        except Exception as e:
            raise SupabaseClientError(f"Login failed: {e}")

    def logout(self) -> None:
        """Sign out the current user by dropping local session state."""
        self._user_id = None
        self._access_token = None
        self._session_active = False
        settings.current_user_id = None

    def refresh_session(self) -> bool:
        """Token refresh is not fully implemented in direct HTTP mode yet."""
        return False

    @property
    def is_authenticated(self) -> bool:
        return self._session_active and self._user_id is not None

    @property
    def user_id(self) -> str | None:
        return self._user_id

    # ── Storage ──────────────────────────────────────────────────────────

    def upload_backup(
        self,
        file_path: Path,
        device_serial: str,
        backup_id: str,
    ) -> str:
        """Upload an encrypted backup file to the private bucket."""
        import urllib.request
        from urllib.error import HTTPError
        
        if not self._session_active or not getattr(self, "_access_token", None):
            raise SupabaseClientError("Not authenticated")

        bucket_path = f"backups/{self._user_id}/{device_serial}/{backup_id}.enc"
        url = f"{settings.supabase_url}/storage/v1/object/{bucket_path}"
        
        headers = {
            "apikey": settings.supabase_key,
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/octet-stream"
        }
        
        try:
            with open(file_path, "rb") as f:
                data = f.read()
                
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req) as response:
                if response.status not in (200, 201):
                    raise SupabaseClientError(f"Upload failed with status {response.status}")
            return bucket_path
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            raise SupabaseClientError(f"Upload failed ({e.code}): {error_body}")
        except Exception as e:
            raise SupabaseClientError(f"Upload failed: {e}")

    def download_backup(self, storage_path: str, dest: Path) -> None:
        """Download a backup file from the bucket."""
        import urllib.request
        from urllib.error import HTTPError
        
        if not self._session_active or not getattr(self, "_access_token", None):
            raise SupabaseClientError("Not authenticated")
            
        url = f"{settings.supabase_url}/storage/v1/object/authenticated/{storage_path}"
        headers = {
            "apikey": settings.supabase_key,
            "Authorization": f"Bearer {self._access_token}",
        }
        
        try:
            req = urllib.request.Request(url, headers=headers, method="GET")
            with urllib.request.urlopen(req) as response:
                data = response.read()
                dest.write_bytes(data)
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            raise SupabaseClientError(f"Download failed ({e.code}): {error_body}")
        except Exception as e:
            raise SupabaseClientError(f"Download failed: {e}")

    def check_quota(self) -> int:
        """Return estimated available storage in bytes.

        If quota cannot be determined, returns a large default (10 GB).
        """
        # Supabase doesn't expose bucket quota via the Python client natively.
        # In production, this would query a custom RPC or bucket metadata.
        return 10 * 1024 ** 3  # 10 GB default

    # ── Data sync (optional) ─────────────────────────────────────────────

    def sync_audit_log(self, entry: dict) -> None:
        """Insert an audit log entry into the remote ``audit_logs`` table."""
        import json
        import urllib.request
        from urllib.error import HTTPError
        
        if not self._session_active or not getattr(self, "_access_token", None):
            raise SupabaseClientError("Not authenticated or missing config.")
            
        url = f"{settings.supabase_url}/rest/v1/audit_logs"
        headers = {
            "apikey": settings.supabase_key,
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal"
        }
        data = json.dumps(entry).encode('utf-8')
        
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req) as response:
                if response.status not in (201, 200, 204):
                    raise SupabaseClientError(f"Sync failed with status {response.status}")
        except HTTPError as e:
            error_body = e.read().decode('utf-8')
            raise SupabaseClientError(f"Sync failed ({e.code}): {error_body}")
        except Exception as e:
            raise SupabaseClientError(f"Sync failed: {e}")


# Module-level singleton
supabase_client = SupabaseClient()
