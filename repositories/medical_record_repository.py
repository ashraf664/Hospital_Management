"""SQLite repository for medical records and immutable prior-state versions."""

import sqlite3

from models import MedicalRecord, MedicalRecordVersion
from repositories.base_repository import BaseRepository, SQLiteParameter
from repositories.exceptions import PersistenceIntegrityError
from repositories.page import DEFAULT_PAGE_LIMIT, Page


_MEDICAL_RECORD_COLUMNS = (
    "medical_record_id, patient_id, doctor_id, appointment_id, record_type, "
    "record_content, created_at, updated_at, is_amended"
)
_MEDICAL_RECORD_VERSION_COLUMNS = (
    "version_id, medical_record_id, patient_id_snapshot, doctor_id_snapshot, "
    "appointment_id_snapshot, record_type_snapshot, record_content_snapshot, "
    "created_at_snapshot, updated_at_snapshot, is_amended_snapshot, "
    "modified_by_user_id, modified_at"
)


class MedicalRecordRepository(BaseRepository):
    """Persist medical record content without managing transactions."""

    def create(self, record: MedicalRecord) -> MedicalRecord:
        cursor = self._execute(
            """
            INSERT INTO medical_records (
                patient_id,
                doctor_id,
                appointment_id,
                record_type,
                record_content
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                record.patient_id,
                record.doctor_id,
                record.appointment_id,
                record.record_type,
                record.record_content,
            ),
        )
        created = self.find_by_id(int(cursor.lastrowid))
        if created is None:
            raise PersistenceIntegrityError(
                "Inserted medical record could not be read back from SQLite."
            )
        return created

    def find_by_id(self, medical_record_id: int) -> MedicalRecord | None:
        row = self._fetchone(
            f"""
            SELECT {_MEDICAL_RECORD_COLUMNS}
            FROM medical_records
            WHERE medical_record_id = ?
            """,
            (medical_record_id,),
        )
        return self._medical_record_from_row(row) if row is not None else None

    def update_content(
        self,
        medical_record_id: int,
        record_type: str,
        record_content: str,
    ) -> MedicalRecord | None:
        cursor = self._execute(
            """
            UPDATE medical_records
            SET record_type = ?,
                record_content = ?,
                updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now'),
                is_amended = 1
            WHERE medical_record_id = ?
            """,
            (record_type, record_content, medical_record_id),
        )
        if cursor.rowcount == 0:
            return None
        return self.find_by_id(medical_record_id)

    def insert_version(
        self,
        version: MedicalRecordVersion,
    ) -> MedicalRecordVersion:
        cursor = self._execute(
            """
            INSERT INTO medical_record_versions (
                medical_record_id,
                patient_id_snapshot,
                doctor_id_snapshot,
                appointment_id_snapshot,
                record_type_snapshot,
                record_content_snapshot,
                created_at_snapshot,
                updated_at_snapshot,
                is_amended_snapshot,
                modified_by_user_id,
                modified_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                version.medical_record_id,
                version.patient_id_snapshot,
                version.doctor_id_snapshot,
                version.appointment_id_snapshot,
                version.record_type_snapshot,
                version.record_content_snapshot,
                version.created_at_snapshot,
                version.updated_at_snapshot,
                int(version.is_amended_snapshot),
                version.modified_by_user_id,
                version.modified_at,
            ),
        )
        row = self._fetchone(
            f"""
            SELECT {_MEDICAL_RECORD_VERSION_COLUMNS}
            FROM medical_record_versions
            WHERE version_id = ?
            """,
            (int(cursor.lastrowid),),
        )
        if row is None:
            raise PersistenceIntegrityError(
                "Inserted medical record version could not be read back from SQLite."
            )
        return self._medical_record_version_from_row(row)

    def list_versions(
        self,
        medical_record_id: int,
        limit: int,
        offset: int,
    ) -> Page[MedicalRecordVersion]:
        Page[MedicalRecordVersion](limit=limit, offset=offset)
        count_row = self._fetchone(
            """
            SELECT COUNT(*) AS total_count
            FROM medical_record_versions
            WHERE medical_record_id = ?
            """,
            (medical_record_id,),
        )
        total_count = int(count_row["total_count"]) if count_row is not None else 0
        rows = self._fetchall(
            f"""
            SELECT {_MEDICAL_RECORD_VERSION_COLUMNS}
            FROM medical_record_versions
            WHERE medical_record_id = ?
            ORDER BY modified_at DESC, version_id DESC
            LIMIT ? OFFSET ?
            """,
            (medical_record_id, limit, offset),
        )
        items = Page[MedicalRecordVersion](
            limit=limit,
            offset=offset,
        ).items
        for row in rows:
            items.append(self._medical_record_version_from_row(row))
        return Page(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
        )

    def search(
        self,
        patient_id: int | None = None,
        doctor_id: int | None = None,
        record_type: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
        allowed_patient_ids: tuple[int, ...] | None = None,
    ) -> Page[MedicalRecord]:
        Page[MedicalRecord](limit=limit, offset=offset)
        if allowed_patient_ids is not None:
            if type(allowed_patient_ids) is not tuple:
                raise TypeError("allowed_patient_ids must be a tuple of integers.")
            if any(type(patient_id_value) is not int for patient_id_value in allowed_patient_ids):
                raise TypeError("allowed_patient_ids must be a tuple of integers.")
            if not allowed_patient_ids:
                return Page(limit=limit, offset=offset)

        clauses: tuple[str, ...] = ()
        parameters: tuple[SQLiteParameter, ...] = ()
        if patient_id is not None:
            clauses += ("patient_id = ?",)
            parameters += (patient_id,)
        if doctor_id is not None:
            clauses += ("doctor_id = ?",)
            parameters += (doctor_id,)
        if record_type is not None:
            clauses += ("record_type = ?",)
            parameters += (record_type,)
        if created_from is not None:
            clauses += ("created_at >= ?",)
            parameters += (created_from,)
        if created_to is not None:
            clauses += ("created_at < ?",)
            parameters += (created_to,)
        if allowed_patient_ids is not None:
            placeholders = ", ".join("?" for _ in allowed_patient_ids)
            clauses += (f"patient_id IN ({placeholders})",)
            parameters += allowed_patient_ids
        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""

        count_row = self._fetchone(
            "SELECT COUNT(*) AS total_count "
            f"FROM medical_records{where_sql}",
            parameters,
        )
        total_count = int(count_row["total_count"]) if count_row is not None else 0
        rows = self._fetchall(
            f"""
            SELECT {_MEDICAL_RECORD_COLUMNS}
            FROM medical_records{where_sql}
            ORDER BY medical_record_id DESC
            LIMIT ? OFFSET ?
            """,
            (*parameters, limit, offset),
        )
        items = Page[MedicalRecord](limit=limit, offset=offset).items
        for row in rows:
            items.append(self._medical_record_from_row(row))
        return Page(
            items=items,
            total_count=total_count,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    def _medical_record_from_row(row: sqlite3.Row) -> MedicalRecord:
        return MedicalRecord(
            medical_record_id=int(row["medical_record_id"]),
            patient_id=int(row["patient_id"]),
            doctor_id=int(row["doctor_id"]),
            appointment_id=(
                int(row["appointment_id"])
                if row["appointment_id"] is not None
                else None
            ),
            record_type=str(row["record_type"]),
            record_content=str(row["record_content"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
            is_amended=bool(row["is_amended"]),
        )

    @staticmethod
    def _medical_record_version_from_row(
        row: sqlite3.Row,
    ) -> MedicalRecordVersion:
        return MedicalRecordVersion(
            version_id=int(row["version_id"]),
            medical_record_id=int(row["medical_record_id"]),
            patient_id_snapshot=int(row["patient_id_snapshot"]),
            doctor_id_snapshot=int(row["doctor_id_snapshot"]),
            appointment_id_snapshot=(
                int(row["appointment_id_snapshot"])
                if row["appointment_id_snapshot"] is not None
                else None
            ),
            record_type_snapshot=str(row["record_type_snapshot"]),
            record_content_snapshot=str(row["record_content_snapshot"]),
            created_at_snapshot=str(row["created_at_snapshot"]),
            updated_at_snapshot=str(row["updated_at_snapshot"]),
            is_amended_snapshot=bool(row["is_amended_snapshot"]),
            modified_by_user_id=int(row["modified_by_user_id"]),
            modified_at=str(row["modified_at"]),
        )
