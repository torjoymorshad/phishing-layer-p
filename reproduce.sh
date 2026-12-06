#!/usr/bin/env bash
# One-command reproduction. Place the three source CSVs next to this script (or set the env vars):
#   KAGGLE=phishing_site_urls.csv  EXTERNAL=dataset_phishing.csv  PHIUSIIL=PhiUSIIL_Phishing_URL_Dataset.csv
# Requires Python >= 3.11 with requirements.txt installed and Node.js >= 18.
set -euo pipefail
cd "$(dirname "$0")"
export KAGGLE=${KAGGLE:-phishing_site_urls.csv} EXTERNAL=${EXTERNAL:-dataset_phishing.csv} PHIUSIIL=${PHIUSIIL:-PhiUSIIL_Phishing_URL_Dataset.csv}
sha256sum "$KAGGLE" "$EXTERNAL" "$PHIUSIIL"   # compare with results/*.json -> sha256
python3 url_preprocessor.py                   # 11 unit tests of Layer P
python3 verify_round10.py                     # quick: recompute Round 10 counts from released per-URL outcomes
if [ "${FULL:-0}" = "1" ]; then              # full re-run (about 25 + 5 + 55 min on 2 vCPU)
  python3 run_experiments_v9.py
  python3 round8_analysis.py
  python3 round9_analysis.py
  python3 round10_analysis.py                  # also re-derives all v9 RF/HGB counts and reports mismatches
fi
