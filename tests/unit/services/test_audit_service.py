"""Authorization and filtering tests for read-only audit queries."""

from pathlib import Path
import tempfile
import unittest

from models import AuditActorType, AuditLog, UserRole
from services import AuditService, AuthenticationService
from services.authorization_service import AUTHORIZATION_GRANTED_ACTION
from ui.bootstrap import create_service_container


_OWNER_PASSWORD = "Synthetic Audit Owner Password 2026!"
_ADMIN_PASSWORD = "Synthetic Audit Admin Password 2026!"
_DOCTOR_PASSWORD = "Synthetic Audit Doctor Password 2026!"
_RECEPTION_PASSWORD = "Synthetic Audit Reception Password 2026!"


class AuditServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "audit.db"
        self.container = create_service_container(self.database_path)
        self.connection = self.container._connection
        self.authentication: AuthenticationService = self.container.authentication
        self.owner_id = self.authentication.create_first_owner(
            "synthetic-audit-owner",
            _OWNER_PASSWORD,
        )
        self.owner = self.authentication.login(
            "synthetic-audit-owner",
            _OWNER_PASSWORD,
        )
        self.admin_id = self.container.user_administration.create_user(
            self.owner.session_token,
            "synthetic-audit-admin",
            _ADMIN_PASSWORD,
            UserRole.ADMIN,
        ).user_id
        self.doctor_id = self.container.user_administration.create_user(
            self.owner.session_token,
            "synthetic-audit-doctor",
            _DOCTOR_PASSWORD,
            UserRole.DOCTOR,
        ).user_id
        self.receptionist_id = self.container.user_administration.create_user(
            self.owner.session_token,
            "synthetic-audit-reception",
            _RECEPTION_PASSWORD,
            UserRole.RECEPTIONIST,
        ).user_id
        self.admin = self.authentication.login(
            "synthetic-audit-admin",
            _ADMIN_PASSWORD,
        )
        self.doctor = self.authentication.login(
            "synthetic-audit-doctor",
            _DOCTOR_PASSWORD,
        )
        self.receptionist = self.authentication.login(
            "synthetic-audit-reception",
            _RECEPTION_PASSWORD,
        )
        self.audit: AuditService = self.container.audit
        self._create_log(
            self.owner_id,
            "synthetic_user_created",
            "user",
            "2031-02-01T00:00:00Z",
        )
        self._create_log(
            self.admin_id,
            "synthetic_patient_created",
            "patient",
            "2031-02-02T00:00:00Z",
        )
        self._create_log(
            self.owner_id,
            "synthetic_patient_updated",
            "patient",
            "2031-02-03T00:00:00Z",
        )
        self._create_log(
            self.owner_id,
            "synthetic_patient_created",
            "patient",
            "2031-02-04T00:00:00Z",
        )
        self.connection.commit()
        self.addCleanup(self.temporary_directory.cleanup)
        self.addCleanup(self.container.close)

    def _create_log(
        self,
        user_id: int,
        action: str,
        entity_type: str,
        occurred_at: str,
    ) -> None:
        self.container.audit.audit_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action=action,
                entity_type=entity_type,
                user_id=user_id,
                entity_id="synthetic-entity-id",
                occurred_at=occurred_at,
                details="synthetic audit details",
            )
        )

    def test_owner_and_admin_can_search_and_list_actions(self) -> None:
        for session in (self.owner, self.admin):
            with self.subTest(role=session.role):
                page = self.audit.search(session.session_token)
                self.assertGreaterEqual(page.total_count, 3)
                self.assertIn(
                    "synthetic_patient_created",
                    self.audit.list_actions(session.session_token),
                )
                actions = self.audit.list_actions(session.session_token)
                self.assertEqual(actions, tuple(sorted(actions)))

    def test_filters_date_boundaries_exclusions_pagination_and_total(self) -> None:
        user_filter = self.audit.search(
            self.owner.session_token,
            user_id=self.admin_id,
        )
        self.assertTrue(
            all(item.user_id == self.admin_id for item in user_filter.items)
        )
        self.assertGreater(user_filter.total_count, 0)
        action_filter = self.audit.search(
            self.owner.session_token,
            action="synthetic_user_created",
        )
        self.assertEqual(action_filter.total_count, 1)
        entity_filter = self.audit.search(
            self.owner.session_token,
            entity_type="user",
        )
        self.assertGreater(entity_filter.total_count, 0)
        self.assertTrue(
            all(item.entity_type == "user" for item in entity_filter.items)
        )

        by_user = self.audit.search(
            self.admin.session_token,
            user_id=self.admin_id,
            action="synthetic_patient_created",
            entity_type="patient",
        )
        self.assertEqual(by_user.total_count, 1)
        self.assertEqual(by_user.items.get(0).user_id, self.admin_id)

        date_page = self.audit.search(
            self.owner.session_token,
            occurred_from="2031-02-02T00:00:00Z",
            occurred_to="2031-02-03T00:00:00Z",
        )
        self.assertEqual(date_page.total_count, 1)
        self.assertEqual(
            date_page.items.get(0).action,
            "synthetic_patient_created",
        )

        excluded = self.audit.audit_repository.search(
            exclude_actions=("synthetic_patient_created",)
        )
        self.assertNotIn(
            "synthetic_patient_created",
            [item.action for item in excluded.items],
        )
        page = self.audit.search(
            self.owner.session_token,
            action="synthetic_patient_created",
            limit=1,
            offset=1,
        )
        self.assertEqual(page.total_count, 2)
        self.assertEqual(page.limit, 1)
        self.assertEqual(page.offset, 1)
        self.assertEqual(page.items.get(0).action, "synthetic_patient_created")
        self.assertEqual(
            page.items.get(0).occurred_at,
            "2031-02-02T00:00:00Z",
        )

    def test_hide_routine_access_excludes_authorization_grant_event(self) -> None:
        included = self.audit.search(self.owner.session_token)
        self.assertIn(
            AUTHORIZATION_GRANTED_ACTION,
            [item.action for item in included.items],
        )
        hidden = self.audit.search(
            self.owner.session_token,
            hide_routine_access=True,
        )
        self.assertNotIn(
            AUTHORIZATION_GRANTED_ACTION,
            [item.action for item in hidden.items],
        )

    def test_doctor_receptionist_and_invalid_sessions_are_denied(self) -> None:
        for session_token in (
            self.doctor.session_token,
            self.receptionist.session_token,
            "invalid-audit-session-token",
        ):
            with self.subTest(session_token=session_token):
                with self.assertRaises(PermissionError):
                    self.audit.search(session_token)
                with self.assertRaises(PermissionError):
                    self.audit.list_actions(session_token)

    def test_invalid_filters_and_pagination_are_rejected(self) -> None:
        token = self.owner.session_token
        invalid_calls = (
            {"user_id": 0},
            {"user_id": True},
            {"action": ""},
            {"action": "a" * 256},
            {"entity_type": 1},
            {"occurred_from": "2031-02-01T00:00:00"},
            {
                "occurred_from": "2031-02-03T00:00:00Z",
                "occurred_to": "2031-02-02T00:00:00Z",
            },
            {"limit": 0},
            {"offset": -1},
            {"hide_routine_access": 1},
        )
        for kwargs in invalid_calls:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises((TypeError, ValueError)):
                    self.audit.search(token, **kwargs)


if __name__ == "__main__":
    unittest.main()
