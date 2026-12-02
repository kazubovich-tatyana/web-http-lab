from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import computed_field, SecretStr
from urllib.parse import quote_plus


class Settings(BaseSettings):
    # db settings
    DB_HOST: str
    DB_PORT: int
    DB_USER: str
    DB_PASSWORD:SecretStr
    DB_NAME: str
    POOL_SIZE: int
    MAX_OVERFLOW: int

    # security settings
    JWT_SECRET_KEY: int
    JWT_ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    # create DNS name
    def _build_url(self, engine:str) -> str:
        # get clear password
        raw_password = self.DB_PASSWORD.get_secret_value()
        # get safe password (escaping characters)
        safe_password = quote_plus(raw_password)
        return f'postgresql+{engine}://{self.DB_USER}:{safe_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}'

    # announced to pydantic that it's property too, and exclude from logs and swagger
    @computed_field(repr=False)
    @property
    def DATABASE_URL_asyncpg(self) -> str:
        return self._build_url('asyncpg')

    @computed_field(repr=False)
    @property
    def DATABASE_URL_psyncopg(self) -> str:
        return self._build_url('psycopg')

    BASE_DIR = Path(__file__).resolve().parents[2]
    model_config = SettingsConfigDict(
        env_file='BASE_DIR/.env',
        env_ignore_empty=True,
        extra ='ignore'
    )

settings = Settings()