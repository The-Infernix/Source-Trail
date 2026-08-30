from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class AppSettings(BaseSettings):
    """Backend runtime configuration (env-file driven, overridable by env vars).

    Every `/api/investigations` request runs the live A -> F engine backed by
    real web providers. There is no bundled demo and no mock mode.

    `GEMINI_API_KEY` (free tier from Google AI Studio) upgrades screenshot
    understanding: the vision model reads platform/author/text/media straight
    from the image and produces the structured claim + search queries. Without
    a key the engine falls back to the built-in rule-based claim extractor, so
    the pipeline stays fully usable with no key configured.

    Alternatively `VISION_PROVIDER=ollama` routes Phase B vision to a local
    Ollama model (`OLLAMA_MODEL`, default "moondream"), which needs no API key
    and keeps every image on the machine.
    """

    upload_dir: str = "uploads"
    max_upload_mb: int = 10
    fetch_timeout_seconds: float = 15.0
    fetch_max_bytes: int = 2 * 1024 * 1024

    evidence_cache_path: str = ""
    evidence_cache_ttl_seconds: int = 60 * 60 * 24

    # Phase B vision provider: "gemini", "ollama", or "none".
    #   gemini -> Google AI Studio free tier (requires a valid GEMINI_API_KEY)
    #   ollama -> local Ollama vision model (no key, no cloud; default model
    #             is "moondream", pull it with `ollama pull moondream`)
    #   none   -> always use the built-in rule-based extractor
    vision_provider: str = "gemini"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    gemini_timeout_seconds: float = 45.0

    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "moondream"
    ollama_timeout_seconds: float = 180.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = AppSettings()


def uploads_dir() -> Path:
    """The directory uploaded media is saved into and served from."""
    path = Path(settings.upload_dir)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path
