"""
round12_stats.py -- statistical validation of the Round 11 experiments from the released per-URL outcomes
(predictions/round11/outcomes_kaggle_round11.csv.gz) and the script-guard results of round11b_guard.py.
No model is retrained. Registrable domains are recovered by re-drawing the same domain-grouped splits.

Primary family (per seed, Holm-corrected within each seed, 22 hypotheses), exact two-sided sign test over
registrable domains on URLs detected under both conditions (domain counted +1 if the first condition has more
evasions in that domain, -1 if fewer):
  H1  P vs none on alpha1A                          x RF, HGB, CharCNN      (3)
  H2  P+script guard vs P on alpha1A                x RF, HGB, CharCNN      (3)
  H3  P vs none on a1+a3, a1+a4, a4+a3, a2+a3       x RF, HGB, CharCNN      (12)
  H4  AT-no-a1 vs undefended base on alpha1, AT-no-a3 vs undefended base on alpha3  x RF, HGB  (4)
Also reported: pooled evaded/detected with exact Clopper-Pearson 95% CIs, pooled exact McNemar tests (descriptive),
per-seed counts, and domain-level event bounds where P(+guard) has zero evasions.
"""
import os, json, random
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.model_selection import GroupShuffleSplit
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'round11_analysis.py')).read()
g = {'__file__': os.path.join(HERE, 'round11_analysis.py')}; exec(src[:src.index('AT_SETS =')], g)
df, SEEDS, ATK = g['df'], g['SEEDS'], g['ATK']
g2 = {'__file__': os.path.join(HERE, 'round11b_guard.py')}
gsrc = open(os.path.join(HERE, 'round11b_guard.py')).read()
genv = dict(g); genv.update(P_=g['P']['full'])
exec(gsrc[gsrc.index('def guard3'):gsrc.index('O = pd.read_csv')], genv)
guard3 = genv['guard3']

def cp(k, n):
    if n == 0: return (float('nan'), float('nan'))
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def sign_p(pos, neg): return 1.0 if pos + neg == 0 else float(binomtest(min(pos, neg), pos + neg, 0.5).pvalue)

O = pd.read_csv(os.path.join(HERE, 'predictions', 'round11', 'outcomes_kaggle_round11.csv.gz'))
# recover domains and add the script-guard condition (P + latin_ext_or_mixed) row by row
DOM, ADD = {}, []
for seed in SEEDS:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
    dte = df.iloc[te_i]; te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
    for i in ph: DOM[(seed, int(i))] = dte.dom.values[i]
    rng = random.Random(seed * 11 + 3); atk = {a: [fn(u, rng) for u in phu] for a, fn in ATK.items()}
    gclean = {int(i): guard3(te[i]) for i in ph}
    gatk = {a: {int(i): guard3(x) for i, x in zip(ph, atk[a])} for a in ATK}
    s = O[(O.seed == seed) & (O.cond == 'P')].copy()
    s['gc'] = s.url_idx.map(gclean); s['ga'] = [gatk[a][i] for a, i in zip(s.attack, s.url_idx)]
    s['detected'] = ((s.detected == 1) | s.gc).astype(int)
    s['evaded'] = ((s.evaded == 1) & ~s.ga.astype(bool)).astype(int)   # caught only by guard before attack -> not evaded
    s['cond'] = 'P+guard_latin_ext_or_mixed'; ADD.append(s.drop(columns=['gc', 'ga']))
O = pd.concat([O] + ADD, ignore_index=True)
O['dom'] = [DOM[(s_, i)] for s_, i in zip(O.seed, O.url_idx)]

