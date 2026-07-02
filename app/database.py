"""
Database Module.

Responsible for database connection setup, Session management, and Declarative Base class
for SQLAlchemy models.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import Config

# Declarative Base for models
Base = declarative_base()

# Placeholders for connection engine and session factory
engine = None
SessionLocal = None

def init_db():
    """
    Initializes the database engine and SessionLocal factory.
    Creates all tables defined in models if they do not exist.
    """
    global engine, SessionLocal
    db_url = Config.get_db_url()
    
    # Initialize SQLAlchemy connection engine
    engine = create_engine(db_url)
    
    # Initialize SessionLocal factory for executing transactions
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Import models here to register them with the metadata before calling create_all
    import app.models  # noqa: F401
    
    # Create all tables if they do not already exist in the database.
    Base.metadata.create_all(bind=engine)
