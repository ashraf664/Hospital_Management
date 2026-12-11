"""Centralized UI localization and layout direction."""

from collections.abc import Callable


class LocalizationManager:
    SUPPORTED = ("en", "ar")

    _TEXT = {
        "en": {
            "app_name": "Hospital Management System",
            "app_short_name": "HMS",
            "dashboard_search_placeholder": "Search workspaces",
            "dashboard_search_label": "Search",
            "dashboard_role_owner": "Owner",
            "dashboard_quick_actions": "Quick actions",
            "dashboard_stat_active_doctors": "Active doctors",
            "dashboard_stat_active_doctors_caption": "Currently available",
            "dashboard_stat_appointments_today": "Appointments today",
            "dashboard_stat_appointments_today_caption": "Scheduled for today",
            "dashboard_stat_open_emergencies": "Open emergencies",
            "dashboard_stat_open_emergencies_caption": "Awaiting closure",
            "dashboard_stat_patients_caption": "Registered patients",
            "overview": "Overview",
            "welcome": "Welcome, {username}",
            "workspace_hint": "{role} workspace  •  Choose a workspace to continue",
            "workspaces": "WORKSPACES",
            "settings": "Settings",
            "sign_out": "Sign out",
            "open_workspace": "Open workspace",
            "coming_soon": "Coming soon",
            "language": "Language",
            "appearance": "Appearance",
            "english": "English",
            "arabic": "العربية",
            "light_mode": "Light Mode",
            "dark_mode": "Dark Mode",
            "save": "Save",
            "settings_saved": "Settings saved.",
            "administrative_notice": (
                "Administrative access does not include medical-record contents."
            ),
            "secure_sign_in": "Secure staff sign in",
            "username": "Username",
            "password": "Password",
            "sign_in": "Sign in",
            "invalid_credentials": "Invalid username or password.",
            "stat_patients": "Patients",
            "stat_doctors": "Doctors",
            "stat_departments": "Departments",
            "stat_appointments": "Appointments",
            "stat_emergency": "Emergency",
            "database_connected": "Database connected",
            "database_unavailable": "Database status unavailable",
            "owner_setup": "Initial Owner setup",
            "feature_manage_users_title": "Staff accounts",
            "feature_departments_title": "Departments",
            "feature_doctors_title": "Doctor directory",
            "feature_patients_title": "Patient demographics",
            "feature_appointments_title": "Appointments",
            "feature_emergency_intake_title": "Emergency intake",
            "feature_audit_title": "Audit log",
            "feature_schedule_title": "My schedule",
            "feature_doctor_profile_title": "My doctor profile",
            "feature_medical_records_title": "Medical records",
            "feature_emergency_cases_title": "Assigned emergency cases",
            "feature_assignments_title": "Care assignments",
            "feature_manage_users_description": "Create staff accounts and assign ordinary roles.",
            "feature_departments_description": "Manage hospital departments.",
            "feature_doctors_description": "Manage the doctor directory and department assignment.",
            "feature_patients_description": "Manage patient identity and contact information only.",
            "feature_appointments_description": "Manage appointment scheduling.",
            "feature_emergency_intake_description": "Manage administrative intake details.",
            "feature_audit_description": "Review security and administrative audit metadata.",
            "feature_schedule_description": "View your own appointment schedule.",
            "feature_doctor_profile_description": "View your own directory profile.",
            "feature_patients_description_doctor": "Access only patients connected to your care responsibilities.",
            "feature_medical_records_description": "Create, view, and amend clinical records for patients under your care.",
            "feature_emergency_cases_description": "View assigned cases and update their intake notes.",
            "feature_assignments_description": "Assign doctors to patients and end assignments.",
            "back_to_dashboard": "Back to dashboard",
            "assignments_description": "Link active doctors with active patients and manage care assignment history.",
            "assignments_doctors": "Active doctors",
            "assignments_patients": "Active patients",
            "assignments_doctor_search": "Search doctors by name",
            "assignments_patient_search": "Search patients by name or number",
            "assignments_search": "Search",
            "assignments_no_doctors": "No active doctors found.",
            "assignments_no_patients": "No active patients found.",
            "assignments_selected_doctor": "Selected doctor: {name}",
            "assignments_selected_patient": "Selected patient: {name}",
            "assignments_select_doctor": "Select an active doctor.",
            "assignments_select_patient": "Select an active patient.",
            "assignments_assign": "Assign doctor to patient",
            "assignments_created": "Care assignment created.",
            "assignments_create_failed": "The care assignment could not be created.",
            "assignments_history": "Assignment history",
            "assignments_status_filter": "Status",
            "assignments_filter_active": "Active",
            "assignments_filter_ended": "Ended",
            "assignments_filter_all": "All",
            "assignments_filter_doctor": "Filter by selected doctor",
            "assignments_filter_patient": "Filter by selected patient",
            "assignments_no_records": "No care assignments found.",
            "assignments_doctor_label": "Doctor",
            "assignments_patient_label": "Patient",
            "assignments_patient_number": "Patient number",
            "assignments_assigned_date": "Assigned",
            "assignments_ended_date": "Ended",
            "assignments_active_status": "Active assignment",
            "assignments_end_reason": "End reason (optional)",
            "assignments_end": "End assignment",
            "assignments_end_confirm_title": "End care assignment",
            "assignments_end_confirm": (
                "End the assignment between {doctor} and {patient}? "
                "The assignment will be ended, not erased. Its history will be kept."
            ),
            "assignments_confirm_action": "End assignment",
            "assignments_cancel": "Cancel",
            "assignments_select_record": "Select an assignment first.",
            "assignments_already_ended": "This assignment has already ended.",
            "assignments_ended_success": "Care assignment ended. Its history was kept.",
            "assignments_record_not_found": "The selected assignment is no longer available.",
            "assignments_select_both": "Select both a doctor and a patient.",
            "assignments_load_doctors_error": "Could not load active doctors.",
            "assignments_load_patients_error": "Could not load active patients.",
            "assignments_load_error": "Could not load assignment history.",
            "assignments_related_load_error": "Could not load doctor or patient details.",
            "assignments_storage_error": "Assignment storage is temporarily unavailable.",
            "assignments_page_range": "{first}-{last} of {total}",
            "assignments_previous": "Previous",
            "assignments_next": "Next",
            "user_management_title": "Create staff account",
            "user_management_card_title": "Ordinary staff account",
            "user_management_description": (
                "Owner accounts cannot be created here. Arabic usernames "
                "and text are supported."
            ),
            "user_management_temporary_password": (
                "Temporary password (at least 12 characters)"
            ),
            "user_management_role_admin": "Admin",
            "user_management_role_doctor": "Doctor",
            "user_management_role_receptionist": "Receptionist",
            "user_management_create_account": "Create account",
            "user_management_username_required": "Enter a username.",
            "user_management_password_too_short": (
                "Password must contain at least 12 characters."
            ),
            "user_management_permission_denied": (
                "You are not permitted to create this account."
            ),
            "user_management_username_in_use": (
                "That username is already in use."
            ),
            "user_management_save_failed": (
                "The account could not be saved. Check the application log."
            ),
            "user_management_account_created": (
                "Account '{username}' was created. User ID: {user_id}."
            ),
            "audit_title": "Audit log",
            "audit_back_to_dashboard": "Back to dashboard",
            "audit_description": (
                "Review read-only security and administrative event metadata."
            ),
            "audit_filters": "Audit filters",
            "audit_action": "Action",
            "audit_all_actions": "All actions",
            "audit_entity_type_placeholder": "Entity type (optional)",
            "audit_user_id_placeholder": "User ID (optional)",
            "audit_from_date": "From date (YYYY-MM-DD, inclusive)",
            "audit_to_date": "To date (YYYY-MM-DD, inclusive)",
            "audit_hide_routine_access": "Hide routine access events",
            "audit_search": "Search",
            "audit_reset": "Reset",
            "audit_selected_details": "Selected event details",
            "audit_select_entry": "Select an event to view its details.",
            "audit_permission_denied": "You are not permitted to view audit logs.",
            "audit_operation_failed": "The audit log operation could not be completed.",
            "audit_loaded": "Audit log loaded.",
            "audit_no_entries": "No audit events match these filters.",
            "audit_entry_summary": (
                "{occurred_at} · User ID {user_id} · {action} · "
                "{entity_type} · Entity ID {entity_id}"
            ),
            "audit_system_user": "System",
            "audit_not_available": "Not available",
            "audit_invalid_user_id": "Enter a positive user ID using English digits.",
            "audit_invalid_date": "Enter valid dates in YYYY-MM-DD format using English digits.",
            "audit_invalid_input": "Check the entered filters and try again.",
            "audit_page_range": "{first}-{last} of {total}",
            "audit_previous": "Previous",
            "audit_next": "Next",
            "medical_records_description": (
                "Create, review, and amend clinical records for patients under your care."
            ),
            "medical_records_patients": "Patients in my care",
            "medical_records_patient_search": "Search patients by name or number",
            "medical_records_search": "Search",
            "medical_records_no_patients": "No active patients in your care were found.",
            "medical_records_records": "Medical records",
            "medical_records_all_types": "All record types",
            "medical_records_from_date": "From date (YYYY-MM-DD, inclusive)",
            "medical_records_to_date": "To date (YYYY-MM-DD, inclusive)",
            "medical_records_select_patient": "Select a patient to view their records.",
            "medical_records_selected_patient": "Selected patient: {name} · {number}",
            "medical_records_viewer": "Selected record · read only",
            "medical_records_new": "New record",
            "medical_records_type_diagnosis": "Diagnosis",
            "medical_records_type_progress_note": "Progress note",
            "medical_records_type_treatment_plan": "Treatment plan",
            "medical_records_type_prescription": "Prescription",
            "medical_records_type_lab_result": "Lab result",
            "medical_records_type_other": "Other",
            "medical_records_appointment_optional": "Appointment ID (optional)",
            "medical_records_create": "Create medical record",
            "medical_records_amend": "Amend selected record",
            "medical_records_history": "History",
            "medical_records_amended_label": "Amended",
            "medical_records_load_failed": "Could not load medical records. Check the application log.",
            "medical_records_ready": "Patient list loaded.",
            "medical_records_record_unavailable": "The selected record is no longer available.",
            "medical_records_record_loaded": "Medical record loaded.",
            "medical_records_new_record_ready": "Enter the new record details.",
            "medical_records_save_amendment": "Save amendment",
            "medical_records_amendment_ready": "Edit the record details, then save the amendment.",
            "medical_records_created": "Medical record created.",
            "medical_records_amended": "Medical record amended. The previous version is in history.",
            "medical_records_select_record": "Select a medical record first.",
            "medical_records_no_records": "No medical records match these filters.",
            "medical_records_no_history": "No previous versions are available.",
            "medical_records_history_loaded": "Previous versions loaded.",
            "medical_records_invalid_date": "Enter dates in YYYY-MM-DD format.",
            "medical_records_invalid_date_range": "The start date must not be after the end date.",
            "medical_records_invalid_appointment_id": "Enter a positive whole-number appointment ID.",
            "medical_records_invalid_type": "Select a valid medical record type.",
            "medical_records_content_required": "Enter the medical record content.",
            "medical_records_content_too_long": "Medical record content must not exceed 10000 characters.",
            "medical_records_unchanged": "The record has no changes to save.",
            "medical_records_appointment_mismatch": "The appointment must belong to this patient and doctor.",
            "medical_records_permission_denied": "You are not permitted to access this medical record.",
            "medical_records_invalid_input": "Check the entered details and try again.",
            "medical_records_operation_failed": "The medical record operation could not be completed.",
            "medical_records_confirm_title": "Confirm medical record amendment",
            "medical_records_confirm_amend": (
                "Save these changes? The previous version will be kept in the record history."
            ),
            "medical_records_confirm_action": "Save amendment",
            "medical_records_cancel": "Cancel",
            "medical_records_page_range": "{first}-{last} of {total}",
            "medical_records_previous": "Previous",
            "medical_records_next": "Next",
            "appointments_schedule_title": "My schedule",
            "appointments_title": "Appointments",
            "appointments_patient_id": "Patient ID",
            "appointments_doctor_id": "Doctor ID",
            "appointments_from_datetime": "From (ISO 8601 with timezone)",
            "appointments_to_datetime": "To (ISO 8601 with timezone)",
            "appointments_status_filter": "Status",
            "appointments_search": "Search",
            "appointments_previous": "Previous",
            "appointments_next": "Next",
            "appointments_page_range": "{first}-{last} of {total}",
            "appointments_details": "Appointment details",
            "appointments_start_datetime": (
                "Start (ISO 8601 with timezone, e.g. 2030-01-02T10:00:00Z)"
            ),
            "appointments_duration": "Duration in minutes (default 30)",
            "appointments_cancellation_reason": (
                "Cancellation reason (required for {status}; Arabic supported)"
            ),
            "appointments_cancellation_reason_label": "Cancellation reason",
            "appointments_select_status": "Select a status",
            "appointments_apply_status": "Apply status transition",
            "appointments_create": "Create appointment",
            "appointments_reschedule": "Reschedule selected appointment",
            "appointments_load_failed": (
                "Could not load appointments. Check the application log."
            ),
            "appointments_patient_short": "Patient",
            "appointments_doctor_short": "Doctor",
            "appointments_no_results": "No appointments found.",
            "appointments_selected": "Selected appointment #{appointment_id}.",
            "appointments_created": "Appointment created.",
            "appointments_not_found": (
                "The selected appointment no longer exists."
            ),
            "appointments_rescheduled": "Appointment rescheduled.",
            "appointments_select_first": "Select an appointment first.",
            "appointments_select_transition": (
                "Select an available status transition."
            ),
            "appointments_transition_failed": (
                "Could not apply the appointment status transition. "
                "Check the application log."
            ),
            "appointments_status_changed": (
                "Appointment status changed to {status}."
            ),
            "appointments_transitions_load_failed": (
                "Could not load available status transitions. "
                "Check the application log."
            ),
            "appointments_no_transitions": "No available transitions",
            "appointments_positive_integer": (
                "{field} must be a positive integer."
            ),
            "appointments_permission_denied": (
                "You are not permitted to perform this appointment action."
            ),
            "appointments_invalid_date_range": (
                "The start date and time must be earlier than the end date and time."
            ),
            "appointments_duration_too_large": (
                "The requested appointment duration is too large."
            ),
            "appointments_terminal_reschedule": (
                "A completed or closed appointment cannot be rescheduled; "
                "create a new appointment instead."
            ),
            "appointments_cancellation_reason_required": (
                "A cancellation reason is required."
            ),
            "appointments_cancel_workflow": (
                "Use the cancellation workflow to cancel an appointment."
            ),
            "appointments_patient_not_found": (
                "The selected patient does not exist."
            ),
            "appointments_patient_inactive": (
                "Appointments require an active patient."
            ),
            "appointments_doctor_not_found": (
                "The selected doctor does not exist."
            ),
            "appointments_doctor_inactive": (
                "Appointments require an active doctor account."
            ),
            "appointments_overlap": (
                "The doctor already has an overlapping active appointment."
            ),
            "appointments_invalid_datetime": (
                "Enter a valid ISO 8601 date and time with a timezone for {field}."
            ),
            "appointments_timezone_required": (
                "Include a timezone for {field}."
            ),
            "appointments_required_field": "{field} is required.",
            "appointments_invalid_status": "Select a valid appointment status.",
            "appointments_unknown_status": (
                "The current appointment status is not recognized."
            ),
            "appointments_invalid_request": (
                "The appointment request could not be completed."
            ),
            "appointments_field": "field",
            "appointments_status_scheduled": "Scheduled",
            "appointments_status_confirmed": "Confirmed",
            "appointments_status_checked_in": "Checked In",
            "appointments_status_in_progress": "In Progress",
            "appointments_status_completed": "Completed",
            "appointments_status_cancelled": "Cancelled",
            "appointments_status_no_show": "No Show",
            "directories_back_to_dashboard": "Back to dashboard",
            "directories_previous": "Previous",
            "directories_next": "Next",
            "directories_zero_results": "0 results",
            "directories_page_range": "{first}-{last} of {total}",
            "directories_positive_integer": (
                "{field} must be a positive integer."
            ),
            "directories_field_department_id": "Department ID",
            "directories_field_user_id": "User ID",
            "departments_title": "Departments",
            "departments_details": "Department details",
            "departments_exact_name": "Exact department name",
            "departments_search": "Search",
            "departments_name": "Name",
            "departments_description": "Description",
            "departments_associated_active_doctors": (
                "Associated active doctors"
            ),
            "departments_count": "{count} department(s)",
            "departments_status_active": "Active",
            "departments_status_inactive": "Inactive",
            "departments_load_failed": (
                "Could not load departments. Check the application log."
            ),
            "departments_associated_doctors_load_failed": (
                "Could not load associated doctors."
            ),
            "departments_no_active_doctors": "No active doctors.",
            "departments_save": "Save department",
            "departments_deactivate_selected": "Deactivate selected",
            "departments_reactivate_selected": "Reactivate selected",
            "departments_clear_form": "Clear form",
            "departments_created": "Department created.",
            "departments_updated": "Department updated.",
            "departments_not_found": (
                "The selected department no longer exists."
            ),
            "departments_duplicate_name": (
                "A department with that name already exists."
            ),
            "departments_save_failed": (
                "Could not save the department. Check the application log."
            ),
            "departments_select_first": "Select a department first.",
            "departments_reactivated": "Department reactivated.",
            "departments_deactivated": "Department deactivated.",
            "departments_status_change_failed": (
                "Could not change department status. Check the application log."
            ),
            "departments_name_required": "Enter a department name.",
            "departments_invalid_id": (
                "The department identifier must be a positive integer."
            ),
            "departments_permission_denied": (
                "You are not permitted to manage departments."
            ),
            "departments_operation_failed": (
                "The department operation could not be completed."
            ),
            "doctors_directory_title": "Doctor directory",
            "doctors_own_profile_title": "My doctor profile",
            "doctors_search_placeholder": "Search by doctor name",
            "doctors_search": "Search directory",
            "doctors_details": "Doctor directory details",
            "doctors_existing_account_id": "Existing Doctor account ID",
            "doctors_active_department_id": "Active department ID",
            "doctors_full_name": "Full name",
            "doctors_specialty": "Specialty",
            "doctors_phone_optional": "Phone (optional)",
            "doctors_save": "Save doctor profile",
            "doctors_deactivate_selected": "Deactivate selected",
            "doctors_reactivate_selected": "Reactivate selected",
            "doctors_clear_form": "Clear form",
            "doctors_count": "{count} doctor(s)",
            "doctors_status_active": "Active",
            "doctors_status_inactive": "Inactive",
            "doctors_department_short": "Department",
            "doctors_load_failed": (
                "Could not load the doctor directory. Check the application log."
            ),
            "doctors_profile_load_failed": (
                "Could not load your profile. Check the application log."
            ),
            "doctors_profile_not_found": (
                "No doctor directory profile is linked to this account."
            ),
            "doctors_created": "Doctor directory entry created.",
            "doctors_updated": "Doctor directory entry updated.",
            "doctors_not_found": (
                "The selected doctor no longer exists."
            ),
            "doctors_account_already_linked": (
                "That account is already linked to a doctor profile."
            ),
            "doctors_save_failed": (
                "Could not save the doctor entry. Check the application log."
            ),
            "doctors_select_first": "Select a doctor first.",
            "doctors_status_change_failed": (
                "Could not change doctor status. Check the application log."
            ),
            "doctors_status_updated": (
                "Doctor profile and linked account status updated."
            ),
            "doctors_name_required": "Enter the doctor's full name.",
            "doctors_specialty_required": "Enter the doctor's specialty.",
            "doctors_linked_active_account_required": (
                "Select an active user account with the Doctor role."
            ),
            "doctors_active_department_required": (
                "Select an active department."
            ),
            "doctors_profile_role_required": (
                "Only a Doctor account can have a doctor profile."
            ),
            "doctors_permission_denied": (
                "You are not permitted to manage this doctor profile."
            ),
            "doctors_operation_failed": (
                "The doctor operation could not be completed."
            ),
            "patients_title": "Patient demographics",
            "patients_care_title": "Patients in my care",
            "patients_search_placeholder": (
                "Search by patient number or name"
            ),
            "patients_search": "Search patients",
            "patients_details": "Demographic details",
            "patients_number": "Patient number",
            "patients_full_name": "Full name",
            "patients_date_of_birth": "Date of birth (YYYY-MM-DD)",
            "patients_sex_optional": "Sex (optional)",
            "patients_phone_optional": "Phone (optional)",
            "patients_address_optional": "Address (optional)",
            "patients_emergency_contact_optional": (
                "Emergency contact (optional)"
            ),
            "patients_save": "Save patient",
            "patients_update_demographics": "Update demographics",
            "patients_deactivate_selected": "Deactivate selected",
            "patients_reactivate_selected": "Reactivate selected",
            "patients_clear_form": "Clear form",
            "patients_count": "{count} patient(s)",
            "patients_status_active": "Active",
            "patients_status_inactive": "Inactive",
            "patients_load_failed": (
                "Could not load patients. Check the application log."
            ),
            "patients_created": "Patient demographics saved.",
            "patients_updated": "Patient demographics updated.",
            "patients_not_found": (
                "The selected patient no longer exists."
            ),
            "patients_duplicate_number": (
                "That patient number is already in use."
            ),
            "patients_save_failed": (
                "Could not save patient demographics. Check the application log."
            ),
            "patients_select_first": "Select a patient first.",
            "patients_status_change_failed": (
                "Could not change patient status. Check the application log."
            ),
            "patients_status_updated": "Patient status updated.",
            "patients_doctor_edit_care_only": (
                "Doctors can edit demographics only for patients in their care."
            ),
            "patients_number_required": "Enter a patient number.",
            "patients_name_required": "Enter the patient's full name.",
            "patients_birth_date_required": "Enter the patient's date of birth.",
            "patients_invalid_birth_date": (
                "Enter the date of birth in YYYY-MM-DD format."
            ),
            "patients_birth_date_in_future": (
                "The date of birth cannot be in the future."
            ),
            "patients_already_deactivated": (
                "The patient is already deactivated."
            ),
            "patients_permission_denied": (
                "You are not permitted to manage these patient demographics."
            ),
            "patients_doctor_profile_required": (
                "A doctor directory profile is required to search patients."
            ),
            "patients_active_doctor_profile_required": (
                "An active doctor directory profile is required to search patients."
            ),
            "patients_operation_failed": (
                "The patient operation could not be completed."
            ),
            "emergency_title": "Emergency intake",
            "emergency_assigned_cases_title": "Assigned emergency cases",
            "emergency_case_number": "Case number",
            "emergency_patient_id": "Patient ID",
            "emergency_arrival_date": "Arrival date (YYYY-MM-DD)",
            "emergency_status_filter": "Status",
            "emergency_search": "Search",
            "emergency_case_intake": "Case intake",
            "emergency_new_case_patient_id_optional": (
                "New case: patient ID (optional)"
            ),
            "emergency_selected_case_patient_id": (
                "Selected case: patient ID to link"
            ),
            "emergency_no_doctor_assigned": "No doctor assigned",
            "emergency_intake_notes_instructions": (
                "Record intake notes (existing note contents are never retrieved here)"
            ),
            "emergency_change_reason": "Change reason",
            "emergency_create_case": "Create case",
            "emergency_link_patient": "Link patient to selected case",
            "emergency_assign_doctor": "Assign / reassign doctor",
            "emergency_update_notes": "Update intake notes",
            "emergency_selected_case_details": "Selected case details",
            "emergency_select_case_admin_details": (
                "Select a case to view administrative details."
            ),
            "emergency_triage_history_title": "Emergency triage history",
            "emergency_select_case_triage_history": (
                "Select a case to view triage history."
            ),
            "emergency_retry_history": "Retry history loading",
            "emergency_triage_reason_required": (
                "Triage change reason (required)"
            ),
            "emergency_triage_reason_missing": (
                "A triage change reason is required."
            ),
            "emergency_save_triage": "Save triage assessment",
            "emergency_outcome_title": "Emergency outcome",
            "emergency_outcome_discharged": "Discharged",
            "emergency_outcome_admitted": "Admitted",
            "emergency_outcome_transferred": "Transferred",
            "emergency_outcome_referred": "Referred",
            "emergency_outcome_deceased": "Deceased",
            "emergency_outcome_other": "Other",
            "emergency_outcome_reason_optional": (
                "Outcome change reason (optional)"
            ),
            "emergency_save_outcome": "Save outcome version",
            "emergency_closure_title": "Closure",
            "emergency_close_case": "Close case",
            "emergency_reopen_closed_case": "Reopen closed case",
            "emergency_assigned_doctor_not_selected": (
                "Assigned doctor: not selected"
            ),
            "emergency_reopen_case": "Reopen case",
            "emergency_status_history_title": "Operational status history",
            "emergency_select_case": "Select a case.",
            "emergency_clinical_history_not_loaded": (
                "Clinical history is not loaded."
            ),
            "emergency_status_history_not_loaded": (
                "Status history is not loaded."
            ),
            "emergency_clinical_history_unavailable": (
                "Clinical history is not available."
            ),
            "emergency_clinical_history_load_failed": (
                "Clinical history could not be loaded. Check the application log."
            ),
            "emergency_status_history_unavailable": (
                "Status history is not available."
            ),
            "emergency_no_outcomes_recorded": "No outcomes recorded.",
            "emergency_outcome_history_record": (
                "Version {version}: {outcome}\n"
                "Explanation: {explanation}\n"
                "Time: {time}"
            ),
            "emergency_no_closures_recorded": "No closures recorded.",
            "emergency_closure_history_record": (
                "Cycle {cycle}, version {version}\n"
                "Summary: {summary}\n"
                "Closed at: {closed_at}"
            ),
            "emergency_no_status_events": "No status events recorded.",
            "emergency_status_history_record": (
                "Sequence {sequence}: {previous} -> {new}\n"
                "Type: {transition}\n"
                "Time: {time}"
            ),
            "emergency_not_available": "Not available",
            "emergency_no_cases_found": "No cases found.",
            "emergency_unlinked": "Unlinked",
            "emergency_not_linked": "Not linked",
            "emergency_unassigned": "Unassigned",
            "emergency_case_list_item": (
                "{case_number}  |  Patient: {patient}  |  "
                "Doctor: {doctor}  |  {status}\n{arrival}"
            ),
            "emergency_loading_case_details": (
                "Loading emergency case details..."
            ),
            "emergency_loading_triage_history": (
                "Loading triage history..."
            ),
            "emergency_triage_access_unavailable": (
                "Triage access is not available for this case."
            ),
            "emergency_case_unavailable": "The case is not available.",
            "emergency_case_load_failed": (
                "Emergency case could not be loaded. Check the application log."
            ),
            "emergency_no_triage_history": (
                "No triage history is available."
            ),
            "emergency_case_not_found": "The case no longer exists.",
            "emergency_assigned_doctor_verified": (
                "Assigned doctor: {doctor} (activity is verified by Service)"
            ),
            "emergency_case_details": (
                "Case: {case_number}\n"
                "Patient ID: {patient_id}\n"
                "Assigned doctor ID: {doctor_id}\n"
                "Status: {status}\n"
                "Arrival: {arrival}"
            ),
            "emergency_case_selected": "Selected {case_number}.",
            "emergency_triage_history_load_failed": (
                "Triage history could not be loaded. Check the application log."
            ),
            "emergency_triage_closed_case": (
                "A new triage assessment cannot be added to a closed case."
            ),
            "emergency_invalid_triage_category": (
                "Select a valid triage category."
            ),
            "emergency_triage_saved_history_refresh_failed": (
                "Assessment saved, but history could not be refreshed."
            ),
            "emergency_triage_save_failed": (
                "Triage assessment could not be saved. Check the application log."
            ),
            "emergency_triage_result_unconfirmed": (
                "Triage assessment outcome could not be confirmed. "
                "Refresh history before trying again."
            ),
            "emergency_triage_saved_display_failed": (
                "Triage assessment was saved, but the result could not "
                "be displayed. Check the application log."
            ),
            "emergency_triage_saved": "Triage assessment saved.",
            "emergency_other_outcome_explanation_required": (
                "An explanation is required for Other."
            ),
            "emergency_clinical_outcome_access_unavailable": (
                "Clinical outcome access is not available."
            ),
            "emergency_outcome_save_failed": (
                "Outcome could not be saved. Check the application log."
            ),
            "emergency_outcome_result_unconfirmed": (
                "Outcome result could not be confirmed. Refresh the case before retrying."
            ),
            "emergency_outcome_saved": "Outcome version saved.",
            "emergency_confirmation_token": "YES",
            "emergency_confirmation_instruction": (
                "Type {token} to confirm."
            ),
            "emergency_confirm_title": "Confirm",
            "emergency_closure_summary_required": (
                "Closure summary is required."
            ),
            "emergency_case_already_closed": "This case is already closed.",
            "emergency_close_confirmation": "Close this emergency case?",
            "emergency_case_closed": "Emergency case closed.",
            "emergency_case_closure_access_unavailable": (
                "Case closure access is not available."
            ),
            "emergency_case_close_failed": (
                "Case could not be closed. Check the application log."
            ),
            "emergency_case_closure_unconfirmed": (
                "Case closure could not be confirmed. Refresh the case."
            ),
            "emergency_reopen_reason_required": (
                "Reopening reason is required."
            ),
            "emergency_only_closed_case_reopen": (
                "Only a closed emergency case can be reopened."
            ),
            "emergency_reopen_confirmation": (
                "Reopen this emergency case?"
            ),
            "emergency_case_reopened": "Emergency case reopened.",
            "emergency_case_reopening_access_unavailable": (
                "Case reopening access is not available."
            ),
            "emergency_case_reopen_failed": (
                "Case could not be reopened. Check the application log."
            ),
            "emergency_case_reopen_unconfirmed": (
                "Case reopening could not be confirmed. Refresh the case."
            ),
            "emergency_triage_red": "RED — Critical",
            "emergency_triage_orange": "ORANGE — Very Urgent",
            "emergency_triage_yellow": "YELLOW — Urgent",
            "emergency_triage_green": "GREEN — Less Urgent",
            "emergency_triage_blue": "BLUE — Non-Urgent",
            "emergency_migration_baseline": "Migration Baseline",
            "emergency_application_event": "Application Event",
            "emergency_triage_history_record": (
                "Sequence: {sequence}\n"
                "Previous: {previous}\n"
                "New: {new}\n"
                "Reason: {reason}\n"
                "Event time: {event_time}\n"
                "Origin: {origin}"
            ),
            "emergency_status_open": "Open",
            "emergency_status_in_treatment": "In Treatment",
            "emergency_status_closed": "Closed",
            "emergency_status_unknown": "Unknown status",
            "emergency_transition_status_changed": "Status changed",
            "emergency_transition_reopened": "Reopened",
            "emergency_transition_unknown": "Status event",
            "emergency_active_doctor_profile_required": (
                "An active doctor profile is required."
            ),
            "emergency_doctor_case_scope": (
                "Doctors may search only their own assigned cases."
            ),
            "emergency_admin_reopen_permission_denied": (
                "Only an Admin may reopen an emergency case."
            ),
            "emergency_permission_denied": (
                "You are not permitted to perform this emergency operation."
            ),
            "emergency_patient_not_found": (
                "The selected patient does not exist."
            ),
            "emergency_notes_case_closed": (
                "Intake notes cannot be updated after the case is closed."
            ),
            "emergency_triage_case_not_open": (
                "Triage can only be updated while the case is open."
            ),
            "emergency_triage_unchanged": (
                "The new triage category matches the current category."
            ),
            "emergency_invalid_outcome": (
                "Select a supported emergency outcome."
            ),
            "emergency_outcome_case_closed": (
                "Outcome cannot be updated for a closed case."
            ),
            "emergency_case_not_ready_to_close": (
                "Only an open In Treatment case can be closed."
            ),
            "emergency_reopen_requires_doctor": (
                "A responsible doctor is required to reopen a case."
            ),
            "emergency_case_number_required": "Enter a case number.",
            "emergency_invalid_arrival_date": (
                "Enter the arrival date in YYYY-MM-DD format."
            ),
            "emergency_selected_doctor_inactive": (
                "The selected doctor is not active."
            ),
            "emergency_doctor_account_inactive": (
                "The selected doctor's account is not active."
            ),
            "emergency_change_reason_required": (
                "A non-empty change reason is required."
            ),
            "emergency_positive_integer": (
                "{field} must contain a positive integer."
            ),
            "emergency_id_field": "ID field",
            "emergency_doctor_id": "Doctor ID",
            "emergency_case_id": "Case ID",
            "emergency_patient_id_required": "Patient ID is required.",
            "emergency_case_created": (
                "Created emergency case {case_number}."
            ),
            "emergency_patient_linked": "Patient linked.",
            "emergency_select_active_doctor": (
                "Select an active doctor before assigning."
            ),
            "emergency_doctor_assignment_saved": (
                "Doctor assignment saved."
            ),
            "emergency_intake_notes_updated": "Intake notes updated.",
            "emergency_select_case_first": "Select a case first.",
            "emergency_operation_failed": (
                "The emergency operation could not be completed."
            ),
        },
        "ar": {
            "app_name": "نظام إدارة المستشفى",
            "app_short_name": "HMS",
            "dashboard_search_placeholder": "ابحث في مساحات العمل",
            "dashboard_search_label": "بحث",
            "dashboard_role_owner": "المالك",
            "dashboard_quick_actions": "إجراءات سريعة",
            "dashboard_stat_active_doctors": "الأطباء النشطون",
            "dashboard_stat_active_doctors_caption": "المتاحون حاليًا",
            "dashboard_stat_appointments_today": "مواعيد اليوم",
            "dashboard_stat_appointments_today_caption": "المجدولة لهذا اليوم",
            "dashboard_stat_open_emergencies": "الحالات الطارئة المفتوحة",
            "dashboard_stat_open_emergencies_caption": "بانتظار الإغلاق",
            "dashboard_stat_patients_caption": "المرضى المسجلون",
            "overview": "نظرة عامة",
            "welcome": "مرحبًا، {username}",
            "workspace_hint": "مساحة عمل {role}  •  اختر مساحة للمتابعة",
            "workspaces": "مساحات العمل",
            "settings": "الإعدادات",
            "sign_out": "تسجيل الخروج",
            "open_workspace": "فتح مساحة العمل",
            "coming_soon": "متاح قريبًا",
            "language": "اللغة",
            "appearance": "المظهر",
            "english": "English",
            "arabic": "العربية",
            "light_mode": "الوضع النهاري",
            "dark_mode": "الوضع الليلي",
            "save": "حفظ",
            "settings_saved": "تم حفظ الإعدادات.",
            "administrative_notice": (
                "الصلاحيات الإدارية لا تشمل محتوى السجلات الطبية."
            ),
            "secure_sign_in": "تسجيل دخول آمن للموظفين",
            "username": "اسم المستخدم",
            "password": "كلمة المرور",
            "sign_in": "تسجيل الدخول",
            "invalid_credentials": "اسم المستخدم أو كلمة المرور غير صحيحة.",
            "stat_patients": "المرضى",
            "stat_doctors": "الأطباء",
            "stat_departments": "الأقسام",
            "stat_appointments": "المواعيد",
            "stat_emergency": "الطوارئ",
            "database_connected": "قاعدة البيانات متصلة",
            "database_unavailable": "حالة قاعدة البيانات غير متاحة",
            "owner_setup": "إعداد حساب المالك الأول",
            "feature_manage_users_title": "حسابات الموظفين",
            "feature_departments_title": "الأقسام",
            "feature_doctors_title": "دليل الأطباء",
            "feature_patients_title": "بيانات المرضى",
            "feature_appointments_title": "المواعيد",
            "feature_emergency_intake_title": "استقبال الحالات الطارئة",
            "feature_audit_title": "سجل التدقيق",
            "feature_schedule_title": "جدولي",
            "feature_doctor_profile_title": "ملفي كطبيب",
            "feature_medical_records_title": "السجلات الطبية",
            "feature_emergency_cases_title": "الحالات الطارئة المعيّنة",
            "feature_assignments_title": "تعيينات الرعاية",
            "feature_manage_users_description": "إنشاء حسابات الموظفين وتحديد أدوارهم.",
            "feature_departments_description": "إدارة أقسام المستشفى.",
            "feature_doctors_description": "إدارة دليل الأطباء وتوزيع الأقسام.",
            "feature_patients_description": "إدارة بيانات المرضى الأساسية وبيانات الاتصال.",
            "feature_appointments_description": "إدارة جدولة المواعيد.",
            "feature_emergency_intake_description": "إدارة بيانات استقبال الحالات الطارئة.",
            "feature_audit_description": "مراجعة بيانات التدقيق الأمنية والإدارية.",
            "feature_schedule_description": "عرض جدول مواعيدك.",
            "feature_doctor_profile_description": "عرض ملفك في دليل الأطباء.",
            "feature_patients_description_doctor": "الوصول إلى المرضى المرتبطين بمسؤوليات رعايتك فقط.",
            "feature_medical_records_description": "إنشاء السجلات السريرية للمرضى الذين تتولى رعايتهم وعرضها وتعديلها.",
            "feature_emergency_cases_description": "عرض الحالات المعيّنة وتحديث بيانات استقبالها.",
            "feature_assignments_description": "تعيين الأطباء للمرضى وإنهاء التعيينات.",
            "back_to_dashboard": "العودة إلى لوحة التحكم",
            "assignments_description": "ربط الأطباء النشطين بالمرضى النشطين وإدارة سجل تعيينات الرعاية.",
            "assignments_doctors": "الأطباء النشطون",
            "assignments_patients": "المرضى النشطون",
            "assignments_doctor_search": "البحث عن طبيب بالاسم",
            "assignments_patient_search": "البحث عن مريض بالاسم أو الرقم",
            "assignments_search": "بحث",
            "assignments_no_doctors": "لم يتم العثور على أطباء نشطين.",
            "assignments_no_patients": "لم يتم العثور على مرضى نشطين.",
            "assignments_selected_doctor": "الطبيب المحدد: {name}",
            "assignments_selected_patient": "المريض المحدد: {name}",
            "assignments_select_doctor": "اختر طبيبًا نشطًا.",
            "assignments_select_patient": "اختر مريضًا نشطًا.",
            "assignments_assign": "تعيين الطبيب للمريض",
            "assignments_created": "تم إنشاء تعيين الرعاية.",
            "assignments_create_failed": "تعذر إنشاء تعيين الرعاية.",
            "assignments_history": "سجل التعيينات",
            "assignments_status_filter": "الحالة",
            "assignments_filter_active": "نشط",
            "assignments_filter_ended": "منتهٍ",
            "assignments_filter_all": "الكل",
            "assignments_filter_doctor": "تصفية حسب الطبيب المحدد",
            "assignments_filter_patient": "تصفية حسب المريض المحدد",
            "assignments_no_records": "لا توجد تعيينات رعاية.",
            "assignments_doctor_label": "الطبيب",
            "assignments_patient_label": "المريض",
            "assignments_patient_number": "رقم المريض",
            "assignments_assigned_date": "تاريخ التعيين",
            "assignments_ended_date": "تاريخ الانتهاء",
            "assignments_active_status": "تعيين نشط",
            "assignments_end_reason": "سبب الإنهاء (اختياري)",
            "assignments_end": "إنهاء التعيين",
            "assignments_end_confirm_title": "إنهاء تعيين الرعاية",
            "assignments_end_confirm": (
                "هل تريد إنهاء التعيين بين {doctor} و{patient}؟ "
                "سيتم إنهاء التعيين ولن يُحذف، وسيُحتفظ بسجله."
            ),
            "assignments_confirm_action": "إنهاء التعيين",
            "assignments_cancel": "إلغاء",
            "assignments_select_record": "اختر تعيينًا أولًا.",
            "assignments_already_ended": "هذا التعيين منتهٍ بالفعل.",
            "assignments_ended_success": "تم إنهاء التعيين مع الاحتفاظ بسجله.",
            "assignments_record_not_found": "التعيين المحدد لم يعد متاحًا.",
            "assignments_select_both": "اختر طبيبًا ومريضًا.",
            "assignments_load_doctors_error": "تعذر تحميل الأطباء النشطين.",
            "assignments_load_patients_error": "تعذر تحميل المرضى النشطين.",
            "assignments_load_error": "تعذر تحميل سجل التعيينات.",
            "assignments_related_load_error": "تعذر تحميل بيانات الطبيب أو المريض.",
            "assignments_storage_error": "خدمة تخزين التعيينات غير متاحة مؤقتًا.",
            "assignments_page_range": "{first}-{last} من {total}",
            "assignments_previous": "السابق",
            "assignments_next": "التالي",
            "user_management_title": "إنشاء حساب موظف",
            "user_management_card_title": "حساب موظف عادي",
            "user_management_description": (
                "لا يمكن إنشاء حساب المالك من هنا. تُقبل أسماء المستخدمين "
                "والنصوص باللغة العربية."
            ),
            "user_management_temporary_password": (
                "كلمة مرور مؤقتة (12 حرفًا على الأقل)"
            ),
            "user_management_role_admin": "مسؤول",
            "user_management_role_doctor": "طبيب",
            "user_management_role_receptionist": "موظف استقبال",
            "user_management_create_account": "إنشاء الحساب",
            "user_management_username_required": "أدخل اسم المستخدم.",
            "user_management_password_too_short": (
                "يجب ألا تقل كلمة المرور عن 12 حرفًا."
            ),
            "user_management_permission_denied": (
                "ليس لديك صلاحية إنشاء هذا الحساب."
            ),
            "user_management_username_in_use": (
                "اسم المستخدم مستخدم بالفعل."
            ),
            "user_management_save_failed": (
                "تعذر حفظ الحساب. راجع سجل التطبيق."
            ),
            "user_management_account_created": (
                "تم إنشاء حساب «{username}». رقم المستخدم: {user_id}."
            ),
            "audit_title": "سجل التدقيق",
            "audit_back_to_dashboard": "العودة إلى لوحة التحكم",
            "audit_description": (
                "مراجعة بيانات أحداث الأمان والإدارة للقراءة فقط."
            ),
            "audit_filters": "عوامل تصفية سجل التدقيق",
            "audit_action": "الإجراء",
            "audit_all_actions": "كل الإجراءات",
            "audit_entity_type_placeholder": "نوع العنصر (اختياري)",
            "audit_user_id_placeholder": "معرّف المستخدم (اختياري)",
            "audit_from_date": "من تاريخ (YYYY-MM-DD، شامل)",
            "audit_to_date": "إلى تاريخ (YYYY-MM-DD، شامل)",
            "audit_hide_routine_access": "إخفاء أحداث الوصول الاعتيادية",
            "audit_search": "بحث",
            "audit_reset": "إعادة ضبط",
            "audit_selected_details": "تفاصيل الحدث المحدد",
            "audit_select_entry": "اختر حدثًا لعرض تفاصيله.",
            "audit_permission_denied": "ليست لديك صلاحية عرض سجل التدقيق.",
            "audit_operation_failed": "تعذر إكمال عملية سجل التدقيق.",
            "audit_loaded": "تم تحميل سجل التدقيق.",
            "audit_no_entries": "لا توجد أحداث تدقيق تطابق عوامل التصفية.",
            "audit_entry_summary": (
                "{occurred_at} · معرّف المستخدم {user_id} · {action} · "
                "{entity_type} · معرّف العنصر {entity_id}"
            ),
            "audit_system_user": "النظام",
            "audit_not_available": "غير متاح",
            "audit_invalid_user_id": "أدخل معرّف مستخدم موجبًا باستخدام الأرقام الإنجليزية.",
            "audit_invalid_date": "أدخل تواريخ صحيحة بالتنسيق YYYY-MM-DD باستخدام الأرقام الإنجليزية.",
            "audit_invalid_input": "تحقق من عوامل التصفية المدخلة ثم حاول مرة أخرى.",
            "audit_page_range": "{first}-{last} من {total}",
            "audit_previous": "السابق",
            "audit_next": "التالي",
            "medical_records_description": (
                "إنشاء السجلات السريرية للمرضى الذين تتولى رعايتهم ومراجعتها وتعديلها."
            ),
            "medical_records_patients": "المرضى الذين أتولى رعايتهم",
            "medical_records_patient_search": "ابحث عن المرضى بالاسم أو الرقم",
            "medical_records_search": "بحث",
            "medical_records_no_patients": "لم يتم العثور على مرضى نشطين ضمن نطاق رعايتك.",
            "medical_records_records": "السجلات الطبية",
            "medical_records_all_types": "كل أنواع السجلات",
            "medical_records_from_date": "من تاريخ (YYYY-MM-DD، شامل)",
            "medical_records_to_date": "إلى تاريخ (YYYY-MM-DD، شامل)",
            "medical_records_select_patient": "اختر مريضًا لعرض سجلاته.",
            "medical_records_selected_patient": "المريض المحدد: {name} · {number}",
            "medical_records_viewer": "السجل المحدد · للقراءة فقط",
            "medical_records_new": "سجل جديد",
            "medical_records_type_diagnosis": "التشخيص",
            "medical_records_type_progress_note": "ملاحظة متابعة",
            "medical_records_type_treatment_plan": "خطة العلاج",
            "medical_records_type_prescription": "وصفة طبية",
            "medical_records_type_lab_result": "نتيجة فحص مخبري",
            "medical_records_type_other": "أخرى",
            "medical_records_appointment_optional": "معرّف الموعد (اختياري)",
            "medical_records_create": "إنشاء سجل طبي",
            "medical_records_amend": "تعديل السجل المحدد",
            "medical_records_history": "السجل السابق",
            "medical_records_amended_label": "معدّل",
            "medical_records_load_failed": "تعذر تحميل السجلات الطبية. راجع سجل التطبيق.",
            "medical_records_ready": "تم تحميل قائمة المرضى.",
            "medical_records_record_unavailable": "السجل المحدد لم يعد متاحًا.",
            "medical_records_record_loaded": "تم تحميل السجل الطبي.",
            "medical_records_new_record_ready": "أدخل تفاصيل السجل الجديد.",
            "medical_records_save_amendment": "حفظ التعديل",
            "medical_records_amendment_ready": "عدّل تفاصيل السجل ثم احفظ التغيير.",
            "medical_records_created": "تم إنشاء السجل الطبي.",
            "medical_records_amended": "تم تعديل السجل الطبي مع الاحتفاظ بالنسخة السابقة في السجل.",
            "medical_records_select_record": "اختر سجلًا طبيًا أولًا.",
            "medical_records_no_records": "لا توجد سجلات طبية تطابق عوامل التصفية.",
            "medical_records_no_history": "لا توجد نسخ سابقة.",
            "medical_records_history_loaded": "تم تحميل النسخ السابقة.",
            "medical_records_invalid_date": "أدخل التواريخ بالتنسيق YYYY-MM-DD.",
            "medical_records_invalid_date_range": "يجب ألا يسبق تاريخ البداية تاريخ النهاية.",
            "medical_records_invalid_appointment_id": "أدخل معرّف موعد صحيحًا وموجبًا.",
            "medical_records_invalid_type": "اختر نوعًا صالحًا للسجل الطبي.",
            "medical_records_content_required": "أدخل محتوى السجل الطبي.",
            "medical_records_content_too_long": "يجب ألا يتجاوز محتوى السجل الطبي 10000 حرف.",
            "medical_records_unchanged": "لا توجد تغييرات لحفظها في السجل.",
            "medical_records_appointment_mismatch": "يجب أن يكون الموعد مرتبطًا بهذا المريض والطبيب.",
            "medical_records_permission_denied": "ليست لديك صلاحية الوصول إلى هذا السجل الطبي.",
            "medical_records_invalid_input": "تحقق من البيانات المدخلة ثم حاول مرة أخرى.",
            "medical_records_operation_failed": "تعذر إكمال عملية السجل الطبي.",
            "medical_records_confirm_title": "تأكيد تعديل السجل الطبي",
            "medical_records_confirm_amend": (
                "هل تريد حفظ هذه التغييرات؟ ستُحفظ النسخة السابقة في سجل التعديلات."
            ),
            "medical_records_confirm_action": "حفظ التعديل",
            "medical_records_cancel": "إلغاء",
            "medical_records_page_range": "{first}-{last} من {total}",
            "medical_records_previous": "السابق",
            "medical_records_next": "التالي",
            "appointments_schedule_title": "جدولي",
            "appointments_title": "المواعيد",
            "appointments_patient_id": "رقم المريض",
            "appointments_doctor_id": "رقم الطبيب",
            "appointments_from_datetime": (
                "من (ISO 8601 مع المنطقة الزمنية)"
            ),
            "appointments_to_datetime": (
                "إلى (ISO 8601 مع المنطقة الزمنية)"
            ),
            "appointments_status_filter": "حالة الموعد",
            "appointments_search": "بحث",
            "appointments_previous": "السابق",
            "appointments_next": "التالي",
            "appointments_page_range": "{first}-{last} من {total}",
            "appointments_details": "تفاصيل الموعد",
            "appointments_start_datetime": (
                "وقت البدء (ISO 8601 مع المنطقة الزمنية، مثال: "
                "2030-01-02T10:00:00Z)"
            ),
            "appointments_duration": "المدة بالدقائق (الافتراضي 30)",
            "appointments_cancellation_reason": (
                "سبب الإلغاء (مطلوب عند اختيار {status})"
            ),
            "appointments_cancellation_reason_label": "سبب الإلغاء",
            "appointments_select_status": "اختر حالة",
            "appointments_apply_status": "تطبيق تغيير الحالة",
            "appointments_create": "إنشاء موعد",
            "appointments_reschedule": "إعادة جدولة الموعد المحدد",
            "appointments_load_failed": (
                "تعذر تحميل المواعيد. راجع سجل التطبيق."
            ),
            "appointments_patient_short": "المريض",
            "appointments_doctor_short": "الطبيب",
            "appointments_no_results": "لا توجد مواعيد.",
            "appointments_selected": "تم تحديد الموعد رقم {appointment_id}.",
            "appointments_created": "تم إنشاء الموعد.",
            "appointments_not_found": "الموعد المحدد لم يعد موجودًا.",
            "appointments_rescheduled": "تمت إعادة جدولة الموعد.",
            "appointments_select_first": "اختر موعدًا أولًا.",
            "appointments_select_transition": (
                "اختر انتقالًا متاحًا لحالة الموعد."
            ),
            "appointments_transition_failed": (
                "تعذر تطبيق تغيير حالة الموعد. راجع سجل التطبيق."
            ),
            "appointments_status_changed": (
                "تم تغيير حالة الموعد إلى {status}."
            ),
            "appointments_transitions_load_failed": (
                "تعذر تحميل انتقالات الحالة المتاحة. راجع سجل التطبيق."
            ),
            "appointments_no_transitions": "لا توجد انتقالات متاحة",
            "appointments_positive_integer": (
                "يجب أن تكون قيمة {field} عددًا صحيحًا موجبًا."
            ),
            "appointments_permission_denied": (
                "ليست لديك صلاحية تنفيذ إجراء الموعد هذا."
            ),
            "appointments_invalid_date_range": (
                "يجب أن يكون تاريخ ووقت البداية قبل تاريخ ووقت النهاية."
            ),
            "appointments_duration_too_large": (
                "مدة الموعد المطلوبة طويلة جدًا."
            ),
            "appointments_terminal_reschedule": (
                "لا يمكن إعادة جدولة موعد مكتمل أو مغلق؛ أنشئ موعدًا جديدًا."
            ),
            "appointments_cancellation_reason_required": (
                "يجب إدخال سبب الإلغاء."
            ),
            "appointments_cancel_workflow": (
                "استخدم إجراء الإلغاء لإلغاء الموعد."
            ),
            "appointments_patient_not_found": "المريض المحدد غير موجود.",
            "appointments_patient_inactive": (
                "يجب أن يكون المريض نشطًا لإنشاء الموعد."
            ),
            "appointments_doctor_not_found": "الطبيب المحدد غير موجود.",
            "appointments_doctor_inactive": (
                "يجب أن يكون حساب الطبيب نشطًا لإنشاء الموعد."
            ),
            "appointments_overlap": (
                "لدى الطبيب موعد نشط آخر يتداخل مع هذا الموعد."
            ),
            "appointments_invalid_datetime": (
                "أدخل تاريخًا ووقتًا صالحين بتنسيق ISO 8601 مع منطقة زمنية "
                "للحقل {field}."
            ),
            "appointments_timezone_required": (
                "أضف المنطقة الزمنية إلى الحقل {field}."
            ),
            "appointments_required_field": "الحقل {field} مطلوب.",
            "appointments_invalid_status": "اختر حالة موعد صحيحة.",
            "appointments_unknown_status": "حالة الموعد الحالية غير معروفة.",
            "appointments_invalid_request": (
                "تعذر تنفيذ طلب الموعد."
            ),
            "appointments_field": "الحقل",
            "appointments_status_scheduled": "مجدول",
            "appointments_status_confirmed": "مؤكد",
            "appointments_status_checked_in": "تم تسجيل الحضور",
            "appointments_status_in_progress": "جارٍ",
            "appointments_status_completed": "مكتمل",
            "appointments_status_cancelled": "ملغي",
            "appointments_status_no_show": "لم يحضر",
            "directories_back_to_dashboard": "العودة إلى لوحة التحكم",
            "directories_previous": "السابق",
            "directories_next": "التالي",
            "directories_zero_results": "0 نتيجة",
            "directories_page_range": "{first}-{last} من {total}",
            "directories_positive_integer": (
                "يجب أن يكون {field} عددًا صحيحًا موجبًا."
            ),
            "directories_field_department_id": "معرّف القسم",
            "directories_field_user_id": "معرّف المستخدم",
            "departments_title": "الأقسام",
            "departments_details": "تفاصيل القسم",
            "departments_exact_name": "اسم القسم بالكامل",
            "departments_search": "بحث",
            "departments_name": "الاسم",
            "departments_description": "الوصف",
            "departments_associated_active_doctors": (
                "الأطباء النشطون المرتبطون بالقسم"
            ),
            "departments_count": "عدد الأقسام: {count}",
            "departments_status_active": "نشط",
            "departments_status_inactive": "غير نشط",
            "departments_load_failed": (
                "تعذر تحميل الأقسام. راجع سجل التطبيق."
            ),
            "departments_associated_doctors_load_failed": (
                "تعذر تحميل الأطباء المرتبطين بالقسم."
            ),
            "departments_no_active_doctors": "لا يوجد أطباء نشطون.",
            "departments_save": "حفظ القسم",
            "departments_deactivate_selected": "إلغاء تنشيط المحدد",
            "departments_reactivate_selected": "إعادة تنشيط المحدد",
            "departments_clear_form": "مسح النموذج",
            "departments_created": "تم إنشاء القسم.",
            "departments_updated": "تم تحديث القسم.",
            "departments_not_found": "القسم المحدد لم يعد موجودًا.",
            "departments_duplicate_name": "يوجد قسم بهذا الاسم بالفعل.",
            "departments_save_failed": (
                "تعذر حفظ القسم. راجع سجل التطبيق."
            ),
            "departments_select_first": "اختر قسمًا أولًا.",
            "departments_reactivated": "تمت إعادة تنشيط القسم.",
            "departments_deactivated": "تم إلغاء تنشيط القسم.",
            "departments_status_change_failed": (
                "تعذر تغيير حالة القسم. راجع سجل التطبيق."
            ),
            "departments_name_required": "أدخل اسم القسم.",
            "departments_invalid_id": (
                "يجب أن يكون معرّف القسم عددًا صحيحًا موجبًا."
            ),
            "departments_permission_denied": (
                "ليست لديك صلاحية إدارة الأقسام."
            ),
            "departments_operation_failed": (
                "تعذر إكمال إجراء القسم."
            ),
            "doctors_directory_title": "دليل الأطباء",
            "doctors_own_profile_title": "ملفي كطبيب",
            "doctors_search_placeholder": "البحث عن طبيب بالاسم",
            "doctors_search": "بحث في الدليل",
            "doctors_details": "تفاصيل دليل الأطباء",
            "doctors_existing_account_id": "معرّف حساب الطبيب الموجود",
            "doctors_active_department_id": "معرّف القسم النشط",
            "doctors_full_name": "الاسم الكامل",
            "doctors_specialty": "التخصص",
            "doctors_phone_optional": "رقم الهاتف (اختياري)",
            "doctors_save": "حفظ ملف الطبيب",
            "doctors_deactivate_selected": "إلغاء تنشيط المحدد",
            "doctors_reactivate_selected": "إعادة تنشيط المحدد",
            "doctors_clear_form": "مسح النموذج",
            "doctors_count": "عدد الأطباء: {count}",
            "doctors_status_active": "نشط",
            "doctors_status_inactive": "غير نشط",
            "doctors_department_short": "القسم",
            "doctors_load_failed": (
                "تعذر تحميل دليل الأطباء. راجع سجل التطبيق."
            ),
            "doctors_profile_load_failed": (
                "تعذر تحميل ملفك. راجع سجل التطبيق."
            ),
            "doctors_profile_not_found": (
                "لا يوجد ملف طبيب مرتبط بهذا الحساب."
            ),
            "doctors_created": "تم إنشاء سجل الطبيب.",
            "doctors_updated": "تم تحديث سجل الطبيب.",
            "doctors_not_found": "الطبيب المحدد لم يعد موجودًا.",
            "doctors_account_already_linked": (
                "هذا الحساب مرتبط بالفعل بملف طبيب."
            ),
            "doctors_save_failed": (
                "تعذر حفظ سجل الطبيب. راجع سجل التطبيق."
            ),
            "doctors_select_first": "اختر طبيبًا أولًا.",
            "doctors_status_change_failed": (
                "تعذر تغيير حالة الطبيب. راجع سجل التطبيق."
            ),
            "doctors_status_updated": (
                "تم تحديث حالة ملف الطبيب والحساب المرتبط به."
            ),
            "doctors_name_required": "أدخل الاسم الكامل للطبيب.",
            "doctors_specialty_required": "أدخل تخصص الطبيب.",
            "doctors_linked_active_account_required": (
                "اختر حسابًا نشطًا بدور طبيب."
            ),
            "doctors_active_department_required": (
                "اختر قسمًا نشطًا."
            ),
            "doctors_profile_role_required": (
                "يجب أن يكون الحساب لطبيب لربطه بملف طبيب."
            ),
            "doctors_permission_denied": (
                "ليست لديك صلاحية إدارة ملف هذا الطبيب."
            ),
            "doctors_operation_failed": (
                "تعذر إكمال إجراء الطبيب."
            ),
            "patients_title": "البيانات الديموغرافية للمرضى",
            "patients_care_title": "المرضى الذين أتابعهم",
            "patients_search_placeholder": (
                "ابحث برقم المريض أو اسمه"
            ),
            "patients_search": "بحث عن المرضى",
            "patients_details": "البيانات الديموغرافية",
            "patients_number": "رقم المريض",
            "patients_full_name": "الاسم الكامل",
            "patients_date_of_birth": "تاريخ الميلاد (YYYY-MM-DD)",
            "patients_sex_optional": "الجنس (اختياري)",
            "patients_phone_optional": "رقم الهاتف (اختياري)",
            "patients_address_optional": "العنوان (اختياري)",
            "patients_emergency_contact_optional": (
                "جهة اتصال الطوارئ (اختياري)"
            ),
            "patients_save": "حفظ بيانات المريض",
            "patients_update_demographics": "تحديث البيانات الديموغرافية",
            "patients_deactivate_selected": "إلغاء تنشيط المحدد",
            "patients_reactivate_selected": "إعادة تنشيط المحدد",
            "patients_clear_form": "مسح النموذج",
            "patients_count": "عدد المرضى: {count}",
            "patients_status_active": "نشط",
            "patients_status_inactive": "غير نشط",
            "patients_load_failed": (
                "تعذر تحميل المرضى. راجع سجل التطبيق."
            ),
            "patients_created": "تم حفظ بيانات المريض.",
            "patients_updated": "تم تحديث بيانات المريض.",
            "patients_not_found": "المريض المحدد لم يعد موجودًا.",
            "patients_duplicate_number": "رقم المريض مستخدم بالفعل.",
            "patients_save_failed": (
                "تعذر حفظ بيانات المريض. راجع سجل التطبيق."
            ),
            "patients_select_first": "اختر مريضًا أولًا.",
            "patients_status_change_failed": (
                "تعذر تغيير حالة المريض. راجع سجل التطبيق."
            ),
            "patients_status_updated": "تم تحديث حالة المريض.",
            "patients_doctor_edit_care_only": (
                "يمكن للطبيب تعديل بيانات المرضى الذين يتابعهم فقط."
            ),
            "patients_number_required": "أدخل رقم المريض.",
            "patients_name_required": "أدخل الاسم الكامل للمريض.",
            "patients_birth_date_required": "أدخل تاريخ ميلاد المريض.",
            "patients_invalid_birth_date": (
                "أدخل تاريخ الميلاد بالتنسيق YYYY-MM-DD."
            ),
            "patients_birth_date_in_future": (
                "لا يمكن أن يكون تاريخ الميلاد في المستقبل."
            ),
            "patients_already_deactivated": (
                "تم إلغاء تنشيط المريض بالفعل."
            ),
            "patients_permission_denied": (
                "ليست لديك صلاحية إدارة البيانات الديموغرافية لهؤلاء المرضى."
            ),
            "patients_doctor_profile_required": (
                "يلزم وجود ملف طبيب للبحث عن المرضى."
            ),
            "patients_active_doctor_profile_required": (
                "يلزم وجود ملف طبيب نشط للبحث عن المرضى."
            ),
            "patients_operation_failed": (
                "تعذر إكمال إجراء المريض."
            ),
            "emergency_title": "استقبال الحالات الطارئة",
            "emergency_assigned_cases_title": "الحالات الطارئة المسندة إليّ",
            "emergency_case_number": "رقم الحالة",
            "emergency_patient_id": "معرّف المريض",
            "emergency_arrival_date": "تاريخ الوصول (YYYY-MM-DD)",
            "emergency_status_filter": "الحالة",
            "emergency_search": "بحث",
            "emergency_case_intake": "استقبال الحالة",
            "emergency_new_case_patient_id_optional": (
                "حالة جديدة: معرّف المريض (اختياري)"
            ),
            "emergency_selected_case_patient_id": (
                "الحالة المحددة: معرّف المريض لربطه"
            ),
            "emergency_no_doctor_assigned": "لا يوجد طبيب مسند",
            "emergency_intake_notes_instructions": (
                "دوّن ملاحظات الاستقبال (لا يتم جلب محتوى الملاحظات السابقة هنا)"
            ),
            "emergency_change_reason": "سبب التغيير",
            "emergency_create_case": "إنشاء حالة",
            "emergency_link_patient": "ربط المريض بالحالة المحددة",
            "emergency_assign_doctor": "إسناد الطبيب أو إعادة إسناده",
            "emergency_update_notes": "تحديث ملاحظات الاستقبال",
            "emergency_selected_case_details": "تفاصيل الحالة المحددة",
            "emergency_select_case_admin_details": (
                "اختر حالة لعرض التفاصيل الإدارية."
            ),
            "emergency_triage_history_title": "سجل فرز الطوارئ",
            "emergency_select_case_triage_history": (
                "اختر حالة لعرض سجل الفرز."
            ),
            "emergency_retry_history": "إعادة محاولة تحميل السجل",
            "emergency_triage_reason_required": (
                "سبب تغيير الفرز (مطلوب)"
            ),
            "emergency_triage_reason_missing": (
                "سبب تغيير الفرز مطلوب."
            ),
            "emergency_save_triage": "حفظ تقييم الفرز",
            "emergency_outcome_title": "نتيجة الحالة الطارئة",
            "emergency_outcome_discharged": "خروج",
            "emergency_outcome_admitted": "إدخال إلى المستشفى",
            "emergency_outcome_transferred": "تحويل",
            "emergency_outcome_referred": "إحالة",
            "emergency_outcome_deceased": "وفاة",
            "emergency_outcome_other": "أخرى",
            "emergency_outcome_reason_optional": (
                "سبب تغيير النتيجة (اختياري)"
            ),
            "emergency_save_outcome": "حفظ إصدار النتيجة",
            "emergency_closure_title": "إغلاق الحالة",
            "emergency_close_case": "إغلاق الحالة",
            "emergency_reopen_closed_case": "إعادة فتح الحالة المغلقة",
            "emergency_assigned_doctor_not_selected": (
                "الطبيب المسند: لم يتم الاختيار"
            ),
            "emergency_reopen_case": "إعادة فتح الحالة",
            "emergency_status_history_title": "سجل الحالة التشغيلية",
            "emergency_select_case": "اختر حالة.",
            "emergency_clinical_history_not_loaded": (
                "لم يتم تحميل السجل السريري."
            ),
            "emergency_status_history_not_loaded": (
                "لم يتم تحميل سجل الحالة."
            ),
            "emergency_clinical_history_unavailable": (
                "السجل السريري غير متاح."
            ),
            "emergency_clinical_history_load_failed": (
                "تعذر تحميل السجل السريري. راجع سجل التطبيق."
            ),
            "emergency_status_history_unavailable": (
                "سجل الحالة غير متاح."
            ),
            "emergency_no_outcomes_recorded": (
                "لا توجد نتائج مسجلة."
            ),
            "emergency_outcome_history_record": (
                "الإصدار {version}: {outcome}\n"
                "التوضيح: {explanation}\n"
                "الوقت: {time}"
            ),
            "emergency_no_closures_recorded": (
                "لا توجد عمليات إغلاق مسجلة."
            ),
            "emergency_closure_history_record": (
                "الدورة {cycle}، الإصدار {version}\n"
                "الملخص: {summary}\n"
                "وقت الإغلاق: {closed_at}"
            ),
            "emergency_no_status_events": (
                "لا توجد تغييرات حالة مسجلة."
            ),
            "emergency_status_history_record": (
                "التسلسل {sequence}: {previous} ← {new}\n"
                "النوع: {transition}\n"
                "الوقت: {time}"
            ),
            "emergency_not_available": "غير متاح",
            "emergency_no_cases_found": "لم يتم العثور على حالات.",
            "emergency_unlinked": "غير مرتبط",
            "emergency_not_linked": "غير مرتبط",
            "emergency_unassigned": "غير مسند",
            "emergency_case_list_item": (
                "{case_number}  |  المريض: {patient}  |  "
                "الطبيب: {doctor}  |  {status}\n{arrival}"
            ),
            "emergency_loading_case_details": (
                "جارٍ تحميل تفاصيل الحالة الطارئة..."
            ),
            "emergency_loading_triage_history": (
                "جارٍ تحميل سجل الفرز..."
            ),
            "emergency_triage_access_unavailable": (
                "لا يتوفر سجل الفرز لهذه الحالة."
            ),
            "emergency_case_unavailable": "الحالة غير متاحة.",
            "emergency_case_load_failed": (
                "تعذر تحميل الحالة الطارئة. راجع سجل التطبيق."
            ),
            "emergency_no_triage_history": (
                "لا يتوفر سجل فرز."
            ),
            "emergency_case_not_found": "لم تعد الحالة موجودة.",
            "emergency_assigned_doctor_verified": (
                "الطبيب المسند: {doctor} (تم التحقق من نشاطه بواسطة الخدمة)"
            ),
            "emergency_case_details": (
                "الحالة: {case_number}\n"
                "معرّف المريض: {patient_id}\n"
                "معرّف الطبيب المسند: {doctor_id}\n"
                "الحالة التشغيلية: {status}\n"
                "وقت الوصول: {arrival}"
            ),
            "emergency_case_selected": "تم اختيار الحالة {case_number}.",
            "emergency_triage_history_load_failed": (
                "تعذر تحميل سجل الفرز. راجع سجل التطبيق."
            ),
            "emergency_triage_closed_case": (
                "لا يمكن إضافة تقييم فرز جديد إلى حالة مغلقة."
            ),
            "emergency_invalid_triage_category": (
                "اختر فئة فرز صحيحة."
            ),
            "emergency_triage_saved_history_refresh_failed": (
                "تم حفظ التقييم، لكن تعذر تحديث السجل."
            ),
            "emergency_triage_save_failed": (
                "تعذر حفظ تقييم الفرز. راجع سجل التطبيق."
            ),
            "emergency_triage_result_unconfirmed": (
                "تعذر تأكيد نتيجة تقييم الفرز. حدّث السجل قبل إعادة المحاولة."
            ),
            "emergency_triage_saved_display_failed": (
                "تم حفظ تقييم الفرز، لكن تعذر عرض النتيجة. راجع سجل التطبيق."
            ),
            "emergency_triage_saved": "تم حفظ تقييم الفرز.",
            "emergency_other_outcome_explanation_required": (
                "يجب إدخال توضيح عند اختيار «أخرى»."
            ),
            "emergency_clinical_outcome_access_unavailable": (
                "لا تتوفر صلاحية الوصول إلى نتيجة الحالة."
            ),
            "emergency_outcome_save_failed": (
                "تعذر حفظ النتيجة. راجع سجل التطبيق."
            ),
            "emergency_outcome_result_unconfirmed": (
                "تعذر تأكيد نتيجة الحفظ. حدّث الحالة قبل إعادة المحاولة."
            ),
            "emergency_outcome_saved": "تم حفظ إصدار النتيجة.",
            "emergency_confirmation_token": "نعم",
            "emergency_confirmation_instruction": (
                "اكتب {token} للتأكيد."
            ),
            "emergency_confirm_title": "تأكيد",
            "emergency_closure_summary_required": (
                "ملخص الإغلاق مطلوب."
            ),
            "emergency_case_already_closed": "الحالة مغلقة بالفعل.",
            "emergency_close_confirmation": "هل تريد إغلاق هذه الحالة الطارئة؟",
            "emergency_case_closed": "تم إغلاق الحالة الطارئة.",
            "emergency_case_closure_access_unavailable": (
                "لا تتوفر صلاحية إغلاق الحالة."
            ),
            "emergency_case_close_failed": (
                "تعذر إغلاق الحالة. راجع سجل التطبيق."
            ),
            "emergency_case_closure_unconfirmed": (
                "تعذر تأكيد إغلاق الحالة. حدّث الحالة."
            ),
            "emergency_reopen_reason_required": (
                "سبب إعادة الفتح مطلوب."
            ),
            "emergency_only_closed_case_reopen": (
                "يمكن إعادة فتح الحالات الطارئة المغلقة فقط."
            ),
            "emergency_reopen_confirmation": (
                "هل تريد إعادة فتح هذه الحالة الطارئة؟"
            ),
            "emergency_case_reopened": "تمت إعادة فتح الحالة الطارئة.",
            "emergency_case_reopening_access_unavailable": (
                "لا تتوفر صلاحية إعادة فتح الحالة."
            ),
            "emergency_case_reopen_failed": (
                "تعذر إعادة فتح الحالة. راجع سجل التطبيق."
            ),
            "emergency_case_reopen_unconfirmed": (
                "تعذر تأكيد إعادة فتح الحالة. حدّث الحالة."
            ),
            "emergency_triage_red": "أحمر — حرج",
            "emergency_triage_orange": "برتقالي — عاجل جدًا",
            "emergency_triage_yellow": "أصفر — عاجل",
            "emergency_triage_green": "أخضر — أقل إلحاحًا",
            "emergency_triage_blue": "أزرق — غير عاجل",
            "emergency_migration_baseline": "سجل أساسي مرحّل",
            "emergency_application_event": "حدث من التطبيق",
            "emergency_triage_history_record": (
                "التسلسل: {sequence}\n"
                "السابق: {previous}\n"
                "الجديد: {new}\n"
                "السبب: {reason}\n"
                "وقت الحدث: {event_time}\n"
                "المصدر: {origin}"
            ),
            "emergency_status_open": "مفتوحة",
            "emergency_status_in_treatment": "قيد العلاج",
            "emergency_status_closed": "مغلقة",
            "emergency_status_unknown": "حالة غير معروفة",
            "emergency_transition_status_changed": "تغيير الحالة",
            "emergency_transition_reopened": "إعادة فتح",
            "emergency_transition_unknown": "حدث حالة",
            "emergency_active_doctor_profile_required": (
                "يلزم وجود ملف طبيب نشط."
            ),
            "emergency_doctor_case_scope": (
                "يمكن للأطباء البحث عن الحالات المسندة إليهم فقط."
            ),
            "emergency_admin_reopen_permission_denied": (
                "يُسمح للمسؤول فقط بإعادة فتح الحالة الطارئة."
            ),
            "emergency_permission_denied": (
                "ليست لديك صلاحية تنفيذ هذا الإجراء في الطوارئ."
            ),
            "emergency_patient_not_found": (
                "المريض المحدد غير موجود."
            ),
            "emergency_notes_case_closed": (
                "لا يمكن تحديث ملاحظات الاستقبال بعد إغلاق الحالة."
            ),
            "emergency_triage_case_not_open": (
                "لا يمكن تحديث الفرز إلا عندما تكون الحالة مفتوحة."
            ),
            "emergency_triage_unchanged": (
                "فئة الفرز الجديدة مطابقة للفئة الحالية."
            ),
            "emergency_invalid_outcome": (
                "اختر نتيجة طارئة مدعومة."
            ),
            "emergency_outcome_case_closed": (
                "لا يمكن تحديث النتيجة لحالة مغلقة."
            ),
            "emergency_case_not_ready_to_close": (
                "يمكن إغلاق الحالة المفتوحة قيد العلاج فقط."
            ),
            "emergency_reopen_requires_doctor": (
                "يلزم تعيين طبيب مسؤول لإعادة فتح الحالة."
            ),
            "emergency_case_number_required": "أدخل رقم الحالة.",
            "emergency_invalid_arrival_date": (
                "أدخل تاريخ الوصول بالتنسيق YYYY-MM-DD."
            ),
            "emergency_selected_doctor_inactive": (
                "الطبيب المحدد غير نشط."
            ),
            "emergency_doctor_account_inactive": (
                "حساب الطبيب المحدد غير نشط."
            ),
            "emergency_change_reason_required": (
                "سبب التغيير مطلوب."
            ),
            "emergency_positive_integer": (
                "يجب أن يحتوي {field} على عدد صحيح موجب."
            ),
            "emergency_id_field": "حقل المعرّف",
            "emergency_doctor_id": "معرّف الطبيب",
            "emergency_case_id": "معرّف الحالة",
            "emergency_patient_id_required": "معرّف المريض مطلوب.",
            "emergency_case_created": (
                "تم إنشاء الحالة الطارئة {case_number}."
            ),
            "emergency_patient_linked": "تم ربط المريض.",
            "emergency_select_active_doctor": (
                "اختر طبيبًا نشطًا قبل الإسناد."
            ),
            "emergency_doctor_assignment_saved": (
                "تم حفظ إسناد الطبيب."
            ),
            "emergency_intake_notes_updated": (
                "تم تحديث ملاحظات الاستقبال."
            ),
            "emergency_select_case_first": "اختر حالة أولًا.",
            "emergency_operation_failed": (
                "تعذر إكمال إجراء الطوارئ."
            ),
        },
    }

    def __init__(
        self,
        language: str = "en",
        on_change: Callable[[str], None] | None = None,
    ) -> None:
        self._language = language if language in self.SUPPORTED else "en"
        self._on_change = on_change

    @property
    def language(self) -> str:
        return self._language

    @property
    def is_rtl(self) -> bool:
        return self._language == "ar"

    def set_language(self, language: str) -> None:
        if language not in self.SUPPORTED:
            raise ValueError(f"Unsupported language: {language!r}")
        if language == self._language:
            return
        self._language = language
        if self._on_change is not None:
            self._on_change(language)

    def t(self, key: str, **values: object) -> str:
        template = self._TEXT[self._language].get(key)
        if template is None:
            template = self._TEXT["en"].get(key, key)
        return template.format(**values)
