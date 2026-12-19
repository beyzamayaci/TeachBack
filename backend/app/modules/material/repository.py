from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.material.model import Material


class MaterialRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_course(self, course_id: int, material_ids: list[int] | None = None) -> list[Material]:
        query = select(Material).where(Material.course_id == course_id)
        if material_ids is not None:
            query = query.where(Material.id.in_(material_ids))
        return list(self.db.scalars(query.order_by(Material.created_at, Material.id)))

    def get_in_course(self, course_id: int, material_id: int) -> Material | None:
        return self.db.scalar(select(Material).where(Material.id == material_id, Material.course_id == course_id))

    def add(self, material: Material) -> Material:
        self.db.add(material)
        self.db.flush()
        return material

    def delete(self, material: Material) -> None:
        self.db.delete(material)
        self.db.flush()
