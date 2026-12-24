from threading import Lock
from time import monotonic

from fastapi import Request

from backend.app.config import get_settings
from backend.app.services.errors import ServiceError


class LoginLimiter:
    """A bounded, per-process fixed-window limiter for login attempts."""

    def __init__(self, limit: int = 30, window: int = 60, max_clients: int = 4096):
        self.limit = limit
        self.window = window
        self.max_clients = max_clients
        self.attempts: dict[str, tuple[float, int]] = {}
        self.lock = Lock()

    def check(self, client: str) -> None:
        now = monotonic()
        with self.lock:
            self.attempts = {key: value for key, value in self.attempts.items() if value[0] > now}
            if client not in self.attempts and len(self.attempts) >= self.max_clients:
                raise ServiceError(429, "Too many login attempts. Try again later.")
            expires, count = self.attempts.get(client, (now + self.window, 0))
            if count >= self.limit:
                raise ServiceError(429, "Too many login attempts. Try again later.")
            self.attempts[client] = (expires, count + 1)


login_limiter = LoginLimiter()


def limit_login_attempts(request: Request) -> None:
    if get_settings().app_env == "production":
        login_limiter.check(request.client.host if request.client else "unknown")
