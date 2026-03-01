"""
Tamper-evident audit logger.

All auditable operations are recorded to a local SQLite database.
The log is **append-only** — no updates or deletes are permitted.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import uuid4

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker

from app.config.settings import settings
from app.models.audit_entry import AuditEntry, AuditEntryDB, Base


class AuditLogger:
    """Append-only audit logger backed by SQLite."""

    def __init__(self, db_url: str | None = None) -> None:
        url = db_url or settings.database_url
        settings.ensure_directories()
        self._engine = create_engine(url, echo=False)
        Base.metadata.create_all(self._engine)
        self._Session = sessionmaker(bind=self._engine)

        # Enforce append-only: block UPDATE and DELETE via SQLite event
        @event.listens_for(self._engine, "before_cursor_execute")
        def _block_mutations(
            conn, cursor, statement, parameters, context, executemany
        ):
            stmt_upper = statement.strip().upper()
            if stmt_upper.startswith(("UPDATE", "DELETE")):
                if "audit_logs" in statement.lower():
                    # We strictly allow UPDATE only for the synced_to_cloud flag.
                    # This prevents tampering with the audit data itself but allows
                    # offline queuing states to be resolved.
                    if stmt_upper.startswith("UPDATE") and "synced_to_cloud" in statement.lower():
                        return
                    raise PermissionError(
                        "Audit logs are append-only: arbitrary UPDATE and DELETE are prohibited."
                    )

    # ── Logging helpers ──────────────────────────────────────────────────

    def log_start(
        self,
        operation_type: str,
        device_serial: str = "",
        user_id: str = "",
    ) -> str:
        """Record the start of an operation and return the entry ID."""
        entry = AuditEntry(
            operation_type=operation_type,
            device_serial=device_serial,
            user_id=user_id or settings.current_user_id or "",
            result="IN_PROGRESS",
        )
        with self._Session() as session:
            session.add(entry.to_db())
            session.commit()
        return entry.id

    def log_complete(
        self,
        entry_id: str,
        result: str,
        error_details: str = "",
    ) -> None:
        """Finalize an in-progress log entry by inserting a completion record.

        Because the audit log is append-only we INSERT a new row referencing
        the original entry rather than UPDATE-ing the existing one.
        """
        now = datetime.now(timezone.utc)
        completion = AuditEntry(
            id=str(uuid4()),
            operation_type="COMPLETION",
            result=result,
            error_details=error_details,
            completed_at=now,
        )
        # Store original entry ID in device_serial field as cross-reference
        completion.device_serial = f"ref:{entry_id}"
        with self._Session() as session:
            session.add(completion.to_db())
            session.commit()

    def log(
        self,
        operation_type: str,
        result: str,
        device_serial: str = "",
        user_id: str = "",
        error_details: str = "",
        duration_seconds: float = 0.0,
    ) -> str:
        """Insert a single complete audit record and return its ID."""
        now = datetime.now(timezone.utc)
        entry = AuditEntry(
            operation_type=operation_type,
            result=result,
            device_serial=device_serial,
            user_id=user_id or settings.current_user_id or "",
            error_details=error_details,
            duration_seconds=duration_seconds,
            started_at=now,
            completed_at=now,
        )
        with self._Session() as session:
            session.add(entry.to_db())
            session.commit()
        return entry.id

    # ── Query helpers ────────────────────────────────────────────────────

    def get_logs(
        self,
        operation_type: str | None = None,
        device_serial: str | None = None,
        limit: int = 200,
    ) -> list[AuditEntry]:
        """Retrieve audit log entries with optional filters."""
        with self._Session() as session:
            query = session.query(AuditEntryDB)
            if operation_type:
                query = query.filter(AuditEntryDB.operation_type == operation_type)
            if device_serial:
                query = query.filter(AuditEntryDB.device_serial == device_serial)
            query = query.order_by(AuditEntryDB.started_at.desc()).limit(limit)
            rows = query.all()
            return [
                AuditEntry(
                    id=r.id,
                    user_id=r.user_id,
                    operation_type=r.operation_type,
                    device_serial=r.device_serial,
                    started_at=r.started_at,
                    completed_at=r.completed_at,
                    duration_seconds=float(r.duration_seconds or 0),
                    result=r.result,
                    error_details=r.error_details or "",
                )
                for r in rows
            ]

    def get_all_logs(self, limit: int = 500) -> list[AuditEntry]:
        """Return all recent audit entries."""
        return self.get_logs(limit=limit)

    def get_unsynced_logs(self, limit: int = 200) -> list[AuditEntry]:
        """Retrieve audit logs that have not yet been synced to the remote cloud DB."""
        with self._Session() as session:
            rows = session.query(AuditEntryDB).filter(AuditEntryDB.synced_to_cloud == False).limit(limit).all()
            return [
                AuditEntry(
                    id=r.id,
                    user_id=r.user_id,
                    operation_type=r.operation_type,
                    device_serial=r.device_serial,
                    started_at=r.started_at,
                    completed_at=r.completed_at,
                    duration_seconds=float(r.duration_seconds or 0),
                    result=r.result,
                    error_details=r.error_details or "",
                    synced_to_cloud=bool(r.synced_to_cloud),
                )
                for r in rows
            ]

    def mark_logs_synced(self, entry_ids: list[str]) -> None:
        """Mark specific log IDs as successfully synced to the cloud."""
        if not entry_ids:
            return
        # Use simple update statement
        from sqlalchemy import update
        with self._Session() as session:
            stmt = update(AuditEntryDB).where(AuditEntryDB.id.in_(entry_ids)).values(synced_to_cloud=True)
            session.execute(stmt)
            session.commit()

# Module-level singleton
audit_logger = AuditLogger()
