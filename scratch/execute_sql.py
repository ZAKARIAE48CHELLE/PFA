import psycopg2
import sys
import os

def execute_sql_file():
    sql_path = "import_dataset.sql"
    if not os.path.exists(sql_path):
        print(f"[-] Error: SQL file not found at {sql_path}")
        sys.exit(1)

    print(f"[*] Reading SQL file: {sql_path}...")
    with open(sql_path, "r", encoding="utf-8") as f:
        content = f.read()

    print("[*] Connecting to PostgreSQL database: auramarket_product...")
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auramarket_product",
            user="postgres",
            password="1708"
        )
    except Exception as e:
        print(f"[-] Database connection failed: {e}")
        sys.exit(1)

    cursor = conn.cursor()

    # Split by semicolon followed by newline
    statements = content.split(";\n")
    total_statements = len(statements)
    print(f"[+] Loaded {total_statements} SQL statements. Executing in a transaction...")

    try:
        count = 0
        for stmt in statements:
            stmt_clean = stmt.strip()
            if stmt_clean and not stmt_clean.startswith("--"):
                cursor.execute(stmt_clean + ";")
                count += 1
                if count % 5000 == 0:
                    print(f"[*] Executed {count} statements...")
        
        print("[*] Committing transaction...")
        conn.commit()
        print(f"[+] Successfully executed {count} statements and imported all data into 'auramarket_product' database!")
    except Exception as e:
        print(f"[-] Error during SQL execution: {e}")
        conn.rollback()
        sys.exit(1)
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    execute_sql_file()
