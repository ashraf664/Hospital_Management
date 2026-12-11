"""SQLite repository for emergency case intake and lookup."""

from dataclasses import dataclass
import sqlite3

from models import EmergencyCase
from repositories.base_repository import BaseRepository, SQLiteParameter
from repositories.exceptions import PersistenceIntegrityError
from repositories.page import DEFAULT_PAGE_LIMIT, Page


_EMERGENCY_CASE_COLUMNS = (
    "emergency_case_id, case_number, patient_id, assigned_doctor_id, "
    "intake_user_id, triage_category, status, arrival_at, closed_at, "
    "intake_notes, created_at, updated_at"
)


@dataclass(frozen=True, slots=True)
class EmergencyTriageHistory:
    """Persisted emergency triage history row."""

    triage_history_id: int
    emergency_case_id: int
    sequence_no: int
    previous_triage_category: str | None
    new_triage_category: str | None
    change_reason: str | None
    event_at: str | None
    recorded_at: str
    actor_user_id: int | None
    audit_log_id: int | None
    record_origin: str


@dataclass(frozen=True, slots=True)
class EmergencyOutcomeVersion:
    """Persisted emergency outcome version."""

    outcome_version_id: int
    emergency_case_id: int
    version_no: int
    outcome_code: str
    outcome_explanation: str | None
    supersedes_version_id: int | None
    change_reason: str | None
    record_origin: str
    event_at: str | None
    recorded_at: str
    actor_user_id: int | None
    audit_log_id: int | None


@dataclass(frozen=True, slots=True)
class EmergencyClosureVersion:
    """Persisted emergency closure version."""

    closure_version_id: int
    emergency_case_id: int
    closure_cycle: int
    version_no: int
    closure_type: str
    closed_at_snapshot: str
    closed_by_user_id: int | None
    closure_summary: str | None
    supersedes_version_id: int | None
    correction_reason: str | None
    record_origin: str
    event_at: str | None
    recorded_at: str
    actor_user_id: int | None
    audit_log_id: int | None


@dataclass(frozen=True, slots=True)
class EmergencyStatusHistory:
    """Persisted emergency status history event."""

    status_history_id: int
    emergency_case_id: int
    sequence_no: int
    previous_status: str | None
    new_status: str
    transition_type: str
    change_reason: str | None
    record_origin: str
    event_at: str | None
    recorded_at: str
    actor_user_id: int | None
    audit_log_id: int | None


