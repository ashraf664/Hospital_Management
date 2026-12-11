-- Diagnostic query for failed legacy validation (run before retrying 0009):
-- SELECT emergency_case_id FROM emergency_cases AS c
-- WHERE (
--     SELECT COUNT(*) FROM emergency_status_history AS s
--     WHERE s.emergency_case_id = c.emergency_case_id
--       AND ((s.record_origin = 'migration_baseline'
--             AND s.transition_type = 'migration_baseline')
--         OR (s.record_origin = 'application_event'
--             AND s.transition_type = 'case_created'))
-- ) <> 1
-- OR NOT EXISTS (
--     SELECT 1 FROM emergency_status_history AS s
--     WHERE s.emergency_case_id = c.emergency_case_id
--       AND s.sequence_no = 1
--       AND ((s.record_origin = 'migration_baseline'
--             AND s.transition_type = 'migration_baseline'
--             AND s.previous_status IS NULL
--             AND s.new_status = c.status
--             AND s.event_at IS NULL
--             AND s.actor_user_id IS NULL
--             AND s.audit_log_id IS NULL)
--         OR (s.record_origin = 'application_event'
--             AND s.transition_type = 'case_created'
--             AND s.previous_status IS NULL
--             AND s.new_status = 'Open'
--             AND c.status = 'Open'
--             AND s.actor_user_id = c.intake_user_id
--             AND s.event_at IS NOT NULL))
-- )
-- OR NOT EXISTS (
--     SELECT 1 FROM emergency_intake_history AS i
--     WHERE i.emergency_case_id = c.emergency_case_id
--       AND i.version_no = 1
--       AND ((i.record_origin = 'migration_baseline'
--             AND i.event_type = 'migration_baseline')
--         OR (i.record_origin = 'application_event'
--             AND i.event_type = 'case_created'))
-- );

CREATE TEMP TABLE migration_0009_invalid_cases (
    emergency_case_id INTEGER PRIMARY KEY,
    valid INTEGER NOT NULL CHECK (valid = 1)
);

INSERT INTO migration_0009_invalid_cases (emergency_case_id, valid)
SELECT emergency_case_id
    , 0
FROM emergency_cases AS emergency_case
WHERE (
    SELECT COUNT(*)
    FROM emergency_status_history AS status_event
    WHERE status_event.emergency_case_id = emergency_case.emergency_case_id
        AND (
            (
                status_event.record_origin = 'migration_baseline'
                AND status_event.transition_type = 'migration_baseline'
            )
            OR (
                status_event.record_origin = 'application_event'
                AND status_event.transition_type = 'case_created'
            )
        )
) <> 1
OR NOT EXISTS (
    SELECT 1
    FROM emergency_status_history AS status_event
    WHERE status_event.emergency_case_id = emergency_case.emergency_case_id
        AND status_event.sequence_no = 1
        AND (
            (
                status_event.record_origin = 'migration_baseline'
                AND status_event.transition_type = 'migration_baseline'
                AND status_event.previous_status IS NULL
                AND status_event.new_status = emergency_case.status
                AND status_event.event_at IS NULL
                AND status_event.actor_user_id IS NULL
                AND status_event.audit_log_id IS NULL
            )
            OR (
                status_event.record_origin = 'application_event'
                AND status_event.transition_type = 'case_created'
                AND status_event.previous_status IS NULL
                AND status_event.new_status = 'Open'
                AND emergency_case.status = 'Open'
                AND status_event.actor_user_id = emergency_case.intake_user_id
                AND status_event.event_at IS NOT NULL
                AND EXISTS (
                    SELECT 1
                    FROM audit_logs AS audit_log
                    JOIN users AS actor
                        ON actor.user_id = status_event.actor_user_id
                    WHERE audit_log.audit_log_id = status_event.audit_log_id
                        AND audit_log.user_id = status_event.actor_user_id
                        AND audit_log.actor_type = 'user'
                        AND audit_log.action = 'emergency_case_created'
                        AND audit_log.entity_type = 'emergency_case'
                        AND audit_log.entity_id =
                            CAST(emergency_case.emergency_case_id AS TEXT)
                        AND actor.role IN ('Admin', 'Receptionist')
                        AND actor.is_active = 1
                )
            )
        )
)
OR NOT EXISTS (
    SELECT 1
    FROM emergency_intake_history AS intake_event
    WHERE intake_event.emergency_case_id = emergency_case.emergency_case_id
        AND intake_event.version_no = 1
        AND (
            (
                intake_event.record_origin = 'migration_baseline'
                AND intake_event.event_type = 'migration_baseline'
                AND intake_event.event_at IS NULL
                AND intake_event.actor_user_id IS NULL
                AND intake_event.audit_log_id IS NULL
                AND intake_event.case_number_snapshot =
                    emergency_case.case_number
                AND intake_event.patient_id_snapshot IS emergency_case.patient_id
                AND intake_event.intake_user_id_snapshot =
                    emergency_case.intake_user_id
                AND intake_event.arrival_at_snapshot =
                    emergency_case.arrival_at
                AND intake_event.intake_notes_snapshot =
                    emergency_case.intake_notes
            )
            OR (
                intake_event.record_origin = 'application_event'
                AND intake_event.event_type = 'case_created'
                AND intake_event.event_at IS NOT NULL
                AND intake_event.actor_user_id = emergency_case.intake_user_id
                AND intake_event.previous_case_number_snapshot IS NULL
                AND intake_event.previous_patient_id_snapshot IS NULL
                AND intake_event.previous_intake_user_id_snapshot IS NULL
                AND intake_event.previous_arrival_at_snapshot IS NULL
                AND intake_event.previous_intake_notes_snapshot IS NULL
                AND intake_event.case_number_snapshot =
                    emergency_case.case_number
                AND intake_event.patient_id_snapshot IS emergency_case.patient_id
                AND intake_event.intake_user_id_snapshot =
                    emergency_case.intake_user_id
                AND intake_event.arrival_at_snapshot =
                    emergency_case.arrival_at
                AND intake_event.intake_notes_snapshot =
                    emergency_case.intake_notes
                AND EXISTS (
                    SELECT 1
                    FROM emergency_status_history AS status_event
                    WHERE status_event.emergency_case_id =
                            emergency_case.emergency_case_id
                        AND status_event.transition_type = 'case_created'
                        AND status_event.record_origin = 'application_event'
                        AND status_event.audit_log_id =
                            intake_event.audit_log_id
                )
            )
        )
) OR (
    SELECT COUNT(*)
    FROM emergency_intake_history AS intake_event
    WHERE intake_event.emergency_case_id = emergency_case.emergency_case_id
        AND (
            (
                intake_event.record_origin = 'migration_baseline'
                AND intake_event.event_type = 'migration_baseline'
            )
            OR (
                intake_event.record_origin = 'application_event'
                AND intake_event.event_type = 'case_created'
            )
        )
) <> 1;

