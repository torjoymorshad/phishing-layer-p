"""round11b_guard.py -- adds a third host guard to results_round11.json without retraining:
'latin_ext_or_mixed' flags a URL whose host of P(u) mixes scripts OR contains a non-ASCII Latin-script letter
(e.g. U+0251, U+0261, U+0131). Single-script non-Latin IDNs (e.g. Hangul, Cyrillic-only) are not flagged.
Attacked URLs are regenerated with the identical random stream of round11_analysis.py; classifier outcomes
under P are read from predictions/round11/outcomes_kaggle_round11.csv.gz."""
import os, json, random
import numpy as np, pandas as pd
from sklearn.model_selection import GroupShuffleSplit
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'round11_analysis.py')).read()
g = {'__file__': os.path.join(HERE, 'round11_analysis.py')}; exec(src[:src.index('AT_SETS =')], g)   # data + helpers, no training
df, ATK, host_unicode, P_, _script, validity = g['df'], g['ATK'], g['host_unicode'], g['P']['full'], g['_script'], g['validity']
def guard3(u):
    h = host_unicode(P_.canonicalize(u))
    for lab in h.split('.'):
        sc = {_script(c) for c in lab if c.isalpha()}
        if len(sc) > 1 or any(ord(c) > 127 and _script(c) == 'LATIN' for c in lab): return True
    return False
O = pd.read_csv(os.path.join(HERE, 'predictions', 'round11', 'outcomes_kaggle_round11.csv.gz'))
O = O[O.cond == 'P']
res = {}; ben = 0; benf = 0; flags = {a: [] for a in ATK}
for seed in g['SEEDS']:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
    dte = df.iloc[te_i]; te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
    rng = random.Random(seed * 11 + 3); atk = {a: [fn(u, rng) for u in phu] for a, fn in ATK.items()}
    gc = np.array([guard3(u) for u in te]); ben += int((y == 0).sum()); benf += int(gc[y == 0].sum())
    gcp = dict(zip(ph, gc[ph]))
    for a in ATK:
        ga = dict(zip(ph, [guard3(x) for x in atk[a]]))
        s = O[(O.seed == seed) & (O.attack == a)]
        for m, sm in s.groupby('model'):
            cls_det = sm.detected.values == 1; cls_ev = sm.evaded.values == 1
            gclean = np.array([gcp[i] for i in sm.url_idx]); gatk = np.array([ga[i] for i in sm.url_idx])
            det = cls_det | gclean
            # evaded under P+guard: caught before the attack (classifier or guard) and, after it, missed by the
            # classifier and not flagged by the guard. Rows caught before only by the guard are counted as not
            # evaded (classifier output on their attacked variant is not stored; at most a few rows per seed).
            ev = cls_det & cls_ev & ~gatk
            r = res.setdefault(m, {}).setdefault(a, [0, 0]); r[0] += int(ev.sum()); r[1] += int(det.sum())
        flags[a] += [v for i, v in ga.items()]
J = json.load(open(os.path.join(HERE, 'results', 'results_round11.json')))
J['guard']['latin_ext_or_mixed'] = {'benign_flagged': benf, 'benign': ben, 'note': 'flag rate over all attacked phishing URLs (applicable or not)',
                                    'flag_rate_attacked': {a: float(np.mean(v)) for a, v in flags.items()}}
for m in res:
    for a, (k, n) in res[m].items():
        J['asr'][m][a]['P+guard_latin_ext_or_mixed'] = {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan')}
json.dump(J, open(os.path.join(HERE, 'results', 'results_round11.json'), 'w'), indent=1, default=float)
print('benign flagged', benf, '/', ben)
for m in res: print(m, {a: f'{k}/{n}' for a, (k, n) in res[m].items()})
