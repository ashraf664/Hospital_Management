CREATE TEMP TABLE migration_0008_status_values (
    status TEXT NOT NULL
        CHECK (status IN ('Open', 'In Treatment', 'Closed'))
);

INSERT INTO migration_0008_status_values (status)
SELECT status
FROM emergency_cases;

INSERT INTO migration_0008_status_values (status)
SELECT previous_status
FROM emergency_status_history
WHERE previous_status IS NOT NULL;

INSERT INTO migration_0008_status_values (status)
SELECT new_status
FROM emergency_status_history;

DROP TABLE migration_0008_status_values;

CREATE TRIGGER emergency_cases_status_value_insert_guard
BEFORE INSERT ON emergency_cases
FOR EACH ROW
WHEN NEW.status NOT IN ('Open', 'In Treatment', 'Closed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid emergency case status.');
END;

CREATE TRIGGER emergency_cases_status_value_update_guard
BEFORE UPDATE OF status ON emergency_cases
FOR EACH ROW
WHEN NEW.status NOT IN ('Open', 'In Treatment', 'Closed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid emergency case status.');
END;

CREATE TRIGGER emergency_status_history_new_value_guard
BEFORE INSERT ON emergency_status_history
FOR EACH ROW
WHEN NEW.new_status NOT IN ('Open', 'In Treatment', 'Closed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid emergency status history value.');
END;

CREATE TRIGGER emergency_status_history_previous_value_guard
BEFORE INSERT ON emergency_status_history
FOR EACH ROW
WHEN NEW.previous_status IS NOT NULL
    AND NEW.previous_status NOT IN ('Open', 'In Treatment', 'Closed')
BEGIN
    SELECT RAISE(ABORT, 'Invalid previous emergency status.');
END;
