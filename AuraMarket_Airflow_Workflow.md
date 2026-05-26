# AuraMarket: Airflow ETL Workflow & Implementation Guide

This reference document provides the complete technical implementation details and visual execution workflow of the **AuraMarket data ingestion pipeline** (`auramarket_pipeline`) running in Apache Airflow.

---

## 🗺️ 1. Airflow Workflow Dependencies

The execution sequence is structured as a single sequential dependency chain to guarantee that raw data is completely loaded and processed before target catalog tables are updated:

```mermaid
graph LR
    trigger_airbyte_sync[1. trigger_airbyte_sync] --> wait_for_airbyte_sync[2. wait_for_airbyte_sync]
    wait_for_airbyte_sync --> preprocess_and_generate_sql[3. preprocess_and_generate_sql]
    preprocess_and_generate_sql --> import_dataset[4. import_dataset]
    import_dataset --> validate_auramarket_data[5. validate_auramarket_data]

    style trigger_airbyte_sync fill:#1b4d3e,stroke:#39ff14,stroke-width:1px,color:#fff
    style wait_for_airbyte_sync fill:#1b4d3e,stroke:#39ff14,stroke-width:1px,color:#fff
    style preprocess_and_generate_sql fill:#1b4d3e,stroke:#39ff14,stroke-width:1px,color:#fff
    style import_dataset fill:#1b4d3e,stroke:#39ff14,stroke-width:1px,color:#fff
    style validate_auramarket_data fill:#1b4d3e,stroke:#39ff14,stroke-width:1px,color:#fff
```

---

## 🛠️ 2. Core Task-by-Task Implementation Details

### 1️⃣ Task: `trigger_airbyte_sync`
* **Operator**: `AirbyteTriggerSyncOperator`
* **Objective**: Reaches out to the Airbyte server to initiate raw file loading from MinIO.
* **Implementation Code Snippet**:
```python
trigger_sync = AirbyteTriggerSyncOperator(
    task_id="trigger_airbyte_sync",
    airbyte_conn_id="airbyte_conn",
    connection_id="c1daa3c4-a8ea-4f87-bad1-d6617454d020",
    asynchronous=True,
)
```

---

### 2️⃣ Task: `wait_for_airbyte_sync`
* **Operator**: `AirbyteJobSensor`
* **Objective**: Pauses DAG execution and polls the Airbyte job until it reports completion.
* **Implementation Code Snippet**:
```python
wait_for_sync = AirbyteJobSensor(
    task_id="wait_for_airbyte_sync",
    airbyte_conn_id="airbyte_conn",
    airbyte_job_id=trigger_sync.output,
)
```

---

### 3️⃣ Task: `preprocess_and_generate_sql`
* **Operator**: `PythonOperator` calling `preprocess_and_generate_sql()`
* **Objective**: Checks for new entries in the stream, converts currencies (EUR ➡️ MAD), assigns category image URLs, and compiles statements.
* **Core Logic Flow**:
  1. Computes a stable Namespace UUID using:
     ```python
     row_id = f"{row['source']}_{make_hash(row['link'])}"
     product_uuid = uuid.uuid5(uuid.NAMESPACE_DNS, row_id)
     ```
  2. Directly queries the database target table `produits` to filter out existing catalog keys.
  3. Preprocesses raw titles, pricing, and conversions in-memory.
  4. Generates an SQL file containing:
     ```sql
     INSERT INTO produits (id, titre, description, prix, prix_min, categorie, image_url, stock, statut, date_publication, vendeur_id, prix_offre) 
     VALUES ('...', '...', '...', ..., ..., '...', '...', ..., 'ACTIF', NOW(), '...', ...) 
     ON CONFLICT (id) DO NOTHING;
     ```

---

