"""Authorized, read-only audit metadata queries."""

from datetime import datetime, timezone
import sqlite3

from database.transaction_manager import TransactionManager
from models import AuditLog
from repositories.audit_log_repository import AuditLogRepository
from repositories.page import DEFAULT_PAGE_LIMIT, Page
from services.authorization_service import (
    AUTHORIZATION_GRANTED_ACTION,
    AuthorizationService,
    Permission,
)


_MAX_FILTER_LENGTH = 255


class AuditService:
    """Authorize and query append-only audit metadata."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        authorization_service: AuthorizationService,
    ) -> None:
        self.transaction_manager = TransactionManager(connection)
        self.authorization_service = authorization_service
        self.audit_repository = AuditLogRepository(connection)

    def search(
        self,
        session_token: str,
        *,
        user_id: int | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        occurred_from: str | None = None,
        occurred_to: str | None = None,
        hide_routine_access: bool = False,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[AuditLog]:
        if user_id is not None:
            self._validate_id(user_id, "user_id")
        normalized_action = (
            self._normalize_filter(action, "action")
            if action is not None
            else None
        )
        normalized_entity_type = (
            self._normalize_filter(entity_type, "entity_type")
            if entity_type is not None
            else None
        )
        normalized_from = (
            self._normalize_timestamp(occurred_from, "occurred_from")
            if occurred_from is not None
            else None
        )
        normalized_to = (
            self._normalize_timestamp(occurred_to, "occurred_to")
            if occurred_to is not None
            else None
        )
        Page[AuditLog](limit=limit, offset=offset)
        if type(hide_routine_access) is not bool:
            raise TypeError("hide_routine_access must be a boolean.")
        if (
            normalized_from is not None
            and normalized_to is not None
            and normalized_from >= normalized_to
        ):
            raise ValueError("occurred_from must be earlier than occurred_to.")

        with self.transaction_manager.transaction():
            self.authorization_service.require_permission(
                session_token,
                Permission.VIEW_AUDIT_METADATA,
            )
            exclude_actions = (
                (AUTHORIZATION_GRANTED_ACTION,)
                if hide_routine_access
                else ()
            )
            return self.audit_repository.search(
                user_id=user_id,
                action=normalized_action,
                entity_type=normalized_entity_type,
                occurred_from=normalized_from,
                occurred_to=normalized_to,
                exclude_actions=exclude_actions,
                limit=limit,
                offset=offset,
            )

    def list_actions(self, session_token: str) -> tuple[str, ...]:
        with self.transaction_manager.transaction():
            self.authorization_service.require_permission(
                session_token,
                Permission.VIEW_AUDIT_METADATA,
            )
            return self.audit_repository.distinct_actions()

    @staticmethod
    def _validate_id(value: int, field_name: str) -> None:
        if type(value) is not int or value < 1:
            raise ValueError(f"{field_name} must be a positive integer.")

    @staticmethod
    def _normalize_filter(value: str, field_name: str) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")
        normalized = value.strip()
        if not normalized:
            raise ValueError(f"{field_name} must not be empty.")
        if len(normalized) > _MAX_FILTER_LENGTH:
            raise ValueError(
                f"{field_name} must not exceed {_MAX_FILTER_LENGTH} characters."
            )
        return normalized

    @staticmethod
    def _normalize_timestamp(value: str, field_name: str) -> str:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")
        normalized = value.strip()
        try:
            parsed = datetime.fromisoformat(
                normalized[:-1] + "+00:00"
                if normalized.endswith("Z")
                else normalized
            )
        except ValueError as error:
            raise ValueError(
                f"{field_name} must be a valid ISO 8601 timestamp with a timezone."
            ) from error
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError(
                f"{field_name} must include an explicit timezone."
            )
        parsed = parsed.astimezone(timezone.utc)
        timespec = "milliseconds" if parsed.microsecond else "seconds"
        return parsed.isoformat(timespec=timespec).replace("+00:00", "Z")
