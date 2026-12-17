"""Clean reference service used to demonstrate controlled fault injection."""


def apply_discount(price: float, percent: float) -> float:
    """Apply percentage discount (0..100 inclusive)."""
    if percent < 0 or percent > 100:
        raise ValueError("percent must be between 0 and 100")
    return round(price * (1 - percent / 100.0), 2)


def add_tag(tag: str, tags: list[str] | None = None) -> list[str]:
    """Append a tag without sharing state across calls."""
    if tags is None:
        tags = []
    tags.append(tag)
    return tags


def find_user_query(username: str) -> tuple[str, tuple[str, ...]]:
    """Return a parameterized SQL query and bound parameters."""
    return "SELECT id, email FROM users WHERE username = ?", (username,)
