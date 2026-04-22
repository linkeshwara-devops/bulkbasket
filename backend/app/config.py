"""
BulkBasket - Configuration Management
Supports development (SQLite) and production (PostgreSQL) environments.
"""

import os
from datetime import timedelta


class BaseConfig:
    """Shared configuration across all environments."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost").split(",")

    # Pagination
    PAGE_SIZE = 20

    # File uploads
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # Rate limiting
    RATELIMIT_DEFAULT = "200 per day;50 per hour"
    RATELIMIT_STORAGE_URL = os.environ.get("REDIS_URL", "memory://")


class DevelopmentConfig(BaseConfig):
    """Development environment - uses SQLite."""
    DEBUG = True
    TESTING = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///bulkbasket_dev.db"
    )


class TestingConfig(BaseConfig):
    """Testing environment - uses in-memory SQLite."""
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=5)
    WTF_CSRF_ENABLED = False


class ProductionConfig(BaseConfig):
    """Production environment - uses PostgreSQL."""
    DEBUG = False
    TESTING = False

    # PostgreSQL connection string from environment
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL")

    # Override SQLite-incompatible options for PostgreSQL
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": 10,
        "max_overflow": 20,
    }

    # Strict CORS in production
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "").split(",")


config_map = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
