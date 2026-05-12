from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://lxdmgr:changeme@postgres:5432/lxd_manager"
    REDIS_URL: str = "redis://redis:6379/0"
    CELERY_BROKER_URL: str = "redis://redis:6379/1"
    SECRET_KEY: str = "change-me-to-a-random-secret-key-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    HEARTBEAT_TIMEOUT_SECONDS: int = 30
    AGENT_REQUEST_TIMEOUT: float = 30.0
    AGENT_CONNECT_TIMEOUT: float = 5.0
    CORS_ORIGINS: str = "http://localhost,http://localhost:80"

    class Config:
        env_file = ".env"


settings = Settings()