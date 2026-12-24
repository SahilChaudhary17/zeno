#!/usr/bin/env bash
set -euo pipefail
mkdir -p backups
docker compose exec -T mysql sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction "$MYSQL_DATABASE"' \
  | gzip > "backups/zeno-$(date +%F).sql.gz"