DROP TABLE migration_0009_invalid_cases;

CREATE UNIQUE INDEX uq_emergency_case_initial_status_event
ON emergency_status_history (emergency_case_id)
WHERE transition_type = 'case_created'
    AND record_origin = 'application_event';

CREATE TRIGGER emergency_case_creation_status_guard
BEFORE INSERT ON emergency_cases
FOR EACH ROW
WHEN NEW.status <> 'Open'
    OR NOT EXISTS (
        SELECT 1
        FROM users AS actor
        WHERE actor.user_id = NEW.intake_user_id
            AND actor.role IN ('Admin', 'Receptionist')
            AND actor.is_active = 1
    )
BEGIN
    SELECT RAISE(
        ABORT,
        'Emergency cases require Open status and an active intake actor.'
    );
END;

CREATE TRIGGER emergency_case_creation_history
AFTER INSERT ON emergency_cases
FOR EACH ROW
BEGIN
    INSERT INTO audit_logs (
        user_id, actor_type, action, entity_type, entity_id,
        occurred_at, details
    )
    VALUES (
        NEW.intake_user_id, 'user', 'emergency_case_created',
        'emergency_case', CAST(NEW.emergency_case_id AS TEXT),
        NEW.created_at, ''
    );

    INSERT INTO emergency_status_history (
        emergency_case_id, sequence_no, previous_status, new_status,
        transition_type, record_origin, event_at, actor_user_id,
        audit_log_id
    )
    VALUES (
        NEW.emergency_case_id, 1, NULL, 'Open', 'case_created',
        'application_event', NEW.created_at, NEW.intake_user_id,
        last_insert_rowid()
    );

    INSERT INTO emergency_intake_history (
        emergency_case_id, version_no, case_number_snapshot,
        patient_id_snapshot, intake_user_id_snapshot, arrival_at_snapshot,
        intake_notes_snapshot, event_type, record_origin, event_at,
        actor_user_id, audit_log_id
    )
    VALUES (
        NEW.emergency_case_id, 1, NEW.case_number, NEW.patient_id,
        NEW.intake_user_id, NEW.arrival_at, NEW.intake_notes, 'case_created',
        'application_event', NEW.created_at, NEW.intake_user_id,
        (
            SELECT audit_log_id
            FROM emergency_status_history
            WHERE status_history_id = last_insert_rowid()
        )
    );
END;
