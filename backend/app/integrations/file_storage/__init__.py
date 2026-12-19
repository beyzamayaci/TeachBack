from functools import lru_cache

from app.core.config import get_settings
from app.integrations.file_storage.base import FileStorage
from app.integrations.file_storage.local import LocalFileStorage


@lru_cache
def get_file_storage() -> FileStorage:
    """FastAPI dependency. Tests override it with a temporary directory."""
    return LocalFileStorage(get_settings().upload_dir)


__all__ = ["FileStorage", "LocalFileStorage", "get_file_storage"]
