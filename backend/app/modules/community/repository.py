from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.community.model import UserProfile


class ProfileRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: int) -> UserProfile | None:
        return self.db.get(UserProfile, user_id)

    def save(self, profile: UserProfile) -> UserProfile:
        self.db.add(profile)
        self.db.flush()
        return profile

    def sharing_group(self, university_key: str, department_key: str) -> list[UserProfile]:
        """Everyone with the same school and department who chose to share."""
        return list(
            self.db.scalars(
                select(UserProfile).where(
                    UserProfile.university_key == university_key,
                    UserProfile.department_key == department_key,
                    UserProfile.share_with_community.is_(True),
                )
            )
        )
