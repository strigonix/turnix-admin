"""Administrator credential checks and bounded in-process sessions."""

from hmac import compare_digest
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

SESSION_SECONDS = 8 * 60 * 60
MAX_SESSIONS = 128


class Sessions:
    """Store opaque sessions for the lifetime of the local server process."""

    def __init__(self, username: str, password: str) -> None:
        self._username = username.encode()
        self._password = password.encode()
        self._sessions: dict[str, float] = {}
        self._lock = Lock()

    def sign_in(self, username: str, password: str, previous: str | None = None) -> str | None:
        """Return a fresh session identifier if both credentials match."""
        valid_user = compare_digest(username.encode(), self._username)
        valid_password = compare_digest(password.encode(), self._password)
        if not (valid_user and valid_password):
            return None
        with self._lock:
            now = monotonic()
            self._sessions = {
                key: expires for key, expires in self._sessions.items() if expires > now
            }
            if previous is not None:
                self._sessions.pop(previous, None)
            if len(self._sessions) >= MAX_SESSIONS:
                self._sessions.pop(next(iter(self._sessions)))
            session = token_urlsafe(32)
            self._sessions[session] = now + SESSION_SECONDS
            return session

    def is_valid(self, session: str | None) -> bool:
        """Check that the supplied session exists and has not expired."""
        if not session:
            return False
        with self._lock:
            return self._sessions.get(session, 0) > monotonic()

    def sign_out(self, session: str | None) -> None:
        """Invalidate an existing session."""
        if session:
            with self._lock:
                self._sessions.pop(session, None)
