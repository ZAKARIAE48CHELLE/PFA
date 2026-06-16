#!/bin/bash

echo "===================================================="
echo "  AuraMarket — Exporting All Datasets (Databases)"
echo "===================================================="
echo ""

# Set output directory
DUMP_DIR="$(dirname "$0")/latest"
mkdir -p "$DUMP_DIR"

echo "Exporting to directory: $DUMP_DIR"
echo ""

# Check if postgres container is running
if ! docker ps -q -f name=auramarket-postgres > /dev/null 2>&1; then
    echo "[ERROR] The container 'auramarket-postgres' is not running."
    echo "Please make sure docker is running and run: docker start auramarket-postgres"
    exit 1
fi

# Databases to export
DATABASES=("auramarket_auth" "auramarket_product" "auramarket_negotiation" "auramarket_audit")

for db in "${DATABASES[@]}"; do
    echo "[EXPORTING] $db ..."
    docker exec -e PGPASSWORD=1708 auramarket-postgres pg_dump -U postgres -d "$db" --clean --if-exists --create --insert > "$DUMP_DIR/$db.sql"
    if [ $? -eq 0 ]; then
        echo "[SUCCESS] Exported $db to latest/$db.sql"
    else
        echo "[FAILED] Failed to export $db"
    fi
    echo ""
done

echo "===================================================="
echo "  Export Completed Successfully!"
echo "===================================================="
echo "You can find the SQL dump files in: $DUMP_DIR"
