"""Application services coordinating authorization and persistence workflows."""

from repositories.exceptions import (
    PersistenceConflictError,
    PersistenceConstraintError,
    PersistenceError,
)
from services.appointment_service import (
    AppointmentConflictError,
    AppointmentService,
)
from services.assignment_service import AssignmentService
from services.audit_service import AuditService
from services.emergency_case_service import (
    EmergencyCaseIntakeView,
    EmergencyCaseService,
    EmergencyTriageView,
)
from services.authentication_service import AuthenticationError, AuthenticationService
from services.authorization_service import AuthorizationService, Permission
from services.department_service import DepartmentService
from services.doctor_service import DoctorService
from services.patient_service import PatientService
from services.medical_record_service import MedicalRecordService
from services.session import AuthenticatedSession, SessionRegistry
from services.user_administration_service import UserAdministrationService

__all__ = [
    "AuthenticatedSession",
    "AuthenticationError",
    "AuthenticationService",
    "AppointmentConflictError",
    "AppointmentService",
    "AssignmentService",
    "AuditService",
    "AuthorizationService",
    "DepartmentService",
    "DoctorService",
    "EmergencyCaseService",
    "EmergencyCaseIntakeView",
    "EmergencyTriageView",
    "MedicalRecordService",
    "PatientService",
    "PersistenceConflictError",
    "PersistenceConstraintError",
    "PersistenceError",
    "Permission",
    "SessionRegistry",
    "UserAdministrationService",
]
