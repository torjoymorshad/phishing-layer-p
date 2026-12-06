# Execution environment of the reported runs
Python 3.13.18 (Linux-6.18.44-fc-v1252-x86_64-with-glibc2.39)
Node.js v22.23.5 (WHATWG URL parser used by whatwg_check.js / whatwg_canon.js)
CPU: 2 vCPU cloud VM; RAM 8 GB; no GPU (CharCNN is NumPy-only)
Python packages: see requirements.txt (pip install -r requirements.txt)
Data (not redistributed; SHA-256 in the results files):
  Kaggle Phishing Site URLs (phishing_site_urls.csv)
  Hannousse & Yahiouche, Web page phishing detection v2 (dataset_phishing.csv), CC BY 4.0
  PhiUSIIL Phishing URL Dataset (PhiUSIIL_Phishing_URL_Dataset.csv), CC BY 4.0
  Tranco list ID Y82ZG (top-1m.csv), obtained 6 December 2026
Run order and approximate wall time on this machine:
  run_experiments_v9.py 22 min | round8_analysis.py 5 min | round9_analysis.py 4 min | round10_analysis.py 53 min
  round11_analysis.py 29 min | round11b_guard.py 1 min | round12_stats.py 8 min | round12_pipeline.py 20 min
  round12b_guard_attacks.py 2 min | verify_all.py <1 min (RERUN=1: about 8 min)
