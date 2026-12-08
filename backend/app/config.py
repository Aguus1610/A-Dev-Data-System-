import os


class Settings:
    database_url = os.getenv("DATABASE_URL", "sqlite:///./asv.db")
    secret_key = os.getenv("ASV_SECRET_KEY", "")          # obligatorio fuera de desarrollo
    storage_dir = os.getenv("ASV_STORAGE_DIR", "./storage")
    max_upload = int(os.getenv("ASV_MAX_UPLOAD_BYTES", str(15 * 1024 * 1024)))
    cors_origins = tuple(o.strip() for o in os.getenv("ASV_CORS_ORIGINS", "").split(",") if o.strip())
    ai_provider = os.getenv("AI_PROVIDER", "none")
    ai_max_calls = int(os.getenv("AI_MAX_CALLS", "1000"))

settings = Settings()
