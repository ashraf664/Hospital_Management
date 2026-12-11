"""SQLite repository for audit event metadata."""

import sqlite3

from models import AuditActorType, AuditLog
from repositories.base_repository import BaseRepository
from repositories.exceptions import PersistenceIntegrityError
from repositories.page import DEFAULT_PAGE_LIMIT, Page


_AUDIT_LOG_COLUMNS = (
    "audit_log_id, user_id, actor_type, action, entity_type, entity_id, "
    "occurred_at, details"
)


class AuditLogRepository(BaseRepository):
    """Persist audit metadata without managing transactions."""

    def search(
        self,
        user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        occurred_from: str | None = None,
        occurred_to: str | None = None,
        exclude_actions: tuple[str, ...] = (),
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[AuditLog]:
        Page[AuditLog](limit=limit, offset=offset)
        if not isinstance(exclude_actions, tuple):
            raise TypeError("exclude_actions must be a tuple.")

        clauses: tuple[str, ...] = ()
        parameters: tuple[str | int, ...] = ()
        if user_id is not None:
            clauses += ("user_id = ?",)
            parameters += (user_id,)
        if action is not None:
            clauses += ("action = ?",)
            parameters += (action,)
        if entity_type is not None:
            clauses += ("entity_type = ?",)
            parameters += (entity_type,)
        if occurred_from is not None:
            clauses += ("occurred_at >= ?",)
            parameters += (occurred_from,)
        if occurred_to is not None:
            clauses += ("occurred_at < ?",)
            parameters += (occurred_to,)
        if exclude_actions:
            placeholders = ", ".join("?" for _ in exclude_actions)
            clauses += (f"action NOT IN ({placeholders})",)
            parameters += exclude_actions
        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""

        count_row = self._fetchone(
            "SELECT COUNT(*) AS total_count "
            f"FROM audit_logs{where_sql}",
            parameters,
        )
        total_count = int(count_row["total_count"]) if count_row is not None else 0
        rows = self._fetchall(
            f"""
            SELECT {_AUDIT_LOG_COLUMNS}
            FROM audit_logs{where_sql}
            ORDER BY audit_log_id DESC
            LIMIT ? OFFSET ?
            """,
            (*parameters, limit, offset),
        )
        items = Page[AuditLog](limit=limit, offset=offset).items
        for row in rows:
            items.append(self._from_row(row))
        return Page(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
        )

    def distinct_actions(self) -> tuple[str, ...]:
        rows = self._fetchall(
            "SELECT DISTINCT action FROM audit_logs ORDER BY action"
        )
        return tuple(str(row["action"]) for row in rows)

    def create(self, audit_log: AuditLog) -> AuditLog:
        """Insert an audit event and return its generated identity and time."""
        cursor = self._execute(
            """
            INSERT INTO audit_logs (
                user_id, actor_type, action, entity_type, entity_id,
                occurred_at, details
            )
            VALUES (?, ?, ?, ?, ?, COALESCE(?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now')), ?)
            """,
            (
                audit_log.user_id,
                audit_log.actor_type.value,
                audit_log.action,
                audit_log.entity_type,
                audit_log.entity_id,
                audit_log.occurred_at,
                audit_log.details,
            ),
        )
        row = self._fetchone(
            """
            SELECT occurred_at
            FROM audit_logs
            WHERE audit_log_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted audit event could not be read back from SQLite."
            )
        return AuditLog(
            audit_log_id=int(cursor.lastrowid),
            actor_type=audit_log.actor_type,
            action=audit_log.action,
            entity_type=audit_log.entity_type,
            user_id=audit_log.user_id,
            entity_id=audit_log.entity_id,
            occurred_at=str(row["occurred_at"]),
            details=audit_log.details,
        )

    @staticmethod
    def _from_row(row: sqlite3.Row) -> AuditLog:
        return AuditLog(
            audit_log_id=int(row["audit_log_id"]),
            actor_type=AuditActorType(row["actor_type"]),
            action=str(row["action"]),
            entity_type=str(row["entity_type"]),
            user_id=(int(row["user_id"]) if row["user_id"] is not None else None),
            entity_id=(
                str(row["entity_id"]) if row["entity_id"] is not None else None
            ),
            occurred_at=str(row["occurred_at"]),
            details=str(row["details"]),
        )
