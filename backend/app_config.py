"""
Configuration settings for the Virtual Stock Trading Platform.
Uses Pydantic Settings for environment variable management.
"""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = "Virtual Stock Trading Platform"
    debug: bool = False
    
    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://postgres:password@localhost:5432/trading",
        description="PostgreSQL connection URL"
    )
    
    # Redis
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )
    
    # ICICI Breeze API
    breeze_api_key: str = Field(
        default="",
        description="ICICI Breeze API Key"
    )
    breeze_api_secret: str = Field(
        default="",
        description="ICICI Breeze API Secret"
    )
    
    # JWT Authentication
    jwt_secret: str = Field(
        default="your-secret-key-change-in-production",
        description="Secret key for JWT token signing"
    )
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 24
    
    # Virtual Trading
    initial_virtual_balance: float = 1000000.0  # 10 Lakhs INR
    
    # Simulation
    simulation_tick_interval_ms: int = 100  # 100ms between ticks in simulation
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