class EmergencyCaseRepository(BaseRepository):
    """Persist emergency cases without managing authorization or transactions."""

    def create(self, case: EmergencyCase) -> EmergencyCase:
        """Insert an emergency case and return its saved database values."""
        cursor = self._execute(
            """
            INSERT INTO emergency_cases (
                case_number, patient_id, assigned_doctor_id, intake_user_id,
                triage_category, status, arrival_at, closed_at, intake_notes
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                case.case_number,
                case.patient_id,
                case.assigned_doctor_id,
                case.intake_user_id,
                case.triage_category,
                case.status,
                case.arrival_at,
                case.closed_at,
                case.intake_notes,
            ),
        )
        created = self.find_by_id(int(cursor.lastrowid))
        if created is None:
            raise PersistenceIntegrityError(
                "Inserted emergency case could not be read back from SQLite."
            )
        return created

    def find_by_id(self, emergency_case_id: int) -> EmergencyCase | None:
        """Find an emergency case by primary key."""
        row = self._fetchone(
            f"""
            SELECT {_EMERGENCY_CASE_COLUMNS}
            FROM emergency_cases
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        return self._case_from_row(row) if row is not None else None

    def find_by_case_number(self, case_number: str) -> EmergencyCase | None:
        """Find an emergency case by its exact unique case number."""
        row = self._fetchone(
            f"""
            SELECT {_EMERGENCY_CASE_COLUMNS}
            FROM emergency_cases
            WHERE case_number = ?
            """,
            (case_number,),
        )
        return self._case_from_row(row) if row is not None else None

    def find_for_doctor(
        self,
        emergency_case_id: int,
        doctor_id: int,
    ) -> EmergencyCase | None:
        """Find a case assigned to the specified current doctor."""
        row = self._fetchone(
            f"""
            SELECT {_EMERGENCY_CASE_COLUMNS}
            FROM emergency_cases
            WHERE emergency_case_id = ?
              AND assigned_doctor_id = ?
            """,
            (emergency_case_id, doctor_id),
        )
        return self._case_from_row(row) if row is not None else None

    def append_triage_history(
        self,
        emergency_case_id: int,
        triage_category: str,
        *,
        previous_triage_category: str | None,
        actor_user_id: int,
        audit_log_id: int,
        change_reason: str,
        event_at: str,
    ) -> EmergencyTriageHistory | None:
        """Append a triage event; database triggers update the current case."""
        if self.find_by_id(emergency_case_id) is None:
            return None

        sequence_row = self._fetchone(
            """
            SELECT COALESCE(MAX(sequence_no), 0) + 1 AS next_sequence
            FROM emergency_triage_history
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if sequence_row is None:
            raise PersistenceIntegrityError(
                "Emergency triage history sequence could not be determined."
            )

        cursor = self._execute(
            """
            INSERT INTO emergency_triage_history (
                emergency_case_id, sequence_no, previous_triage_category,
                new_triage_category, change_reason, record_origin, event_at,
                actor_user_id, audit_log_id
            )
            VALUES (?, ?, ?, ?, ?, 'application_event', ?, ?, ?)
            """,
            (
                emergency_case_id,
                int(sequence_row["next_sequence"]),
                previous_triage_category,
                triage_category,
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        row = self._fetchone(
            """
            SELECT triage_history_id, emergency_case_id, sequence_no,
                   previous_triage_category, new_triage_category,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_triage_history
            WHERE triage_history_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted emergency triage history could not be read back."
            )
        return self._triage_history_from_row(row)

    def list_triage_history(
        self,
        emergency_case_id: int,
    ) -> tuple[EmergencyTriageHistory, ...]:
        """Return triage history rows in chronological order."""
        rows = self._fetchall(
            """
            SELECT triage_history_id, emergency_case_id, sequence_no,
                   previous_triage_category, new_triage_category,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_triage_history
            WHERE emergency_case_id = ?
            ORDER BY sequence_no ASC
            """,
            (emergency_case_id,),
        )
        return tuple(self._triage_history_from_row(row) for row in rows)

    def append_outcome_version(
        self,
        emergency_case_id: int,
        outcome_code: str,
        *,
        outcome_explanation: str | None,
        change_reason: str | None,
        actor_user_id: int,
        audit_log_id: int,
        event_at: str,
    ) -> EmergencyOutcomeVersion | None:
        """Append an outcome version; the caller owns the transaction."""
        if outcome_code == "Other" and not outcome_explanation:
            raise ValueError("Other outcomes require an explanation.")
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None
        previous = self._fetchone(
            """
            SELECT outcome_version_id
            FROM emergency_outcome_versions
            WHERE emergency_case_id = ?
            ORDER BY version_no DESC
            LIMIT 1
            """,
            (emergency_case_id,),
        )
        next_version = self._fetchone(
            """
            SELECT COALESCE(MAX(version_no), 0) + 1 AS next_version
            FROM emergency_outcome_versions
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if next_version is None:
            raise PersistenceIntegrityError(
                "Emergency outcome version could not be determined."
            )
        cursor = self._execute(
            """
            INSERT INTO emergency_outcome_versions (
                emergency_case_id, version_no, outcome_code,
                outcome_explanation, supersedes_version_id, change_reason,
                record_origin, event_at, actor_user_id, audit_log_id
            )
            VALUES (?, ?, ?, ?, ?, ?, 'application_event', ?, ?, ?)
            """,
            (
                emergency_case_id,
                int(next_version["next_version"]),
                outcome_code,
                outcome_explanation,
                (
                    int(previous["outcome_version_id"])
                    if previous is not None
                    else None
                ),
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        row = self._fetchone(
            """
            SELECT outcome_version_id, emergency_case_id, version_no,
                   outcome_code, outcome_explanation, supersedes_version_id,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_outcome_versions
            WHERE outcome_version_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted emergency outcome could not be read back."
            )
        return self._outcome_from_row(row)

    def list_outcome_versions(
        self,
        emergency_case_id: int,
    ) -> tuple[EmergencyOutcomeVersion, ...]:
        """Return outcome versions in version order."""
        rows = self._fetchall(
            """
            SELECT outcome_version_id, emergency_case_id, version_no,
                   outcome_code, outcome_explanation, supersedes_version_id,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_outcome_versions
            WHERE emergency_case_id = ?
            ORDER BY version_no ASC
            """,
            (emergency_case_id,),
        )
        return tuple(self._outcome_from_row(row) for row in rows)

    def get_latest_outcome_version(
        self,
        emergency_case_id: int,
    ) -> EmergencyOutcomeVersion | None:
        """Return the latest outcome version, if one exists."""
        row = self._fetchone(
            """
            SELECT outcome_version_id, emergency_case_id, version_no,
                   outcome_code, outcome_explanation, supersedes_version_id,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_outcome_versions
            WHERE emergency_case_id = ?
            ORDER BY version_no DESC
            LIMIT 1
            """,
            (emergency_case_id,),
        )
        return self._outcome_from_row(row) if row is not None else None

    def append_closure_version(
        self,
        emergency_case_id: int,
        closed_at_snapshot: str,
        *,
        closed_by_user_id: int,
        closure_summary: str,
        actor_user_id: int,
        audit_log_id: int,
        event_at: str,
    ) -> EmergencyClosureVersion | None:
        """Append an ordinary closure version; corrections are unsupported."""
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None
        cycle = self._fetchone(
            """
            SELECT COALESCE(MAX(closure_cycle), 0) + 1 AS next_cycle
            FROM emergency_closure_versions
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if cycle is None:
            raise PersistenceIntegrityError(
                "Emergency closure cycle could not be determined."
            )
        cursor = self._execute(
            """
            INSERT INTO emergency_closure_versions (
                emergency_case_id, closure_cycle, version_no, closure_type,
                closed_at_snapshot, closed_by_user_id, closure_summary,
                record_origin, event_at, actor_user_id, audit_log_id
            )
            VALUES (?, ?, 1, 'closed', ?, ?, ?, 'application_event',
                    ?, ?, ?)
            """,
            (
                emergency_case_id,
                int(cycle["next_cycle"]),
                closed_at_snapshot,
                closed_by_user_id,
                closure_summary,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        row = self._fetchone(
            """
            SELECT closure_version_id, emergency_case_id, closure_cycle,
                   version_no, closure_type, closed_at_snapshot,
                   closed_by_user_id, closure_summary, supersedes_version_id,
                   correction_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_closure_versions
            WHERE closure_version_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted emergency closure could not be read back."
            )
        return self._closure_from_row(row)

    def list_closure_versions(
        self,
        emergency_case_id: int,
    ) -> tuple[EmergencyClosureVersion, ...]:
        """Return closure versions in cycle and version order."""
        rows = self._fetchall(
            """
            SELECT closure_version_id, emergency_case_id, closure_cycle,
                   version_no, closure_type, closed_at_snapshot,
                   closed_by_user_id, closure_summary, supersedes_version_id,
                   correction_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_closure_versions
            WHERE emergency_case_id = ?
            ORDER BY closure_cycle ASC, version_no ASC
            """,
            (emergency_case_id,),
        )
        return tuple(self._closure_from_row(row) for row in rows)

    def get_latest_closure_version(
        self,
        emergency_case_id: int,
    ) -> EmergencyClosureVersion | None:
        """Return the latest closure version, if one exists."""
        row = self._fetchone(
            """
            SELECT closure_version_id, emergency_case_id, closure_cycle,
                   version_no, closure_type, closed_at_snapshot,
                   closed_by_user_id, closure_summary, supersedes_version_id,
                   correction_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_closure_versions
            WHERE emergency_case_id = ?
            ORDER BY closure_cycle DESC, version_no DESC
            LIMIT 1
            """,
            (emergency_case_id,),
        )
        return self._closure_from_row(row) if row is not None else None

    def append_status_history(
        self,
        emergency_case_id: int,
        new_status: str,
        *,
        previous_status: str,
        transition_type: str,
        change_reason: str | None,
        actor_user_id: int,
        audit_log_id: int,
        event_at: str,
    ) -> EmergencyStatusHistory | None:
        """Append a status event; database triggers enforce authorization."""
        # Keep this set aligned with emergency_status_history_guard in Migration 0003.
        if (transition_type, previous_status, new_status) not in {
            ("status_changed", "Open", "In Treatment"),
            ("status_changed", "In Treatment", "Open"),
            ("status_changed", "In Treatment", "Closed"),
            ("reopened", "Closed", "Open"),
        }:
            raise ValueError("Unsupported emergency status transition.")
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None
        sequence = self._fetchone(
            """
            SELECT COALESCE(MAX(sequence_no), 0) + 1 AS next_sequence
            FROM emergency_status_history
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if sequence is None:
            raise PersistenceIntegrityError(
                "Emergency status sequence could not be determined."
            )
        cursor = self._execute(
            """
            INSERT INTO emergency_status_history (
                emergency_case_id, sequence_no, previous_status, new_status,
                transition_type, change_reason, record_origin, event_at,
                actor_user_id, audit_log_id
            )
            VALUES (?, ?, ?, ?, ?, ?, 'application_event', ?, ?, ?)
            """,
            (
                emergency_case_id,
                int(sequence["next_sequence"]),
                previous_status,
                new_status,
                transition_type,
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        row = self._fetchone(
            """
            SELECT status_history_id, emergency_case_id, sequence_no,
                   previous_status, new_status, transition_type,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_status_history
            WHERE status_history_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted emergency status history could not be read back."
            )
        return self._status_history_from_row(row)

    def list_status_history(
        self,
        emergency_case_id: int,
    ) -> tuple[EmergencyStatusHistory, ...]:
        """Return status events in sequence order."""
        rows = self._fetchall(
            """
            SELECT status_history_id, emergency_case_id, sequence_no,
                   previous_status, new_status, transition_type,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_status_history
            WHERE emergency_case_id = ?
            ORDER BY sequence_no ASC
            """,
            (emergency_case_id,),
        )
        return tuple(self._status_history_from_row(row) for row in rows)

    def get_latest_status_history(
        self,
        emergency_case_id: int,
    ) -> EmergencyStatusHistory | None:
        """Return the latest status event, if one exists."""
        row = self._fetchone(
            """
            SELECT status_history_id, emergency_case_id, sequence_no,
                   previous_status, new_status, transition_type,
                   change_reason, record_origin, event_at, recorded_at,
                   actor_user_id, audit_log_id
            FROM emergency_status_history
            WHERE emergency_case_id = ?
            ORDER BY sequence_no DESC
            LIMIT 1
            """,
            (emergency_case_id,),
        )
        return self._status_history_from_row(row) if row is not None else None

    def record_case_created(
        self,
        case: EmergencyCase,
        *,
        actor_user_id: int,
        audit_log_id: int,
        event_at: str,
    ) -> None:
        """Record the initial intake and status snapshots for a new case."""
        self._execute(
            """
            INSERT INTO emergency_status_history (
                emergency_case_id, sequence_no, previous_status, new_status,
                transition_type, record_origin, event_at, actor_user_id,
                audit_log_id
            )
            VALUES (?, 1, NULL, ?, 'case_created',
                    'application_event', ?, ?, ?)
            """,
            (
                case.emergency_case_id,
                case.status,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        self._execute(
            """
            INSERT INTO emergency_intake_history (
                emergency_case_id, version_no, case_number_snapshot,
                patient_id_snapshot, intake_user_id_snapshot,
                arrival_at_snapshot, intake_notes_snapshot, event_type,
                record_origin, event_at, actor_user_id, audit_log_id
            )
            VALUES (?, 1, ?, ?, ?, ?, ?, 'case_created',
                    'application_event', ?, ?, ?)
            """,
            (
                case.emergency_case_id,
                case.case_number,
                case.patient_id,
                case.intake_user_id,
                case.arrival_at,
                case.intake_notes,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )

    def record_doctor_assignment(
        self,
        emergency_case_id: int,
        doctor_id: int,
        *,
        actor_user_id: int,
        audit_log_id: int,
        change_reason: str,
        event_at: str,
    ) -> EmergencyCase | None:
        """Append an assignment event; its trigger changes the current doctor."""
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None

        sequence_row = self._fetchone(
            """
            SELECT COALESCE(MAX(sequence_no), 0) + 1 AS next_sequence
            FROM emergency_doctor_assignments
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if sequence_row is None:
            raise PersistenceIntegrityError(
                "Emergency doctor assignment sequence could not be determined."
            )

        self._execute(
            """
            INSERT INTO emergency_doctor_assignments (
                emergency_case_id, sequence_no, previous_doctor_id,
                new_doctor_id, change_reason, record_origin, event_at,
                actor_user_id, audit_log_id
            )
            VALUES (?, ?, ?, ?, ?, 'application_event', ?, ?, ?)
            """,
            (
                emergency_case_id,
                int(sequence_row["next_sequence"]),
                case.assigned_doctor_id,
                doctor_id,
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        return self.find_by_id(emergency_case_id)

    def update_intake_notes(
        self,
        emergency_case_id: int,
        intake_notes: str,
        *,
        actor_user_id: int,
        audit_log_id: int,
        change_reason: str,
        event_at: str,
    ) -> EmergencyCase | None:
        """Append an intake snapshot; the trigger applies the new notes."""
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None

        version_row = self._fetchone(
            """
            SELECT COALESCE(MAX(version_no), 0) + 1 AS next_version
            FROM emergency_intake_history
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if version_row is None:
            raise PersistenceIntegrityError(
                "Emergency intake history version could not be determined."
            )

        self._execute(
            """
            INSERT INTO emergency_intake_history (
                emergency_case_id, version_no, previous_case_number_snapshot,
                case_number_snapshot, previous_patient_id_snapshot,
                patient_id_snapshot, previous_intake_user_id_snapshot,
                intake_user_id_snapshot, previous_arrival_at_snapshot,
                arrival_at_snapshot, intake_notes_snapshot,
                previous_intake_notes_snapshot, event_type, change_reason,
                record_origin, event_at, actor_user_id, audit_log_id
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                'intake_updated', ?, 'application_event', ?, ?, ?
            )
            """,
            (
                emergency_case_id,
                int(version_row["next_version"]),
                case.case_number,
                case.case_number,
                case.patient_id,
                case.patient_id,
                case.intake_user_id,
                case.intake_user_id,
                case.arrival_at,
                case.arrival_at,
                intake_notes,
                case.intake_notes,
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        return self.find_by_id(emergency_case_id)

    def link_patient(
        self,
        emergency_case_id: int,
        patient_id: int,
        *,
        actor_user_id: int,
        audit_log_id: int,
        change_reason: str,
        event_at: str,
    ) -> EmergencyCase | None:
        """Record a patient link; the database trigger updates the case."""
        case = self.find_by_id(emergency_case_id)
        if case is None:
            return None

        version_row = self._fetchone(
            """
            SELECT COALESCE(MAX(version_no), 0) + 1 AS next_version
            FROM emergency_intake_history
            WHERE emergency_case_id = ?
            """,
            (emergency_case_id,),
        )
        if version_row is None:
            raise PersistenceIntegrityError(
                "Emergency intake history version could not be determined."
            )

        self._execute(
            """
            INSERT INTO emergency_intake_history (
                emergency_case_id, version_no, previous_case_number_snapshot,
                case_number_snapshot, previous_patient_id_snapshot,
                patient_id_snapshot, previous_intake_user_id_snapshot,
                intake_user_id_snapshot, previous_arrival_at_snapshot,
                arrival_at_snapshot, intake_notes_snapshot,
                previous_intake_notes_snapshot, event_type, change_reason,
                record_origin, event_at, actor_user_id, audit_log_id
            )
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                'patient_linked', ?, 'application_event', ?, ?, ?
            )
            """,
            (
                emergency_case_id,
                int(version_row["next_version"]),
                case.case_number,
                case.case_number,
                case.patient_id,
                patient_id,
                case.intake_user_id,
                case.intake_user_id,
                case.arrival_at,
                case.arrival_at,
                case.intake_notes,
                case.intake_notes,
                change_reason,
                event_at,
                actor_user_id,
                audit_log_id,
            ),
        )
        return self.find_by_id(emergency_case_id)

    def search(
        self,
        case_number: str | None = None,
        patient_id: int | None = None,
        assigned_doctor_id: int | None = None,
        arrival_date: str | None = None,
        status: str | None = None,
        triage_category: str | None = None,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[EmergencyCase]:
        """Search emergency cases using exact filters and bounded pagination."""
        Page[EmergencyCase](limit=limit, offset=offset)
        clauses: tuple[str, ...] = ()
        parameters: tuple[SQLiteParameter, ...] = ()
        if case_number is not None:
            clauses += ("case_number = ?",)
            parameters += (case_number,)
        if patient_id is not None:
            clauses += ("patient_id = ?",)
            parameters += (patient_id,)
        if assigned_doctor_id is not None:
            clauses += ("assigned_doctor_id = ?",)
            parameters += (assigned_doctor_id,)
        if arrival_date is not None:
            clauses += ("substr(arrival_at, 1, 10) = ?",)
            parameters += (arrival_date,)
        if status is not None:
            clauses += ("status = ?",)
            parameters += (status,)
        if triage_category is not None:
            clauses += ("triage_category = ?",)
            parameters += (triage_category,)
        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""

        count_row = self._fetchone(
            f"SELECT COUNT(*) AS total_count FROM emergency_cases{where_sql}",
            parameters,
        )
        total_count = int(count_row["total_count"]) if count_row is not None else 0
        rows = self._fetchall(
            f"""
            SELECT {_EMERGENCY_CASE_COLUMNS}
            FROM emergency_cases{where_sql}
            ORDER BY arrival_at DESC, emergency_case_id ASC
            LIMIT ? OFFSET ?
            """,
            (*parameters, limit, offset),
        )
        items = Page[EmergencyCase](limit=limit, offset=offset).items
        for row in rows:
            items.append(self._case_from_row(row))
        return Page(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _case_from_row(row: sqlite3.Row) -> EmergencyCase:
        return EmergencyCase(
            emergency_case_id=int(row["emergency_case_id"]),
            case_number=str(row["case_number"]),
            patient_id=(
                int(row["patient_id"]) if row["patient_id"] is not None else None
            ),
            assigned_doctor_id=(
                int(row["assigned_doctor_id"])
                if row["assigned_doctor_id"] is not None
                else None
            ),
            intake_user_id=int(row["intake_user_id"]),
            triage_category=(
                str(row["triage_category"])
                if row["triage_category"] is not None
                else None
            ),
            status=str(row["status"]),
            arrival_at=str(row["arrival_at"]),
            closed_at=(
                str(row["closed_at"]) if row["closed_at"] is not None else None
            ),
            intake_notes=str(row["intake_notes"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    @staticmethod
    def _triage_history_from_row(
        row: sqlite3.Row,
    ) -> EmergencyTriageHistory:
        return EmergencyTriageHistory(
            triage_history_id=int(row["triage_history_id"]),
            emergency_case_id=int(row["emergency_case_id"]),
            sequence_no=int(row["sequence_no"]),
            previous_triage_category=(
                str(row["previous_triage_category"])
                if row["previous_triage_category"] is not None
                else None
            ),
            new_triage_category=(
                str(row["new_triage_category"])
                if row["new_triage_category"] is not None
                else None
            ),
            change_reason=(
                str(row["change_reason"])
                if row["change_reason"] is not None
                else None
            ),
            event_at=(
                str(row["event_at"]) if row["event_at"] is not None else None
            ),
            recorded_at=str(row["recorded_at"]),
            actor_user_id=(
                int(row["actor_user_id"])
                if row["actor_user_id"] is not None
                else None
            ),
            audit_log_id=(
                int(row["audit_log_id"])
                if row["audit_log_id"] is not None
                else None
            ),
            record_origin=str(row["record_origin"]),
        )

    @staticmethod
    def _outcome_from_row(row: sqlite3.Row) -> EmergencyOutcomeVersion:
        return EmergencyOutcomeVersion(
            outcome_version_id=int(row["outcome_version_id"]),
            emergency_case_id=int(row["emergency_case_id"]),
            version_no=int(row["version_no"]),
            outcome_code=str(row["outcome_code"]),
            outcome_explanation=(
                str(row["outcome_explanation"])
                if row["outcome_explanation"] is not None
                else None
            ),
            supersedes_version_id=(
                int(row["supersedes_version_id"])
                if row["supersedes_version_id"] is not None
                else None
            ),
            change_reason=(
                str(row["change_reason"])
                if row["change_reason"] is not None
                else None
            ),
            record_origin=str(row["record_origin"]),
            event_at=str(row["event_at"]) if row["event_at"] is not None else None,
            recorded_at=str(row["recorded_at"]),
            actor_user_id=(
                int(row["actor_user_id"])
                if row["actor_user_id"] is not None
                else None
            ),
            audit_log_id=(
                int(row["audit_log_id"])
                if row["audit_log_id"] is not None
                else None
            ),
        )

    @staticmethod
    def _closure_from_row(row: sqlite3.Row) -> EmergencyClosureVersion:
        return EmergencyClosureVersion(
            closure_version_id=int(row["closure_version_id"]),
            emergency_case_id=int(row["emergency_case_id"]),
            closure_cycle=int(row["closure_cycle"]),
            version_no=int(row["version_no"]),
            closure_type=str(row["closure_type"]),
            closed_at_snapshot=str(row["closed_at_snapshot"]),
            closed_by_user_id=(
                int(row["closed_by_user_id"])
                if row["closed_by_user_id"] is not None
                else None
            ),
            closure_summary=(
                str(row["closure_summary"])
                if row["closure_summary"] is not None
                else None
            ),
            supersedes_version_id=(
                int(row["supersedes_version_id"])
                if row["supersedes_version_id"] is not None
                else None
            ),
            correction_reason=(
                str(row["correction_reason"])
                if row["correction_reason"] is not None
                else None
            ),
            record_origin=str(row["record_origin"]),
            event_at=str(row["event_at"]) if row["event_at"] is not None else None,
            recorded_at=str(row["recorded_at"]),
            actor_user_id=(
                int(row["actor_user_id"])
                if row["actor_user_id"] is not None
                else None
            ),
            audit_log_id=(
                int(row["audit_log_id"])
                if row["audit_log_id"] is not None
                else None
            ),
        )

    @staticmethod
    def _status_history_from_row(row: sqlite3.Row) -> EmergencyStatusHistory:
        return EmergencyStatusHistory(
            status_history_id=int(row["status_history_id"]),
            emergency_case_id=int(row["emergency_case_id"]),
            sequence_no=int(row["sequence_no"]),
            previous_status=(
                str(row["previous_status"])
                if row["previous_status"] is not None
                else None
            ),
            new_status=str(row["new_status"]),
            transition_type=str(row["transition_type"]),
            change_reason=(
                str(row["change_reason"])
                if row["change_reason"] is not None
                else None
            ),
            record_origin=str(row["record_origin"]),
            event_at=str(row["event_at"]) if row["event_at"] is not None else None,
            recorded_at=str(row["recorded_at"]),
            actor_user_id=(
                int(row["actor_user_id"])
                if row["actor_user_id"] is not None
                else None
            ),
            audit_log_id=(
                int(row["audit_log_id"])
                if row["audit_log_id"] is not None
                else None
            ),
        )
