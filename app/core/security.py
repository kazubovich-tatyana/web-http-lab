from datetime import datetime, timezone, timedelta

from pwdlib import PasswordHash
import jwt

from app.core.settings import settings

SECRET_KEY = settings.JWT_SECRET_KEY.get_secret_value()
ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

password_hash = PasswordHash.recommended()


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


def verify_user_password(password: str, pass_hash: str) -> bool:
    return password_hash.verify(password, pass_hash)


def create_access_token(user_id: int) -> str:
    expire = (
            datetime.now(timezone.utc)
            + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {'sub': str(user_id), 'exp': expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> int | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get('sub')
        if user_id is None:
            return None
        return int(user_id)
    except jwt.InvalidTokenError:
        return None