#!/usr/bin/env bash
# Rebuild every dataset, table, chart and report from scratch (about 30 seconds).
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"

echo "== 01 retail cleaning + EDA"
(cd 01-retail-sales-cleaning-eda && $PY src/generate_raw_data.py && $PY src/clean_data.py >/dev/null && $PY src/analyze.py >/dev/null)

echo "== 02 SQL analytics"
(cd 02-sql-business-analytics && $PY build_database.py && $PY run_queries.py >/dev/null)

echo "== 03 RFM segmentation"
(cd 03-customer-segmentation-rfm && $PY src/generate_transactions.py && $PY src/rfm_analysis.py >/dev/null)

echo "== 04 Power BI kit"
(cd 04-powerbi-sales-dashboard-kit && $PY src/build_star_schema.py && $PY src/validate_kpis.py >/dev/null && $PY src/render_dashboard_preview.py)

echo "done"
