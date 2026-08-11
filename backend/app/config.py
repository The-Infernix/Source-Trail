from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class AppSettings(BaseSettings):
    """Backend runtime configuration (env-file driven, overridable by env vars).

    `REAL_ENGINE` switches the investigation service between the bundled mock
    (default; fast demos / offline work) and the live A -> F engine backed by
    real web providers.
    """

    real_engine: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = AppSettings()
