from turnix_admin.auth import SESSION_SECONDS, Sessions


def test_sessions_rotate_expire_and_revoke(monkeypatch):
    now = 200.0
    monkeypatch.setattr("turnix_admin.auth.monotonic", lambda: now)
    sessions = Sessions("admin", "contraseña")
    assert sessions.sign_in("admin", "wrong") is None
    assert sessions.sign_in("wrong", "contraseña") is None
    first = sessions.sign_in("admin", "contraseña")
    assert first and sessions.is_valid(first)
    second = sessions.sign_in("admin", "contraseña", first)
    assert second and second != first
    assert not sessions.is_valid(first)
    sessions.sign_out(second)
    assert not sessions.is_valid(second)
    last = sessions.sign_in("admin", "contraseña")
    now += SESSION_SECONDS
    assert not sessions.is_valid(last)
