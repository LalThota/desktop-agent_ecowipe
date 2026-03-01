"""
Background worker for offline queue synchronization.

Periodically checks the local SQLite audit log for entries that haven't
been synced to Supabase (synced_to_cloud=False) and pushes them to the cloud.
"""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal
import time

from app.core.audit_logger import audit_logger
from app.integrations.supabase_client import supabase_client
from app.config.settings import settings


class CloudSyncWorker(QThread):
    """Background Daemon for flushing offline audit queues to the cloud.
    
    Signals
    -------
    sync_status : str
        Human readable status update (e.g. "Synced 5 audit logs").
    """

    sync_status = Signal(str)

    def __init__(self, interval_seconds: int = 30) -> None:
        super().__init__()
        self._interval = interval_seconds
        self._stopped = False

    def stop(self) -> None:
        """Gracefully stop the background sync."""
        self._stopped = True

    def run(self) -> None:
        """Main event loop."""
        while not self._stopped:
            if settings.has_supabase_config:
                self._run_sync_cycle()
            
            # Sleep in small increments to remain responsive to stop()
            for _ in range(self._interval * 10):
                if self._stopped:
                    break
                time.sleep(0.1)

    def _run_sync_cycle(self) -> None:
        """Fetch unsynced logs and push them to Supabase."""
        try:
            unsynced = audit_logger.get_unsynced_logs(limit=50) # Batch size 50
            if not unsynced:
                return

            synced_ids = []
            for entry in unsynced:
                if self._stopped:
                    break
                
                # Format for Supabase
                payload = {
                    "id": entry.id,
                    "user_id": entry.user_id,
                    "operation_type": entry.operation_type,
                    "device_serial": entry.device_serial,
                    "started_at": entry.started_at.isoformat() if entry.started_at else None,
                    "completed_at": entry.completed_at.isoformat() if entry.completed_at else None,
                    "duration_seconds": float(entry.duration_seconds),
                    "result": entry.result,
                    "error_details": entry.error_details,
                }
                
                # Try to push
                try:
                    # In real prod, we might want bulk insert. Single insert for reliability.
                    supabase_client.sync_audit_log(payload)
                    synced_ids.append(entry.id)
                except Exception:
                    # Supabase client already swallows exceptions in sync_audit_log,
                    # but if it raises, we skip and try again later.
                    pass
            
            # Mark successfully pushed logs as synced
            if synced_ids:
                audit_logger.mark_logs_synced(synced_ids)
                self.sync_status.emit(f"Cloud DB: Synced {len(synced_ids)} offline logs.")
                
        except Exception as e:
            # Silently fail on network/db errors and retry next cycle
            pass

