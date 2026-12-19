from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PayloadTooLargeError, UnprocessableError
from app.integrations.file_storage import FileStorage
from app.modules.course.model import Course
from app.modules.material.extractor import TextExtractor, count_units
from app.modules.material.model import Material
from app.modules.material.repository import MaterialRepository
from app.modules.material.schema import MaterialDetailOut, MaterialOut


def to_material_out(material: Material) -> MaterialOut:
    return MaterialOut(
        id=material.id,
        course_id=material.course_id,
        title=material.title,
        has_file=bool(material.file_path),
        char_count=len(material.raw_text),
        page_count=count_units(material.raw_text),
        created_at=material.created_at,
    )


class MaterialService:
    def __init__(
        self,
        db: Session,
        materials: MaterialRepository,
        storage: FileStorage,
        extractor: TextExtractor,
        max_upload_bytes: int,
    ) -> None:
        self.db = db
        self.materials = materials
        self.storage = storage
        self.extractor = extractor
        self.max_upload_bytes = max_upload_bytes

    def list_materials(self, course: Course) -> list[MaterialOut]:
        return [to_material_out(m) for m in self.materials.list_by_course(course.id)]

    def upload(self, course: Course, filename: str, data: bytes, title: str | None) -> MaterialOut:
        if len(data) > self.max_upload_bytes:
            raise PayloadTooLargeError(f"The file is larger than {self.max_upload_bytes // (1024 * 1024)} MB.")
        extracted = self.extractor.extract(filename, data)  # raises 422 before anything is saved
        stored_path = self.storage.save(filename, data)
        try:
            material = self.materials.add(
                Material(
                    course_id=course.id,
                    title=(title or "").strip() or filename,
                    raw_text=extracted.text,
                    file_path=stored_path,
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self.storage.delete(stored_path)
            raise
        return to_material_out(material)

    def add_text(self, course: Course, title: str, text: str) -> MaterialOut:
        text = text.strip()
        if not text:
            raise UnprocessableError("The text must not be empty.")
        material = self.materials.add(Material(course_id=course.id, title=title.strip(), raw_text=text, file_path=None))
        self.db.commit()
        return to_material_out(material)

    def get_material(self, course: Course, material_id: int, include_text: bool) -> MaterialDetailOut:
        material = self._require(course, material_id)
        base = to_material_out(material)
        return MaterialDetailOut(**base.model_dump(), raw_text=material.raw_text if include_text else None)

    def delete_material(self, course: Course, material_id: int) -> None:
        material = self._require(course, material_id)
        stored_path = material.file_path
        self.materials.delete(material)
        self.db.commit()
        if stored_path:
            self.storage.delete(stored_path)

    def _require(self, course: Course, material_id: int) -> Material:
        material = self.materials.get_in_course(course.id, material_id)
        if material is None:
            raise NotFoundError("Material not found.")
        return material
