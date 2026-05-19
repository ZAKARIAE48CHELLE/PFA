# AuraMarket End-to-End Data Pipeline Architecture

This document outlines the simplified system architecture, component integrations, and execution flow of the AuraMarket data warehouse ingestion pipeline.

---

## 1. System Architecture Diagram

```mermaid
graph TD
    %% Define Nodes
    subgraph Data Sources & Raw Storage [1. Data Sources & Raw Storage]
        A1[Crawler / Scraping Script] -->|Uploads JSONL files| B[(MinIO Bucket: auramarket-raw)]
        style B fill:#3a0066,stroke:#8833ff,stroke-width:2px,color:#fff
    end

    subgraph Data Ingestion Layer [2. Data Ingestion Layer]
        B -->|Every 5 mins Sync| AB[Airbyte Sync Connection]
        AB -->|Writes raw stream| C[(PostgreSQL Staging: public.auramarket_stream)]
        style C fill:#003366,stroke:#3399ff,stroke-width:2px,color:#fff
    end

    subgraph Airflow DAG Orchestration [3. Airflow DAG Orchestration]
        AF[Airflow Scheduler] -->|1. Triggers Sync| AB
        AF -->|2. Runs Pretreatment & SQL Generation| D[preprocess_and_generate_sql Task]
        AF -->|3. Runs Catalog Load| E[import_dataset Task]
        AF -->|4. Runs View Refresh| F[validate_auramarket_data Task]
        
        style AF fill:#226622,stroke:#55cc55,stroke-width:2px,color:#fff
    end

    subgraph Direct In-Memory Preprocessing & Generation [4. Preprocessing & Generation]
        C --> D
        D -->|Checks for new records & generates SQL| G[File: /tmp/import_dataset.sql]
        style G fill:#555,stroke:#999,stroke-width:2px,color:#fff
    end

    subgraph Final Target Warehouse [5. Final Target Warehouse]
        G --> E
        E -->|ON CONFLICT DO NOTHING| H[(Target Table: produits)]
        E -->|ON CONFLICT DO NOTHING| I[(Target Table: offres)]
        H -->|Creates Clean View| J[(public.auramarket_clean)]
        style H fill:#004411,stroke:#33cc66,stroke-width:2px,color:#fff
        style I fill:#004411,stroke:#33cc66,stroke-width:2px,color:#fff
    end

    %% Class styles
    classDef default fill:#111,stroke:#333,color:#fff;
```

---

## 2. Ingestion & Transformation Flow

### Stage 1: Raw Uploads (MinIO)
Crawling/Scraping scripts upload Jumia, Amazon, CDiscount, and Steam raw data as standard **JSONL** (JSON Lines) files to a MinIO bucket named `auramarket-raw`.

### Stage 2: Airbyte Ingestion
* **Source**: S3/MinIO source configuration pointing to the `auramarket-raw` bucket.
* **Destination**: PostgreSQL destination pointing to database `auramarket_product`.
* **Sync Schedule**: Triggered programmatically via Airflow every 5 minutes, running the raw ingestion into `public.auramarket_stream`.

### Stage 3 & 4: Direct Preprocessing & SQL Generation (`preprocess_and_generate_sql`)
* **Delta Extraction**: Reads raw data from the stream table, computes deterministic UUIDs based on product attributes, and queries target `produits` to identify and process **only new records**.
* **In-Memory Preprocessing**: Normalizes titles, parses prices, converts currencies (EUR to MAD), and filters entries through quality control standards.
* **Metadata & Visual Assets**: Assigns category-aligned Unsplash image URLs, seller details, stock levels, and promotional statistics.
* **SQL Output**: Generates idempotent SQL statements (`INSERT INTO ... ON CONFLICT (id) DO NOTHING;`) directly into `/tmp/import_dataset.sql`.

### Stage 5: Final Catalog Load (`import_dataset`)
* **Database Catalog Insertion**: Assures database tables exist and executes the `/tmp/import_dataset.sql` transactional script inside your target `produits` and `offres` tables safely.
* **Clean View Refresh**: Refreshes view `public.auramarket_clean` to query `public.produits` directly, preserving integration.

---

## 3. How to Deploy & Manage

### Docker Container Controls
Make sure the Postgres, Microservices, and Airflow environments are started:
```powershell
# Start database backend
cd "AURA_MARKET/microservices"
docker-compose up -d

# Start Airflow environment
cd "airflow"
docker-compose up -d
```

### Airflow Orchestration UI Setup
Open the Airflow Dashboard at `http://localhost:8080` (credentials: `admin`/`admin`):
1. **Unpause the DAG**: Search for `auramarket_pipeline` and switch it to **Active**.
2. **Trigger Pipeline**: Run the pipeline manually to watch the entire ETL pipeline fetch from MinIO, process incrementally, and update the catalog!
