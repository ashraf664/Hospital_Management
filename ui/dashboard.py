"""Role-specific dashboard content; authorization remains in Services."""

from dataclasses import dataclass

from models.enums import UserRole


@dataclass(frozen=True, slots=True)
class DashboardFeature:
    key: str
    title: str
    description: str
    available: bool = False
    icon: str = "•"


_OWNER_FEATURES = (
    DashboardFeature(
        "manage_users",
        "Staff accounts",
        "Create staff accounts and assign ordinary roles.",
        available=True,
        icon="STAFF",
    ),
    DashboardFeature(
        "departments",
        "Departments",
        "Manage hospital departments.",
        available=True,
        icon="DEPT",
    ),
    DashboardFeature(
        "doctors",
        "Doctor directory",
        "Manage the doctor directory and department assignment.",
        available=True,
        icon="MD",
    ),
    DashboardFeature(
        "patients",
        "Patient demographics",
        "Manage patient identity and contact information only.",
        available=True,
        icon="PAT",
    ),
    DashboardFeature(
        "appointments",
        "Appointments",
        "Manage appointment scheduling.",
        available=True,
        icon="APT",
    ),
    DashboardFeature(
        "emergency_intake",
        "Emergency intake",
        "Manage administrative intake details.",
        available=True,
        icon="ER",
    ),
    DashboardFeature(
        "audit",
        "Audit log",
        "Review security and administrative audit metadata.",
        available=True,
        icon="AUDIT",
    ),
)

_CARE_ASSIGNMENTS_FEATURE = DashboardFeature(
    "assignments",
    "Care assignments",
    "Assign doctors to patients and end assignments.",
    available=True,
    icon="CARE",
)

_ADMIN_FEATURES = _OWNER_FEATURES + (_CARE_ASSIGNMENTS_FEATURE,)

_DOCTOR_FEATURES = (
    DashboardFeature(
        "schedule",
        "My schedule",
        "View your own appointment schedule.",
        available=True,
        icon="SCHEDULE",
    ),
    DashboardFeature(
        "doctor_profile",
        "My doctor profile",
        "View your own directory profile.",
        available=True,
        icon="PROFILE",
    ),
    DashboardFeature(
        "patients",
        "Patients in my care",
        "Access only patients connected to your care responsibilities.",
        available=True,
        icon="CARE",
    ),
    DashboardFeature(
        "medical_records",
        "Medical records",
        "Create, view, and amend clinical records for patients under your care.",
        available=True,
        icon="CLINICAL",
    ),
    DashboardFeature(
        "emergency_cases",
        "Assigned emergency cases",
        "View assigned cases and update their intake notes.",
        available=True,
        icon="EMERGENCY",
    ),
)

_RECEPTIONIST_FEATURES = (
    DashboardFeature(
        "doctors",
        "Doctor directory",
        "Search the nonclinical doctor directory.",
        available=True,
        icon="MD",
    ),
    DashboardFeature(
        "patients",
        "Patient intake",
        "Manage demographic and contact information.",
        available=True,
        icon="PAT",
    ),
    DashboardFeature(
        "appointments",
        "Appointments",
        "Schedule and manage appointments.",
        available=True,
        icon="APT",
    ),
    DashboardFeature(
        "emergency_intake",
        "Emergency intake",
        "Create cases and manage permitted intake information.",
        available=True,
        icon="ER",
    ),
)


def dashboard_features_for(role: UserRole) -> tuple[DashboardFeature, ...]:
    if role is UserRole.OWNER:
        return _OWNER_FEATURES
    if role is UserRole.ADMIN:
        return _ADMIN_FEATURES
    if role is UserRole.DOCTOR:
        return _DOCTOR_FEATURES
    if role is UserRole.RECEPTIONIST:
        return _RECEPTIONIST_FEATURES
    raise ValueError(f"Unsupported user role: {role!r}")


def dashboard_quick_actions_for(
    role: UserRole,
) -> tuple[DashboardFeature, ...]:
    preferred_keys = {
        UserRole.OWNER: ("patients", "appointments", "emergency_intake"),
        UserRole.ADMIN: ("patients", "appointments", "emergency_intake"),
        UserRole.DOCTOR: ("schedule", "patients", "emergency_cases"),
        UserRole.RECEPTIONIST: ("patients", "appointments", "emergency_intake"),
    }
    available = {
        feature.key: feature
        for feature in dashboard_features_for(role)
        if feature.available
    }
    return tuple(
        available[key]
        for key in preferred_keys[role]
        if key in available
    )[:3]


def dashboard_stat_keys_for(role: UserRole) -> tuple[str, ...]:
    available = {
        feature.key
        for feature in dashboard_features_for(role)
        if feature.available
    }
    stat_features = (
        ("patients", ("patients",)),
        ("doctors", ("doctors",)),
        ("appointments_today", ("appointments", "schedule")),
        ("open_emergencies", ("emergency_intake", "emergency_cases")),
    )
    return tuple(
        stat_key
        for stat_key, feature_keys in stat_features
        if available.intersection(feature_keys)
    )
