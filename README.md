# Layer P — Deterministic URL Normalization for Phishing URL Detection

Code, results and per-URL predictions for the manuscript
**"Benefits and Limitations of Deterministic URL Normalization for Adversarial Robustness in Machine Learning-Based Phishing URL Detection"**
(Torjoy Golam Morshad, Department of Information Systems & Security, Tongmyong University, Busan).

Layer P is a model-agnostic pre-processing layer that canonicalizes a URL before feature extraction:
M1 unreserved-only percent decoding (RFC 3986 §2.3) → M3 non-printable removal and path-slash compression →
M2 NFC + Punycode decoding + confusable folding (UTS #39) → M4 IPv4 canonical form (WHATWG).

```python
from url_preprocessor import URLPreprocessor
P = URLPreprocessor()
P.canonicalize("xn--pypal-4ve.com/login")   # -> 'paypal.com/login'
P.canonicalize("3232235777/auth")           # -> '192.168.1.1/auth'
```

Key results (5 seeds; see the paper for intervals and tests): on same-source Kaggle data, clean F1 0.851 (RF) / 0.882 (HGB);
undefended IDN-homoglyph ASR 3.10% / 4.22%, reduced to 0 observed evasions by P with no change in clean metrics;
replicated on the independent Hannousse & Yahiouche corpus, on the 2024 PhiUSIIL corpus and with a character-level CNN.
Look-alikes outside P's 18-entry table still evade P alone; a host-script guard on P's output removes them (9/36,552 benign URLs flagged).
Browser (WHATWG) canonicalization does not remove IDN-homoglyph evasion; adversarial training removes all evasions but raises the RF clean FPR from 9.2% to 17.6%.

The data files are not included in full: download the source datasets as described below.

## Files
| File | Purpose |
|---|---|
| url_preprocessor.py | Layer P v1.1; `python url_preprocessor.py` runs 11 unit tests |
| common.py | URL parsing, features, attacks, defences, models (shared, unchanged from v8) |
| run_experiments_v9.py | Main harness: 5 seeds, Clopper–Pearson ASR, McNemar tests, WHATWG validity filter, external validation |
| whatwg_check.js | Parses original/attacked URL pairs with Node's WHATWG URL implementation |
| run_experiments_v8.py | Earlier harness; source of latency, idempotency and dataset-artifact diagnostic (results_v8.json) |
| round8_analysis.py | Overlap after normalization, dependence-robust statistics, paired clean differences, unseen-domain results, RF+HGB latency (→ results/results_round8.json) |
| round9_analysis.py | Adversarial evaluation on unseen external domains; Holm-corrected per-seed domain-level tests (→ results/results_round9.json) |
| round10_analysis.py | Round 10: browser-canonicalization and adversarial-training baselines, CharCNN, PhiUSIIL (2024), recall at fixed FPR, corrected unseen-domain subset, Holm; re-derives all v9 RF/HGB counts (→ results/results_round10.json) |
| round11_analysis.py | Round 11: adaptive homoglyphs outside P's table, combined tactics, held-out-tactic adversarial training, host-script guards (→ results/results_round11.json) |
| round11b_guard.py | Adds the mixed-script-or-non-ASCII-Latin guard to results_round11.json without retraining |
| guards.py | Host-script guards G1 (mixed-script), G2 (v13 script guard), G3 (UTS #39-aligned) |
| round12_stats.py | Exact intervals, McNemar and per-seed domain sign tests with Holm for the 22 Round 11 hypotheses |
| round12_pipeline.py | Complete pipeline latency, incremental false positives, multilingual (Tranco IDN) per-script analysis |
| round12b_guard_attacks.py | Attack-side evaluation of G1–G3 |
| round13b_majestic_idn.py | External validation of the frozen guards (G3 frozen; hash in results/g3_freeze_record.json) on Majestic Million IDNs, domain-disjoint from the Tranco development set |
| round13_external_idn.py | Same protocol on Cisco Umbrella names (second external sample) |
| verify_all.py | Recomputes every reported count from raw predictions, re-implements the statistics, optional seed re-execution (RERUN=1) and V8 external-guard checks |
| round14_unconditional.py, round14b_unconditional.py | Re-executions of the main and adaptive experiments storing every post-attack prediction (unconditional post-attack recall) |
| round14_summarise.py | Unconditional and selective post-attack recall with domain-clustered intervals |
| round14c_guard_compare.py, uts39_hr.js | Controlled guard comparison (5 rules x 2 host representations) with a Script_Extensions-based UTS #39 restriction-level baseline (Node.js/ICU) |
| REPRODUCTION_PROTOCOL.md | Protocol and report template for an independent third-party reproduction (not yet performed) |
| ENVIRONMENT.md / requirements.txt | Exact versions, data sources, run order and wall times |
| charcnn.py | Character-level CNN (NumPy only) |
| whatwg_canon.js | Browser-canonicalization baseline (Node WHATWG URL serialization) |
| verify_round10.py | Recomputes all 375 pooled Round 10 counts from the released per-URL outcome files (no data needed) |
| reproduce.sh | One-command reproduction (`FULL=1` re-runs every experiment) |
| predictions/round10/outcomes_*.csv.gz | Per-URL attack outcomes (seed, model, defence, tactic, url_idx, detected, evaded) for applicable variants |
| scripts/build_v12.py | Regenerates every table of manuscript v12 (ANON=1 builds the anonymized copy) |
| scripts/build_v11.py | Regenerates every table of manuscript v11 (ANON=1 builds the anonymized copy) |
| scripts/build_v10.py | Regenerates every table of manuscript v10 |
| scripts/build_v9.py | Regenerates every manuscript table from the results files |
| results/results_v9.json | All Section 5–6 numbers (Kaggle; external if run) incl. per-seed counts |
| results/results_v8.json | Latency, idempotency, format statistics, prefix-rule diagnostic |
| results/run_log_v9.txt, run_log_v8.txt | Console logs of the reported runs |
| predictions/predictions_v9.csv.gz | Per-URL predictions for every set × seed × model × tactic × defence (none/naive/P) |
| predictions/attacked_pairs_seed42.csv.gz | Original/attacked URL pairs used for the functional-equivalence check |
| predictions/sampled_dataset_v8.csv.gz | The 50,000 sampled Kaggle URLs with labels and domain keys (row index = url_idx) |

## Reproduce
1. Kaggle "Phishing Site URLs" (phishing_site_urls.csv; licence: Open Database License / DbCL 1.0);
   optional external corpus: Hannousse & Yahiouche "Web page phishing detection" (dataset_phishing.csv, CC BY 4.0).
   Set KAGGLE / EXTERNAL paths at the top of run_experiments_v9.py. SHA-256 checksums are in results_v9.json.
2. `pip install -r requirements.txt` and Node.js ≥ 18.
3. `python run_experiments_v9.py` (≈7 min on 2 vCPU without the external corpus, ≈22 min with it).
4. Round 10: also download PhiUSIIL (UCI id 967, CC BY 4.0) and run `./reproduce.sh` (quick check) or `FULL=1 ./reproduce.sh` (≈55 min extra for round10_analysis.py).

ASR definition, counts and statistics: manuscript §3.1 and §5.5–5.6; per-seed counts in results_v9.json → kaggle.asr.*.per_seed.

## Citation
If you use this code, please cite the paper (citation details will be added on publication).
