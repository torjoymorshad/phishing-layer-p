#!/usr/bin/env bash
# One-command reproduction. Place the source files next to this script (or set the env vars):
#   KAGGLE=phishing_site_urls.csv EXTERNAL=dataset_phishing.csv PHIUSIIL=PhiUSIIL_Phishing_URL_Dataset.csv TRANCO=top-1m.csv
# Requires Python 3.13 with requirements.txt installed and Node.js >= 18 (see ENVIRONMENT.md).
set -euo pipefail
cd "$(dirname "$0")"
export KAGGLE=${KAGGLE:-phishing_site_urls.csv} EXTERNAL=${EXTERNAL:-dataset_phishing.csv}
export PHIUSIIL=${PHIUSIIL:-PhiUSIIL_Phishing_URL_Dataset.csv} TRANCO=${TRANCO:-top-1m.csv}
sha256sum "$KAGGLE" "$EXTERNAL" "$PHIUSIIL" "$TRANCO" || true   # compare with results/*.json -> sha256
python3 url_preprocessor.py                    # 11 unit tests of Layer P
python3 verify_all.py                          # quick: recompute all reported counts from raw predictions, re-implemented statistics
if [ "${FULL:-0}" = "1" ]; then               # full re-run, about 2.5 h on 2 vCPU (ENVIRONMENT.md)
  python3 run_experiments_v9.py
  python3 round8_analysis.py
  python3 round9_analysis.py
  python3 round10_analysis.py                  # also re-derives all v9 RF/HGB counts and reports mismatches
  python3 round11_analysis.py
  python3 round11b_guard.py
  python3 round12_stats.py
  python3 round12_pipeline.py
  python3 round12b_guard_attacks.py
  RERUN=1 python3 verify_all.py                # includes a from-scratch re-execution of one Round 11 seed
fi
