from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str
    environment: str
    database_url: str

    # Add JWT token
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

# ..................Fro POST /activity-logs.........
    APP_TIMEZONE: str = "Asia/Dhaka"
    ACTIVITY_LOG_CUTOFF_HOUR: int = 22
    refresh_token_expire_days: int = 7


# ..............POST /auth/password-reset/request..............
    refresh_token_expire_days: int = 7
    password_reset_expire_minutes: int = 30

# .............POST /api/v1/admin/digests/preview............
    digest_max_attempts: int = 3
    mail_sink_dir: str = "mail_sink"
    mail_sink_force_fail: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

# A global instance is created that can be imported throughout the entire project
settings = Settings()











"""
# ..... check & hit terminal
 python -c "from app.config import settings; print(settings.app_name)"

# ........ Check data base connected 
python -c "from app.database import engine; conn = engine.connect(); print('Database connected successfully!'); conn.close()"
"""
