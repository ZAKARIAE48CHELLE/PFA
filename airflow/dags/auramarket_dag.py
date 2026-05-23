from datetime import datetime, timedelta, timezone
import re
import math
import hashlib

import pandas as pd
from sqlalchemy import create_engine

from airflow import DAG
from airflow.providers.airbyte.operators.airbyte import AirbyteTriggerSyncOperator
from airflow.providers.airbyte.sensors.airbyte import AirbyteJobSensor
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.operators.python import PythonOperator


# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────

AIRBYTE_CONNECTION_ID = "9899cb35-6497-4152-b0ca-4beb79b3297e"

DB_URL = (
    "postgresql+psycopg2://postgres:1708"
    "@auramarket-postgres:5432/auramarket_product"
)

EUR_TO_MAD = 10.85

default_args = {
    "owner": "auramarket",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def parse_price(raw):

    if raw is None or (
        isinstance(raw, float)
        and math.isnan(raw)
    ):
        return None

    if isinstance(raw, (int, float)):
        return float(raw)

    raw = str(raw).strip()

    if not raw:
        return None

    raw = raw.split("/")[0]

    raw = re.sub(r"[€$£DH\s]", "", raw)

    raw = raw.replace(",", ".")

    raw = re.sub(r"[^\d.]", "", raw)

    if not raw:
        return None

    try:
        return float(raw)

    except:
        return None


def eur_to_mad(value):

    if value is None:
        return None

    return round(value * EUR_TO_MAD, 2)


def convert_prices_to_mad(
    price_initial,
    price_offre,
    currency
):

    if currency == "EUR":

        return (
            eur_to_mad(price_initial),
            eur_to_mad(price_offre)
        )

    return (
        price_initial,
        price_offre
    )


def parse_rating(raw):

    if raw is None or raw == "":
        return None

    try:

        value = float(str(raw).strip())

        if 0 <= value <= 5:
            return round(value, 2)

        return None

    except:
        return None


def clean_title(raw):

    if not raw:
        return ""

    return re.sub(
        r"\s+",
        " ",
        str(raw)
    ).strip()


def compute_discount_pct(
    price_initial,
    price_offre
):

    if (
        price_initial
        and price_offre
        and price_initial > 0
    ):

        pct = (
            (price_initial - price_offre)
            / price_initial
        ) * 100

        return round(pct, 2)

    return None


def parse_date_str(raw):

    if raw is None:
        return None

    raw = str(raw).strip()

    if re.match(r"^\d{4}-\d{2}-\d{2}$", raw):
        return raw

    return None


def make_row_id(source, link):

    h = hashlib.md5(
        f"{source}|{link}".encode()
    ).hexdigest()[:12]

    return f"{source[:3].upper()}_{h}"


def flag_duplicates(df):

    df = df.copy()

    df["is_duplicate"] = df.duplicated(
        subset=[
            "title_clean",
            "price_offre_mad",
            "source"
        ],
        keep="first"
    )

    return df


# ─────────────────────────────────────────────
# QUALITY RULES
# ─────────────────────────────────────────────

def apply_quality_rules(df):

    # Remove empty titles
    df = df[
        df["title_clean"].str.len() > 0
    ].copy()

    # Keep rows with at least one price
    has_price = (
        df["price_initial"].notna()
        | df["price_offre"].notna()
    )

    df = df[has_price].copy()

    # Cap unrealistic values
    for col in [
        "price_initial",
        "price_offre",
        "price_initial_mad",
        "price_offre_mad",
    ]:

        df[col] = df[col].where(
            df[col].isna()
            | (
                (df[col] >= 0)
                & (df[col] <= 1_000_000)
            )
        )

    # Clip discount
    df["discount_pct"] = df[
        "discount_pct"
    ].clip(0, 99)

    # Remove duplicates
    df = flag_duplicates(df)

    df = df[
        ~df["is_duplicate"]
    ].copy()

    return df


# ─────────────────────────────────────────────
# PREPROCESS & SQL SCRIPT GENERATION TASK
# ─────────────────────────────────────────────

def preprocess_and_generate_sql():
    import uuid
    import random
    import pandas as pd
    from sqlalchemy import create_engine

    engine = create_engine(DB_URL)

    # 1. Fetch raw data from stream
    print("Reading raw Airbyte data from stream...")
    try:
        df = pd.read_sql("SELECT * FROM public.auramarket_stream", engine)
        print(f"{len(df):,} raw rows loaded.")
    except Exception as e:
        print("No raw stream table found, or error reading:", e)
        with open("/tmp/import_dataset.sql", "w", encoding="utf-8") as f:
            f.write("-- No raw data\n")
        return

    if df.empty:
        print("Raw stream is empty.")
        with open("/tmp/import_dataset.sql", "w", encoding="utf-8") as f:
            f.write("-- Raw stream empty\n")
        return

    # 2. Check which ones already exist in target table 'produits' using deterministic UUID
    try:
        existing_product_ids = set(pd.read_sql("SELECT id::text FROM public.produits", engine)["id"])
    except Exception as e:
        print("No existing produits table or error reading, assuming empty:", e)
        existing_product_ids = set()

    # Generate stable string ID for each raw record
    df["row_id"] = df.apply(
        lambda row: make_row_id(
            str(row.get("source", "")),
            str(row.get("link", ""))
        ),
        axis=1
    )

    # Apply deterministic UUID conversion based on stable row ID to prevent duplication
    df["p_uuid"] = df["row_id"].apply(lambda rid: str(uuid.uuid5(uuid.NAMESPACE_DNS, str(rid))))
    
    # Filter to process and generate SQL for ONLY the new ones
    df_new = df[~df["p_uuid"].isin(existing_product_ids)].copy()
    print(f"Found {len(df_new):,} new products to process straight to target catalog.")

    if df_new.empty:
        print("All products in the stream have already been loaded.")
        with open("/tmp/import_dataset.sql", "w", encoding="utf-8") as f:
            f.write("-- All products already loaded\n")
        return

    # 3. Clean and normalize ONLY the new records in-memory
    df_new["title_clean"] = df_new["title_clean"].apply(clean_title)
    df_new["price_initial"] = df_new["price_initial"].apply(parse_price)
    df_new["price_offre"] = df_new["price_offre"].apply(parse_price)
    df_new["rating"] = df_new["rating"].apply(parse_rating)
    df_new["date"] = df_new["date"].apply(parse_date_str)

    # Prices normalization logic
    def normalize_prices(row):
        p_init = row["price_initial"]
        p_offre = row["price_offre"]
        if p_init is None and p_offre is not None:
            p_init = p_offre
            p_offre = None
        elif p_init is not None and p_offre is not None and p_init == p_offre:
            p_offre = None
        row["price_initial"] = p_init
        row["price_offre"] = p_offre
        return row

    df_new = df_new.apply(normalize_prices, axis=1)

    # Discount Calculation
    df_new["discount_pct"] = df_new.apply(
        lambda row: compute_discount_pct(
            row["price_initial"],
            row["price_offre"]
        ),
        axis=1
    )

    # Currency conversions to MAD
    mad_prices = df_new.apply(
        lambda row: convert_prices_to_mad(
            row["price_initial"],
            row["price_offre"],
            row.get("currency", "MAD")
        ),
        axis=1,
        result_type="expand"
    )
    df_new["price_initial_mad"] = mad_prices[0]
    df_new["price_offre_mad"] = mad_prices[1]

    df_new["eur_to_mad_rate"] = df_new["currency"].apply(
        lambda x: EUR_TO_MAD if x == "EUR" else None
    )

    # Apply quality rules
    df_new = apply_quality_rules(df_new)
    print(f"{len(df_new):,} records ready after cleaning and QA filters.")

    if df_new.empty:
        print("No valid products remaining after quality checks.")
        with open("/tmp/import_dataset.sql", "w", encoding="utf-8") as f:
            f.write("-- No valid products remaining after QA\n")
        return

    # 4. Generate SQL script with category mappings and visual assets
    category_mapping = {
        'Smartphones': 'Smartphones',
        'Tablettes': 'Smartphones',
        'Téléphones & Tablettes': 'Smartphones',
        'Tlphones & Tablettes': 'Smartphones',
        'TV & Home Cinéma': 'Smartphones',
        'TV & Home Cinma': 'Smartphones',
        
        'Informatique': 'Informatique',
        'Audio': 'Informatique',
        'Photo & Caméra': 'Informatique',
        'Photo & Camra': 'Informatique',
        'Accessoires': 'Informatique',
        'Électronique': 'Informatique',
        'lectronique': 'Informatique',
        
        'Gaming': 'Gaming',
        'Steam Specials': 'Gaming',
        'Steam Top Sellers': 'Gaming',
        'Steam All Games': 'Gaming',
        'Jouets': 'Gaming',
        'Jeux & Jouets': 'Gaming',
        
        'Électroménager': 'Électroménager',
        'lectromnager': 'Électroménager',
        'TV & Vidéo': 'Électroménager',
        'TV & Vido': 'Électroménager',
        
        'Mode Homme': 'Mode',
        'Mode Femme': 'Mode',
        'Montres': 'Mode',
        
        'Maison': 'Maison',
        'Maison & Cuisine': 'Maison',
        
        'Beauté': 'Beauté',
        'Beaut': 'Beauté',
        'Beauté & Santé': 'Beauté',
        'Beaut & Sant': 'Beauté',
        
        'Sport': 'Sport'
    }

    category_images = {
        'Smartphones': [
            'https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?w=500',
            'https://images.unsplash.com/photo-1598327105666-5b89351aff97?w=500',
            'https://images.unsplash.com/photo-1565630916779-e303be97b6f5?w=500',
            'https://images.unsplash.com/photo-1574757565409-e17b19fe57cb?w=500',
        ],
        'Informatique': [
            'https://images.unsplash.com/photo-1496181130204-755241544e35?w=500',
            'https://images.unsplash.com/photo-1526738549149-8e07eca6c147?w=500',
            'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=500',
            'https://images.unsplash.com/photo-1588449668338-d1517689ee14?w=500',
            'https://images.unsplash.com/photo-1547082299-de196ea013d6?w=500',
        ],
        'Gaming': [
            'https://images.unsplash.com/photo-1534447677768-be436bb09401?w=500',
            'https://images.unsplash.com/photo-1587654780291-39c9404d746b?w=500',
            'https://images.unsplash.com/photo-1607604276583-eef5d076aa5f?w=500',
            'https://images.unsplash.com/photo-1558000143-a78f8299c40b?w=500',
        ],
        'Électroménager': [
            'https://images.unsplash.com/photo-1584622650111-993a426fbf0a?w=500',
            'https://images.unsplash.com/photo-1574269909862-7e1d70bb8078?w=500',
            'https://images.unsplash.com/photo-1583847268964-b28dc8f51f92?w=500',
        ],
        'Mode': [
            'https://images.unsplash.com/photo-1483985988355-763728e1935b?w=500',
            'https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500',
            'https://images.unsplash.com/photo-1523170335258-f5ed11844a49?w=500',
            'https://images.unsplash.com/photo-1551028711-0305df2f9fb3?w=500',
            'https://images.unsplash.com/photo-1542272604-787c3835535d?w=500',
        ],
        'Maison': [
            'https://images.unsplash.com/photo-1513694203232-719a280e022f?w=500',
            'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=500',
            'https://images.unsplash.com/photo-1533090161767-e6ffed986c88?w=500',
            'https://images.unsplash.com/photo-1517668808822-9ebb02f2a0e6?w=500',
        ],
        'Beauté': [
            'https://images.unsplash.com/photo-1596462502278-27bfdc403348?w=500',
            'https://images.unsplash.com/photo-1556228720-195a672e8a03?w=500',
            'https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?w=500',
        ],
        'Sport': [
            'https://images.unsplash.com/photo-1517838277536-f5f99be501cd?w=500',
            'https://images.unsplash.com/photo-1485965120184-e220f721d03e?w=500',
            'https://images.unsplash.com/photo-1509563268479-0f004cf3f58b?w=500',
            'https://images.unsplash.com/photo-1502680390469-be75c86b636f?w=500',
        ]
    }

    def clean_sql_str(val):
        if val is None or pd.isna(val):
            return "NULL"
        return str(val).replace("'", "''")

    vendeur_id = "a0000000-0000-0000-0000-000000000002"

    with open("/tmp/import_dataset.sql", "w", encoding="utf-8") as f:
        f.write("-- Direct catalog import generated on " + str(pd.Timestamp.now()) + "\n\n")

        for _, row in df_new.iterrows():
            p_id = row["p_uuid"]
            
            titre_raw = row['title_clean']
            titre = clean_sql_str(titre_raw)
            if len(titre) > 255:
                titre = titre[:252] + "..."

            description = clean_sql_str(f"Produit importé de {row['source']}. {row['title_clean']}")
            prix = float(row['price_initial_mad']) if pd.notna(row['price_initial_mad']) else 0.0
            if prix <= 0:
                continue

            prix_min = round(prix * random.choice([0.7, 0.75, 0.8]), 2)
            
            prix_offre_val = None
            prix_offre_str = "NULL"
            if pd.notna(row['price_offre_mad']) and float(row['price_offre_mad']) > 0:
                prix_offre_val = round(float(row['price_offre_mad']), 2)
                if prix_offre_val >= prix:
                    prix_offre_val = round(prix * 0.85, 2)
                prix_offre_str = str(prix_offre_val)

            # Category resolution
            cat_raw = row.get('category', 'Autre')
            mapped_cat = category_mapping.get(cat_raw, 'Informatique')
            categorie = clean_sql_str(mapped_cat)

            # Image URL resolution
            images = category_images.get(mapped_cat, category_images['Informatique'])
            image_url = clean_sql_str(random.choice(images))

            stock = random.randint(5, 30)
            statut = "ACTIF"
            
            date_pub = "NOW()"
            if pd.notna(row['date']):
                date_pub = f"'{row['date']}'"

            # 1. Insert Product statement (Idempotent ON CONFLICT DO NOTHING)
            sql_prod = (
                f"INSERT INTO produits (id, titre, description, prix, prix_min, categorie, image_url, stock, statut, date_publication, vendeur_id, prix_offre) "
                f"VALUES ('{p_id}', '{titre}', '{description}', {prix}, {prix_min}, '{categorie}', '{image_url}', {stock}, '{statut}', {date_pub}, '{vendeur_id}', {prix_offre_str}) "
                f"ON CONFLICT (id) DO NOTHING;\n"
            )
            f.write(sql_prod)

            # 2. Insert corresponding Offer statement if product is discounted
            if prix_offre_val is not None:
                o_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"OFFRE_{p_id}"))
                offre_titre = clean_sql_str(f"PROMO - {titre_raw}")
                if len(offre_titre) > 255:
                    offre_titre = offre_titre[:252] + "..."

                offre_desc = clean_sql_str(f"Super promotion de {row['source']}")
                discount_pct = round((1 - prix_offre_val / prix) * 100, 2)

                sql_offre = (
                    f"INSERT INTO offres (id, titre, description, prix_propose, prix_final, statut, date_creation, date_expiration, date_debut, date_fin, pourcentage_discount, produit_id, acheteur_id, agent_genere) "
                    f"VALUES ('{o_id}', '{offre_titre}', '{offre_desc}', {prix}, {prix_offre_val}, 'VALIDEE', NOW(), NOW() + INTERVAL '30 days', NOW() - INTERVAL '1 day', NOW() + INTERVAL '30 days', {discount_pct}, '{p_id}', NULL, FALSE) "
                    f"ON CONFLICT (id) DO NOTHING;\n"
                )
                f.write(sql_offre)

    print("Successfully generated SQL script in /tmp/import_dataset.sql")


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
        print("No generated SQL file found at", sql_path)
        return

    with open(sql_path, "r", encoding="utf-8") as f:
        queries = f.read()

    if not queries.strip():
        print("SQL file is empty, nothing to run.")
        return

    print("Running generated SQL imports...")
    with engine.begin() as connection:
        for statement in queries.split(";\n"):
            stmt_clean = statement.strip()
            # Ignore empty blocks and comment lines (e.g. headers or "-- No new data")
            if stmt_clean and not stmt_clean.startswith("--"):
                # Escape percent signs to prevent psycopg2 formatting errors
                stmt_escaped = stmt_clean.replace("%", "%%")
                connection.exec_driver_sql(stmt_escaped + ";")

    print("Import completed successfully!")


