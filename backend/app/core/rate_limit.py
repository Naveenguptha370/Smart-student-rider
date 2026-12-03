import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """In-memory sliding window rate limiter for sensitive endpoints (login, OTP, SOS)."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60, max_tracked_keys: int = 4096):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _prune_stale_keys(self, cutoff: float) -> None:
        """Drop expired client buckets so long-running processes do not retain stale keys."""
        stale_keys = [
            k for k, dq in self._hits.items()
            if not dq or dq[-1] < cutoff
        ]
        for k in stale_keys:
            del self._hits[k]

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        if len(self._hits) >= self.max_tracked_keys and key not in self._hits:
            self._prune_stale_keys(cutoff)
        bucket = self._hits[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait before trying again.",
            )
        bucket.append(now)

    def reset(self) -> None:
        self._hits.clear()


auth_rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60)
otp_rate_limiter = SlidingWindowRateLimiter(max_requests=12, window_seconds=60)
sos_rate_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60)


def limit_auth_requests(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    auth_rate_limiter.check(f"auth:{client_ip}")


def limit_otp_requests(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    otp_rate_limiter.check(f"otp:{client_ip}")


def limit_sos_requests(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    sos_rate_limiter.check(f"sos:{client_ip}")
