"""Authorized doctor-to-patient care assignment workflows."""

import sqlite3

from database.transaction_manager import TransactionManager
from models import (
    AuditActorType,
    AuditLog,
    DoctorPatientAssignment,
)
from repositories.audit_log_repository import AuditLogRepository
from repositories.assignment_repository import AssignmentRepository
from repositories.doctor_repository import DoctorRepository
from repositories.page import DEFAULT_PAGE_LIMIT, Page
from repositories.patient_repository import PatientRepository
from services.authorization_service import AuthorizationService, Permission


class AssignmentService:
    """Authorize, validate, and audit care assignment operations."""

    def __init__(
        self,
        connection: sqlite3.Connection,
        authorization_service: AuthorizationService,
    ) -> None:
        self.transaction_manager = TransactionManager(connection)
        self.authorization_service = authorization_service
        self.assignment_repository = AssignmentRepository(connection)
        self.doctor_repository = DoctorRepository(connection)
        self.patient_repository = PatientRepository(connection)
        self.audit_repository = AuditLogRepository(connection)

    def assign(
        self,
        session_token: str,
        doctor_id: int,
        patient_id: int,
    ) -> DoctorPatientAssignment:
        self._validate_id(doctor_id, "doctor_id")
        self._validate_id(patient_id, "patient_id")
        with self.transaction_manager.transaction():
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.MANAGE_CARE_ASSIGNMENTS,
            )
            doctor = self.doctor_repository.find_by_id(doctor_id)
            if doctor is None or not doctor.is_active:
                raise ValueError("An active doctor is required.")
            patient = self.patient_repository.find_by_id(patient_id)
            if patient is None or not patient.is_active:
                raise ValueError("An active patient is required.")
            if self.assignment_repository.find_active_pair(
                doctor_id,
                patient_id,
            ) is not None:
                raise ValueError(
                    "An active assignment already exists for this doctor and patient."
                )

            created = self.assignment_repository.create(
                DoctorPatientAssignment(
                    doctor_id=doctor_id,
                    patient_id=patient_id,
                    assigned_by_user_id=actor.user_id,
                )
            )
            self._audit(
                actor.user_id,
                "care_assignment_created",
                created.assignment_id,
                f"doctor_id={doctor_id};patient_id={patient_id}",
            )
            return created

    def end_assignment(
        self,
        session_token: str,
        assignment_id: int,
        end_reason: str | None = None,
    ) -> DoctorPatientAssignment | None:
        self._validate_id(assignment_id, "assignment_id")
        normalized_reason = self._optional_reason(end_reason)
        with self.transaction_manager.transaction():
            actor = self.authorization_service.require_permission(
                session_token,
                Permission.MANAGE_CARE_ASSIGNMENTS,
            )
            assignment = self.assignment_repository.find_by_id(assignment_id)
            if assignment is None:
                return None
            if assignment.ended_at is not None:
                raise ValueError("The care assignment has already ended.")
            ended = self.assignment_repository.end(
                assignment_id,
                actor.user_id,
                normalized_reason,
            )
            if ended is not None:
                self._audit(
                    actor.user_id,
                    "care_assignment_ended",
                    assignment_id,
                )
            return ended

    def find_by_id(
        self,
        session_token: str,
        assignment_id: int,
    ) -> DoctorPatientAssignment | None:
        self._validate_id(assignment_id, "assignment_id")
        with self.transaction_manager.transaction():
            self.authorization_service.require_permission(
                session_token,
                Permission.MANAGE_CARE_ASSIGNMENTS,
            )
            return self.assignment_repository.find_by_id(assignment_id)

    def search(
        self,
        session_token: str,
        *,
        doctor_id: int | None = None,
        patient_id: int | None = None,
        is_active: bool | None = None,
        limit: int = DEFAULT_PAGE_LIMIT,
        offset: int = 0,
    ) -> Page[DoctorPatientAssignment]:
        if doctor_id is not None:
            self._validate_id(doctor_id, "doctor_id")
        if patient_id is not None:
            self._validate_id(patient_id, "patient_id")
        if is_active is not None and type(is_active) is not bool:
            raise TypeError("is_active must be a boolean or None.")
        with self.transaction_manager.transaction():
            self.authorization_service.require_permission(
                session_token,
                Permission.MANAGE_CARE_ASSIGNMENTS,
            )
            return self.assignment_repository.search(
                doctor_id=doctor_id,
                patient_id=patient_id,
                is_active=is_active,
                limit=limit,
                offset=offset,
            )

    def _audit(
        self,
        user_id: int,
        action: str,
        assignment_id: int | None,
        details: str = "",
    ) -> None:
        self.audit_repository.create(
            AuditLog(
                actor_type=AuditActorType.USER,
                action=action,
                entity_type="doctor_patient_assignment",
                user_id=user_id,
                entity_id=(
                    str(assignment_id) if assignment_id is not None else None
                ),
                details=details,
            )
        )

    @staticmethod
    def _validate_id(value: int, field_name: str) -> None:
        if type(value) is not int or value < 1:
            raise ValueError(f"{field_name} must be a positive integer.")

    @staticmethod
    def _optional_reason(value: str | None) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError("end_reason must be a string or None.")
        normalized = value.strip()
        if len(normalized) > 500:
            raise ValueError("end_reason must not exceed 500 characters.")
        return normalized or None
