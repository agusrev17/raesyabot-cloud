import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = BASE_DIR / "uploads"
LOGS_DIR = BASE_DIR / "logs"


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes")


class Settings:
    host = os.getenv("RAESYA_HOST", "127.0.0.1")
    port = int(os.getenv("RAESYA_PORT", "8000"))
    allow_remote = _bool("RAESYA_ALLOW_REMOTE", False)
    in_docker = _bool("RAESYA_IN_DOCKER", False)
    extra_hosts = {h.strip().lower() for h in os.getenv("RAESYA_ALLOWED_HOSTS", "").split(",") if h.strip()}
    allowed_origins = [
        o.strip()
        for o in os.getenv(
            "RAESYA_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if o.strip()
    ]
    max_upload_bytes = int(os.getenv("RAESYA_MAX_UPLOAD_MB", "50")) * 1024 * 1024
    max_unzipped_bytes = 5 * max_upload_bytes
    max_zip_files = 5000
    database_url = f"sqlite:///{DATA_DIR / 'raesyabot.db'}"


settings = Settings()
for d in (DATA_DIR, UPLOADS_DIR, LOGS_DIR):
    d.mkdir(parents=True, exist_ok=True)
