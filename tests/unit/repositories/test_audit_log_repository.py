"""SQLite-backed tests for read-only AuditLogRepository queries."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from database.connection_manager import ConnectionManager
from database.database_initializer import DatabaseInitializer
from models import AuditActorType, AuditLog, User, UserRole
from repositories import AuditLogRepository, UserRepository


class AuditLogRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "audit.db"
        DatabaseInitializer(self.database_path).initialize()
        self.connection = ConnectionManager(self.database_path).connect()
        self.user_repository = UserRepository(self.connection)
        self.audit_repository = AuditLogRepository(self.connection)
        self.user_id = self.user_repository.create(
            User(
                username="synthetic-audit-repository-user",
                password_hash="synthetic-hash",
                role=UserRole.ADMIN,
            )
        ).user_id
        self.rows = (
            self._create_log(
                "patient_created",
                "patient",
                "2030-01-01T00:00:00Z",
            ),
            self._create_log(
                "appointment_created",
                "appointment",
                "2030-01-02T00:00:00Z",
            ),
            self._create_log(
                "patient_updated",
                "patient",
                "2030-01-03T00:00:00Z",
            ),
        )
        self.connection.commit()
        self.addCleanup(self.temporary_directory.cleanup)
        self.addCleanup(self.connection.close)

    def _create_log(
        self,
        action: str,
        entity_type: str,
        occurred_at: str,
    ) -> AuditLog:
        return self.audit_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action=action,
                entity_type=entity_type,
                user_id=self.user_id,
                entity_id="synthetic-entity-id",
                occurred_at=occurred_at,
                details="synthetic audit metadata",
            )
        )

    def test_search_filters_dates_exclusions_pagination_and_order(self) -> None:
        by_user = self.audit_repository.search(user_id=self.user_id)
        self.assertEqual(by_user.total_count, 3)
        self.assertEqual(
            [item.action for item in by_user.items],
            [
                "patient_updated",
                "appointment_created",
                "patient_created",
            ],
        )
        self.assertEqual(
            self.audit_repository.search(
                action="appointment_created"
            ).total_count,
            1,
        )
        self.assertEqual(
            self.audit_repository.search(entity_type="patient").total_count,
            2,
        )
        date_page = self.audit_repository.search(
            occurred_from="2030-01-02T00:00:00Z",
            occurred_to="2030-01-03T00:00:00Z",
        )
        self.assertEqual(date_page.total_count, 1)
        self.assertEqual(date_page.items.get(0).action, "appointment_created")
        excluded = self.audit_repository.search(
            exclude_actions=("appointment_created", "patient_updated")
        )
        self.assertEqual(excluded.total_count, 1)
        self.assertEqual(excluded.items.get(0).action, "patient_created")

        page = self.audit_repository.search(limit=1, offset=1)
        self.assertEqual(page.total_count, 3)
        self.assertEqual(page.limit, 1)
        self.assertEqual(page.offset, 1)
        self.assertEqual(page.items.get(0).action, "appointment_created")

    def test_distinct_actions_are_sorted(self) -> None:
        self.assertEqual(
            self.audit_repository.distinct_actions(),
            ("appointment_created", "patient_created", "patient_updated"),
        )

    def test_audit_repository_has_no_update_or_delete_api(self) -> None:
        self.assertFalse(hasattr(self.audit_repository, "update"))
        self.assertFalse(hasattr(self.audit_repository, "delete"))
        audit_log_id = self.rows[0].audit_log_id

        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "UPDATE audit_logs SET action = ? WHERE audit_log_id = ?",
                ("synthetic_changed_action", audit_log_id),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "DELETE FROM audit_logs WHERE audit_log_id = ?",
                (audit_log_id,),
            )


if __name__ == "__main__":
    unittest.main()
