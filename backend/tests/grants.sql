GRANT SELECT (id, label, role, created_at_utc, revoked_at_utc, latest_request_utc),
  INSERT (label, role, created_at_utc, token_sha256), UPDATE (revoked_at_utc)
  ON turnix_admin_test.api_tokens TO 'ci_app'@'%';
GRANT SELECT, UPDATE (resolved_at_utc, resolution_note)
  ON turnix_admin_test.boe_update_failures TO 'ci_app'@'%';
GRANT SELECT ON turnix_admin_test.turnix_schema TO 'ci_app'@'%';
GRANT SELECT ON turnix_admin_test.turnix_operations TO 'ci_app'@'%';
