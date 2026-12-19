from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.model import User
from app.modules.auth.repository import UserRepository
from app.modules.auth.schema import LoginRequest, RegisterRequest, TokenResponse, UserOut

# Hash used to keep login timing similar when the e-mail does not exist.
_DUMMY_HASH = hash_password("not-a-real-password")


class AuthService:
    def __init__(self, db: Session, users: UserRepository) -> None:
        self.db = db
        self.users = users

    def register(self, data: RegisterRequest) -> TokenResponse:
        email = data.email.lower()
        if self.users.get_by_email(email):
            raise ConflictError("An account with this e-mail already exists.")
        user = User(email=email, full_name=data.full_name, password_hash=hash_password(data.password), role="student")
        try:
            self.users.add(user)
            self.db.commit()
        except IntegrityError as exc:  # two requests registered the same e-mail at once
            self.db.rollback()
            raise ConflictError("An account with this e-mail already exists.") from exc
        return self._token_response(user)

    def login(self, data: LoginRequest) -> TokenResponse:
        user = self.users.get_by_email(data.email.lower())
        if user is None:
            verify_password(data.password, _DUMMY_HASH)
            raise UnauthorizedError("Wrong e-mail or password.")
        if not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("Wrong e-mail or password.")
        return self._token_response(user)

    @staticmethod
    def _token_response(user: User) -> TokenResponse:
        return TokenResponse(access_token=create_access_token(user.id), user=UserOut.model_validate(user))
