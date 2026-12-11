"""Authorized clinical record workflows with immutable amendment history."""

from datetime import datetime, timezone
import sqlite3

from database.transaction_manager import TransactionManager
from models import (
    Appointment,
    AuditActorType,
    AuditLog,
    MedicalRecord,
    MedicalRecordVersion,
    UserRole,
)
from repositories.appointment_repository import AppointmentRepository
from repositories.assignment_repository import AssignmentRepository
from repositories.audit_log_repository import AuditLogRepository
from repositories.exceptions import PersistenceIntegrityError
from repositories.medical_record_repository import MedicalRecordRepository
from repositories.page import DEFAULT_PAGE_LIMIT, MAX_PAGE_LIMIT, Page
from services.authorization_service import AuthorizationService, Permission


RECORD_TYPES = (
    "Diagnosis",
    "Progress note",
    "Treatment plan",
    "Prescription",
    "Lab result",
    "Other",
)
_MAX_RECORD_CONTENT_LENGTH = 10_000


class MedicalRecordService:
    """Authorize, validate, and audit clinical record operations."""

    RECORD_TYPES = RECORD_TYPES

    def __init__(
        self,
        connection: sqlite3.Connection,
        authorization_service: AuthorizationService,
    ) -> None:
        self.transaction_manager = TransactionManager(connection)
        self.authorization_service = authorization_service
        self.medical_record_repository = MedicalRecordRepository(connection)
        self.appointment_repository = AppointmentRepository(connection)
        self.assignment_repository = AssignmentRepository(connection)
        self.audit_repository = AuditLogRepository(connection)

    def create(
        self,
        session_token: str,
        patient_id: int,
        record_type: str,
        record_content: str,
        appointment_id: int | None = None,
    ) -> MedicalRecord:
        self._validate_id(patient_id, "patient_id")
        if appointment_id is not None:
            self._validate_id(appointment_id, "appointment_id")
        normalized_type = self._normalize_record_type(record_type)
        normalized_content = self._record_content(record_content)

        with self.transaction_manager.transaction("IMMEDIATE"):
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.UPDATE_CLINICAL_CONTENT,
            )
            doctor_id = self._active_doctor_id(actor.user_id)
            self.authorization_service.require_patient_access(
                session_token,
                patient_id,
                clinical=True,
                write=True,
            )
            if appointment_id is not None:
                self._require_matching_appointment(
                    appointment_id,
                    patient_id,
                    doctor_id,
                )

            created = self.medical_record_repository.create(
                MedicalRecord(
                    patient_id=patient_id,
                    doctor_id=doctor_id,
                    appointment_id=appointment_id,
                    record_type=normalized_type,
                    record_content=normalized_content,
                )
            )
            self._audit(
                actor.user_id,
                "medical_record_created",
                created.medical_record_id,
                f"patient_id={patient_id}",
            )
            return created

    def amend(
        self,
        session_token: str,
        medical_record_id: int,
        record_type: str,
        record_content: str,
    ) -> MedicalRecord:
        self._validate_id(medical_record_id, "medical_record_id")
        normalized_type = self._normalize_record_type(record_type)
        normalized_content = self._record_content(record_content)

        with self.transaction_manager.transaction("IMMEDIATE"):
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.UPDATE_CLINICAL_CONTENT,
            )
            self.authorization_service.require_medical_record_access(
                session_token,
                medical_record_id,
                write=True,
            )
            record = self.medical_record_repository.find_by_id(medical_record_id)
            if record is None:
                raise PermissionError("Medical-record access is not permitted.")
            self.authorization_service.require_patient_access(
                session_token,
                record.patient_id,
                clinical=True,
                write=True,
            )
            if (
                record.record_type == normalized_type
                and record.record_content == normalized_content
            ):
                raise ValueError("The medical record content is unchanged.")
            if record.created_at is None or record.updated_at is None:
                raise PersistenceIntegrityError(
                    "Persisted medical record timestamps are unavailable."
                )

            modified_at = self._utc_timestamp()
            version = self.medical_record_repository.insert_version(
                MedicalRecordVersion(
                    medical_record_id=medical_record_id,
                    patient_id_snapshot=record.patient_id,
                    doctor_id_snapshot=record.doctor_id,
                    appointment_id_snapshot=record.appointment_id,
                    record_type_snapshot=record.record_type,
                    record_content_snapshot=record.record_content,
                    created_at_snapshot=record.created_at,
                    updated_at_snapshot=record.updated_at,
                    is_amended_snapshot=record.is_amended,
                    modified_by_user_id=actor.user_id,
                    modified_at=modified_at,
                )
            )
            updated = self.medical_record_repository.update_content(
                medical_record_id,
                normalized_type,
                normalized_content,
            )
            if updated is None:
                raise PersistenceIntegrityError(
                    "Medical record could not be updated after versioning."
                )
            self._audit(
                actor.user_id,
                "medical_record_amended",
                medical_record_id,
                f"patient_id={record.patient_id};version_id={version.version_id}",
            )
            return updated

    def find_by_id(
        self,
        session_token: str,
        medical_record_id: int,
    ) -> MedicalRecord | None:
        self._validate_id(medical_record_id, "medical_record_id")
        with self.transaction_manager.transaction():
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.VIEW_CLINICAL_CONTENT,
            )
            self.authorization_service.require_medical_record_access(
                session_token,
                medical_record_id,
            )
            record = self.medical_record_repository.find_by_id(medical_record_id)
            if record is None:
                raise PermissionError("Medical-record access is not permitted.")
            self.authorization_service.require_patient_access(
                session_token,
                record.patient_id,
                clinical=True,
            )
            self._audit(
                actor.user_id,
                "medical_record_viewed",
                medical_record_id,
                f"patient_id={record.patient_id}",
            )
            return record

    def search(
        self,
        session_token: str,
        *,
        patient_id: int | None = None,
        record_type: str | None = None,
        created_from: str | None = None,
        created_to: str | None = None,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[MedicalRecord]:
        if patient_id is not None:
            self._validate_id(patient_id, "patient_id")
        normalized_type = (
            self._normalize_record_type(record_type)
            if record_type is not None
            else None
        )
        normalized_from = (
            self._normalize_timestamp(created_from, "created_from")
            if created_from is not None
            else None
        )
        normalized_to = (
            self._normalize_timestamp(created_to, "created_to")
            if created_to is not None
            else None
        )
        Page[MedicalRecord](limit=limit, offset=offset)
        if (
            normalized_from is not None
            and normalized_to is not None
            and normalized_from >= normalized_to
        ):
            raise ValueError("created_from must be earlier than created_to.")

        with self.transaction_manager.transaction():
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.VIEW_CLINICAL_CONTENT,
            )
            doctor_id = self._active_doctor_id(actor.user_id)
            allowed_patient_ids = self._active_assigned_patient_ids(doctor_id)
            if patient_id is not None:
                self.authorization_service.require_patient_access(
                    session_token,
                    patient_id,
                    clinical=True,
                )
            return self.medical_record_repository.search(
                patient_id=patient_id,
                doctor_id=doctor_id,
                record_type=normalized_type,
                created_from=normalized_from,
                created_to=normalized_to,
                limit=limit,
                offset=offset,
                allowed_patient_ids=allowed_patient_ids,
            )

    def list_versions(
        self,
        session_token: str,
        medical_record_id: int,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[MedicalRecordVersion]:
        self._validate_id(medical_record_id, "medical_record_id")
        Page[MedicalRecordVersion](limit=limit, offset=offset)
        with self.transaction_manager.transaction():
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.VIEW_CLINICAL_CONTENT,
            )
            self.authorization_service.require_medical_record_access(
                session_token,
                medical_record_id,
            )
            record = self.medical_record_repository.find_by_id(medical_record_id)
            if record is None:
                raise PermissionError("Medical-record access is not permitted.")
            self.authorization_service.require_patient_access(
                session_token,
                record.patient_id,
                clinical=True,
            )
            versions = self.medical_record_repository.list_versions(
                medical_record_id,
                limit,
                offset,
            )
            self._audit(
                actor.user_id,
                "medical_record_history_viewed",
                medical_record_id,
                f"patient_id={record.patient_id}",
            )
            return versions

    def _active_doctor_id(self, user_id: int) -> int:
        authorization_repository = (
            self.authorization_service.authorization_repository
        )
        doctor_id = authorization_repository.doctor_id_for_user(user_id)
        if (
            doctor_id is None
            or not authorization_repository.doctor_is_active(doctor_id)
        ):
            raise PermissionError("Medical-record access is not permitted.")
        return doctor_id

    def _active_assigned_patient_ids(
        self,
        doctor_id: int,
    ) -> tuple[int, ...]:
        patient_ids: list[int] = []
        offset = 0
        while True:
            page = self.assignment_repository.search(
                doctor_id=doctor_id,
                is_active=True,
                limit=MAX_PAGE_LIMIT,
                offset=offset,
            )
            for assignment in page.items:
                patient_ids.append(assignment.patient_id)
            offset += page.limit
            if offset >= page.total_count:
                break
        return tuple(patient_ids)

    def _require_matching_appointment(
        self,
        appointment_id: int,
        patient_id: int,
        doctor_id: int,
    ) -> Appointment:
        appointment = self.appointment_repository.find_by_id(appointment_id)
        if (
            appointment is None
            or appointment.patient_id != patient_id
            or appointment.doctor_id != doctor_id
        ):
            raise ValueError(
                "The appointment must belong to this patient and doctor."
            )
        return appointment

    def _audit(
        self,
        user_id: int,
        action: str,
        medical_record_id: int,
        details: str = "",
    ) -> None:
        self.audit_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action=action,
                entity_type="medical_record",
                user_id=user_id,
                entity_id=str(medical_record_id),
                details=details,
            )
        )

    @staticmethod
    def _validate_id(value: int, field_name: str) -> None:
        if type(value) is not int or value < 1:
            raise ValueError(f"{field_name} must be a positive integer.")

    @classmethod
    def _normalize_record_type(cls, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("record_type must be a string.")
        normalized = value.strip()
        if normalized not in cls.RECORD_TYPES:
            raise ValueError("record_type is not an allowed medical record type.")
        return normalized

    @staticmethod
    def _record_content(value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("record_content must be a string.")
        normalized = value.strip()
        if not normalized:
            raise ValueError("record_content must not be empty.")
        if len(normalized) > _MAX_RECORD_CONTENT_LENGTH:
            raise ValueError(
                "record_content must not exceed 10000 characters."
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

    @staticmethod
    def _utc_timestamp() -> str:
        return datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        ).replace("+00:00", "Z")
