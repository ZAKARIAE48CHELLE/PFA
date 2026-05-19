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

AIRBYTE_CONNECTION_ID = "c1daa3c4-a8ea-4f87-bad1-d6617454d020"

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
# PREPROCESS
# ─────────────────────────────────────────────

def preprocess_data():

    engine = create_engine(DB_URL)

    print("Reading raw Airbyte data...")

    df = pd.read_sql(
        "SELECT * FROM public.auramarket_stream",
        engine
    )

    print(f"{len(df):,} rows loaded")

    # ─────────────────────────
    # ID GENERATION
    # ─────────────────────────

    df["id"] = df.apply(
        lambda row:
        make_row_id(
            str(row.get("source", "")),
            str(row.get("link", ""))
        ),
        axis=1
    )

    # ─────────────────────────
    # INCREMENTAL FILTERING
    # ─────────────────────────

    try:
        existing_ids = pd.read_sql("SELECT id FROM public.auramarket_preprocessed", engine)["id"]
        df = df[~df["id"].isin(existing_ids)].copy()
        print(f"Processing {len(df):,} new rows")
    except:
        print("No existing table, processing all rows")

    if df.empty:
        print("No new data to process.")
        return

    # ─────────────────────────
    # NORMALIZATION
    # ─────────────────────────

    df["title_clean"] = df[
        "title_clean"
    ].apply(clean_title)

    df["price_initial"] = df[
        "price_initial"
    ].apply(parse_price)

    df["price_offre"] = df[
        "price_offre"
    ].apply(parse_price)

    df["rating"] = df[
        "rating"
    ].apply(parse_rating)

    df["date"] = df[
        "date"
    ].apply(parse_date_str)

    # ─────────────────────────
    # PRICE LOGIC
    # ─────────────────────────

    def normalize_prices(row):

        p_init = row["price_initial"]
        p_offre = row["price_offre"]

        # Case B
        if p_init is None and p_offre is not None:

            p_init = p_offre
            p_offre = None

        # Case C
        elif (
            p_init is not None
            and p_offre is not None
            and p_init == p_offre
        ):

            p_offre = None

        row["price_initial"] = p_init
        row["price_offre"] = p_offre

        return row

    df = df.apply(normalize_prices, axis=1)

    # ─────────────────────────
    # DISCOUNT
    # ─────────────────────────

    df["discount_pct"] = df.apply(

        lambda row:
        compute_discount_pct(
            row["price_initial"],
            row["price_offre"]
        ),

        axis=1
    )

    # ─────────────────────────
    # CURRENCY NORMALIZATION
    # ─────────────────────────

    mad_prices = df.apply(

        lambda row:
        convert_prices_to_mad(
            row["price_initial"],
            row["price_offre"],
            row.get("currency", "MAD")
        ),

        axis=1,
        result_type="expand"
    )

    df["price_initial_mad"] = mad_prices[0]

    df["price_offre_mad"] = mad_prices[1]

    df["eur_to_mad_rate"] = df[
        "currency"
    ].apply(
        lambda x:
        EUR_TO_MAD if x == "EUR" else None
    )

    # ─────────────────────────
    # REMOVE AIRBYTE COLUMNS
    # ─────────────────────────

    airbyte_cols = [

        "_ab_source_file_url",
        "_ab_source_file_last_modified",
        "_airbyte_raw_id",
        "_airbyte_extracted_at",
        "_airbyte_meta",
    ]

    df = df.drop(
        columns=[
            c for c in airbyte_cols
            if c in df.columns
        ],
        errors="ignore"
    )

    # ─────────────────────────
    # QUALITY RULES
    # ─────────────────────────

    df = apply_quality_rules(df)

    print(f"{len(df):,} rows after cleaning")

    # ─────────────────────────
    # SAVE TABLE
    # Incremental append — existing rows are preserved.
    # The table is never dropped, so the auramarket_clean
    # view dependency is never broken.
    # ─────────────────────────

    df.to_sql(
        "auramarket_preprocessed",
        engine,
        schema="public",
        if_exists="append",
        index=False,
        method="multi"
    )

    print(
        f"Saved {len(df):,} new rows "
        "to auramarket_preprocessed"
    )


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
    # AIRBYTE
    # ─────────────────────────

    trigger_sync = AirbyteTriggerSyncOperator(

        task_id="trigger_airbyte_sync",

        airbyte_conn_id="airbyte_conn",

        connection_id=AIRBYTE_CONNECTION_ID,

        asynchronous=True,
    )

    wait_for_sync = AirbyteJobSensor(

        task_id="wait_for_airbyte_sync",

        airbyte_conn_id="airbyte_conn",

        airbyte_job_id=trigger_sync.output,
    )

    # ─────────────────────────
    # PREPROCESS
    # ─────────────────────────

    preprocess = PythonOperator(

        task_id="preprocess_data",

        python_callable=preprocess_data,
    )

    # ─────────────────────────
    # CLEAN VIEW
    # ─────────────────────────

    validate_data = SQLExecuteQueryOperator(

        task_id="validate_auramarket_data",

        conn_id="auramarket_postgres_conn",

        sql="""

        DROP VIEW IF EXISTS public.auramarket_clean CASCADE;

        CREATE VIEW public.auramarket_clean AS

        SELECT *

        FROM public.auramarket_preprocessed;

        """,
    )

    (
        trigger_sync
        >> wait_for_sync
        >> preprocess
        >> validate_data
    )