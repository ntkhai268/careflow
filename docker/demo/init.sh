#!/bin/bash
set -euo pipefail
for area in identity hospital_directory patient appointment queue notification consultation prescription lab emr analytics ai ai_voice; do
  createdb -U "$POSTGRES_USER" "demo_$area"
  pg_restore -U "$POSTGRES_USER" -d "demo_$area" --exit-on-error --no-owner --no-acl "/snapshot/$area.dump"
done
touch "$PGDATA/.demo-ready"
