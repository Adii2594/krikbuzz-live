import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class RateLimiter:
    """Allows `limit` requests per `window` seconds for each client address."""

    def __init__(self, limit: int, window: int) -> None:
        self.limit = limit
        self.window = window
        self.hits: defaultdict[str, deque[float]] = defaultdict(deque)

    def __call__(self, request: Request) -> None:
        key = request.client.host if request.client else "unknown"
        now = time.monotonic()
        hits = self.hits[key]
        while hits and now - hits[0] > self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            raise HTTPException(429, "Too many attempts. Please wait a minute.")
        hits.append(now)


auth_limit = RateLimiter(limit=10, window=60)