def sync_airbyte_data():
    """
    Synchronizes the scraped data from MinIO to PostgreSQL.
    Attempts to trigger the Airbyte sync connection, but will immediately
    fall back to a direct, ultra-fast S3-to-PostgreSQL Pandas load if Airbyte
    is bypassed, fails, or takes too long (timeout).
    """
    import os
    import time
    import boto3
    import pandas as pd
    import json
    from sqlalchemy import create_engine
    from airflow.providers.airbyte.hooks.airbyte import AirbyteHook
    from airflow.exceptions import AirflowException

    # Check environment variable for bypass, default to True for maximum speed and reliability
    bypass_airbyte = os.environ.get("BYPASS_AIRBYTE", "True").strip().lower() == "true"
    
    def run_direct_load(reason):
        print(f"⚠️ Falling back to Direct MinIO S3 Load because: {reason}")
        try:
            s3 = boto3.client(
                's3',
                endpoint_url='http://minio:9000',
                aws_access_key_id='admin',
                aws_secret_access_key='admin123'
            )
            bucket = 'auramarket-raw'
            key = 'unified_dataset.json'
            
            print(f"Fetching '{key}' from MinIO...")
            obj = s3.get_object(Bucket=bucket, Key=key)
            lines = obj['Body'].read().decode('utf-8', errors='ignore').splitlines()
            records = [json.loads(line) for line in lines if line.strip()]
            
            print(f"Loaded {len(records)} records from MinIO S3.")
            if not records:
                print("No records to sync. Creating empty stream table.")
                df = pd.DataFrame()
            else:
                df = pd.DataFrame(records)
                
            engine = create_engine(DB_URL)
            print("Writing to public.auramarket_stream table...")
            df.to_sql('auramarket_stream', engine, if_exists='replace', index=False)
            print("✅ Direct MinIO-to-PostgreSQL sync completed successfully!")
        except Exception as ex:
            print(f"❌ Direct load fallback failed: {ex}")
            raise ex

    if bypass_airbyte:
        run_direct_load("BYPASS_AIRBYTE environment variable is set to True.")
        return

    print("Attempting to trigger Airbyte sync connection...")
    try:
        hook = AirbyteHook(airbyte_conn_id="airbyte_conn")
        job_object = hook.submit_sync_connection(connection_id=AIRBYTE_CONNECTION_ID)
        
        if hook.api_type == "config":
            job_id = job_object.json()["job"]["id"]
        else:
            job_id = job_object.json()["jobId"]
            
        print(f"Airbyte sync triggered successfully. Job ID: {job_id}. Polling with 30s timeout...")
        
        # Wait for job to finish with a short timeout (30 seconds)
        hook.wait_for_job(job_id=job_id, wait_seconds=5, timeout=30)
        print("✅ Airbyte sync job completed successfully!")
        
    except Exception as e:
        print(f"Airbyte sync failed, timed out, or connection refused: {e}")
        run_direct_load(f"Airbyte sync failed/timed out: {e}")


