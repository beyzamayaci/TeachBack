from abc import ABC, abstractmethod


class FileStorage(ABC):
    """Where uploaded files are kept. Services depend on this interface only."""

    @abstractmethod
    def save(self, filename: str, data: bytes) -> str:
        """Stores the bytes and returns a storage path to keep in the database."""

    @abstractmethod
    def delete(self, path: str) -> None:
        """Removes a stored file. Missing files are ignored."""