def pooled(m, a, c):
    s = O[(O.model == m) & (O.attack == a) & (O.cond == c) & (O.detected == 1)]
    k, n = int(s.evaded.sum()), len(s); lo, hi = cp(k, n)
    per = {int(sd): [int(x.evaded.sum()), len(x)] for sd, x in s.groupby('seed')}
    out = {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan'), 'cp_lo': lo, 'cp_hi': hi, 'per_seed': per}
    if k == 0 and n:
        nd = min(x.dom.nunique() for _, x in s.groupby('seed')); out['domain_event_bound'] = float(beta.ppf(0.975, 1, nd)); out['min_seed_domains'] = int(nd)
    return out
def paired(m1, c1, m2, c2, a, seed=None):
    A = O[(O.model == m1) & (O.cond == c1) & (O.attack == a)]; B = O[(O.model == m2) & (O.cond == c2) & (O.attack == a)]
    if seed is not None: A, B = A[A.seed == seed], B[B.seed == seed]
    J = A.merge(B, on=['seed', 'url_idx', 'dom'], suffixes=('', '_2'))
    J = J[(J.detected == 1) & (J.detected_2 == 1)]
    b = int(((J.evaded == 1) & (J.evaded_2 == 0)).sum()); c = int(((J.evaded == 0) & (J.evaded_2 == 1)).sum())
    d = (J.evaded - J.evaded_2).groupby(J.dom).sum(); pos, neg = int((d > 0).sum()), int((d < 0).sum())
    return {'n': len(J), 'first_only': b, 'second_only': c, 'mcnemar_p': sign_p(b, c), 'dom_pos': pos, 'dom_neg': neg, 'domain_sign_p': sign_p(pos, neg)}

FAM = []
for m in ('RF', 'HGB', 'CharCNN'):
    FAM.append(('H1', f'{m}: P vs none, a1A', (m, 'P', m, 'none', 'a1A_adaptive')))
    FAM.append(('H2', f'{m}: P+script guard vs P, a1A', (m, 'P+guard_latin_ext_or_mixed', m, 'P', 'a1A_adaptive')))
    for a in ('c_a1+a3', 'c_a1+a4', 'c_a4+a3', 'c_a2+a3'):
        FAM.append(('H3', f'{m}: P vs none, {a}', (m, 'P', m, 'none', a)))
for b in ('RF', 'HGB'):
    FAM.append(('H4', f'{b}: AT-no-a1 vs none, a1', (f'{b}-AT-no-a1', 'none', b, 'none', 'a1_idn')))
    FAM.append(('H4', f'{b}: AT-no-a3 vs none, a3', (f'{b}-AT-no-a3', 'none', b, 'none', 'a3_noise')))
RES = {}
for sd in SEEDS:
    ps = [paired(*args, seed=sd) for _, _, args in FAM]
    pv = np.array([x['domain_sign_p'] for x in ps]); order = np.argsort(pv); adj = np.empty(len(pv)); run = 0.0
    for r, i in enumerate(order): run = max(run, min(1.0, (len(pv) - r) * pv[i])); adj[i] = run
    for (h, lab, _), x, q in zip(FAM, ps, adj):
        e = RES.setdefault(lab, {'hyp': h, 'per_seed': []}); e['per_seed'].append({'seed': sd, **x, 'holm_p': float(q)})
for lab, e in RES.items():
    args = next(a for h, l, a in FAM if l == lab)
    e['pooled'] = paired(*args)
    e['seeds_sig_unadjusted'] = int(sum(x['domain_sign_p'] < 0.05 for x in e['per_seed']))
    e['seeds_sig_holm'] = int(sum(x['holm_p'] < 0.05 for x in e['per_seed']))
    e['direction'] = 'first lower' if e['pooled']['first_only'] < e['pooled']['second_only'] else ('first higher' if e['pooled']['first_only'] > e['pooled']['second_only'] else 'equal')
POOL = {m: {a: {c: pooled(m, a, c) for c in sorted(O[(O.model == m) & (O.attack == a)].cond.unique())} for a in ATK} for m in sorted(O.model.unique())}
OUT = {'family': [f'{h}: {l}' for h, l, _ in FAM], 'family_size_per_seed': len(FAM), 'tests': RES, 'pooled': POOL,
       'note': 'Sign test over registrable domains per seed; Holm within each seed over the 22 hypotheses; pooled McNemar is descriptive.'}
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round12_stats.json'), 'w'), indent=1, default=float)
for lab, e in RES.items():
    p = e['pooled']; print(f'{lab:38s} first/second-only {p["first_only"]:>5}/{p["second_only"]:<5} dom +{p["dom_pos"]}/-{p["dom_neg"]}  sig {e["seeds_sig_unadjusted"]}/5  Holm {e["seeds_sig_holm"]}/5  {e["direction"]}')
