# Shopify Product Sync

A modular Python application that synchronizes product data from a Shopify development store into a PostgreSQL database using the Shopify Admin REST API and SQLAlchemy ORM.

The application performs idempotent synchronization by inserting new records and updating existing ones without creating duplicates. It is designed with a clean architecture, structured logging, and fault-tolerant error handling.

---

## Tech Stack

- Python 3.12+
- Shopify Admin REST API
- PostgreSQL
- SQLAlchemy
- Requests
- python-dotenv

---

## Features

- Synchronizes Shopify products, variants, images, pricing, inventory, and related product information.
- Performs idempotent synchronization using Shopify IDs as unique identifiers.
- Inserts new records and updates existing records without creating duplicates.
- Automatically creates required database tables on the first run.
- Handles Shopify API authentication, connection failures, and rate limiting.
- Retries HTTP 429 responses using the `Retry-After` header or exponential backoff.
- Uses isolated database transactions so failures in one product do not interrupt the remaining synchronization process.
- Stores credentials securely using environment variables.
- Displays a synchronization summary after each execution.

---

## Project Structure

```text
shopify-product-sync/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── shopify_client.py
│   └── sync_service.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Prerequisites

- Python 3.12 or later
- PostgreSQL
- Shopify Development Store
- Shopify Admin API Access Token

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd shopify-product-sync
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

**Windows**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Variables

Create a `.env` file using the provided template.

```bash
cp .env.example .env
```

Example:

```ini
SHOPIFY_SHOP_URL=your-store.myshopify.com
SHOPIFY_ACCESS_TOKEN=your_admin_api_access_token
SHOPIFY_API_VERSION=2024-04

DB_HOST=localhost
DB_PORT=5432
DB_NAME=shopify_sync
DB_USER=postgres
DB_PASSWORD=your_password
```

---

## Database Setup

Create the PostgreSQL database.

```sql
CREATE DATABASE shopify_sync;
```

The application automatically creates the required tables on the first run.

---

## Running the Application

```bash
python -m app.main
```

---

## Synchronization Workflow

1. Load configuration from the `.env` file.
2. Connect to PostgreSQL.
3. Initialize the database schema if required.
4. Fetch products from the Shopify Admin REST API.
5. Check whether each product already exists.
6. Insert new products or update existing ones.
7. Synchronize variants and images.
8. Commit the transaction for each product.
9. Display a synchronization summary.

---

## Example Output

```text
===================================
     SYNCHRONIZATION SUMMARY
===================================
Total Products Fetched: 50
Products Inserted:      50
Products Updated:       0
Variants Processed:     65
Images Processed:       80
Failed Product Records: 0
Total Execution Time:   2.08 seconds
===================================
```

Running the application again updates existing records instead of inserting duplicates.

```text
===================================
     SYNCHRONIZATION SUMMARY
===================================
Total Products Fetched: 50
Products Inserted:      0
Products Updated:       50
Variants Processed:     65
Images Processed:       80
Failed Product Records: 0
===================================
```

---

## Error Handling

### API Errors

- Handles authentication failures (401/403)
- Handles connection and timeout errors
- Retries HTTP 429 rate-limited requests using the `Retry-After` header or exponential backoff

### Database Errors

- Rolls back failed transactions
- Continues processing remaining products
- Logs errors without terminating the synchronization process

---

## Assumptions

- Shopify Product IDs, Variant IDs, and Image IDs are globally unique and used as primary keys.
- Deleting a product cascades deletion of related variants and images.
- The application synchronizes data from a single Shopify development store.

---

## Future Improvements

- Support Shopify API pagination for stores with more than 250 products.
- Implement webhook-based real-time synchronization.
- Synchronize product deletions from Shopify.
- Schedule automatic synchronization using Cron or Windows Task Scheduler.
- Add unit and integration tests.
