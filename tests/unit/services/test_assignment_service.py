"""SQLite-backed authorization and workflow tests for care assignments."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from models import UserRole
from repositories.exceptions import PersistenceConstraintError
from services import AuthenticationService, AssignmentService
from ui.bootstrap import create_service_container


_OWNER_PASSWORD = "Synthetic Assignment Owner Password 2026!"
_ADMIN_PASSWORD = "Synthetic Assignment Admin Password 2026!"
_DOCTOR_PASSWORD = "Synthetic Assignment Doctor Password 2026!"
_RECEPTION_PASSWORD = "Synthetic Assignment Reception Password 2026!"


class AssignmentServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "assignments.db"
        self.container = create_service_container(self.database_path)
        self.connection = self.container._connection
        self.authentication: AuthenticationService = self.container.authentication
        self.assignments: AssignmentService = self.container.assignments
        self.owner_id = self.authentication.create_first_owner(
            "synthetic-assignment-owner",
            _OWNER_PASSWORD,
        )
        self.owner = self.authentication.login(
            "synthetic-assignment-owner",
            _OWNER_PASSWORD,
        )
        self.admin_id = self._create_user(
            "synthetic-assignment-admin",
            _ADMIN_PASSWORD,
            UserRole.ADMIN,
        )
        self.doctor_user_id = self._create_user(
            "synthetic-assignment-doctor",
            _DOCTOR_PASSWORD,
            UserRole.DOCTOR,
        )
        self.receptionist_id = self._create_user(
            "synthetic-assignment-reception",
            _RECEPTION_PASSWORD,
            UserRole.RECEPTIONIST,
        )
        self.admin = self.authentication.login(
            "synthetic-assignment-admin",
            _ADMIN_PASSWORD,
        )
        self.doctor = self.authentication.login(
            "synthetic-assignment-doctor",
            _DOCTOR_PASSWORD,
        )
        self.receptionist = self.authentication.login(
            "synthetic-assignment-reception",
            _RECEPTION_PASSWORD,
        )
        department = self.container.departments.create(
            self.admin.session_token,
            "Synthetic Assignment Department",
        )
        doctor = self.container.doctors.create(
            self.admin.session_token,
            self.doctor_user_id,
            department.department_id,
            "Synthetic Assignment Doctor",
            "Synthetic Specialty",
        )
        self.doctor_id = doctor.doctor_id
        patient = self.container.patients.create(
            self.admin.session_token,
            "SYNTH-ASSIGN-001",
            "Synthetic Assignment Patient",
            "1980-01-02",
        )
        self.patient_id = patient.patient_id
        second_patient = self.container.patients.create(
            self.admin.session_token,
            "SYNTH-ASSIGN-002",
            "Synthetic Assignment Patient Two",
            "1981-02-03",
        )
        self.second_patient_id = second_patient.patient_id
        self.addCleanup(self.temporary_directory.cleanup)
        self.addCleanup(self.container.close)

    def _create_user(
        self,
        username: str,
        password: str,
        role: UserRole,
    ) -> int:
        created = self.container.user_administration.create_user(
            self.owner.session_token,
            username,
            password,
            role,
        )
        return created.user_id

    def test_admin_assigns_searches_ends_and_audits(self) -> None:
        assignment = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        self.assertEqual(assignment.doctor_id, self.doctor_id)
        self.assertEqual(assignment.patient_id, self.patient_id)
        self.assertEqual(assignment.assigned_by_user_id, self.admin_id)
        self.assertIsNone(assignment.ended_at)

        page = self.assignments.search(
            self.admin.session_token,
            doctor_id=self.doctor_id,
            is_active=True,
        )
        self.assertEqual(page.total_count, 1)
        self.assertEqual(page.items.get(0).assignment_id, assignment.assignment_id)

        ended = self.assignments.end_assignment(
            self.admin.session_token,
            assignment.assignment_id,
            "  Care transfer completed  ",
        )
        self.assertIsNotNone(ended)
        self.assertEqual(ended.end_reason, "Care transfer completed")
        self.assertEqual(ended.ended_by_user_id, self.admin_id)
        self.assertTrue(ended.ended_at.endswith("Z"))

        actions = self.connection.execute(
            """
            SELECT action
            FROM audit_logs
            WHERE entity_type = 'doctor_patient_assignment'
            ORDER BY audit_log_id
            """
        ).fetchall()
        self.assertEqual(
            [row["action"] for row in actions],
            ["care_assignment_created", "care_assignment_ended"],
        )

    def test_doctor_patient_write_access_tracks_active_assignment(self) -> None:
        with self.assertRaises(PermissionError):
            self.container.authorization.require_patient_access(
                self.doctor.session_token,
                self.patient_id,
                write=True,
            )

        assignment = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        principal = self.container.authorization.require_patient_access(
            self.doctor.session_token,
            self.patient_id,
            write=True,
        )
        self.assertEqual(principal.user_id, self.doctor_user_id)

        self.assignments.end_assignment(
            self.admin.session_token,
            assignment.assignment_id,
        )
        with self.assertRaises(PermissionError):
            self.container.authorization.require_patient_access(
                self.doctor.session_token,
                self.patient_id,
                write=True,
            )

    def test_only_admin_can_assign_or_search(self) -> None:
        before = self.connection.execute(
            "SELECT COUNT(*) FROM doctor_patient_assignments"
        ).fetchone()[0]
        denied_tokens = (
            self.owner.session_token,
            self.receptionist.session_token,
            self.doctor.session_token,
            "invalid-assignment-session-token",
        )
        for token in denied_tokens:
            with self.subTest(token=token):
                with self.assertRaises(PermissionError):
                    self.assignments.assign(
                        token,
                        self.doctor_id,
                        self.patient_id,
                    )
                with self.assertRaises(PermissionError):
                    self.assignments.search(token)

        after = self.connection.execute(
            "SELECT COUNT(*) FROM doctor_patient_assignments"
        ).fetchone()[0]
        self.assertEqual(after, before)

    def test_validation_duplicate_end_and_unknown_assignment(self) -> None:
        with self.assertRaises(ValueError):
            self.assignments.assign(
                self.admin.session_token,
                0,
                self.patient_id,
            )
        with self.assertRaises(ValueError):
            self.assignments.assign(
                self.admin.session_token,
                999999,
                self.patient_id,
            )
        with self.assertRaises(ValueError):
            self.assignments.assign(
                self.admin.session_token,
                self.doctor_id,
                999999,
            )

        assignment = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        with self.assertRaises(ValueError):
            self.assignments.assign(
                self.admin.session_token,
                self.doctor_id,
                self.patient_id,
            )
        with self.assertRaises(ValueError):
            self.assignments.end_assignment(
                self.admin.session_token,
                assignment.assignment_id,
                "x" * 501,
            )
        self.assertIsNone(
            self.assignments.end_assignment(self.admin.session_token, 999999)
        )

        self.assignments.end_assignment(
            self.admin.session_token,
            assignment.assignment_id,
        )
        with self.assertRaises(ValueError):
            self.assignments.end_assignment(
                self.admin.session_token,
                assignment.assignment_id,
            )

        self.container.patients.set_active(
            self.admin.session_token,
            self.second_patient_id,
            False,
        )
        with self.assertRaises(ValueError):
            self.assignments.assign(
                self.admin.session_token,
                self.doctor_id,
                self.second_patient_id,
            )

    def test_pair_can_be_assigned_again_after_assignment_ends(self) -> None:
        first = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        self.assignments.end_assignment(
            self.admin.session_token,
            first.assignment_id,
        )

        second = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        self.assertNotEqual(first.assignment_id, second.assignment_id)
        self.assertIsNone(second.ended_at)

    def test_assignment_and_audit_creation_roll_back_together(self) -> None:
        self.connection.execute(
            """
            CREATE TRIGGER reject_test_assignment_create_audit
            BEFORE INSERT ON audit_logs
            WHEN NEW.action = 'care_assignment_created'
            BEGIN
                SELECT RAISE(ABORT, 'synthetic audit failure');
            END
            """
        )
        with self.assertRaises(PersistenceConstraintError):
            self.assignments.assign(
                self.admin.session_token,
                self.doctor_id,
                self.patient_id,
            )
        self.assertEqual(
            self.connection.execute(
                "SELECT COUNT(*) FROM doctor_patient_assignments"
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """
                SELECT COUNT(*) FROM audit_logs
                WHERE entity_type = 'doctor_patient_assignment'
                """
            ).fetchone()[0],
            0,
        )

    def test_assignment_end_and_audit_failure_roll_back_together(self) -> None:
        assignment = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        self.connection.execute(
            """
            CREATE TRIGGER reject_test_assignment_end_audit
            BEFORE INSERT ON audit_logs
            WHEN NEW.action = 'care_assignment_ended'
            BEGIN
                SELECT RAISE(ABORT, 'synthetic audit failure');
            END
            """
        )

        with self.assertRaises(PersistenceConstraintError):
            self.assignments.end_assignment(
                self.admin.session_token,
                assignment.assignment_id,
                "Synthetic reason",
            )
        stored = self.assignments.find_by_id(
            self.admin.session_token,
            assignment.assignment_id,
        )
        self.assertIsNotNone(stored)
        self.assertIsNone(stored.ended_at)
        self.assertIsNone(stored.ended_by_user_id)
        self.assertIsNone(stored.end_reason)
        self.assertEqual(
            self.connection.execute(
                """
                SELECT COUNT(*) FROM audit_logs
                WHERE action = 'care_assignment_ended'
                """
            ).fetchone()[0],
            0,
        )

    def test_direct_delete_is_rejected_by_schema_trigger(self) -> None:
        assignment = self.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                "DELETE FROM doctor_patient_assignments WHERE assignment_id = ?",
                (assignment.assignment_id,),
            )

        stored = self.assignments.find_by_id(
            self.admin.session_token,
            assignment.assignment_id,
        )
        self.assertIsNotNone(stored)


if __name__ == "__main__":
    unittest.main()
