USE turnix_admin_test;

INSERT INTO boe_update_failures (occurred_at_utc, publication_day, phase, boe_id, reason)
SELECT '2026-11-28 12:00:00', '2026-11-27', 'document', 'BOE-A-2026-10001',
       CONCAT('Document ', seq, ' failed 100% validation.')
FROM seq_1_to_52;

INSERT INTO boe_update_failures (occurred_at_utc, publication_day, phase, boe_id, reason)
VALUES
    ('2026-11-28 12:00:00', '2026-11-27', 'document', 'BOE-A-2026-10001', 'Unrelated document failure.'),
    ('2026-11-28 12:00:00', '2026-11-27', 'summary', NULL, 'Unrelated summary failure.');

INSERT INTO turnix_operations (
    operation_id, kind, state, owner, requested_at_utc, started_at_utc, heartbeat_at_utc
) VALUES (
    'integration-operation', 'ingest', 'running', 'test',
    '2026-11-28 12:00:00', '2026-11-28 12:01:00', '2026-11-28 12:02:00'
)
ON DUPLICATE KEY UPDATE operation_id = operation_id;
