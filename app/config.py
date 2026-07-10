import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    openai_api_key: str = ""
    openai_model: str = "gpt-5.4"
    admin_password: str = ""
    session_secret: str = "change-this-secret"
    max_upload_mb: int = 250
    render_dpi: int = 170
    worker_concurrency: int = 1
    data_dir: Path = Path(os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "./data"))
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
settings.data_dir.mkdir(parents=True, exist_ok=True)
for name in ("uploads", "outputs", "pages"):
    (settings.data_dir / name).mkdir(parents=True, exist_ok=True)
