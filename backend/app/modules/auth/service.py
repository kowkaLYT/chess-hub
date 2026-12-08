"""Сервіс автентифікації: реєстрація, вхід, оновлення токенів і вихід."""

from uuid import UUID

from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.modules.auth.schemas import (
    AuthResponse,
    LoginRequest,
    LogoutResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import UserMeResponse


class AuthService:
    """Бізнес-логіка реєстрації та керування JWT-сесіями."""

    def __init__(self, user_repository: UserRepository) -> None:
        self._user_repo = user_repository

    async def register(self, payload: RegisterRequest) -> AuthResponse:
        """Реєструє нового користувача та одразу видає пару JWT-токенів."""
        if await self._user_repo.exists_by_email(payload.email):
            raise ConflictError("Користувач із таким email вже зареєстрований.")

        if await self._user_repo.exists_by_username(payload.username):
            raise ConflictError("Користувач із таким іменем вже існує.")

        password_hash = hash_password(payload.password)
        user = await self._user_repo.create(
            username=payload.username,
            email=payload.email,
            hashed_password=password_hash,
        )
        return self._build_auth_response(user)

    async def login(self, payload: LoginRequest) -> AuthResponse:
        """Перевіряє облікові дані (email або username) та видає JWT-токени."""
        user = await self._user_repo.get_by_identifier(payload.identifier)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise UnauthorizedError("Невірний логін або пароль.")

        if not user.is_active:
            raise ForbiddenError("Акаунт користувача деактивовано.")

        return self._build_auth_response(user)

    async def refresh(self, payload: RefreshRequest) -> TokenResponse:
        """Перевіряє refresh-токен та генерує нову пару access/refresh токенів."""
        claims = decode_token(payload.refresh_token, expected_type="refresh")
        subject = claims.get("sub")
        if not subject:
            raise UnauthorizedError("У refresh-токені відсутній ідентифікатор користувача.")

        try:
            user_id = UUID(str(subject))
        except ValueError as exc:
            raise UnauthorizedError("Некоректний ідентифікатор користувача в токені.") from exc

        user = await self._user_repo.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Користувача не знайдено.")

        if not user.is_active:
            raise ForbiddenError("Акаунт користувача деактивовано.")

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    def logout(self, current_user: User) -> LogoutResponse:
        """Завершує поточну клієнтську сесію користувача."""
        _ = current_user
        return LogoutResponse(detail="Вихід із системи виконано успішно.")

    def _build_auth_response(self, user: User) -> AuthResponse:
        """Формує відповідь із токенами доступу та даними користувача."""
        return AuthResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserMeResponse.model_validate(user),
        )
