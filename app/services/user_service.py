from app.exceptions import (
    UserNotFoundError,
    DataExistsError,
    UserAlreadyExistsError,
    InvalidCredentialsError
)
from app.schemas import (
    UserResponse,
    UserFullResponse,
    OwnNoteResponse,
    UserUpdate,
    PasswordChange,
    UserPasswordUpdateDB
)
from app.models import UsersModel
from app.repositories import (
    UserRepository,
    NoteRepository,
    PermissionRepository
)
from app.enums import NoteStatus, AccessStatus
from app.core.security import (
    verify_user_password,
    get_password_hash
)


class UserService:
    def __init__(
            self,
            user_repo: UserRepository,
            note_repo: NoteRepository,
            permission_repo: PermissionRepository
    ):
        self.user_repo = user_repo
        self.note_repo = note_repo
        self.permission_repo = permission_repo

    async def _get_user_by_id(self, user_id: int) -> UsersModel:
        user = await self.user_repo.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError(f'User with id = {user_id} not found')
        return user

    async def get_public_user_by_login(self, login: str) -> UserResponse:
        user = await self.user_repo.get_by_login(login)
        if user is None:
            raise UserNotFoundError(f'User with login = {login} not found')
        return UserResponse.model_validate(user)

    async def get_my_profile(
            self,
            user_id: int,
            count_recent_notes: int = 5
    ) -> UserFullResponse:
        user = await self._get_user_by_id(user_id)

        raw_status_count = await self.note_repo.get_count_by_status(
            user_id=user_id
        )
        raw_access_count = await self.permission_repo.get_count_by_access(
            user_id=user_id
        )
        recent_note_models, _ = await self.note_repo.get_own_notes(
            user_id=user_id,
            limit=count_recent_notes
        )

        count_by_status = {
            status: raw_status_count.get(status, 0) for status in NoteStatus
        }
        count_by_access = {
            access: raw_access_count.get(access, 0) for access in AccessStatus
        }
        recent_notes = [
            OwnNoteResponse.model_validate(note) for note in recent_note_models
        ]

        return UserFullResponse(
            **UserResponse.model_validate(user).model_dump(),
            created_at=user.created_at,
            total_own_notes=sum(count_by_status.values()),
            shared_with_me_count=sum(count_by_access.values()),
            recent_notes=recent_notes,
            count_by_access=count_by_access,
            count_by_status=count_by_status
        )

    async def update_profile(
            self,
            user_id: int,
            user_schema: UserUpdate
    ) -> UserResponse:
        try:
            user = await self.user_repo.update(user_id, user_schema)
        except DataExistsError as e:
            raise UserAlreadyExistsError(
                'User with such login already exists'
            ) from e
        if user is None:
            raise UserNotFoundError(f'User with id = {user_id} not found')
        return UserResponse.model_validate(user)

    async def change_password(
            self,
            user_id: int,
            pas_schema: PasswordChange
    ) -> None:
        user = await self._get_user_by_id(user_id)
        if not verify_user_password(
                pass_hash=user.password_hash,
                password=pas_schema.old_password
        ):
            raise InvalidCredentialsError('Invalid password')
        if verify_user_password(
                pass_hash=user.password_hash,
                password=pas_schema.new_password
        ):
            raise InvalidCredentialsError('New password must be different')
        new_pas_hash = get_password_hash(pas_schema.new_password)
        await self.user_repo.update(
            user_id,
            UserPasswordUpdateDB(password_hash=new_pas_hash)
        )

    async def delete_profile(self, user_id: int) -> None:
        is_deleted = await self.user_repo.delete(obj_id=user_id)
        if not is_deleted:
            raise UserNotFoundError(f'User with id = {user_id} not found')










