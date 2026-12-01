from pathlib import Path

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        extra="ignore",
    )

    database_url: str = "sqlite:///./roadvision.db"
    secret_key: str = "dev-only-change-me"

    # Lightweight ONNX model for production
    model_path: str = "models/best.onnx"

    confidence_threshold: float = 0.20
    iou_threshold: float = 0.70

    max_upload_size_mb: int = 100
    process_every_n_frames: int = 3

    cors_origins: str = (
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )
    cors_origin_regex: str = r"^https://roadvision(-[a-z0-9-]+)*\.vercel\.app$"

    demo_mode: bool = False

    # Optional root directory for persistent storage (e.g. /data on Render/Railway)
    storage_dir: Path | None = None
    upload_dir: Path | None = None
    results_dir: Path | None = None
    reports_dir: Path | None = None

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        if isinstance(value, str) and value.startswith("postgres://"):
            return "postgresql://" + value[len("postgres://"):]
        return value

    @model_validator(mode="after")
    def resolve_storage_dirs(self):
        root = self.storage_dir or BASE_DIR
        if self.upload_dir is None:
            self.upload_dir = root / "uploads"
        if self.results_dir is None:
            self.results_dir = root / "results"
        if self.reports_dir is None:
            self.reports_dir = root / "reports"
        return self


settings = Settings()

for directory in (
    settings.upload_dir,
    settings.results_dir,
    settings.reports_dir,
):
    directory.mkdir(parents=True, exist_ok=True)
