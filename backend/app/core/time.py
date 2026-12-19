from datetime import datetime, timezone


def utcnow() -> datetime:
    """Naive UTC 'now'. All timestamps in the database are naive UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
