"""In-memory session metadata prototype, not a remote desktop server."""
import secrets
from threading import Lock

class DesktopSessions:
    def __init__(self, limit=4):
        if type(limit) is not int or not 1 <= limit <= 1024:
            raise ValueError("Invalid limit")
        self.limit = limit
        self._sessions = {}
        self._lock = Lock()

    def create(self, owner):
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError("Owner required")
        with self._lock:
            if len(self._sessions) >= self.limit:
                raise RuntimeError("Capacity reached")
            if owner in self._sessions.values():
                raise RuntimeError("Owner already has a session")
            sid = secrets.token_urlsafe(24)
            self._sessions[sid] = owner
            return {"id": sid, "state": "requested", "desktop_running": False}

    def close(self, owner, sid):
        with self._lock:
            if sid not in self._sessions or self._sessions[sid] != owner:
                raise PermissionError("Session unavailable")
            del self._sessions[sid]

    def count(self):
        with self._lock:
            return len(self._sessions)
