"""Main CustomTkinter window and navigation."""

import logging
import sqlite3
from datetime import datetime, time, timedelta
from pathlib import Path

import customtkinter as ctk

from models.enums import UserRole
from repositories.exceptions import PersistenceConflictError, PersistenceError
from services.authentication_service import (
    AuthenticationError,
    AuthenticationService,
)
from services.appointment_service import AppointmentService
from services.assignment_service import AssignmentService
from services.department_service import DepartmentService
from services.doctor_service import DoctorService
from services.emergency_case_service import EmergencyCaseService
from services.medical_record_service import MedicalRecordService
from services.patient_service import PatientService
from services.session import AuthenticatedSession
from services.user_administration_service import UserAdministrationService
from ui.bootstrap import ServiceContainer
from ui.screens.dashboard import DashboardScreen
from ui.screens.directories import (
    DepartmentDirectoryScreen,
    DoctorDirectoryScreen,
    PatientDirectoryScreen,
)
from ui.screens.assignments import AssignmentScreen
from ui.screens.audit_log import AuditLogScreen
from ui.screens.login import LoginScreen
from ui.screens.owner_setup import OwnerSetupScreen
from ui.screens.appointments import AppointmentScreen
from ui.screens.emergency_intake import EmergencyIntakeScreen
from ui.screens.medical_records import MedicalRecordScreen
from ui.screens.user_management import UserManagementScreen
from ui.screens.settings import SettingsScreen
from ui.localization import LocalizationManager
from ui.preferences import PreferencesStore
from ui.theme import ThemeManager


_LOGGER = logging.getLogger(__name__)


