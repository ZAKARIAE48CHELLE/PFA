import sys
from pathlib import Path

# Add airflow/dags folder to Python path so we can import directly
sys.path.append(str(Path(__file__).parent / "airflow" / "dags"))

try:
    import pandas as pd
    from sqlalchemy import create_engine
    import auramarket_dag
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Please install requirements first: pip install pandas sqlalchemy psycopg2-binary")
    sys.exit(1)

# Override DB_URL in the DAG module to connect to the host-mapped port (5433)
# In Docker compose, auramarket-postgres is mapped to host port 5433
LOCAL_DB_URL = "postgresql+psycopg2://postgres:1708@localhost:5433/auramarket_product"
auramarket_dag.DB_URL = LOCAL_DB_URL

def test_pipeline():
    print("=" * 60)
    print("           AuraMarket ETL Pipeline Verification")
    print("=" * 60)
    print(f"Connecting to Postgres at: {LOCAL_DB_URL}")
    
    try:
        engine = create_engine(LOCAL_DB_URL)
        # Check connection
        with engine.connect() as conn:
            print("✓ Connection successful!")
    except Exception as e:
        print(f"✗ Failed to connect to database: {e}")
        print("Please make sure docker-compose in AURA_MARKET/microservices is running!")
        return

    # 1. Run Preprocessing and SQL Generation
    print("\n--- Running Stage 3 & 4: Unified Preprocessing and SQL Generation ---")
    try:
        auramarket_dag.preprocess_and_generate_sql()
        print("✓ Preprocessing and SQL Script generation completed successfully at: /tmp/import_dataset.sql")
    except Exception as e:
        print(f"✗ Preprocessing and SQL Generation failed: {e}")
        print("Note: This might fail if the staging table 'auramarket_stream' doesn't exist yet (Airbyte hasn't run).")

    # 2. Run Target Database Catalog Import
    print("\n--- Running Stage 5: Final Catalog Load ---")
    try:
        auramarket_dag.import_dataset()
        print("✓ Target Catalog Import completed successfully!")
    except Exception as e:
        print(f"✗ Catalog Import failed: {e}")

    # 4. Display counts
    print("\n--- Final Catalog Verification Summary ---")
    try:
        df_prod = pd.read_sql("SELECT COUNT(*) as count FROM public.produits", engine)
        df_off = pd.read_sql("SELECT COUNT(*) as count FROM public.offres", engine)
        print(f"✓ Products currently in catalog ('produits' table): {df_prod.iloc[0]['count']}")
        print(f"✓ Active promotions in catalog ('offres' table)  : {df_off.iloc[0]['count']}")
    except Exception as e:
        print(f"✗ Verification query failed: {e}")

    print("=" * 60)

if __name__ == "__main__":
    test_pipeline()
