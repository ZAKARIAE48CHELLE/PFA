#!/bin/bash

echo "===================================================="
echo "  AuraMarket — Importing All Datasets (Databases)"
echo "===================================================="
echo ""

# Set dump directory
DUMP_DIR="$(dirname "$0")/latest"

if [ ! -d "$DUMP_DIR" ]; then
    echo "[ERROR] The dump directory '$DUMP_DIR' does not exist."
    echo "Please make sure you have the 'latest' folder containing the SQL dumps."
    exit 1
fi

# Check if postgres container is running
if ! docker ps -q -f name=auramarket-postgres > /dev/null 2>&1; then
    echo "[ERROR] The container 'auramarket-postgres' is not running."
    echo "Starting the postgres container..."
    docker start auramarket-postgres
    sleep 5
    
    if ! docker ps -q -f name=auramarket-postgres > /dev/null 2>&1; then
        echo "[ERROR] Could not start 'auramarket-postgres'. Please start docker and try again."
        exit 1
    fi
fi

# Databases to import
DATABASES=("auramarket_auth" "auramarket_product" "auramarket_negotiation" "auramarket_audit")

for db in "${DATABASES[@]}"; do
    if [ -f "$DUMP_DIR/$db.sql" ]; then
        echo "[IMPORTING] $db from latest/$db.sql ..."
        docker exec -i -e PGPASSWORD=1708 auramarket-postgres psql -U postgres -d postgres < "$DUMP_DIR/$db.sql"
        if [ $? -eq 0 ]; then
            echo "[SUCCESS] Imported $db successfully."
        else
            echo "[FAILED] Failed to import $db."
        fi
    else
        echo "[WARNING] Dump file '$DUMP_DIR/$db.sql' not found. Skipping."
    fi
    echo ""
done

echo "===================================================="
echo "  Import Completed Successfully!"
echo "===================================================="
