# AuraMarket: Complete End-to-End Data Pipeline & ETL Guide

This reference document explains the complete lifecycle of product data inside the **AuraMarket** platform. It traces every step—from scraping raw pages, hosting them on object storage, orchestrating ingestion, cleaning data, generating transactional inserts, and updating the database for consumption by the JADE Java agents.

---

## 🗺️ 1. Global Data Flow Architecture

The data flows through five progressive states to ensure maximum performance, deduplication, and catalog cleanliness:

```mermaid
graph TD
    %% Source & Scrapers
    A[Web Scrapers: Jumia, Amazon, Steam] -->|Writes local .jsonl| B[MinIO S3-Compatible Bucket]
    
    %% Ingestion
    B -->|Synchronizes every 5 mins| C[Airbyte connection]
    C -->|Dumps raw streams| D[(Postgres Staging: public.auramarket_stream)]
    
    %% Orchestration
    E[Airflow auramarket_pipeline] -->|1. Triggers Sync| C
    E -->|2. Runs Preprocessing & SQL Generation| F[Python: preprocess_and_generate_sql]
    
    %% Processing & Deduplication
    D --> F
    F -->|Compares deterministic UUIDs with catalog| G[(Postgres Catalog: public.produits)]
    F -->|Generates new inserts| H[File: /tmp/import_dataset.sql]
    
    %% Catalog Load
    E -->|3. Runs Import| I[Python: import_dataset]
    H --> I
    I -->|ON CONFLICT DO NOTHING| G
    I -->|ON CONFLICT DO NOTHING| J[(Postgres catalog: public.offres)]
    
    %% Consumer Layer
    G -->|Refreshes clean view| K[(public.auramarket_clean)]
    K -->|Read by JADE AgentNegociation| L[Java Agent Negociation]
    
    style B fill:#3a0066,stroke:#8833ff,stroke-width:2px,color:#fff
    style D fill:#003366,stroke:#3399ff,stroke-width:2px,color:#fff
    style G fill:#004411,stroke:#33cc66,stroke-width:2px,color:#fff
    style J fill:#004411,stroke:#33cc66,stroke-width:2px,color:#fff
    style K fill:#226666,stroke:#33cccc,stroke-width:2px,color:#fff
    style L fill:#664400,stroke:#ffaa00,stroke-width:2px,color:#fff
```

---

## ⚙️ 2. Detailed Pipeline Steps

### 📌 Step 1: Raw Web Scraping (`.jsonl`)
* **Objective**: Periodically scrape ecommerce and gaming platforms (Jumia, Amazon, CDiscount, Steam).
* **Format**: Scrapers output records as **JSON Lines (JSONL)** files. Each line represents a self-contained product containing raw attributes:
  ```json
  {"title": "Samsung Galaxy S23", "price_initial": "850 EUR", "price_offre": "799 EUR", "rating": "4.5 stars", "link": "http...", "source": "Amazon", "currency": "EUR"}
  ```

### 📌 Step 2: Storage Object Layer (MinIO)
* **Objective**: Store the raw scraped files in an enterprise-ready, S3-compatible cloud storage bucket.
* **Mechanism**: Scrapers upload the generated `.jsonl` files directly into a MinIO bucket called `auramarket-raw`.

### 📌 Step 3: Stream Ingestion (Airbyte)
* **Objective**: Fetch raw streams from MinIO and stage them in PostgreSQL.
* **Mechanism**: Airbyte runs a manual sync schedule controlled by Airflow. It reads the files in the `auramarket-raw` bucket and appends them directly into `public.auramarket_stream` as a staging layer.

### 📌 Step 4: Incremental Preprocessing & Generation (Airflow Task 1)
* **Objective**: Filter out duplicates, clean and normalize raw data, and compile it into SQL statements.
* **Flow**:
  1. **Delta Filtering**: The task computes a **deterministic UUID** using Python's `uuid.uuid5` algorithm for every product in `auramarket_stream` based on its source and link (e.g. `JUM_24fa82d`).
  2. It queries your final `produits` table to find existing IDs and filters out any products that are already in your catalog.
  3. **In-Memory Normalization**: For only the *new* products, it cleanses titles, parses messy rating/price values, and converts currencies (EUR prices are converted to MAD using current exchange rates).
  4. **Category & Visual Asset Mapping**: Standardizes categories and dynamically maps high-resolution, matching Unsplash pictures to give the frontend and dashboard a premium visual layout.
  5. **Script Writing**: Outputs transactional, idempotent SQL statements into `/tmp/import_dataset.sql`:
     ```sql
     INSERT INTO produits (...) VALUES (...) ON CONFLICT (id) DO NOTHING;
     INSERT INTO offres (...) VALUES (...) ON CONFLICT (id) DO NOTHING;
     ```

### 📌 Step 5: Final Catalog Load (Airflow Task 2)
* **Objective**: Inject the clean items into the target database tables.
* **Flow**:
  1. Assures the primary tables `produits` and `offres` exist.
  2. Runs migrations to alter the existing tables and automatically add any missing columns (e.g. `prix_offre` in `produits`, `pourcentage_discount` in `offres`).
  3. Bypasses SQLAlchemy's colon compiler by using the driver-level `exec_driver_sql()` method to insert the records inside a secure database transaction.

### 📌 Step 6: View Refresh & Java Agent Consumption
* **Objective**: Update the clean view for consumption by other services.
* **Flow**:
  1. Drops and re-creates the database view `public.auramarket_clean` to point directly to `public.produits`.
  2. **Negotiation bridge**: The JADE `AgentNegociation` agent reads the catalog from `auramarket_clean` / `produits` to negotiate deals, establish plancher pricing policies, and activate active offers!

---

## 🚀 3. How to Deploy & Monitor

### 1️⃣ Start Docker Services
Make sure your PostgreSQL, Microservices, and Airflow containers are running:
```powershell
# Start Postgres & Catalog Microservices
cd "AURA_MARKET/microservices"
docker-compose up -d --build

# Start Apache Airflow orchestrator
cd "airflow"
docker-compose up -d
```

### 2️⃣ Connections inside the Airflow UI
In the Airflow Dashboard (`http://localhost:8080`), add your connection parameters under **Admin ➡️ Connections**:
* **`airbyte_conn`**: HTTP type, Host: `airbyte-abctl-control-plane` (or network proxy), Port: `80`
* **`auramarket_postgres_conn`**: Postgres type, Host: `auramarket-postgres`, Port: `5432`, Database: `auramarket_product`, User: `postgres`, Password: `1708`

### 3️⃣ Running the Pipeline
Toggle `auramarket_pipeline` to **Active** inside the Airflow DAG list and click **Trigger**. Airflow will seamlessly orchestrate the MinIO-to-PostgreSQL ETL pipeline.

---

## 🎯 4. Idempotency & Cleanliness Standards
* **No Table Bloat**: The intermediate `auramarket_preprocessed` database table has been completely removed to avoid table clutter. All calculations are performed efficiently in-memory during the Airflow DAG task execution.
* **Zero Duplication**: Because product IDs are compiled into deterministic, namespace-isolated UUIDs (`uuid.uuid5`), multiple scraper syncs will map to identical IDs. The `ON CONFLICT (id) DO NOTHING` clauses guarantee no database catalog duplication occurs!
