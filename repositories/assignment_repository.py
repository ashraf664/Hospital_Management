"""SQLite repository for doctor-to-patient care assignments."""

import sqlite3

from models import DoctorPatientAssignment
from repositories.base_repository import BaseRepository, SQLiteParameter
from repositories.exceptions import PersistenceIntegrityError
from repositories.page import DEFAULT_PAGE_LIMIT, Page


_ASSIGNMENT_COLUMNS = (
    "assignment_id, doctor_id, patient_id, assigned_by_user_id, assigned_at, "
    "ended_by_user_id, ended_at, end_reason"
)


class AssignmentRepository(BaseRepository):
    """Persist care assignments without managing authorization or transactions."""

    def create(
        self,
        assignment: DoctorPatientAssignment,
    ) -> DoctorPatientAssignment:
        cursor = self._execute(
            """
            INSERT INTO doctor_patient_assignments (
                doctor_id, patient_id, assigned_by_user_id
            )
            VALUES (?, ?, ?)
            """,
            (
                assignment.doctor_id,
                assignment.patient_id,
                assignment.assigned_by_user_id,
            ),
        )
        created = self.find_by_id(int(cursor.lastrowid))
        if created is None:
            raise PersistenceIntegrityError(
                "Inserted care assignment could not be read back from SQLite."
            )
        return created

    def end(
        self,
        assignment_id: int,
        ended_by_user_id: int,
        end_reason: str | None,
    ) -> DoctorPatientAssignment | None:
        cursor = self._execute(
            """
            UPDATE doctor_patient_assignments
            SET ended_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                ended_by_user_id = ?,
                end_reason = ?
            WHERE assignment_id = ? AND ended_at IS NULL
            """,
            (ended_by_user_id, end_reason, assignment_id),
        )
        if cursor.rowcount == 0:
            return None
        return self.find_by_id(assignment_id)

    def find_by_id(self, assignment_id: int) -> DoctorPatientAssignment | None:
        row = self._fetchone(
            f"""
            SELECT {_ASSIGNMENT_COLUMNS}
            FROM doctor_patient_assignments
            WHERE assignment_id = ?
            """,
            (assignment_id,),
        )
        return self._assignment_from_row(row) if row is not None else None

    def find_active_pair(
        self,
        doctor_id: int,
        patient_id: int,
    ) -> DoctorPatientAssignment | None:
        row = self._fetchone(
            f"""
            SELECT {_ASSIGNMENT_COLUMNS}
            FROM doctor_patient_assignments
            WHERE doctor_id = ? AND patient_id = ? AND ended_at IS NULL
            """,
            (doctor_id, patient_id),
        )
        return self._assignment_from_row(row) if row is not None else None

    def search(
        self,
        doctor_id: int | None = None,
        patient_id: int | None = None,
        is_active: bool | None = None,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[DoctorPatientAssignment]:
        Page[DoctorPatientAssignment](limit=limit, offset=offset)
        if is_active is not None and type(is_active) is not bool:
            raise TypeError("is_active must be a boolean or None.")

        clauses: tuple[str, ...] = ()
        parameters: tuple[SQLiteParameter, ...] = ()
        if doctor_id is not None:
            clauses += ("doctor_id = ?",)
            parameters += (doctor_id,)
        if patient_id is not None:
            clauses += ("patient_id = ?",)
            parameters += (patient_id,)
        if is_active is not None:
            clauses += (
                "ended_at IS NULL" if is_active else "ended_at IS NOT NULL",
            )
        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""

        count_row = self._fetchone(
            "SELECT COUNT(*) AS total_count "
            f"FROM doctor_patient_assignments{where_sql}",
            parameters,
        )
        total_count = int(count_row["total_count"]) if count_row is not None else 0
        rows = self._fetchall(
            f"""
            SELECT {_ASSIGNMENT_COLUMNS}
            FROM doctor_patient_assignments{where_sql}
            ORDER BY assignment_id DESC
            LIMIT ? OFFSET ?
            """,
            (*parameters, limit, offset),
        )
        items = Page[DoctorPatientAssignment](
            limit=limit,
            offset=offset,
        ).items
        for row in rows:
            items.append(self._assignment_from_row(row))
        return Page(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _assignment_from_row(
        row: sqlite3.Row,
    ) -> DoctorPatientAssignment:
        return DoctorPatientAssignment(
            assignment_id=int(row["assignment_id"]),
            doctor_id=int(row["doctor_id"]),
            patient_id=int(row["patient_id"]),
            assigned_by_user_id=int(row["assigned_by_user_id"]),
            assigned_at=str(row["assigned_at"]),
            ended_by_user_id=(
                int(row["ended_by_user_id"])
                if row["ended_by_user_id"] is not None
                else None
            ),
            ended_at=(
                str(row["ended_at"]) if row["ended_at"] is not None else None
            ),
            end_reason=row["end_reason"],
        )
