#!/bin/bash
set -euo pipefail

# Executed only when the database volume is first initialized.
: "${GALAXY_DATABASE:?Set GALAXY_DATABASE}"
: "${GALAXY_USERNAME:?Set GALAXY_USERNAME}"
: "${GALAXY_PASSWORD:?Set GALAXY_PASSWORD}"
psql --username "$POSTGRES_USER" --dbname postgres --set ON_ERROR_STOP=1 \
    --set galaxy_user="$GALAXY_USERNAME" --set galaxy_db="$GALAXY_DATABASE" \
    --set galaxy_password="$GALAXY_PASSWORD" <<'SQL'
CREATE ROLE :"galaxy_user" LOGIN PASSWORD :'galaxy_password';
CREATE DATABASE :"galaxy_db" OWNER :"galaxy_user";
SQL
psql --username "$POSTGRES_USER" --dbname "$GALAXY_DATABASE" \
    --set ON_ERROR_STOP=1 --command 'CREATE EXTENSION IF NOT EXISTS postgis;'
