# Third-party reproduction protocol (Layer P, Version 16)

**Status: not yet performed.** No one other than the author has run this protocol. Fill in Section 4 only after another researcher has actually executed it in a fresh environment.

## 1. Who and where
- **Reproducer:** a researcher not involved in the study.
- **Environment:** a new machine or a clean container with no copy of the author's files except the released archive.
- **Software:**
  - Python 3.11 or later.
  - Node.js 18 or later; needed only for the WHATWG browser baseline.

## 2. Inputs (obtain independently and check SHA-256)

| Dataset | Source | SHA-256 |
|---|---|---|
| Kaggle Phishing Site URLs (Tiwari, 2020, v1) | kaggle.com/datasets/taruntiwarihp/phishing-site-urls | b1a7c26b354632c80817e10af154c4e5007f9480fb43a8ac2730491500fa2780 |
| Hannousse & Yahiouche (2020) | Mendeley Data | 21093e2902e5441c86a6daf95e86e7c332046e477fdf109a579d7bd81e586d6c |
| PhiUSIIL (2024) | UCI ML Repository | a236549cd369cd80bd478ff8e1779cbf44c58d5c3f79f7a51a1adbed7d06d1c6 |
| Tranco list Y82ZG | tranco-list.eu/list/Y82ZG | 885133a5e51a0f22287a931924176bf27428b04a7953b8c98898f0e1ad74379c |
| Majestic Million (copy supplied 6 Dec 2026) | majestic.com/reports/majestic-million | 7af03259ce0845545cdfad683ab3ed3e6952b05c3f553c17fed25b19717c0d98 |
| Cisco Umbrella top-1M (copy of 6 Dec 2026) | Cisco Umbrella static list | 9cc33c57660647708865d36e3da0d3ecc80b6086e72d28c47ecb1fd63b786cba |

Popularity lists change daily. A newly downloaded Majestic or Umbrella list will have a different hash. In that case, run step 3d on the new copy and report the result as a new external sample, not as a reproduction.

## 3. Steps
```
pip install -r requirements.txt
bash reproduce.sh                 # a) re-runs all experiments
python3 verify_all.py             # b) V1-V6, V8 from released predictions
RERUN=1 python3 verify_all.py     # c) adds V7 (from-scratch seed 42)
MAJESTIC=/path/majestic_million.csv python3 round13b_majestic_idn.py   # d) external guard validation; aborts if guards.py differs from g3_freeze_record.json
UMBRELLA=/path/top-1m.csv python3 round13_external_idn.py           #    second external sample
python3 round14_unconditional.py && python3 round14b_unconditional.py   # e) re-executions storing all post-attack predictions (~1.5 h)
python3 round14_summarise.py && python3 round14c_guard_compare.py       # f) unconditional recall; controlled guard comparison (needs Node.js with ICU)
```

## 4. Report template (to be completed by the reproducer)

| Item | Expected | Observed | Match? |
|---|---|---|---|
| verify_all.py total checks / mismatches | 2,685 / 0 |  |  |
| Round 11 seed 42 re-execution (V7) | 189 / 0 |  |  |
| External G3 flags | 8 / 1,120 (Majestic); 5 / 95 (Umbrella) |  |  |
| Re-execution: conditional groups reproduced | 375 / 375 and 135 / 135 |  |  |
| Post-attack recall under P, Kaggle, any of α1–α4 (RF / HGB / CharCNN) | equals clean recall |  |  |
| Max abs. difference in any reported ASR (pp) | 0 (same seeds) |  |  |

- **Reproducer name, affiliation, date:**
- **Hardware, OS, Python, scikit-learn, NumPy and Node versions:**
- **Deviations from the protocol:**
- **Signature or e-mail confirmation:**
