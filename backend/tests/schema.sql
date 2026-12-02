-- Disposable fixture for the tables used by Admin at Turnix revision 0007_production.
CREATE TABLE api_tokens (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    label VARCHAR(100) NOT NULL,
    token_sha256 VARBINARY(32) NOT NULL UNIQUE,
    role VARCHAR(8) COLLATE utf8mb4_bin NOT NULL,
    created_at_utc DATETIME NOT NULL,
    revoked_at_utc DATETIME,
    latest_request_utc DATETIME,
    previous_request_utc DATETIME
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE boe_update_failures (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    occurred_at_utc DATETIME NOT NULL,
    publication_day DATE NOT NULL,
    phase VARCHAR(32) NOT NULL,
    boe_id VARCHAR(30),
    reason TEXT NOT NULL,
    resolved_at_utc DATETIME,
    resolution_note VARCHAR(1000),
    INDEX ix_boe_update_failures_occurred_at_utc (occurred_at_utc),
    INDEX ix_boe_failures_resolution (resolved_at_utc, occurred_at_utc, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS turnix_operations (
    operation_id VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
    kind ENUM('ingest', 'backup', 'deploy') NOT NULL,
    state ENUM('queued', 'running', 'succeeded', 'failed', 'recovery_required') NOT NULL,
    owner VARCHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    requested_at_utc DATETIME(6) NOT NULL,
    started_at_utc DATETIME(6) NULL,
    finished_at_utc DATETIME(6) NULL,
    heartbeat_at_utc DATETIME(6) NULL,
    outcome VARCHAR(32) CHARACTER SET ascii NULL,
    INDEX ix_turnix_operations_state (state, requested_at_utc)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS turnix_schema (
    id TINYINT PRIMARY KEY CHECK (id = 1),
    schema_level INT NOT NULL,
    minimum_runtime_level INT NOT NULL,
    CHECK (minimum_runtime_level BETWEEN 1 AND schema_level)
) ENGINE=InnoDB;

INSERT INTO turnix_schema (id, schema_level, minimum_runtime_level)
VALUES (1, 7, 7)
ON DUPLICATE KEY UPDATE id = id;
