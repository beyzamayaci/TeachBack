import os
import uuid
from pathlib import Path

from app.integrations.file_storage.base import FileStorage


class LocalFileStorage(FileStorage):
    def __init__(self, base_dir: str) -> None:
        self.base_dir = Path(base_dir)

    def save(self, filename: str, data: bytes) -> str:
        # The stored name is generated; only the (lowercased) extension of the original is kept.
        extension = os.path.splitext(filename)[1].lower()[:10]
        stored_name = f"{uuid.uuid4().hex}{extension}"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        (self.base_dir / stored_name).write_bytes(data)
        return stored_name

    def delete(self, path: str) -> None:
        target = (self.base_dir / path).resolve()
        if self.base_dir.resolve() in target.parents:
            target.unlink(missing_ok=True)
