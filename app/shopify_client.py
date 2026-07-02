"""
Shopify Client Module.

Communicates with the Shopify Admin REST API using the requests library.
Handles authentication, timeouts, rate-limiting (HTTP 429) with Retry-After or exponential backoff,
and specific HTTP status code categorization.
"""

import time
import logging
import requests
from app.config import Config

logger = logging.getLogger("shopify_client")

class ShopifyClient:
    """
    Shopify API client to fetch product data using Admin REST API.
    """
    def __init__(self):
        self.shop_url = Config.SHOPIFY_SHOP_URL
        self.access_token = Config.SHOPIFY_ACCESS_TOKEN
        self.api_version = Config.SHOPIFY_API_VERSION

        if getattr(Config, "USE_MOCK", False):
            self.shop_url = "mock-store.myshopify.com"
            self.access_token = "mock-token"
        elif not self.shop_url or not self.access_token:
            raise ValueError("Shopify credentials not initialized. Check your environment variables.")

        # Ensure the shop_url is just the host name
        self.shop_url = self.shop_url.replace("https://", "").replace("http://", "").strip("/")

        # Base API URL
        self.base_url = f"https://{self.shop_url}/admin/api/{self.api_version}"
        
        # Headers for authenticated Admin API request
        self.headers = {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json"
        }

    def fetch_products(self, max_retries: int = 3) -> list:
        """
        Fetches products from the Shopify Admin REST API.
        
        Implements error handling, timeout handling, and rate limit backoff (HTTP 429).
        
        Returns:
            list: List of products (dictionaries).
        Raises:
            Exception: If authentication fails, requests time out, or connection fails after retries.
        """
        if getattr(Config, "USE_MOCK", False):
            logger.info("Running in MOCK mode. Generating simulated product data...")
            return [
                {
                    "id": 1111111111,
                    "title": "Mock Premium T-Shirt",
                    "vendor": "Mock Vendor",
                    "product_type": "Apparel",
                    "handle": "mock-premium-t-shirt",
                    "created_at": "2026-07-01T12:00:00Z",
                    "updated_at": "2026-07-02T08:00:00Z",
                    "variants": [
                        {
                            "id": 2222222221,
                            "title": "Small / Red",
                            "price": "19.99",
                            "sku": "TSHIRT-RED-S",
                            "inventory_quantity": 50,
                            "barcode": "1234567890",
                            "created_at": "2026-07-01T12:00:00Z",
                            "updated_at": "2026-07-02T08:00:00Z"
                        },
                        {
                            "id": 2222222222,
                            "title": "Medium / Blue",
                            "price": "21.99",
                            "sku": "TSHIRT-BLUE-M",
                            "inventory_quantity": 30,
                            "barcode": "1234567891",
                            "created_at": "2026-07-01T12:00:00Z",
                            "updated_at": "2026-07-02T08:00:00Z"
                        }
                    ],
                    "images": [
                        {
                            "id": 3333333331,
                            "src": "https://example.com/tshirt-red.jpg",
                            "alt": "Mock Red T-Shirt",
                            "position": 1,
                            "created_at": "2026-07-01T12:00:00Z",
                            "updated_at": "2026-07-02T08:00:00Z"
                        }
                    ]
                },
                {
                    "id": 1111111112,
                    "title": "Mock Leather Jacket",
                    "vendor": "Mock Leather Co",
                    "product_type": "Outerwear",
                    "handle": "mock-leather-jacket",
                    "created_at": "2026-07-01T14:00:00Z",
                    "updated_at": "2026-07-02T09:00:00Z",
                    "variants": [
                        {
                            "id": 2222222223,
                            "title": "Large / Black",
                            "price": "149.99",
                            "sku": "JACKET-BLK-L",
                            "inventory_quantity": 10,
                            "barcode": "1234567892",
                            "created_at": "2026-07-01T14:00:00Z",
                            "updated_at": "2026-07-02T09:00:00Z"
                        }
                    ],
                    "images": []
                }
            ]
        url = f"{self.base_url}/products.json"
        attempt = 0
        backoff_factor = 2

        while attempt <= max_retries:
            try:
                logger.info(f"Sending GET request to Shopify products endpoint (Attempt {attempt + 1}/{max_retries + 1})...")
                response = requests.get(url, headers=self.headers, timeout=10)
                
                # Check for rate limiting
                if response.status_code == 429:
                    attempt += 1
                    if attempt > max_retries:
                        raise Exception("Shopify API Rate Limit exceeded. Max retries reached.")
                    
                    # Read Retry-After header. Defaults to exponential backoff if not present
                    retry_after_str = response.headers.get("Retry-After")
                    if retry_after_str:
                        wait_time = float(retry_after_str)
                        logger.warning(f"Rate limited (HTTP 429). Shopify requested waiting {wait_time} seconds. Sleeping...")
                    else:
                        wait_time = backoff_factor ** attempt
                        logger.warning(f"Rate limited (HTTP 429). Retry-After header missing. Backing off for {wait_time} seconds...")
                    
                    time.sleep(wait_time)
                    continue

                # Raise exceptions for other 4xx/5xx status codes
                response.raise_for_status()
                
                data = response.json()
                products = data.get("products", [])
                logger.info(f"Successfully fetched {len(products)} products from Shopify.")
                return products
                
            except requests.exceptions.Timeout as timeout_err:
                attempt += 1
                logger.warning(f"Connection timeout (Attempt {attempt}/{max_retries + 1}): {timeout_err}")
                if attempt > max_retries:
                    raise Exception("Failed to connect to Shopify API: request timed out.")
                time.sleep(backoff_factor ** attempt)
                
            except requests.exceptions.HTTPError as http_err:
                status = http_err.response.status_code
                err_text = http_err.response.text
                
                # Handle authentication errors specifically
                if status in (401, 403):
                    raise Exception(f"Shopify Authentication Failed (HTTP {status}): Access denied. Check API credentials.")
                
                raise Exception(f"Shopify REST API HTTP Error {status}: {err_text}")
                
            except requests.exceptions.RequestException as req_err:
                raise Exception(f"Shopify REST API Network/Connection Error: {req_err}")
                
        raise Exception("Failed to retrieve products from Shopify API due to repeated failures.")