### 4️⃣ Task: `import_dataset`
* **Operator**: `PythonOperator` calling `import_dataset()`
* **Objective**: Creates target catalog schemas, runs automatic database column migrations (`prix_offre`, `pourcentage_discount`, etc.), and executes inserts safely at driver-level.
* **Implementation Code**:
```python
def import_dataset():
    from sqlalchemy import create_engine, text
    import os

    engine = create_engine(DB_URL)

    # Ensure tables exist in target DB
    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS produits (
                id UUID PRIMARY KEY,
                titre VARCHAR(255) NOT NULL,
                description TEXT,
                prix DOUBLE PRECISION NOT NULL,
                prix_min DOUBLE PRECISION NOT NULL,
                categorie VARCHAR(255),
                image_url TEXT,
                stock INTEGER DEFAULT 0,
                statut VARCHAR(50),
                date_publication TIMESTAMP,
                vendeur_id UUID,
                prix_offre DOUBLE PRECISION
            );
        """))
        
        # Robust alter: Ensure column prix_offre exists in produits
        connection.execute(text("ALTER TABLE public.produits ADD COLUMN IF NOT EXISTS prix_offre DOUBLE PRECISION;"))

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS offres (
                id UUID PRIMARY KEY,
                titre VARCHAR(255),
                description TEXT,
                prix_propose DOUBLE PRECISION,
                prix_final DOUBLE PRECISION,
                statut VARCHAR(50),
                date_creation TIMESTAMP,
                date_expiration TIMESTAMP,
                date_debut TIMESTAMP,
                date_fin TIMESTAMP,
                pourcentage_discount DOUBLE PRECISION DEFAULT 0.0,
                produit_id UUID,
                acheteur_id UUID,
                agent_genere BOOLEAN DEFAULT FALSE
            );
        """))

        # Robust alter: Ensure offres columns exist
        connection.execute(text("ALTER TABLE public.offres ADD COLUMN IF NOT EXISTS pourcentage_discount DOUBLE PRECISION DEFAULT 0.0;"))
        connection.execute(text("ALTER TABLE public.offres ADD COLUMN IF NOT EXISTS agent_genere BOOLEAN DEFAULT FALSE;"))

    # Read and run generated SQL script
    sql_path = "/tmp/import_dataset.sql"
    if not os.path.exists(sql_path):
        return

    with open(sql_path, "r", encoding="utf-8") as f:
        queries = f.read()

    if not queries.strip():
        return

    with engine.begin() as connection:
        for statement in queries.split(";\n"):
            stmt_clean = statement.strip()
            # Ignore empty blocks and comment lines (e.g. headers or "-- No new data")
            if stmt_clean and not stmt_clean.startswith("--"):
                # Escape percent signs to prevent psycopg2 formatting errors
                stmt_escaped = stmt_clean.replace("%", "%%")
                connection.exec_driver_sql(stmt_escaped + ";")
```

---

### 5️⃣ Task: `validate_auramarket_data`
* **Operator**: `SQLExecuteQueryOperator`
* **Objective**: Safely updates database view `public.auramarket_clean` to point directly to `public.produits`.
* **Implementation Code Snippet**:
```python
validate_data = SQLExecuteQueryOperator(
    task_id="validate_auramarket_data",
    conn_id="auramarket_postgres_conn",
    sql="""
    DROP VIEW IF EXISTS public.auramarket_clean CASCADE;
    CREATE VIEW public.auramarket_clean AS
    SELECT *
    FROM public.produits;
    """,
)
```

---

## 🏛️ 3. Database Target Warehouse Schemas

Your cleaned dataset populates these two core relational tables inside your PostgreSQL database (`auramarket_product` schema):

### 📋 1. Table: `produits`
Stores active products loaded incrementally with normalized attributes:
* `id` (UUID, Primary Key): Deterministic UUID generated from source page link.
* `titre` (VARCHAR): Product name.
* `description` (TEXT): Detailed description text.
* `prix` (DOUBLE PRECISION): Raw/original price mapped in MAD.
* `prix_min` (DOUBLE PRECISION): Plancher price allowed for negotiation (default: 80% of original price).
* `categorie` (VARCHAR): Clean category (`Smartphones`, `Informatique`, `Gaming`, `Électroménager`, `Mode`, `Maison`, `Beauté`, `Sport`).
* `image_url` (TEXT): Curated visual assets assigned from Unsplash.
* `stock` (INTEGER): Available inventory quantity.
* `statut` (VARCHAR): Catalog status (`ACTIF`, `BLOQUE`, `VENDU`, `EN_ATTENTE`).
* `date_publication` (TIMESTAMP): Creation date.
* `vendeur_id` (UUID): Default seller identifier.
* `prix_offre` (DOUBLE PRECISION): Discount price from seller offers.

### 📋 2. Table: `offres`
Stores active promotions and discount campaign offers:
* `id` (UUID, Primary Key): Deterministic UUID generated from product key.
* `titre` (VARCHAR): Mapped discount title.
* `description` (TEXT): Campaign details.
* `prix_propose` (DOUBLE PRECISION): Reference original price.
* `prix_final` (DOUBLE PRECISION): Final discounted offer price.
* `statut` (VARCHAR): Mapped state (`VALIDEE`).
* `date_creation`, `date_expiration`, `date_debut`, `date_fin` (TIMESTAMP): Validation dates.
* `pourcentage_discount` (DOUBLE PRECISION): Discount rate percentage (calculated dynamically).
* `produit_id` (UUID): Foreign key linking back to `produits`.
* `acheteur_id` (UUID): Target buyer identifier.
* `agent_genere` (BOOLEAN): States whether negotiation agents triggered the offer.
