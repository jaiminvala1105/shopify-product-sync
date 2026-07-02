"""
Main Application Entry Point.

Responsible for setting up structured logging, validating system configuration,
initializing the PostgreSQL database connections, and triggering the synchronization runner.
"""

import sys
import logging
from app.config import Config
from app.database import init_db
from app.sync_service import SyncService

# Configure global logging format and level
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - [%(name)s] - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("main")

def main():
    logger.info("Initializing Shopify Product Sync application...")
    
    try:
        # Load and validate environment variables from .env
        Config.validate()
        logger.info("Configuration validated successfully.")
        
        # Initialize Database connection and create tables if they do not exist
        init_db()
        logger.info("Database initialized (schema verified/created).")
        
        # Initialize Synchronization orchestrator
        sync_service = SyncService()
        
        # Execute the sync pipeline
        sync_service.sync_products()
        
    except ValueError as val_err:
        logger.error(f"Configuration Error: {val_err}")
        sys.exit(1)
    except Exception as exc:
        logger.critical(f"A critical error occurred during startup initialization: {exc}")
        sys.exit(1)

if __name__ == "__main__":
    main()
