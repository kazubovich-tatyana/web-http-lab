from app.core.security import (
    get_password_hash,
    verify_user_password,
    create_access_token
)
from app.repositories import UserRepository
from app.schemas import UserCreate, UserCreateDB, UserResponse
from app.exceptions import (
    UserAlreadyExistsError,
    InvalidCredentialsError,
    DataExistsError
)


class AuthService:
    def __init__(self, repo: UserRepository):
        self.user_repo = repo

    async def register(self, user_data: UserCreate) -> UserResponse:
        if await self.user_repo.check_exists(user_data.login):
            raise UserAlreadyExistsError(f'User {user_data.login} already exists')

        db_schema = UserCreateDB(
            **user_data.model_dump(exclude={'password'}),
            password_hash=get_password_hash(user_data.password),
        )
        try:
            user = await self.user_repo.create(db_schema)
        except DataExistsError as e:
            raise UserAlreadyExistsError(
                f'User {user_data.login} already exists'
            ) from e
        return UserResponse.model_validate(user)

    async def login(self, login: str, password: str) -> str:
        user = await self.user_repo.get_by_login(login)
        if user is None or not verify_user_password(
                pass_hash=user.password_hash,
                password=password
        ):
            raise InvalidCredentialsError('Invalid login or password')

        return create_access_token(user.id)



