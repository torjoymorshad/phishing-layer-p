"""round12b_guard_attacks.py -- attack-side evaluation of the three host-script guards (guards.py) combined with P,
for every Round 11 attack and model, from the released Round 11 per-URL outcomes (classifier under P) and the
regenerated attacked URLs (identical random stream). No retraining.
Evaded under P+G: detected before the attack (classifier or guard) and, after it, missed by the classifier and not
flagged by the guard; rows detected before only by the guard count as not evaded (their attacked classifier output
is not stored). Pooled counts with exact Clopper-Pearson CIs, per-seed counts, exact McNemar (P+G vs P) and per-seed
domain-level sign tests (P+G vs P). G3 was specified after the multilingual analysis; its tests are secondary and
reported with a Holm correction over the 3 models within each seed for the adaptive attack."""
import os, json, random
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.model_selection import GroupShuffleSplit
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'round11_analysis.py')).read()
g = {'__file__': os.path.join(HERE, 'round11_analysis.py')}; exec(src[:src.index('AT_SETS =')], g)
df, SEEDS, ATK = g['df'], g['SEEDS'], g['ATK']
import sys; sys.path.insert(0, HERE)
from guards import GUARDS
def cp(k, n): return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def tp(b, c): return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)
O = pd.read_csv(os.path.join(HERE, 'predictions', 'round11', 'outcomes_kaggle_round11.csv.gz'))
O = O[(O.cond == 'P') & O.model.isin(['RF', 'HGB', 'CharCNN'])]
ROWS = []; BEN = {gn: [0, 0] for gn in GUARDS}
for seed in SEEDS:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
    dte = df.iloc[te_i]; te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
    rng = random.Random(seed * 11 + 3); atk = {a: [fn(u, rng) for u in phu] for a, fn in ATK.items()}
    for gn, gf in GUARDS.items():
        gc = np.array([gf(u) for u in te]); BEN[gn][0] += int(gc[y == 0].sum()); BEN[gn][1] += int((y == 0).sum())
        gcp = dict(zip(ph.tolist(), gc[ph]))
        for a in ATK:
            ga = dict(zip(ph.tolist(), [gf(x) for x in atk[a]]))
            s = O[(O.seed == seed) & (O.attack == a)].copy()
            s['gc'] = s.url_idx.map(gcp).astype(bool); s['ga'] = s.url_idx.map(ga).astype(bool)
            s['det_g'] = (s.detected == 1) | s.gc; s['ev_g'] = (s.detected == 1) & (s.evaded == 1) & ~s.ga
            s['guard'] = gn; s['dom'] = dte.dom.values[s.url_idx.values]
            ROWS.append(s[['seed', 'model', 'attack', 'url_idx', 'dom', 'guard', 'detected', 'evaded', 'det_g', 'ev_g']])
R = pd.concat(ROWS, ignore_index=True)
OUT = {'benign_kaggle_flagged': {gn: {'flagged': v[0], 'n': v[1]} for gn, v in BEN.items()}, 'pooled': {}, 'paired_vs_P': {}}
for (gn, m, a), x in R.groupby(['guard', 'model', 'attack']):
    d = x[x.det_g]; k, n = int(d.ev_g.sum()), len(d); lo, hi = cp(k, n)
    per = {int(sd): [int(z.ev_g.sum()), len(z)] for sd, z in d.groupby('seed')}
    e = {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan'), 'cp_lo': lo, 'cp_hi': hi, 'per_seed': per}
    if k == 0 and n: e['domain_event_bound'] = float(beta.ppf(0.975, 1, min(z.dom.nunique() for _, z in d.groupby('seed'))))
    OUT['pooled'].setdefault(gn, {}).setdefault(m, {})[a] = e
    J = x[(x.detected == 1)]   # URLs detected by the classifier under both P and P+G
    b = int((J.ev_g & ~(J.evaded == 1)).sum()); c = int(((J.evaded == 1) & ~J.ev_g).sum())
    seeds = []
    for sd, z in J.groupby('seed'):
        dd = (z.ev_g.astype(int) - z.evaded).groupby(z.dom).sum(); pos, neg = int((dd > 0).sum()), int((dd < 0).sum())
        seeds.append({'seed': int(sd), 'dom_pos': pos, 'dom_neg': neg, 'p': tp(pos, neg)})
    OUT['paired_vs_P'].setdefault(gn, {}).setdefault(m, {})[a] = {'guard_only_evaded': b, 'P_only_evaded': c, 'mcnemar_p': tp(b, c), 'per_seed': seeds}
# secondary Holm (G3, adaptive attack, 3 models per seed)
for sd_i in range(len(SEEDS)):
    ps = [OUT['paired_vs_P']['G3_uts39_aligned'][m]['a1A_adaptive']['per_seed'][sd_i]['p'] for m in ('RF', 'HGB', 'CharCNN')]
    order = np.argsort(ps); run = 0.0; adj = [0] * 3
    for r, i in enumerate(order): run = max(run, min(1.0, (3 - r) * ps[i])); adj[i] = run
    for m, q in zip(('RF', 'HGB', 'CharCNN'), adj): OUT['paired_vs_P']['G3_uts39_aligned'][m]['a1A_adaptive']['per_seed'][sd_i]['holm_p_secondary'] = q
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round12_guards.json'), 'w'), indent=1, default=float)
for gn in GUARDS:
    print(gn, 'benign kaggle', BEN[gn], {m: {a: f"{OUT['pooled'][gn][m][a]['evaded']}/{OUT['pooled'][gn][m][a]['detected']}" for a in ('a1A_adaptive', 'c_a1A+a3', 'a1_idn')} for m in ('RF', 'HGB', 'CharCNN')})
