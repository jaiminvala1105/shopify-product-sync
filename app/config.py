"""
Configuration Module.

Responsible for loading and validating environment variables from the .env file.
Keeps configuration centralized and prevents hard-coding credentials.
"""

import os
from dotenv import load_dotenv

# Prevent SQLAlchemy C extensions import hang on some environments
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT_RUNTIME", "1")

# Load environment variables from .env file
load_dotenv()

class Config:
    # Shopify Configuration
    SHOPIFY_SHOP_URL = os.getenv("SHOPIFY_SHOP_URL")
    SHOPIFY_ACCESS_TOKEN = os.getenv("SHOPIFY_ACCESS_TOKEN")
    SHOPIFY_API_VERSION = os.getenv("SHOPIFY_API_VERSION", "2024-04")
    
    # Database Configuration
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "shopify_sync")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD")

    # Mock mode flag
    USE_MOCK = False

    @classmethod
    def get_db_url(cls):
        """Constructs and returns the database URL for SQLAlchemy connection."""
        if cls.USE_MOCK:
            return "sqlite:///shopify_sync.db"
        return f"postgresql://{cls.DB_USER}:{cls.DB_PASSWORD}@{cls.DB_HOST}:{cls.DB_PORT}/{cls.DB_NAME}"

    @classmethod
    def validate(cls):
        """Validates that necessary configuration options are provided. Falls back to mock mode if not."""
        missing = []
        if not cls.SHOPIFY_SHOP_URL:
            missing.append("SHOPIFY_SHOP_URL")
        if not cls.SHOPIFY_ACCESS_TOKEN:
            missing.append("SHOPIFY_ACCESS_TOKEN")
        if not cls.DB_PASSWORD:
            missing.append("DB_PASSWORD")
            
        if missing:
            cls.USE_MOCK = True
            import logging
            logger = logging.getLogger("config")
            logger.warning(
                f"Missing environment variables: {', '.join(missing)}. "
                "Running in MOCK mode with SQLite database (shopify_sync.db) and simulated product data."
            )
        else:
            cls.USE_MOCK = False
