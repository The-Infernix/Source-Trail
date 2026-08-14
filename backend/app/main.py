from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.api.investigations import router as investigations_router
from app.api.uploads import router as uploads_router
from app.config import uploads_dir


class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()

app = FastAPI(title="SourceTrail API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.allowed_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(investigations_router, prefix="/api")
app.include_router(uploads_router, prefix="/api")

# Uploaded media is served back from the same directory it is saved into.
uploads_dir().mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir()), name="uploads")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
