from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.integrations.file_storage import FileStorage, get_file_storage
from app.modules.material.extractor import TextExtractor
from app.modules.material.repository import MaterialRepository
from app.modules.material.retrieval import RetrievalService
from app.modules.material.service import MaterialService


def get_material_service(
    db: Session = Depends(get_db), storage: FileStorage = Depends(get_file_storage)
) -> MaterialService:
    return MaterialService(db, MaterialRepository(db), storage, TextExtractor(), get_settings().max_upload_bytes)


def get_retrieval_service(db: Session = Depends(get_db)) -> RetrievalService:
    return RetrievalService(MaterialRepository(db))
