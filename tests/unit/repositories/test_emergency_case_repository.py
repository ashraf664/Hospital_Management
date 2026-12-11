"""SQLite-backed tests for EmergencyCaseRepository."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

from database.connection_manager import ConnectionManager
from database.database_initializer import DatabaseInitializer
from database.transaction_manager import TransactionManager
from models import (
    AuditActorType,
    AuditLog,
    Department,
    Doctor,
    EmergencyCase,
    Patient,
    User,
    UserRole,
)
from repositories import (
    AuditLogRepository,
    DepartmentRepository,
    DoctorRepository,
    EmergencyCaseRepository,
    PatientRepository,
    PersistenceConflictError,
    PersistenceConstraintError,
    UserRepository,
)


class EmergencyCaseRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "emergency.db"
        DatabaseInitializer(self.database_path).initialize()
        self.connection = ConnectionManager(self.database_path).connect()
        self.user_repository = UserRepository(self.connection)
        self.department_repository = DepartmentRepository(self.connection)
        self.doctor_repository = DoctorRepository(self.connection)
        self.patient_repository = PatientRepository(self.connection)
        self.case_repository = EmergencyCaseRepository(self.connection)
        self.audit_log_repository = AuditLogRepository(self.connection)
        self.receptionist_id = self.create_user(
            "synthetic-receptionist",
            UserRole.RECEPTIONIST,
        )
        self.admin_id = self.create_user("synthetic-admin", UserRole.ADMIN)
        self.doctor_id = self.create_doctor("synthetic-emergency-doctor")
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

    def create_doctor(self, username: str) -> int:
        department = self.department_repository.create(
            Department(name=f"Department for {username}")
        )
        doctor_user_id = self.create_user(username, UserRole.DOCTOR)
        doctor = self.doctor_repository.create(
            Doctor(
                user_id=doctor_user_id,
                department_id=department.department_id,
                full_name=f"Synthetic {username}",
                specialty="Synthetic Specialty",
            )
        )
        return doctor.doctor_id

    def doctor_user_id(self) -> int:
        row = self.connection.execute(
            "SELECT user_id FROM doctors WHERE doctor_id = ?",
            (self.doctor_id,),
        ).fetchone()
        assert row is not None
        return int(row["user_id"])

    def create_patient(self, patient_number: str) -> int:
        patient = self.patient_repository.create(
            Patient(
                patient_number=patient_number,
                full_name="Synthetic Emergency Patient",
                date_of_birth="1980-01-02",
            )
        )
        return patient.patient_id

    def create_case(
        self,
        case_number: str,
        *,
        patient_id: int | None = None,
        assigned_doctor_id: int | None = None,
        intake_user_id: int | None = None,
        triage_category: str | None = None,
        status: str = "Open",
        arrival_at: str = "2030-01-02T10:00:00Z",
        closed_at: str | None = None,
        intake_notes: str = "",
    ) -> EmergencyCase:
        return self.case_repository.create(
            EmergencyCase(
                case_number=case_number,
                patient_id=patient_id,
                assigned_doctor_id=assigned_doctor_id,
                intake_user_id=(
                    self.receptionist_id
                    if intake_user_id is None
                    else intake_user_id
                ),
                triage_category=triage_category,
                status=status,
                arrival_at=arrival_at,
                closed_at=closed_at,
                intake_notes=intake_notes,
            )
        )

    def create_audit(
        self,
        case_id: int,
        user_id: int,
        action: str,
        occurred_at: str = "2030-01-02T11:00:00Z",
    ) -> int:
        audit = self.audit_log_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action=action,
                entity_type="emergency_case",
                user_id=user_id,
                entity_id=str(case_id),
                occurred_at=occurred_at,
            )
        )
        return int(audit.audit_log_id)

    def _move_case_to_closed(self, case_id: int, doctor_user_id: int, hour: int) -> None:
        start_at = f"2030-01-02T{hour:02d}:00:00Z"
        self.case_repository.append_status_history(
            case_id,
            "In Treatment",
            previous_status="Open",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                case_id, doctor_user_id, "emergency_status_changed", start_at
            ),
            event_at=start_at,
        )
        closed_at = f"2030-01-02T{hour + 2:02d}:00:00Z"
        closure_audit_id = self.create_audit(
            case_id, doctor_user_id, "emergency_case_closed", closed_at
        )
        self.case_repository.append_closure_version(
            case_id,
            closed_at,
            closed_by_user_id=doctor_user_id,
            closure_summary="Synthetic closure",
            actor_user_id=doctor_user_id,
            audit_log_id=closure_audit_id,
            event_at=closed_at,
        )
        self.case_repository.append_status_history(
            case_id,
            "Closed",
            previous_status="In Treatment",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=closure_audit_id,
            event_at=closed_at,
        )

    def test_create_reads_saved_case_with_nullable_values_and_timestamps(self) -> None:
        created = self.create_case("ER-SYNTH-001")

        self.assertIsInstance(created.emergency_case_id, int)
        self.assertEqual(created.case_number, "ER-SYNTH-001")
        self.assertIsNone(created.patient_id)
        self.assertIsNone(created.assigned_doctor_id)
        self.assertEqual(created.intake_user_id, self.receptionist_id)
        self.assertIsNone(created.triage_category)
        self.assertEqual(created.status, "Open")
        self.assertEqual(created.arrival_at, "2030-01-02T10:00:00Z")
        self.assertIsNone(created.closed_at)
        self.assertEqual(created.intake_notes, "")
        self.assertIsNotNone(created.created_at)
        self.assertIsNotNone(created.updated_at)
        self.assertRegex(created.created_at, r"^\d{4}-\d{2}-\d{2}T.*Z$")
        self.assertRegex(created.updated_at, r"^\d{4}-\d{2}-\d{2}T.*Z$")
        self.assertEqual(
            self.case_repository.find_by_id(created.emergency_case_id),
            created,
        )

    def test_outcome_versions_append_and_link_previous_version(self) -> None:
        created = self.create_case(
            "ER-SYNTH-OUTCOME",
            assigned_doctor_id=self.doctor_id,
        )
        first_audit = self.create_audit(
            created.emergency_case_id, self.doctor_user_id(), "emergency_outcome_added"
        )
        first = self.case_repository.append_outcome_version(
            created.emergency_case_id,
            "Admitted",
            outcome_explanation=None,
            change_reason="Initial outcome",
            actor_user_id=self.doctor_user_id(),
            audit_log_id=first_audit,
            event_at="2030-01-02T11:00:00Z",
        )
        self.assertIsNotNone(first)
        assert first is not None
        second_audit = self.create_audit(
            created.emergency_case_id, self.doctor_user_id(), "emergency_outcome_updated"
        )
        second = self.case_repository.append_outcome_version(
            created.emergency_case_id,
            "Other",
            outcome_explanation="Transferred to an external facility",
            change_reason="Updated outcome",
            actor_user_id=self.doctor_user_id(),
            audit_log_id=second_audit,
            event_at="2030-01-02T12:00:00Z",
        )
        self.assertIsNotNone(second)
        assert second is not None
        self.assertEqual((first.version_no, second.version_no), (1, 2))
        self.assertEqual(second.supersedes_version_id, first.outcome_version_id)
        self.assertEqual(
            self.case_repository.get_latest_outcome_version(
                created.emergency_case_id
            ),
            second,
        )
        self.assertEqual(
            len(self.case_repository.list_outcome_versions(created.emergency_case_id)),
            2,
        )

    def test_outcome_other_requires_explanation_before_persistence(self) -> None:
        created = self.create_case(
            "ER-SYNTH-OUTCOME-VALIDATION",
            assigned_doctor_id=self.doctor_id,
        )
        with self.assertRaises(ValueError):
            self.case_repository.append_outcome_version(
                created.emergency_case_id,
                "Other",
                outcome_explanation="",
                change_reason=None,
                actor_user_id=self.doctor_user_id(),
                audit_log_id=self.create_audit(
                    created.emergency_case_id,
                    self.doctor_user_id(),
                    "emergency_outcome_added",
                ),
                event_at="2030-01-02T11:00:00Z",
            )

    def test_all_outcome_codes_are_persisted_by_the_repository(self) -> None:
        created = self.create_case(
            "ER-SYNTH-ALL-OUTCOMES",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        outcome_codes = (
            "Discharged",
            "Admitted",
            "Transferred",
            "Referred",
            "Deceased",
            "Other",
        )
        for index, outcome_code in enumerate(outcome_codes, start=1):
            version = self.case_repository.append_outcome_version(
                created.emergency_case_id,
                outcome_code,
                outcome_explanation=(
                    "Synthetic explanation" if outcome_code == "Other" else None
                ),
                change_reason="Synthetic outcome update",
                actor_user_id=doctor_user_id,
                audit_log_id=self.create_audit(
                    created.emergency_case_id,
                    doctor_user_id,
                    "emergency_outcome_updated",
                    f"2030-01-02T{10 + index:02d}:00:00Z",
                ),
                event_at=f"2030-01-02T{10 + index:02d}:00:00Z",
            )
            self.assertIsNotNone(version)
            assert version is not None
            self.assertEqual(version.version_no, index)
            self.assertEqual(version.outcome_code, outcome_code)
        self.assertEqual(
            [version.outcome_code for version in
             self.case_repository.list_outcome_versions(
                 created.emergency_case_id
             )],
            list(outcome_codes),
        )

    def test_invalid_outcome_actor_or_audit_is_rejected_by_sqlite_trigger(self) -> None:
        created = self.create_case(
            "ER-SYNTH-OUTCOME-ACTOR",
            assigned_doctor_id=self.doctor_id,
        )
        audit_log_id = self.create_audit(
            created.emergency_case_id,
            self.receptionist_id,
            "emergency_outcome_added",
        )
        with self.assertRaises(PersistenceConstraintError):
            self.case_repository.append_outcome_version(
                created.emergency_case_id,
                "Admitted",
                outcome_explanation=None,
                change_reason="Invalid actor",
                actor_user_id=self.receptionist_id,
                audit_log_id=audit_log_id,
                event_at="2030-01-02T11:00:00Z",
            )
        with self.assertRaises(PersistenceConstraintError):
            self.case_repository.append_outcome_version(
                created.emergency_case_id,
                "Admitted",
                outcome_explanation=None,
                change_reason="Invalid audit",
                actor_user_id=self.doctor_user_id(),
                audit_log_id=999999,
                event_at="2030-01-02T11:00:00Z",
            )

    def test_status_history_append_updates_case_and_preserves_sequence(self) -> None:
        created = self.create_case(
            "ER-SYNTH-STATUS-REPOSITORY",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        first = self.case_repository.append_status_history(
            created.emergency_case_id,
            "In Treatment",
            previous_status="Open",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id, doctor_user_id, "emergency_status_changed"
            ),
            event_at="2030-01-02T11:00:00Z",
        )
        self.assertIsNotNone(first)
        self.assertEqual(
            self.case_repository.find_by_id(created.emergency_case_id).status,
            "In Treatment",
        )
        second = self.case_repository.append_status_history(
            created.emergency_case_id,
            "Open",
            previous_status="In Treatment",
            transition_type="status_changed",
            change_reason="Returned for observation",
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id, doctor_user_id, "emergency_status_changed"
            ),
            event_at="2030-01-02T12:00:00Z",
        )
        self.assertIsNotNone(second)
        self.assertEqual(
            [event.sequence_no for event in self.case_repository.list_status_history(
                created.emergency_case_id
            )],
            [1, 2, 3],
        )

    def test_closure_version_appends_and_updates_case(self) -> None:
        created = self.create_case(
            "ER-SYNTH-CLOSURE-REPOSITORY",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        self.case_repository.append_status_history(
            created.emergency_case_id,
            "In Treatment",
            previous_status="Open",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id, doctor_user_id, "emergency_status_changed"
            ),
            event_at="2030-01-02T11:00:00Z",
        )
        closure = self.case_repository.append_closure_version(
            created.emergency_case_id,
            "2030-01-02T13:00:00Z",
            closed_by_user_id=doctor_user_id,
            closure_summary="Synthetic closure",
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id, doctor_user_id, "emergency_case_closed"
            ),
            event_at="2030-01-02T13:00:00Z",
        )
        self.assertIsNotNone(closure)
        assert closure is not None
        self.assertEqual((closure.closure_cycle, closure.version_no), (1, 1))
        self.assertEqual(closure.closure_type, "closed")
        self.assertEqual(
            self.case_repository.find_by_id(created.emergency_case_id).closed_at,
            "2030-01-02T13:00:00Z",
        )

    def test_status_history_closes_case_after_required_closure_event(self) -> None:
        created = self.create_case(
            "ER-SYNTH-CLOSE-STATUS",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        in_treatment = self.case_repository.append_status_history(
            created.emergency_case_id,
            "In Treatment",
            previous_status="Open",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id,
                doctor_user_id,
                "emergency_status_changed",
            ),
            event_at="2030-01-02T11:00:00Z",
        )
        self.assertIsNotNone(in_treatment)
        closed_at = "2030-01-02T13:00:00Z"
        closure_audit_id = self.create_audit(
            created.emergency_case_id,
            doctor_user_id,
            "emergency_case_closed",
            closed_at,
        )
        closure = self.case_repository.append_closure_version(
            created.emergency_case_id,
            closed_at,
            closed_by_user_id=doctor_user_id,
            closure_summary="Synthetic closure",
            actor_user_id=doctor_user_id,
            audit_log_id=closure_audit_id,
            event_at=closed_at,
        )
        self.assertIsNotNone(closure)
        closed = self.case_repository.append_status_history(
            created.emergency_case_id,
            "Closed",
            previous_status="In Treatment",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=closure_audit_id,
            event_at=closed_at,
        )
        self.assertIsNotNone(closed)
        assert closed is not None
        saved = self.case_repository.find_by_id(created.emergency_case_id)
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertEqual(saved.status, "Closed")
        self.assertEqual(saved.closed_at, closed_at)
        history = self.case_repository.list_status_history(
            created.emergency_case_id
        )
        self.assertEqual([event.sequence_no for event in history], [1, 2, 3])
        self.assertEqual(history[-1].new_status, "Closed")
        self.assertEqual(history[-1].audit_log_id, closure_audit_id)

    def test_closure_cycle_increments_after_reopening(self) -> None:
        created = self.create_case(
            "ER-SYNTH-CLOSURE-CYCLES",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        self._move_case_to_closed(created.emergency_case_id, doctor_user_id, 11)
        reopen_at = "2030-01-02T14:00:00Z"
        reopened = self.case_repository.append_status_history(
            created.emergency_case_id,
            "Open",
            previous_status="Closed",
            transition_type="reopened",
            change_reason="Admin approved reopening",
            actor_user_id=self.admin_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id,
                self.admin_id,
                "emergency_case_reopened",
                reopen_at,
            ),
            event_at=reopen_at,
        )
        self.assertIsNotNone(reopened)
        self.case_repository.append_status_history(
            created.emergency_case_id,
            "In Treatment",
            previous_status="Open",
            transition_type="status_changed",
            change_reason=None,
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id,
                doctor_user_id,
                "emergency_status_changed",
                "2030-01-02T15:00:00Z",
            ),
            event_at="2030-01-02T15:00:00Z",
        )
        second = self.case_repository.append_closure_version(
            created.emergency_case_id,
            "2030-01-02T16:00:00Z",
            closed_by_user_id=doctor_user_id,
            closure_summary="Second synthetic closure",
            actor_user_id=doctor_user_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id,
                doctor_user_id,
                "emergency_case_closed",
                "2030-01-02T16:00:00Z",
            ),
            event_at="2030-01-02T16:00:00Z",
        )
        self.assertIsNotNone(second)
        assert second is not None
        self.assertEqual((second.closure_cycle, second.version_no), (2, 1))

    def test_status_history_rejects_invalid_transition(self) -> None:
        created = self.create_case(
            "ER-SYNTH-INVALID-TRANSITION",
            assigned_doctor_id=self.doctor_id,
        )
        with self.assertRaises(ValueError):
            self.case_repository.append_status_history(
                created.emergency_case_id,
                "Closed",
                previous_status="Open",
                transition_type="status_changed",
                change_reason=None,
                actor_user_id=self.doctor_user_id(),
                audit_log_id=999999,
                event_at="2030-01-02T11:00:00Z",
            )

    def test_status_history_rejects_invalid_transition_type_combinations(self) -> None:
        created = self.create_case(
            "ER-SYNTH-INVALID-COMBINATIONS",
            assigned_doctor_id=self.doctor_id,
        )
        for transition_type, previous_status, new_status in (
            ("reopened", "In Treatment", "Closed"),
            ("status_changed", "Closed", "Open"),
        ):
            with self.subTest(
                transition_type=transition_type,
                previous_status=previous_status,
                new_status=new_status,
            ), self.assertRaises(ValueError):
                self.case_repository.append_status_history(
                    created.emergency_case_id,
                    new_status,
                    previous_status=previous_status,
                    transition_type=transition_type,
                    change_reason="Invalid combination",
                    actor_user_id=self.admin_id,
                    audit_log_id=999999,
                    event_at="2030-01-02T11:00:00Z",
                )

    def test_reopened_closed_to_open_is_accepted_for_valid_admin_audit(self) -> None:
        created = self.create_case(
            "ER-SYNTH-VALID-REOPEN",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        self._move_case_to_closed(created.emergency_case_id, doctor_user_id, 10)
        event_at = "2030-01-02T14:00:00Z"
        reopened = self.case_repository.append_status_history(
            created.emergency_case_id,
            "Open",
            previous_status="Closed",
            transition_type="reopened",
            change_reason="Admin approved reopening",
            actor_user_id=self.admin_id,
            audit_log_id=self.create_audit(
                created.emergency_case_id,
                self.admin_id,
                "emergency_case_reopened",
                event_at,
            ),
            event_at=event_at,
        )
        self.assertIsNotNone(reopened)
        assert reopened is not None
        self.assertEqual(reopened.new_status, "Open")
        self.assertEqual(reopened.transition_type, "reopened")
        self.assertEqual(
            self.case_repository.find_by_id(created.emergency_case_id).status,
            "Open",
        )

    def test_historical_versions_are_append_only(self) -> None:
        created = self.create_case(
            "ER-SYNTH-APPEND-ONLY",
            assigned_doctor_id=self.doctor_id,
        )
        doctor_user_id = self.doctor_user_id()
        audit_log_id = self.create_audit(
            created.emergency_case_id,
            doctor_user_id,
            "emergency_outcome_added",
        )
        outcome = self.case_repository.append_outcome_version(
            created.emergency_case_id,
            "Admitted",
            outcome_explanation=None,
            change_reason="Initial outcome",
            actor_user_id=doctor_user_id,
            audit_log_id=audit_log_id,
            event_at="2030-01-02T11:00:00Z",
        )
        assert outcome is not None
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                """
                UPDATE emergency_outcome_versions
                SET outcome_code = 'Deceased'
                WHERE outcome_version_id = ?
                """,
                (outcome.outcome_version_id,),
            )
        with self.assertRaises(sqlite3.IntegrityError):
            self.connection.execute(
                """
                DELETE FROM emergency_outcome_versions
                WHERE outcome_version_id = ?
                """,
                (outcome.outcome_version_id,),
            )

    def test_create_can_link_existing_patient_and_currently_assigned_doctor(self) -> None:
        patient_id = self.create_patient("SYNTH-EMERGENCY-001")

        created = self.create_case(
            "ER-SYNTH-002",
            patient_id=patient_id,
            assigned_doctor_id=self.doctor_id,
            triage_category="Synthetic category",
            intake_notes="Synthetic intake notes",
        )

        self.assertEqual(created.patient_id, patient_id)
        self.assertEqual(created.assigned_doctor_id, self.doctor_id)
        self.assertEqual(created.triage_category, "Synthetic category")
        self.assertEqual(created.intake_notes, "Synthetic intake notes")

    def test_find_by_id_and_case_number_return_none_when_missing(self) -> None:
        created = self.create_case("ER-SYNTH-FIND")

        self.assertEqual(
            self.case_repository.find_by_id(created.emergency_case_id),
            created,
        )
        self.assertEqual(
            self.case_repository.find_by_case_number("ER-SYNTH-FIND"),
            created,
        )
        self.assertIsNone(self.case_repository.find_by_id(9999))
        self.assertIsNone(self.case_repository.find_by_case_number("ER-MISSING"))

    def test_find_for_doctor_returns_only_currently_assigned_cases(self) -> None:
        assigned = self.create_case(
            "ER-SYNTH-ASSIGNED",
            assigned_doctor_id=self.doctor_id,
        )
        unassigned = self.create_case("ER-SYNTH-UNASSIGNED")

        self.assertEqual(
            self.case_repository.find_for_doctor(
                assigned.emergency_case_id,
                self.doctor_id,
            ),
            assigned,
        )
        self.assertIsNone(
            self.case_repository.find_for_doctor(
                unassigned.emergency_case_id,
                self.doctor_id,
            )
        )
        self.assertIsNone(
            self.case_repository.find_for_doctor(
                assigned.emergency_case_id,
                9999,
            )
        )
        self.assertIsNone(self.case_repository.find_for_doctor(9999, self.doctor_id))

    def test_list_triage_history_reads_nullable_migration_baseline(self) -> None:
        created = self.create_case("ER-SYNTH-TRIAGE-BASELINE")
        self.connection.execute(
            """
            INSERT INTO emergency_triage_history (
                emergency_case_id, sequence_no, new_triage_category,
                record_origin
            )
            VALUES (?, 1, NULL, 'migration_baseline')
            """,
            (created.emergency_case_id,),
        )

        history = self.case_repository.list_triage_history(
            created.emergency_case_id
        )

        self.assertEqual(len(history), 1)
        baseline = history[0]
        self.assertEqual(baseline.sequence_no, 1)
        self.assertEqual(baseline.record_origin, "migration_baseline")
        self.assertIsNone(baseline.previous_triage_category)
        self.assertIsNone(baseline.new_triage_category)
        self.assertIsNone(baseline.change_reason)
        self.assertIsNone(baseline.event_at)
        self.assertIsNone(baseline.actor_user_id)
        self.assertIsNone(baseline.audit_log_id)
        self.assertRegex(
            baseline.recorded_at,
            r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d+Z$",
        )

    def test_link_patient_updates_case_and_missing_case_returns_none(self) -> None:
        created = self.create_case("ER-SYNTH-LINK")
        patient_id = self.create_patient("SYNTH-ER-LINK")
        event_at = "2030-01-02T11:00:00Z"
        with TransactionManager(self.connection).transaction():
            audit_log = self.audit_log_repository.create(
                AuditLog(
                    actor_type=AuditActorType.USER,
                    action="patient_linked",
                    entity_type="emergency_case",
                    user_id=self.receptionist_id,
                    entity_id=str(created.emergency_case_id),
                    occurred_at=event_at,
                )
            )
            linked = self.case_repository.link_patient(
                created.emergency_case_id,
                patient_id,
                actor_user_id=self.receptionist_id,
                audit_log_id=int(audit_log.audit_log_id),
                change_reason="Synthetic patient identification",
                event_at=event_at,
            )

        self.assertIsNotNone(linked)
        self.assertEqual(linked.patient_id, patient_id)
        self.assertEqual(linked.case_number, created.case_number)
        self.assertEqual(linked.intake_user_id, created.intake_user_id)
        history = self.connection.execute(
            """
            SELECT event_type, previous_patient_id_snapshot,
                   patient_id_snapshot, change_reason, actor_user_id,
                   audit_log_id, event_at
            FROM emergency_intake_history
            WHERE emergency_case_id = ?
            """,
            (created.emergency_case_id,),
        ).fetchone()
        self.assertEqual(history["event_type"], "patient_linked")
        self.assertIsNone(history["previous_patient_id_snapshot"])
        self.assertEqual(history["patient_id_snapshot"], patient_id)
        self.assertEqual(history["change_reason"], "Synthetic patient identification")
        self.assertEqual(history["actor_user_id"], self.receptionist_id)
        self.assertEqual(history["audit_log_id"], audit_log.audit_log_id)
        self.assertEqual(history["event_at"], event_at)
        self.assertIsNone(
            self.case_repository.link_patient(
                9999,
                patient_id,
                actor_user_id=self.receptionist_id,
                audit_log_id=int(audit_log.audit_log_id),
                change_reason="Synthetic missing case",
                event_at=event_at,
            )
        )

    def test_link_patient_foreign_key_failure_preserves_original_cause(self) -> None:
        created = self.create_case("ER-SYNTH-BAD-LINK")
        event_at = "2030-01-02T11:00:00Z"
        with self.assertRaises(PersistenceConstraintError) as raised:
            with TransactionManager(self.connection).transaction():
                audit_log = self.audit_log_repository.create(
                    AuditLog(
                        actor_type=AuditActorType.USER,
                        action="patient_linked",
                        entity_type="emergency_case",
                        user_id=self.receptionist_id,
                        entity_id=str(created.emergency_case_id),
                        occurred_at=event_at,
                    )
                )
                self.case_repository.link_patient(
                    created.emergency_case_id,
                    9999,
                    actor_user_id=self.receptionist_id,
                    audit_log_id=int(audit_log.audit_log_id),
                    change_reason="Synthetic invalid patient",
                    event_at=event_at,
                )

        self.assertIsInstance(raised.exception.__cause__, sqlite3.IntegrityError)
        self.assertIs(raised.exception.original_cause, raised.exception.__cause__)

    def test_search_filters_by_case_patient_doctor_date_status_and_triage(self) -> None:
        patient_id = self.create_patient("SYNTH-ER-SEARCH")
        matching = self.create_case(
            "ER-SYNTH-SEARCH-1",
            patient_id=patient_id,
            assigned_doctor_id=self.doctor_id,
            triage_category="Synthetic triage",
            arrival_at="2030-01-02T10:00:00Z",
        )
        doctor_user_id = self.connection.execute(
            "SELECT user_id FROM doctors WHERE doctor_id = ?",
            (self.doctor_id,),
        ).fetchone()[0]
        audit_log = self.audit_log_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action="emergency_status_changed",
                entity_type="emergency_status",
                user_id=doctor_user_id,
                entity_id=str(matching.emergency_case_id),
                occurred_at="2030-01-02T10:01:00Z",
            )
        )
        self.connection.execute(
            """
            INSERT INTO emergency_status_history (
                emergency_case_id, sequence_no, previous_status, new_status,
                transition_type, record_origin, event_at, actor_user_id,
                audit_log_id
            )
            VALUES (?, 2, 'Open', 'In Treatment', 'status_changed',
                    'application_event', ?, ?, ?)
            """,
            (
                matching.emergency_case_id,
                "2030-01-02T10:01:00Z",
                doctor_user_id,
                audit_log.audit_log_id,
            ),
        )
        self.create_case(
            "ER-SYNTH-SEARCH-2",
            patient_id=patient_id,
            assigned_doctor_id=self.doctor_id,
            triage_category="Other triage",
            status="Open",
            arrival_at="2030-01-03T10:00:00Z",
        )

        self.assertEqual(
            self.case_repository.search(
                case_number="ER-SYNTH-SEARCH-1"
            ).total_count,
            1,
        )
        self.assertEqual(
            self.case_repository.search(patient_id=patient_id).total_count,
            2,
        )
        self.assertEqual(
            self.case_repository.search(
                assigned_doctor_id=self.doctor_id
            ).total_count,
            2,
        )
        self.assertEqual(
            self.case_repository.search(arrival_date="2030-01-02").total_count,
            1,
        )
        self.assertEqual(
            self.case_repository.search(status="Open").total_count,
            1,
        )
        self.assertEqual(
            self.case_repository.search(
                triage_category="Synthetic triage"
            ).total_count,
            1,
        )
        combined = self.case_repository.search(
            case_number="ER-SYNTH-SEARCH-1",
            patient_id=patient_id,
            assigned_doctor_id=self.doctor_id,
            arrival_date="2030-01-02",
            status="In Treatment",
            triage_category="Synthetic triage",
        )
        self.assertEqual(combined.total_count, 1)
        self.assertEqual(
            combined.items.get(0),
            self.case_repository.find_by_id(matching.emergency_case_id),
        )

    def test_search_paginates_with_total_count_and_stable_ordering(self) -> None:
        cases = (
            self.create_case(
                "ER-SYNTH-PAGE-1",
                arrival_at="2030-01-02T10:00:00Z",
            ),
            self.create_case(
                "ER-SYNTH-PAGE-2",
                arrival_at="2030-01-03T10:00:00Z",
            ),
            self.create_case(
                "ER-SYNTH-PAGE-3",
                arrival_at="2030-01-03T10:00:00Z",
            ),
        )

        first_page = self.case_repository.search(limit=2)
        second_page = self.case_repository.search(limit=2, offset=2)
        empty_page = self.case_repository.search(limit=2, offset=10)
        maximum_page = self.case_repository.search(limit=200)

        self.assertEqual(first_page.total_count, 3)
        self.assertEqual(first_page.limit, 2)
        self.assertEqual(first_page.offset, 0)
        self.assertEqual(
            [case.emergency_case_id for case in first_page.items],
            [cases[1].emergency_case_id, cases[2].emergency_case_id],
        )
        self.assertEqual(
            [case.emergency_case_id for case in second_page.items],
            [cases[0].emergency_case_id],
        )
        self.assertEqual(second_page.total_count, 3)
        self.assertEqual(empty_page.total_count, 3)
        self.assertEqual(len(empty_page.items), 0)
        self.assertEqual(maximum_page.limit, 200)

        for kwargs in (
            {"limit": 0},
            {"limit": 201},
            {"offset": -1},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.case_repository.search(**kwargs)

    def test_unique_and_check_errors_are_translated_with_original_cause(self) -> None:
        self.create_case("ER-SYNTH-DUPLICATE")
        with self.assertRaises(PersistenceConflictError) as duplicate:
            self.create_case("ER-SYNTH-DUPLICATE")
        self.assertIsInstance(duplicate.exception.__cause__, sqlite3.IntegrityError)
        self.assertIs(duplicate.exception.original_cause, duplicate.exception.__cause__)

        with self.assertRaises(PersistenceConstraintError) as blank_number:
            self.create_case("   ")
        self.assertIsInstance(blank_number.exception.__cause__, sqlite3.IntegrityError)

        with self.assertRaises(PersistenceConstraintError) as invalid_arrival:
            self.create_case(
                "ER-SYNTH-BAD-TIME",
                arrival_at="not-a-timestamp",
            )
        self.assertIsInstance(invalid_arrival.exception.__cause__, sqlite3.IntegrityError)
        self.assertIs(
            invalid_arrival.exception.original_cause,
            invalid_arrival.exception.__cause__,
        )

    def test_create_rejects_missing_foreign_keys(self) -> None:
        for values in (
            {"intake_user_id": 9999},
            {"patient_id": 9999},
            {"assigned_doctor_id": 9999},
        ):
            with self.subTest(values=values), self.assertRaises(
                PersistenceConstraintError
            ) as raised:
                self.create_case(
                    f"ER-SYNTH-FK-{len(values)}-{next(iter(values))}",
                    **values,
                )
            self.assertIsInstance(raised.exception.__cause__, sqlite3.IntegrityError)
            self.assertIs(raised.exception.original_cause, raised.exception.__cause__)

    def test_repository_uses_shared_connection_and_external_rollback(self) -> None:
        statements: list[str] = []
        self.connection.set_trace_callback(statements.append)
        self.connection.execute("BEGIN")

        created = self.create_case("ER-SYNTH-ROLLBACK")

        self.assertIs(self.case_repository.connection, self.connection)
        self.assertTrue(self.connection.in_transaction)
        self.assertFalse(
            any(
                statement.strip().upper() in {"COMMIT", "ROLLBACK"}
                for statement in statements[1:]
            )
        )
        self.connection.set_trace_callback(None)
        self.connection.rollback()
        self.assertIsNone(
            self.case_repository.find_by_id(created.emergency_case_id)
        )

    def test_repository_does_not_expose_delete_or_clinical_mutation_operations(self) -> None:
        for forbidden_operation in (
            "delete",
            "update_status",
            "update_triage",
            "update_outcome",
            "close_case",
            "assign_doctor",
        ):
            self.assertFalse(hasattr(self.case_repository, forbidden_operation))


if __name__ == "__main__":
    unittest.main()
