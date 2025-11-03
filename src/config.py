from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: Optional[str] = None
    
    session_cache_ttl: int = 3600
    rag_cache_ttl: int = 1800
    
    request_timeout: float = 1.5
    max_concurrent_requests: int = 100
    rate_limit_per_minute: int = 60
    
    telegram_bot_token: Optional[str] = None
    telegram_chunk_size: int = 4096
    
    embedding_model: str = "all-MiniLM-L6-v2"
    max_documents: int = 5
    similarity_threshold: float = 0.7
    
    debug: bool = False
    log_level: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