class HospitalManagementApp(ctk.CTk):
    """Present screens while delegating authentication and permissions."""

    def __init__(self, services: ServiceContainer) -> None:
        super().__init__()
        self.services = services
        self.authentication: AuthenticationService = services.authentication
        self.user_administration: UserAdministrationService = (
            services.user_administration
        )
        self.department_service: DepartmentService = services.departments
        self.doctor_service: DoctorService = services.doctors
        self.patient_service: PatientService = services.patients
        self.appointment_service: AppointmentService = services.appointments
        self.assignment_service: AssignmentService = services.assignments
        self.emergency_case_service: EmergencyCaseService = (
            services.emergency_cases
        )
        self.medical_record_service: MedicalRecordService = (
            services.medical_records
        )
        self.audit_service = services.audit
        self.session: AuthenticatedSession | None = None
        self.current_screen: ctk.CTkFrame | None = None
        self.localization = LocalizationManager()
        self.theme = ThemeManager("dark")
        self.preferences = PreferencesStore(
            Path(__file__).resolve().parent.parent / "data" / "ui_preferences.json"
        )

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("Hospital Management System")
        self.geometry("1080x760")
        self.minsize(860, 620)
        self.configure(fg_color="#0b1628")
        self.protocol("WM_DELETE_WINDOW", self._close)
        self._show_initial_screen()

    def _show_initial_screen(self) -> None:
        if self.authentication.first_owner_setup_available():
            self._show_owner_setup()
        else:
            self._show_login()

    def _show_login(self, message: str = "") -> None:
        self._replace_screen(
            LoginScreen(
                self,
                self._login,
                message=message,
                localization=self.localization,
            )
        )

    def _show_owner_setup(self) -> None:
        self._replace_screen(
            OwnerSetupScreen(
                self,
                self._create_first_owner,
                localization=self.localization,
            )
        )

    def _show_dashboard(self) -> None:
        if self.session is None:
            self._show_login()
            return
        self._replace_screen(
            DashboardScreen(
                self,
                self.session,
                self._logout,
                self._open_feature,
                self._show_settings,
                self._toggle_language,
                self._toggle_theme,
                self.localization,
                self.theme,
                self._dashboard_stats,
            )
        )

    def _save_ui_preferences(self) -> None:
        if self.session is None:
            return
        self.preferences.save(
            self.session.user_id,
            language=self.localization.language,
            appearance=self.theme.mode,
        )

    def _toggle_language(self) -> None:
        language = "en" if self.localization.language == "ar" else "ar"
        self.localization.set_language(language)
        self._save_ui_preferences()
        self._show_dashboard()

    def _toggle_theme(self) -> None:
        mode = "light" if self.theme.mode == "dark" else "dark"
        self.theme.set_mode(mode)
        self._save_ui_preferences()
        self._show_dashboard()

    def _dashboard_stats(self) -> dict[str, int | str | None]:
        if self.session is None:
            return {}
        token = self.session.session_token
        stats: dict[str, int | str | None] = {"connection": "connected"}
        try:
            stats["patients"] = self.patient_service.search(
                token, limit=1, offset=0
            ).total_count
        except PermissionError:
            stats["patients"] = None
        except (PersistenceError, sqlite3.Error, ValueError):
            stats["patients"] = "—"
        try:
            stats["doctors"] = self.doctor_service.search(
                token, limit=1, offset=0, is_active=True
            ).total_count
        except PermissionError:
            stats["doctors"] = None
        except (PersistenceError, sqlite3.Error, ValueError):
            stats["doctors"] = "—"
        today = datetime.now().date()
        start_from = datetime.combine(today, time.min).astimezone()
        start_to = datetime.combine(
            today + timedelta(days=1),
            time.min,
        ).astimezone()
        try:
            stats["appointments_today"] = self.appointment_service.search(
                token,
                start_from=start_from.isoformat(timespec="seconds"),
                start_to=start_to.isoformat(timespec="seconds"),
                limit=1,
                offset=0,
            ).total_count
        except PermissionError:
            stats["appointments_today"] = None
        except (PersistenceError, sqlite3.Error, ValueError):
            stats["appointments_today"] = "—"
        try:
            stats["open_emergencies"] = self.emergency_case_service.search_cases(
                token,
                status="Open",
                limit=1,
                offset=0,
            ).total_count
        except PermissionError:
            stats["open_emergencies"] = None
        except (PersistenceError, sqlite3.Error, ValueError):
            stats["open_emergencies"] = "—"
        return stats

    def _show_settings(self) -> None:
        if self.session is None:
            return
        self._replace_screen(
            SettingsScreen(
                self,
                self.localization,
                self.theme,
                self.preferences,
                self.session.user_id,
                self._show_dashboard,
            )
        )

    def _open_feature(self, feature_key: str) -> None:
        if self.session is None:
            return
        if feature_key == "manage_users":
            if self.session.role not in {UserRole.OWNER, UserRole.ADMIN}:
                return
            screen = UserManagementScreen(
                self,
                self.session,
                self.user_administration,
                self._show_dashboard,
            )
        elif feature_key == "departments":
            if self.session.role not in {UserRole.OWNER, UserRole.ADMIN}:
                return
            screen = DepartmentDirectoryScreen(
                self,
                self.session,
                self.department_service,
                self.doctor_service,
                self._show_dashboard,
            )
        elif feature_key == "assignments":
            if self.session.role is not UserRole.ADMIN:
                return
            screen = AssignmentScreen(
                self,
                self.session,
                self.assignment_service,
                self.doctor_service,
                self.patient_service,
                self._show_dashboard,
                self.localization,
            )
        elif feature_key == "doctors":
            if self.session.role not in {
                UserRole.OWNER,
                UserRole.ADMIN,
                UserRole.RECEPTIONIST,
            }:
                return
            screen = DoctorDirectoryScreen(
                self,
                self.session,
                self.doctor_service,
                self._show_dashboard,
            )
        elif feature_key == "doctor_profile":
            if self.session.role is not UserRole.DOCTOR:
                return
            screen = DoctorDirectoryScreen(
                self,
                self.session,
                self.doctor_service,
                self._show_dashboard,
                own_profile=True,
            )
        elif feature_key in {"appointments", "schedule"}:
            if feature_key == "schedule" and self.session.role is not UserRole.DOCTOR:
                return
            if feature_key == "appointments" and self.session.role is UserRole.DOCTOR:
                return
            screen = AppointmentScreen(
                self,
                self.session,
                self.appointment_service,
                self._show_dashboard,
            )
        elif feature_key == "patients":
            screen = PatientDirectoryScreen(
                self,
                self.session,
                self.patient_service,
                self._show_dashboard,
            )
        elif feature_key in {"emergency_intake", "emergency_cases"}:
            if self.session.role not in {
                UserRole.OWNER,
                UserRole.ADMIN,
                UserRole.RECEPTIONIST,
                UserRole.DOCTOR,
            }:
                return
            screen = EmergencyIntakeScreen(
                self,
                self.session,
                self.emergency_case_service,
                self._show_dashboard,
            )
        elif feature_key == "medical_records":
            if self.session.role is not UserRole.DOCTOR:
                return
            screen = MedicalRecordScreen(
                self,
                self.session,
                self.medical_record_service,
                self.patient_service,
                self.doctor_service,
                self._show_dashboard,
                self.localization,
            )
        elif feature_key == "audit":
            if self.session.role not in {UserRole.OWNER, UserRole.ADMIN}:
                return
            screen = AuditLogScreen(
                self,
                self.session,
                self.audit_service,
                self._show_dashboard,
                self.localization,
            )
        else:
            return
        self._replace_screen(screen)

    def _login(self, username: str, password: str) -> None:
        screen = self.current_screen
        if not isinstance(screen, LoginScreen):
            return
        try:
            self.session = self.authentication.login(username, password)
        except AuthenticationError:
            screen.show_feedback("Invalid username or password.")
        except PersistenceError:
            _LOGGER.exception("Authentication could not be completed.")
            screen.show_feedback(
                "Sign in is temporarily unavailable. Check the application log."
            )
        except sqlite3.Error:
            _LOGGER.exception("Authentication encountered a database error.")
            screen.show_feedback(
                "Sign in is temporarily unavailable. Check the application log."
            )
        else:
            saved = self.preferences.load(self.session.user_id)
            self.theme.set_mode(saved.get("appearance", "dark"))
            self.localization.set_language(saved.get("language", "en"))
            self._show_dashboard()

    def _create_first_owner(self, username: str, password: str) -> None:
        screen = self.current_screen
        if not isinstance(screen, OwnerSetupScreen):
            return
        try:
            self.authentication.create_first_owner(username, password)
        except (ValueError, PermissionError) as error:
            if isinstance(error, PermissionError):
                if not self.authentication.first_owner_setup_available():
                    self._show_login(
                        "Initial setup is no longer available. Sign in instead."
                    )
                    return
            screen.show_feedback(str(error))
        except PersistenceConflictError:
            screen.show_feedback("That username is already in use.")
        except PersistenceError:
            _LOGGER.exception("Initial Owner setup could not be completed.")
            screen.show_feedback(
                "The account could not be saved. Check the application log."
            )
        except sqlite3.Error:
            _LOGGER.exception("Initial Owner setup encountered a database error.")
            screen.show_feedback(
                "The account could not be saved. Check the application log."
            )
        else:
            self._show_login("Owner account created. Sign in to continue.")

    def _logout(self) -> None:
        session = self.session
        if session is None:
            self._show_login()
            return
        message = "You have signed out."
        try:
            self.authentication.logout(session.session_token)
        except (PersistenceError, sqlite3.Error):
            _LOGGER.exception("Could not audit session sign-out.")
            message = (
                "Your session ended locally, but sign-out auditing failed. "
                "Check the application log."
            )
        finally:
            self.session = None
            self._show_login(message)

    def _replace_screen(self, screen: ctk.CTkFrame) -> None:
        previous = self.current_screen
        self.current_screen = screen
        if previous is not None:
            previous.destroy()
        screen.pack(fill="both", expand=True)

    def _close(self) -> None:
        if self.session is not None:
            try:
                self.authentication.logout(self.session.session_token)
            except (PersistenceError, sqlite3.Error):
                _LOGGER.exception("Could not audit sign-out while closing.")
            finally:
                self.session = None
        self.destroy()
