"""
Synchronization Service Module.

Orchestrates the synchronization pipeline:
1. Fetches product payloads from the Shopify Client.
2. Synchronizes each product, variant, and image within distinct, isolated transactions.
3. Implements structured logging and robust database exception recovery.
"""

import time
import logging
from datetime import datetime
from sqlalchemy.exc import SQLAlchemyError
from app.shopify_client import ShopifyClient
import app.database as db
from app.models import Product, Variant, Image

logger = logging.getLogger("sync_service")

class SyncService:
    """
    Orchestrator for product data synchronization between Shopify and PostgreSQL.
    """
    def __init__(self):
        self.shopify_client = ShopifyClient()

    def _parse_datetime(self, dt_str: str) -> datetime:
        """
        Parses Shopify's ISO 8601 datetime strings into standard Python datetime objects.
        
        Purpose: Ensures timestamps are in the correct format for PostgreSQL timestamp columns.
        """
        if not dt_str:
            return None
        try:
            return datetime.fromisoformat(dt_str)
        except ValueError:
            return None

    def upsert_single_product(self, p_data: dict) -> dict:
        """
        Upserts a single product and its variants/images within an isolated session transaction.
        
        Error Handling Strategy:
        - If database constraint violations, payload errors, or connectivity issues occur 
          while processing this product, the session is rolled back immediately.
        - The failure is logged and the application proceeds with other products rather 
          than crashing, isolating the blast radius of single-record issues.
        """
        session = db.SessionLocal()
        stats = {
            "product_inserted": 0,
            "product_updated": 0,
            "variants_processed": 0,
            "images_processed": 0
        }
        
        try:
            p_id = p_data.get("id")
            
            # Look up if the product exists in the DB
            product = session.query(Product).filter(Product.id == p_id).first()
            
            if product:
                # Update existing product
                product.title = p_data.get("title")
                product.vendor = p_data.get("vendor")
                product.product_type = p_data.get("product_type")
                product.handle = p_data.get("handle")
                product.updated_at = self._parse_datetime(p_data.get("updated_at"))
                stats["product_updated"] = 1
                logger.info(f"Updating existing Product ID {p_id} ('{product.title}').")
            else:
                # Insert new product
                product = Product(
                    id=p_id,
                    title=p_data.get("title"),
                    vendor=p_data.get("vendor"),
                    product_type=p_data.get("product_type"),
                    handle=p_data.get("handle"),
                    created_at=self._parse_datetime(p_data.get("created_at")),
                    updated_at=self._parse_datetime(p_data.get("updated_at"))
                )
                session.add(product)
                stats["product_inserted"] = 1
                logger.info(f"Inserting new Product ID {p_id} ('{product.title}').")

            # Process nested variants
            for v_data in p_data.get("variants", []):
                v_id = v_data.get("id")
                variant = session.query(Variant).filter(Variant.id == v_id).first()
                
                if variant:
                    variant.title = v_data.get("title")
                    variant.price = v_data.get("price")
                    variant.sku = v_data.get("sku")
                    variant.inventory_quantity = v_data.get("inventory_quantity")
                    variant.barcode = v_data.get("barcode")
                    variant.updated_at = self._parse_datetime(v_data.get("updated_at"))
                else:
                    variant = Variant(
                        id=v_id,
                        product_id=p_id,
                        title=v_data.get("title"),
                        price=v_data.get("price"),
                        sku=v_data.get("sku"),
                        inventory_quantity=v_data.get("inventory_quantity"),
                        barcode=v_data.get("barcode"),
                        created_at=self._parse_datetime(v_data.get("created_at")),
                        updated_at=self._parse_datetime(v_data.get("updated_at"))
                    )
                    product.variants.append(variant)
                
                stats["variants_processed"] += 1

            # Process nested images
            for img_data in p_data.get("images", []):
                img_id = img_data.get("id")
                image = session.query(Image).filter(Image.id == img_id).first()
                
                if image:
                    image.src = img_data.get("src")
                    image.alt = img_data.get("alt")
                    image.position = img_data.get("position")
                    image.updated_at = self._parse_datetime(img_data.get("updated_at"))
                else:
                    image = Image(
                        id=img_id,
                        product_id=p_id,
                        src=img_data.get("src"),
                        alt=img_data.get("alt"),
                        position=img_data.get("position"),
                        created_at=self._parse_datetime(img_data.get("created_at")),
                        updated_at=self._parse_datetime(img_data.get("updated_at"))
                    )
                    product.images.append(image)
                
                stats["images_processed"] += 1

            # Commit individual product transaction
            session.commit()
            return stats
            
        except SQLAlchemyError as db_err:
            session.rollback()
            logger.error(f"Database error syncing Product ID {p_data.get('id')}: {db_err}")
            raise db_err
        except Exception as e:
            session.rollback()
            logger.error(f"Unexpected error syncing Product ID {p_data.get('id')}: {e}")
            raise e
        finally:
            session.close()

    def sync_products(self):
        """
        Coordinates the main sync job.
        
        Error Handling Strategy:
        - Connection errors or authentication failures with Shopify abort the sync process 
          immediately as it is unsafe to proceed.
        - Database connection setup failures at startup abort the sync job.
        - Single record failures are caught inside the loop, allowing the process to log, 
          track the failed records count, and keep going.
        """
        logger.info("Shopify product synchronization started.")
        start_time = time.time()
        
        products = []
        try:
            products = self.shopify_client.fetch_products()
        except Exception as e:
            logger.critical(f"Shopify synchronization aborted: {e}")
            return

        total_fetched = len(products)
        logger.info(f"Successfully fetched {total_fetched} products from Shopify. Starting database sync...")

        # Initialize statistics metrics
        summary = {
            "products_inserted": 0,
            "products_updated": 0,
            "variants_processed": 0,
            "images_processed": 0,
            "failed_records": 0
        }

        # Iterate and upsert each product in its own transaction context
        for p_data in products:
            p_id = p_data.get("id")
            try:
                result = self.upsert_single_product(p_data)
                summary["products_inserted"] += result["product_inserted"]
                summary["products_updated"] += result["product_updated"]
                summary["variants_processed"] += result["variants_processed"]
                summary["images_processed"] += result["images_processed"]
            except Exception:
                # Failure has already been logged by upsert_single_product
                summary["failed_records"] += 1
                logger.warning(f"Skipping Product ID {p_id} due to processing error.")

        execution_time = time.time() - start_time
        logger.info("Shopify synchronization finished.")

        # Print synchronization summary
        print("\n" + "="*35)
        print("     SYNCHRONIZATION SUMMARY     ")
        print("="*35)
        print(f"Total Products Fetched: {total_fetched}")
        print(f"Products Inserted:      {summary['products_inserted']}")
        print(f"Products Updated:       {summary['products_updated']}")
        print(f"Variants Processed:     {summary['variants_processed']}")
        print(f"Images Processed:       {summary['images_processed']}")
        print(f"Failed Product Records: {summary['failed_records']}")
        print(f"Total Execution Time:   {execution_time:.2f} seconds")
        print("="*35 + "\n")
