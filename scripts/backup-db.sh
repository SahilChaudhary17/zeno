#!/usr/bin/env bash
# Dumps the database. Needs pg_dump and DATABASE_URL_UNPOOLED (a plain postgresql:// URL).
set -euo pipefail
: "${DATABASE_URL_UNPOOLED:?set it to the direct connection string}"
mkdir -p backups
pg_dump --no-owner "$DATABASE_URL_UNPOOLED" | gzip > "backups/zeno-$(date +%F).sql.gz"
