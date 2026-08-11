from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Image Annotation Platform"
    api_prefix: str = "/api"
    data_dir: Path = Path("data")
    max_upload_mb: int = 20
    allowed_origins: str = "http://localhost:5173,http://localhost:8080"
    frontend_dir: Path | None = None

    model_config = SettingsConfigDict(env_prefix="IAP_", env_file=".env")

    @property
    def database_path(self) -> Path:
        return self.data_dir / "annotations.sqlite3"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]
