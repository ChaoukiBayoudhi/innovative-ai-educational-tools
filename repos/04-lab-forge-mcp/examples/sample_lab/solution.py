"""Reference solution for a small sliding-window rate limiter lab."""


def _is_expired(ts: float, now: float, window: float) -> bool:
    return (now - ts) >= window


def allow_request(timestamps: list[float], now: float, window: float, limit: int) -> bool:
    """Return True if a new request at `now` is allowed within the sliding `window`."""
    active = [t for t in timestamps if not _is_expired(t, now, window)]
    return len(active) < limit


def count_allowed(events: list[float], window: float, limit: int) -> int:
    """Count how many sequential events are accepted by the rate limiter."""
    accepted: list[float] = []
    for ts in events:
        if allow_request(accepted, ts, window, limit):
            accepted.append(ts)
    return len(accepted)