# ─────────────────────────────────────────────
# DAG
# ─────────────────────────────────────────────

with DAG(

    dag_id="auramarket_pipeline",

    default_args=default_args,

    description=(
        "AuraMarket Real-Time Warehouse Pipeline"
    ),

    schedule=None,

    start_date=datetime(2024, 1, 1),

    catchup=False,

    tags=["auramarket"],

) as dag:

    # ─────────────────────────
    # DYNAMIC SYNCRONIZATION (Hybrid / Fallback)
    # ─────────────────────────

    sync_data = PythonOperator(

        task_id="sync_airbyte_data",

        python_callable=sync_airbyte_data,
    )

    # ─────────────────────────
    # PREPROCESS & GENERATE SQL
    # ─────────────────────────

    preprocess_and_generate = PythonOperator(

        task_id="preprocess_and_generate_sql",

        python_callable=preprocess_and_generate_sql,
    )

    # ─────────────────────────
    # IMPORT DATASET
    # ─────────────────────────

    import_data = PythonOperator(

        task_id="import_dataset",

        python_callable=import_dataset,
    )

    # ─────────────────────────
    # CLEAN VIEW (Points directly to produits)
    # ─────────────────────────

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

    (
        sync_data
        >> preprocess_and_generate
        >> import_data
        >> validate_data
    )