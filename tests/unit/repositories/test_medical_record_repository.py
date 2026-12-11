"""SQLite-backed tests for MedicalRecordRepository."""

from pathlib import Path
import sqlite3
import tempfile
import time
import unittest

from database.connection_manager import ConnectionManager
from database.database_initializer import DatabaseInitializer
from models import (
    Department,
    Doctor,
    MedicalRecord,
    MedicalRecordVersion,
    Patient,
    User,
    UserRole,
)
from repositories import (
    DepartmentRepository,
    DoctorRepository,
    MedicalRecordRepository,
    PatientRepository,
    UserRepository,
)


class MedicalRecordRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "records.db"
        DatabaseInitializer(self.database_path).initialize()
        self.connection = ConnectionManager(self.database_path).connect()
        self.user_repository = UserRepository(self.connection)
        self.department_repository = DepartmentRepository(self.connection)
        self.doctor_repository = DoctorRepository(self.connection)
        self.patient_repository = PatientRepository(self.connection)
        self.medical_record_repository = MedicalRecordRepository(self.connection)
        self.version_user_id = self.create_user(
            "record-version-user",
            UserRole.ADMIN,
        )
        self.patient_id = self.create_patient("SYNTH-RECORD-001")
        self.doctor_id = self.create_doctor("record-doctor-one")
        self.addCleanup(self.temporary_directory.cleanup)
        self.addCleanup(self.connection.close)

    def create_user(self, username: str, role: UserRole) -> int:
        user = self.user_repository.create(
            User(
                username=username,
                password_hash=f"synthetic-hash-{username}",
                role=role,
            )
        )
        return user.user_id

    def create_patient(self, patient_number: str) -> int:
        patient = self.patient_repository.create(
            Patient(
                patient_number=patient_number,
                full_name="Synthetic Medical Record Patient",
                date_of_birth="1980-01-02",
            )
        )
        return patient.patient_id

    def create_doctor(self, username: str) -> int:
        department = self.department_repository.create(
            Department(name=f"Department for {username}")
        )
        user_id = self.create_user(username, UserRole.DOCTOR)
        doctor = self.doctor_repository.create(
            Doctor(
                user_id=user_id,
                department_id=department.department_id,
                full_name=f"Synthetic {username}",
                specialty="Synthetic Specialty",
            )
        )
        return doctor.doctor_id

    def create_record(
        self,
        *,
        patient_id: int | None = None,
        doctor_id: int | None = None,
        record_type: str = "Progress Note",
        record_content: str = "Synthetic clinical content.",
    ) -> MedicalRecord:
        return self.medical_record_repository.create(
            MedicalRecord(
                patient_id=self.patient_id if patient_id is None else patient_id,
                doctor_id=self.doctor_id if doctor_id is None else doctor_id,
                record_type=record_type,
                record_content=record_content,
            )
        )

    def create_version(
        self,
        record: MedicalRecord,
        *,
        modified_at: str,
    ) -> MedicalRecordVersion:
        return self.medical_record_repository.insert_version(
            MedicalRecordVersion(
                medical_record_id=record.medical_record_id,
                patient_id_snapshot=record.patient_id,
                doctor_id_snapshot=record.doctor_id,
                appointment_id_snapshot=record.appointment_id,
                record_type_snapshot=record.record_type,
                record_content_snapshot=record.record_content,
                created_at_snapshot=record.created_at,
                updated_at_snapshot=record.updated_at,
                is_amended_snapshot=record.is_amended,
                modified_by_user_id=self.version_user_id,
                modified_at=modified_at,
            )
        )

    def test_create_and_find_return_persisted_defaults_and_nullable_appointment(
        self,
    ) -> None:
        created = self.create_record()

        self.assertIsInstance(created.medical_record_id, int)
        self.assertEqual(created.patient_id, self.patient_id)
        self.assertEqual(created.doctor_id, self.doctor_id)
        self.assertIsNone(created.appointment_id)
        self.assertEqual(created.record_type, "Progress Note")
        self.assertEqual(created.record_content, "Synthetic clinical content.")
        self.assertIsNotNone(created.created_at)
        self.assertIsNotNone(created.updated_at)
        self.assertIs(created.is_amended, False)
        self.assertRegex(created.created_at, r"^\d{4}-\d{2}-\d{2}T.*Z$")
        self.assertRegex(created.updated_at, r"^\d{4}-\d{2}-\d{2}T.*Z$")
        self.assertEqual(
            self.medical_record_repository.find_by_id(created.medical_record_id),
            created,
        )
        self.assertIsNone(self.medical_record_repository.find_by_id(9999))

    def test_update_content_amends_content_without_changing_identity_or_creation(
        self,
    ) -> None:
        created = self.create_record()
        time.sleep(0.02)

        updated = self.medical_record_repository.update_content(
            created.medical_record_id,
            "Updated Progress Note",
            "Updated synthetic clinical content.",
        )

        self.assertIsNotNone(updated)
        self.assertEqual(updated.record_type, "Updated Progress Note")
        self.assertEqual(updated.record_content, "Updated synthetic clinical content.")
        self.assertEqual(updated.patient_id, created.patient_id)
        self.assertEqual(updated.doctor_id, created.doctor_id)
        self.assertEqual(updated.appointment_id, created.appointment_id)
        self.assertEqual(updated.created_at, created.created_at)
        self.assertGreater(updated.updated_at, created.updated_at)
        self.assertIs(updated.is_amended, True)
        self.assertIsNone(
            self.medical_record_repository.update_content(
                9999,
                "Missing",
                "Missing synthetic content.",
            )
        )

    def test_version_snapshot_round_trips_and_lists_newest_first(self) -> None:
        record = self.create_record()
        older = self.create_version(
            record,
            modified_at="2030-01-01T10:00:00.000Z",
        )
        newer = self.create_version(
            record,
            modified_at="2030-01-02T10:00:00.000Z",
        )

        page = self.medical_record_repository.list_versions(
            record.medical_record_id,
            limit=10,
            offset=0,
        )

        self.assertEqual(page.total_count, 2)
        self.assertEqual(
            [version.version_id for version in page.items],
            [newer.version_id, older.version_id],
        )
        self.assertEqual(page.items.get(0), newer)
        self.assertEqual(newer.record_content_snapshot, record.record_content)
        self.assertEqual(newer.modified_at, "2030-01-02T10:00:00.000Z")

    def test_list_versions_paginates_and_validates_bounds(self) -> None:
        record = self.create_record()
        versions = (
            self.create_version(record, modified_at="2030-01-01T10:00:00.000Z"),
            self.create_version(record, modified_at="2030-01-02T10:00:00.000Z"),
            self.create_version(record, modified_at="2030-01-03T10:00:00.000Z"),
        )

        first_page = self.medical_record_repository.list_versions(
            record.medical_record_id,
            limit=2,
            offset=0,
        )
        second_page = self.medical_record_repository.list_versions(
            record.medical_record_id,
            limit=2,
            offset=2,
        )

        self.assertEqual(first_page.total_count, 3)
        self.assertEqual(
            [version.version_id for version in first_page.items],
            [versions[2].version_id, versions[1].version_id],
        )
        self.assertEqual(
            [version.version_id for version in second_page.items],
            [versions[0].version_id],
        )
        with self.assertRaises(ValueError):
            self.medical_record_repository.list_versions(
                record.medical_record_id,
                limit=0,
                offset=0,
            )

    def test_search_filters_by_patient_doctor_and_record_type(self) -> None:
        second_patient_id = self.create_patient("SYNTH-RECORD-002")
        second_doctor_id = self.create_doctor("record-doctor-two")
        first_record = self.create_record(record_type="Progress Note")
        second_record = self.create_record(
            patient_id=second_patient_id,
            record_type="Discharge Summary",
        )
        third_record = self.create_record(
            doctor_id=second_doctor_id,
            record_type="Progress Note",
        )

        by_patient = self.medical_record_repository.search(
            patient_id=second_patient_id
        )
        by_doctor = self.medical_record_repository.search(
            doctor_id=second_doctor_id
        )
        by_type = self.medical_record_repository.search(
            record_type="Discharge Summary"
        )

        self.assertEqual(
            [record.medical_record_id for record in by_patient.items],
            [second_record.medical_record_id],
        )
        self.assertEqual(
            [record.medical_record_id for record in by_doctor.items],
            [third_record.medical_record_id],
        )
        self.assertEqual(
            [record.medical_record_id for record in by_type.items],
            [second_record.medical_record_id],
        )
        self.assertEqual(
            self.medical_record_repository.find_by_id(first_record.medical_record_id),
            first_record,
        )

    def test_search_created_range_is_inclusive_from_and_exclusive_to(self) -> None:
        start_record = self.create_record(record_content="Start boundary.")
        inside_record = self.create_record(record_content="Inside boundary.")
        end_record = self.create_record(record_content="End boundary.")
        self.connection.executemany(
            """
            UPDATE medical_records
            SET created_at = ?
            WHERE medical_record_id = ?
            """,
            (
                ("2030-01-02T00:00:00.000Z", start_record.medical_record_id),
                ("2030-01-02T12:00:00.000Z", inside_record.medical_record_id),
                ("2030-01-03T00:00:00.000Z", end_record.medical_record_id),
            ),
        )

        result = self.medical_record_repository.search(
            created_from="2030-01-02T00:00:00.000Z",
            created_to="2030-01-03T00:00:00.000Z",
        )

        self.assertEqual(result.total_count, 2)
        self.assertEqual(
            {record.medical_record_id for record in result.items},
            {start_record.medical_record_id, inside_record.medical_record_id},
        )

    def test_search_allowed_patient_ids_and_empty_scope(self) -> None:
        second_patient_id = self.create_patient("SYNTH-RECORD-003")
        self.create_record(record_content="First patient content.")
        second_record = self.create_record(
            patient_id=second_patient_id,
            record_content="Second patient content.",
        )

        scoped = self.medical_record_repository.search(
            allowed_patient_ids=(second_patient_id,),
        )
        empty_scope = self.medical_record_repository.search(
            allowed_patient_ids=(),
        )

        self.assertEqual(scoped.total_count, 1)
        self.assertEqual(scoped.items.get(0), second_record)
        self.assertEqual(empty_scope.total_count, 0)
        self.assertEqual(len(empty_scope.items), 0)

    def test_search_paginates_in_descending_id_order_and_counts_all_matches(
        self,
    ) -> None:
        records = (
            self.create_record(record_type="Progress Note"),
            self.create_record(record_type="Progress Note"),
            self.create_record(record_type="Progress Note"),
        )

        first_page = self.medical_record_repository.search(
            record_type="Progress Note",
            limit=2,
        )
        second_page = self.medical_record_repository.search(
            record_type="Progress Note",
            limit=2,
            offset=2,
        )
        beyond_page = self.medical_record_repository.search(
            record_type="Progress Note",
            limit=2,
            offset=5,
        )

        self.assertEqual(first_page.total_count, 3)
        self.assertEqual(
            [record.medical_record_id for record in first_page.items],
            [records[2].medical_record_id, records[1].medical_record_id],
        )
        self.assertEqual(
            [record.medical_record_id for record in second_page.items],
            [records[0].medical_record_id],
        )
        self.assertEqual(beyond_page.total_count, 3)
        self.assertEqual(len(beyond_page.items), 0)
        with self.assertRaises(ValueError):
            self.medical_record_repository.search(limit=201)

    def test_database_rejects_direct_deletes_from_records_and_versions(self) -> None:
        record = self.create_record()
        unversioned_record = self.create_record()
        version = self.create_version(
            record,
            modified_at="2030-01-01T10:00:00.000Z",
        )

        with self.assertRaisesRegex(
            sqlite3.IntegrityError,
            "Medical records cannot be permanently deleted.",
        ):
            self.connection.execute(
                "DELETE FROM medical_records WHERE medical_record_id = ?",
                (unversioned_record.medical_record_id,),
            )
        with self.assertRaisesRegex(
            sqlite3.IntegrityError,
            "Medical record versions are append-only.",
        ):
            self.connection.execute(
                "DELETE FROM medical_record_versions WHERE version_id = ?",
                (version.version_id,),
            )

    def test_repository_leaves_transaction_control_to_caller(self) -> None:
        statements: list[str] = []
        self.connection.set_trace_callback(statements.append)
        self.connection.execute("BEGIN")

        created = self.create_record()

        repository_statements = tuple(statements[1:])
        self.assertIs(
            self.medical_record_repository.connection,
            self.connection,
        )
        self.assertTrue(self.connection.in_transaction)
        self.assertFalse(
            any(
                statement.strip().upper() in {"COMMIT", "ROLLBACK"}
                for statement in repository_statements
            )
        )
        self.connection.set_trace_callback(None)
        self.connection.rollback()
        self.assertIsNone(
            self.medical_record_repository.find_by_id(created.medical_record_id)
        )


if __name__ == "__main__":
    unittest.main()
