"""SQLite-backed authorization and workflow tests for medical records."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from models import UserRole
from repositories.exceptions import PersistenceConstraintError
from services import AuthenticationService, MedicalRecordService
from ui.bootstrap import create_service_container


_OWNER_PASSWORD = "Synthetic Medical Record Owner Password 2026!"
_ADMIN_PASSWORD = "Synthetic Medical Record Admin Password 2026!"
_DOCTOR_PASSWORD = "Synthetic Medical Record Doctor Password 2026!"
_SECOND_DOCTOR_PASSWORD = "Synthetic Medical Record Second Doctor Password 2026!"
_RECEPTION_PASSWORD = "Synthetic Medical Record Reception Password 2026!"


class MedicalRecordServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "records.db"
        self.container = create_service_container(self.database_path)
        self.connection = self.container._connection
        self.authentication: AuthenticationService = self.container.authentication
        self.records: MedicalRecordService = self.container.medical_records
        self.owner_id = self.authentication.create_first_owner(
            "synthetic-record-owner",
            _OWNER_PASSWORD,
        )
        self.owner = self.authentication.login(
            "synthetic-record-owner",
            _OWNER_PASSWORD,
        )
        self.admin_id = self._create_user(
            "synthetic-record-admin",
            _ADMIN_PASSWORD,
            UserRole.ADMIN,
        )
        self.doctor_user_id = self._create_user(
            "synthetic-record-doctor",
            _DOCTOR_PASSWORD,
            UserRole.DOCTOR,
        )
        self.second_doctor_user_id = self._create_user(
            "synthetic-record-doctor-two",
            _SECOND_DOCTOR_PASSWORD,
            UserRole.DOCTOR,
        )
        self.receptionist_id = self._create_user(
            "synthetic-record-reception",
            _RECEPTION_PASSWORD,
            UserRole.RECEPTIONIST,
        )
        self.admin = self.authentication.login(
            "synthetic-record-admin",
            _ADMIN_PASSWORD,
        )
        self.doctor = self.authentication.login(
            "synthetic-record-doctor",
            _DOCTOR_PASSWORD,
        )
        self.second_doctor = self.authentication.login(
            "synthetic-record-doctor-two",
            _SECOND_DOCTOR_PASSWORD,
        )
        self.receptionist = self.authentication.login(
            "synthetic-record-reception",
            _RECEPTION_PASSWORD,
        )
        department = self.container.departments.create(
            self.admin.session_token,
            "Synthetic Medical Records Department",
        )
        self.doctor_id = self.container.doctors.create(
            self.admin.session_token,
            self.doctor_user_id,
            department.department_id,
            "Synthetic Medical Records Doctor",
            "Synthetic Specialty",
        ).doctor_id
        self.second_doctor_id = self.container.doctors.create(
            self.admin.session_token,
            self.second_doctor_user_id,
            department.department_id,
            "Synthetic Medical Records Doctor Two",
            "Synthetic Specialty",
        ).doctor_id
        self.patient_id = self.container.patients.create(
            self.admin.session_token,
            "SYNTH-MEDICAL-001",
            "Synthetic Medical Records Patient",
            "1980-01-02",
        ).patient_id
        self.second_patient_id = self.container.patients.create(
            self.admin.session_token,
            "SYNTH-MEDICAL-002",
            "Synthetic Medical Records Patient Two",
            "1981-02-03",
        ).patient_id
        self.assignment = self.container.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.patient_id,
        )
        self.second_assignment = self.container.assignments.assign(
            self.admin.session_token,
            self.second_doctor_id,
            self.second_patient_id,
        )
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

    def create_record(
        self,
        *,
        patient_id: int | None = None,
        record_type: str = "Diagnosis",
        record_content: str = "Synthetic confidential clinical content.",
        appointment_id: int | None = None,
    ):
        return self.records.create(
            self.doctor.session_token,
            self.patient_id if patient_id is None else patient_id,
            record_type,
            record_content,
            appointment_id,
        )

    def create_appointment(
        self,
        *,
        patient_id: int,
        doctor_id: int,
    ) -> int:
        appointment = self.container.appointments.create(
            self.admin.session_token,
            patient_id,
            doctor_id,
            "2030-01-02T10:00:00Z",
        )
        return appointment.appointment_id

    def test_assigned_doctor_can_create_view_search_and_amend(self) -> None:
        appointment_id = self.create_appointment(
            patient_id=self.patient_id,
            doctor_id=self.doctor_id,
        )
        record = self.create_record(
            record_type="  Diagnosis ",
            record_content="  Synthetic clinical text one.  ",
            appointment_id=appointment_id,
        )

        self.assertEqual(record.doctor_id, self.doctor_id)
        self.assertEqual(record.patient_id, self.patient_id)
        self.assertEqual(record.record_type, "Diagnosis")
        self.assertEqual(record.record_content, "Synthetic clinical text one.")
        self.assertEqual(record.appointment_id, appointment_id)
        self.assertFalse(record.is_amended)
        self.assertEqual(
            self.records.find_by_id(
                self.doctor.session_token,
                record.medical_record_id,
            ),
            record,
        )

        page = self.records.search(
            self.doctor.session_token,
            patient_id=self.patient_id,
            record_type="Diagnosis",
            limit=10,
            offset=0,
        )
        self.assertEqual(page.total_count, 1)
        self.assertEqual(page.items.get(0), record)

        amended = self.records.amend(
            self.doctor.session_token,
            record.medical_record_id,
            "Progress note",
            "Synthetic clinical text two.",
        )
        self.assertEqual(amended.record_type, "Progress note")
        self.assertEqual(amended.record_content, "Synthetic clinical text two.")
        self.assertTrue(amended.is_amended)

    def test_amendment_keeps_exact_snapshot_and_original_creation_data(self) -> None:
        original = self.create_record()
        amended = self.records.amend(
            self.doctor.session_token,
            original.medical_record_id,
            "Treatment plan",
            "Synthetic updated clinical plan.",
        )

        versions = self.records.list_versions(
            self.doctor.session_token,
            original.medical_record_id,
        )
        self.assertEqual(versions.total_count, 1)
        snapshot = versions.items.get(0)
        self.assertEqual(snapshot.medical_record_id, original.medical_record_id)
        self.assertEqual(snapshot.patient_id_snapshot, original.patient_id)
        self.assertEqual(snapshot.doctor_id_snapshot, original.doctor_id)
        self.assertEqual(snapshot.appointment_id_snapshot, original.appointment_id)
        self.assertEqual(snapshot.record_type_snapshot, original.record_type)
        self.assertEqual(snapshot.record_content_snapshot, original.record_content)
        self.assertEqual(snapshot.created_at_snapshot, original.created_at)
        self.assertEqual(snapshot.updated_at_snapshot, original.updated_at)
        self.assertIs(snapshot.is_amended_snapshot, False)
        self.assertEqual(amended.created_at, original.created_at)
        self.assertEqual(amended.patient_id, original.patient_id)
        self.assertEqual(amended.doctor_id, original.doctor_id)

    def test_audit_failure_rolls_back_version_and_record_update(self) -> None:
        record = self.create_record()
        self.connection.execute(
            """
            CREATE TRIGGER reject_test_medical_record_amend_audit
            BEFORE INSERT ON audit_logs
            WHEN NEW.action = 'medical_record_amended'
            BEGIN
                SELECT RAISE(ABORT, 'synthetic audit failure');
            END
            """
        )

        with self.assertRaises(PersistenceConstraintError):
            self.records.amend(
                self.doctor.session_token,
                record.medical_record_id,
                "Other",
                "Synthetic failed amendment.",
            )

        stored = self.connection.execute(
            """
            SELECT record_type, record_content, is_amended, created_at, updated_at
            FROM medical_records
            WHERE medical_record_id = ?
            """,
            (record.medical_record_id,),
        ).fetchone()
        self.assertEqual(stored["record_type"], record.record_type)
        self.assertEqual(stored["record_content"], record.record_content)
        self.assertEqual(stored["is_amended"], 0)
        self.assertEqual(stored["created_at"], record.created_at)
        self.assertEqual(stored["updated_at"], record.updated_at)
        self.assertEqual(
            self.connection.execute(
                """
                SELECT COUNT(*) FROM medical_record_versions
                WHERE medical_record_id = ?
                """,
                (record.medical_record_id,),
            ).fetchone()[0],
            0,
        )

    def test_audit_metadata_never_contains_clinical_content(self) -> None:
        clinical_content = "Unique synthetic confidential phrase 937."
        record = self.create_record(record_content=clinical_content)
        self.records.amend(
            self.doctor.session_token,
            record.medical_record_id,
            "Other",
            "Another synthetic clinical phrase.",
        )
        self.records.find_by_id(
            self.doctor.session_token,
            record.medical_record_id,
        )
        self.records.list_versions(
            self.doctor.session_token,
            record.medical_record_id,
        )

        rows = self.connection.execute(
            """
            SELECT action, entity_id, details
            FROM audit_logs
            WHERE entity_type = 'medical_record'
                AND action IN (
                    'medical_record_created',
                    'medical_record_amended',
                    'medical_record_viewed',
                    'medical_record_history_viewed'
                )
            """
        ).fetchall()
        self.assertTrue(rows)
        for row in rows:
            with self.subTest(action=row["action"]):
                self.assertNotIn(clinical_content, row["details"])
                self.assertEqual(row["entity_id"], str(record.medical_record_id))
        self.assertEqual(
            {row["action"] for row in rows},
            {
                "medical_record_created",
                "medical_record_amended",
                "medical_record_viewed",
                "medical_record_history_viewed",
            },
        )

    def test_appointment_must_match_patient_and_authoring_doctor(self) -> None:
        mismatched_patient_appointment = self.create_appointment(
            patient_id=self.second_patient_id,
            doctor_id=self.doctor_id,
        )
        mismatched_doctor_appointment = self.create_appointment(
            patient_id=self.patient_id,
            doctor_id=self.second_doctor_id,
        )

        for appointment_id in (
            999999,
            mismatched_patient_appointment,
            mismatched_doctor_appointment,
        ):
            with self.subTest(appointment_id=appointment_id):
                with self.assertRaises(ValueError):
                    self.create_record(appointment_id=appointment_id)

    def test_unassigned_doctor_cannot_access_patient_records(self) -> None:
        record = self.create_record()
        for operation in (
            lambda: self.records.create(
                self.second_doctor.session_token,
                self.patient_id,
                "Diagnosis",
                "Synthetic unauthorized content.",
            ),
            lambda: self.records.find_by_id(
                self.second_doctor.session_token,
                record.medical_record_id,
            ),
            lambda: self.records.search(
                self.second_doctor.session_token,
                patient_id=self.patient_id,
            ),
            lambda: self.records.amend(
                self.second_doctor.session_token,
                record.medical_record_id,
                "Other",
                "Synthetic unauthorized amendment.",
            ),
            lambda: self.records.list_versions(
                self.second_doctor.session_token,
                record.medical_record_id,
            ),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(PermissionError):
                    operation()

        self.assertEqual(
            self.records.search(self.second_doctor.session_token).total_count,
            0,
        )

    def test_only_authoring_doctor_can_amend_record(self) -> None:
        record = self.create_record()
        self.container.assignments.assign(
            self.admin.session_token,
            self.second_doctor_id,
            self.patient_id,
        )

        with self.assertRaises(PermissionError):
            self.records.amend(
                self.second_doctor.session_token,
                record.medical_record_id,
                "Other",
                "Synthetic unauthorized amendment.",
            )

    def test_admin_owner_receptionist_and_invalid_token_are_denied(self) -> None:
        record = self.create_record()
        denied_tokens = (
            self.admin.session_token,
            self.owner.session_token,
            self.receptionist.session_token,
            "invalid-medical-record-session-token",
        )
        for token in denied_tokens:
            with self.subTest(token=token):
                with self.assertRaises(PermissionError):
                    self.records.create(
                        token,
                        self.patient_id,
                        "Diagnosis",
                        "Synthetic forbidden content.",
                    )
                with self.assertRaises(PermissionError):
                    self.records.find_by_id(token, record.medical_record_id)
                with self.assertRaises(PermissionError):
                    self.records.search(token)
                with self.assertRaises(PermissionError):
                    self.records.amend(
                        token,
                        record.medical_record_id,
                        "Other",
                        "Synthetic forbidden amendment.",
                    )
                with self.assertRaises(PermissionError):
                    self.records.list_versions(token, record.medical_record_id)

    def test_ended_assignment_immediately_removes_record_access(self) -> None:
        record = self.create_record()
        self.container.assignments.end_assignment(
            self.admin.session_token,
            self.assignment.assignment_id,
        )

        for operation in (
            lambda: self.records.find_by_id(
                self.doctor.session_token,
                record.medical_record_id,
            ),
            lambda: self.records.amend(
                self.doctor.session_token,
                record.medical_record_id,
                "Other",
                "Synthetic no longer authorized amendment.",
            ),
            lambda: self.records.list_versions(
                self.doctor.session_token,
                record.medical_record_id,
            ),
            lambda: self.records.search(
                self.doctor.session_token,
                patient_id=self.patient_id,
            ),
        ):
            with self.subTest(operation=operation):
                with self.assertRaises(PermissionError):
                    operation()
        self.assertEqual(
            self.records.search(self.doctor.session_token).total_count,
            0,
        )

    def test_search_is_scoped_to_active_patients_and_authored_records(self) -> None:
        own_record = self.create_record()
        other_doctor_record = self.records.create(
            self.second_doctor.session_token,
            self.second_patient_id,
            "Diagnosis",
            "Synthetic second doctor's record.",
        )
        self.container.assignments.assign(
            self.admin.session_token,
            self.doctor_id,
            self.second_patient_id,
        )
        self.container.assignments.assign(
            self.admin.session_token,
            self.second_doctor_id,
            self.patient_id,
        )
        other_author_same_patient = self.records.create(
            self.second_doctor.session_token,
            self.patient_id,
            "Progress note",
            "Synthetic different author record.",
        )

        page = self.records.search(self.doctor.session_token)

        returned_ids = {
            record.medical_record_id
            for record in page.items
        }
        self.assertIn(own_record.medical_record_id, returned_ids)
        self.assertNotIn(other_doctor_record.medical_record_id, returned_ids)
        self.assertNotIn(other_author_same_patient.medical_record_id, returned_ids)

    def test_unknown_and_inaccessible_record_ids_have_same_permission_error(
        self,
    ) -> None:
        inaccessible = self.create_record()
        for record_id in (inaccessible.medical_record_id, 999999):
            with self.subTest(record_id=record_id):
                with self.assertRaisesRegex(
                    PermissionError,
                    "Medical-record access is not permitted.",
                ):
                    self.records.find_by_id(
                        self.second_doctor.session_token,
                        record_id,
                    )

    def test_record_validation_and_no_op_amendment(self) -> None:
        for patient_id in (0, True):
            with self.subTest(patient_id=patient_id), self.assertRaises(ValueError):
                self.records.create(
                    self.doctor.session_token,
                    patient_id,
                    "Diagnosis",
                    "Synthetic clinical content.",
                )
        for record_type in ("", "Unknown"):
            with self.subTest(record_type=record_type), self.assertRaises(ValueError):
                self.create_record(record_type=record_type)
        for record_content in ("", "   ", "x" * 10_001):
            with self.subTest(content_length=len(record_content)), self.assertRaises(
                ValueError
            ):
                self.create_record(record_content=record_content)
        for appointment_id in (0, True):
            with self.subTest(appointment_id=appointment_id), self.assertRaises(
                ValueError
            ):
                self.create_record(appointment_id=appointment_id)

        record = self.create_record()
        with self.assertRaises(ValueError):
            self.records.amend(
                self.doctor.session_token,
                record.medical_record_id,
                record.record_type,
                record.record_content,
            )
        for record_id in (0, True):
            with self.subTest(record_id=record_id), self.assertRaises(ValueError):
                self.records.find_by_id(self.doctor.session_token, record_id)

    def test_search_validates_iso_timestamp_filters_and_page_bounds(self) -> None:
        for filters in (
            {"created_from": "2030-01-01"},
            {"created_to": "not-a-timestamp"},
            {
                "created_from": "2030-01-02T00:00:00Z",
                "created_to": "2030-01-01T00:00:00Z",
            },
        ):
            with self.subTest(filters=filters), self.assertRaises(ValueError):
                self.records.search(self.doctor.session_token, **filters)
        with self.assertRaises(ValueError):
            self.records.search(self.doctor.session_token, limit=0)

    def test_inactive_doctor_profile_is_denied(self) -> None:
        self.connection.execute(
            "UPDATE doctors SET is_active = 0 WHERE doctor_id = ?",
            (self.doctor_id,),
        )
        with self.assertRaises(PermissionError):
            self.records.search(self.doctor.session_token)
        with self.assertRaises(PermissionError):
            self.create_record()


if __name__ == "__main__":
    unittest.main()
