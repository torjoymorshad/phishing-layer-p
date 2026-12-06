"""
round12_pipeline.py -- the complete extended pipeline  u -> P -> script guard -> features -> classifier.

 (1) Latency per URL (single thread, time.perf_counter, 2,000 Kaggle seed-42 test URLs) of every stage and of
     the complete pipeline for RF, HGB and CharCNN.
 (2) Incremental false-positive rate of the guard and of the complete pipeline on benign URLs:
     Kaggle test splits (5 seeds, models trained on the split), and the full benign parts of the 2020 external
     corpus and of PhiUSIIL (Kaggle-trained models, 5 seeds).
 (3) Multilingual benign-domain safety on real popular internationalized domains from the Tranco list
     (TRANCO=path to top-1m.csv): every Punycode (xn--) domain, grouped by the Unicode script of its decoded
     labels, plus an equal-size random ASCII control sample. FPR of the classifier alone, with P, and with P+guard;
     the guard's own flag rate per script. Skipped (and reported as not run) if the file is absent.
"""
import os, re, json, time, random, hashlib, unicodedata
import numpy as np, pandas as pd
from sklearn.model_selection import GroupShuffleSplit
from scipy.stats import beta
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'round11_analysis.py')).read()
g = {'__file__': os.path.join(HERE, 'round11_analysis.py')}; exec(src[:src.index('AT_SETS =')], g)
df, SEEDS, Featurizer, MODELS, CharCNN, P, host_unicode, _script = g['df'], g['SEEDS'], g['Featurizer'], g['MODELS'], g['CharCNN'], g['P']['full'], g['host_unicode'], g['_script']
from guards import GUARDS, script_of
guard = GUARDS['G3_uts39_aligned']   # latency of the most complex guard
EXTERNAL = os.environ.get('EXTERNAL', '/home/claude/ext/dataset_phishing.csv')
PHI = os.environ.get('PHIUSIIL', '/home/claude/phi/PhiUSIIL_Phishing_URL_Dataset.csv')
TRANCO = os.environ.get('TRANCO', '/home/claude/tranco/top-1m.csv')
t0 = time.time()
def log(*a): print(f'[{time.time()-t0:6.0f}s]', *a, flush=True)
def cp(k, n): return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
OUT = {}

# ------------------------------------------------------------------ (1) latency
tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=42).split(df, df.y, df.dom))
dtr, dte = df.iloc[tr_i], df.iloc[te_i]
feat = Featurizer().fit(dtr.URL.tolist()); Xtr = feat.transform(dtr.URL.tolist())
rf = MODELS['RF'](42); rf.set_params(n_jobs=1); rf.fit(Xtr, dtr.y.values)
hgb = MODELS['HGB'](42).fit(Xtr, dtr.y.values)
cnn = CharCNN(seed=42, epochs=6).fit(dtr.URL.tolist(), dtr.y.values)
sample = dte.URL.sample(2000, random_state=1).tolist()
def timeit(fn):
    ts = []
    for u in sample:
        a = time.perf_counter(); fn(u); ts.append((time.perf_counter() - a) * 1000)
    ts = np.array(ts); return {'mean': float(ts.mean()), 'p50': float(np.median(ts)), 'p99': float(np.percentile(ts, 99))}
for u in sample[:50]: rf.predict_proba(feat.transform([u])); cnn.predict_proba([u])   # warm-up
L = {'P': timeit(P.canonicalize), 'guard_G3_on_P_output': timeit(lambda u: guard(u)),
     'features': timeit(lambda u: feat.transform([u])),
     'rf_infer': timeit(lambda u: rf.predict_proba(feat.transform([u]))), 'hgb_infer': timeit(lambda u: hgb.predict_proba(feat.transform([u]))),
     'cnn_infer': timeit(lambda u: cnn.predict_proba([u]))}
def full(model):
    def f(u):
        c = P.canonicalize(u); flag = guard(u)
        if model == 'cnn': p = cnn.predict_proba([c])[0, 1]
        else: p = (rf if model == 'rf' else hgb).predict_proba(feat.transform([c]))[0, 1]
        return flag or p >= 0.5
    return f
for m in ('rf', 'hgb', 'cnn'): L[f'full_{m}'] = timeit(full(m))
L['note'] = 'guard_G3_on_P_output includes its own call of P; full_* = P + guard + features + model (one P call is shared in practice, so full_* slightly overstates).'
L['n_urls'] = len(sample); L['rf_n_jobs'] = 1
OUT['latency_ms'] = L
log('latency', {k: round(v['mean'], 3) for k, v in L.items() if isinstance(v, dict)})

# ------------------------------------------------------------------ models per seed trained on full Kaggle (cross-dataset)
ex = pd.read_csv(EXTERNAL)[['url', 'status']].drop_duplicates('url'); ex_ben = ex[ex.status == 'legitimate'].url.tolist()
ph = pd.read_csv(PHI, usecols=['URL', 'label'], encoding='utf-8-sig').drop_duplicates('URL')
ph_ben_raw = ph[ph.label == 1].URL.tolist()
ph_ben = list(dict.fromkeys(re.sub(r'/$', '', re.sub(r'^https?://(www\.)?', '', u)) for u in ph_ben_raw))
# multilingual set
ML = None
if os.path.exists(TRANCO):
    tr = pd.read_csv(TRANCO, header=None, names=['rank', 'domain'])
    OUT['tranco_meta'] = {'file': os.path.basename(TRANCO), 'sha256': hashlib.sha256(open(TRANCO, 'rb').read()).hexdigest(), 'rows': len(tr)}
    idn = tr[tr.domain.str.contains('xn--', na=False)].copy()
    def script_class(d):
        sc = set()
        for lab in host_unicode(d).split('.'):
            for c in lab:
                if c.isalpha():
                    s = script_of(c)
                    if s == 'LATIN' and ord(c) < 128: continue
                    sc.add(s)
        if not sc: return 'ASCII_ONLY'
        if len(sc) > 1: return 'MULTI:' + '+'.join(sorted(sc))
        return next(iter(sc))
    idn['script'] = idn.domain.map(script_class)
    asc = tr[~tr.domain.str.contains('xn--', na=False)].sample(len(idn), random_state=0).copy(); asc['script'] = 'ASCII control'
    ML = pd.concat([idn, asc], ignore_index=True)
    OUT['tranco_meta']['idn_domains'] = len(idn); OUT['tranco_meta']['script_counts'] = idn.script.value_counts().to_dict()
    log('tranco idn', len(idn))

SETS = {'external_benign': ex_ben, 'phiusiil_benign_stripped': ph_ben}
if ML is not None: SETS['tranco_multilingual'] = ML.domain.tolist()
SETS_ALL = dict(SETS); SETS_ALL['kaggle_all_benign'] = df[df.y == 0].URL.tolist()
GF = {gn: {k: np.array([gfn(u) for u in v]) for k, v in SETS_ALL.items()} for gn, gfn in GUARDS.items()}
OUT['guard_flags'] = {gn: {k: {'flagged': int(v.sum()), 'n': int(len(v)), 'rate': float(v.mean()), 'cp95': cp(int(v.sum()), len(v))} for k, v in d.items()} for gn, d in GF.items()}
OUT['guard_flagged_examples'] = {gn: {k: [u for u, f in zip(SETS_ALL[k], v) if f][:15] for k, v in d.items()} for gn, d in GF.items()}
FP = {}
Xc = {}
for seed in SEEDS:
    f_ = Featurizer().fit(df.URL.tolist()); X = f_.transform(df.URL.tolist()); y = df.y.values
    mods = {'RF': MODELS['RF'](seed).fit(X, y), 'HGB': MODELS['HGB'](seed).fit(X, y), 'CharCNN': CharCNN(seed=seed, epochs=6).fit(df.URL.tolist(), y)}
    for k, urls in SETS.items():
        Pc = [P.canonicalize(u) for u in urls]
        XP = {'none': f_.transform(urls), 'P': f_.transform(Pc)}
        for m, clf in mods.items():
            for c in ('none', 'P'):
                pr = (clf.predict_proba(urls if c == 'none' else Pc)[:, 1] if m == 'CharCNN' else clf.predict_proba(XP[c])[:, 1]) >= 0.5
                FP.setdefault(k, {}).setdefault(m, {}).setdefault(c, []).append(pr)
            for gn in GUARDS: FP[k][m].setdefault(f'P+{gn}', []).append(FP[k][m]['P'][-1] | GF[gn][k])
    log('seed', seed, 'done')
RES = {}
for k, d in FP.items():
    for m, dd in d.items():
        for c, lst in dd.items():
            A = np.vstack(lst); RES.setdefault(k, {}).setdefault(m, {})[c] = {'fpr_mean': float(A.mean()), 'fpr_per_seed': [float(a.mean()) for a in A],
                                                                              'flagged_sum': int(A.sum()), 'trials': int(A.size)}
        RES[k][m]['incremental_guard'] = {gn: {'mean_extra_flags_per_seed': float(np.mean([(gp & ~p).sum() for gp, p in zip(dd[f'P+{gn}'], dd['P'])])),
                                              'n': int(len(dd['P'][0]))} for gn in GUARDS}
OUT['benign_fpr'] = RES
if ML is not None:
    scr = ML.script.values; PS = {}
    for m in ('RF', 'HGB', 'CharCNN'):
        for c in ['none', 'P'] + [f'P+{gn}' for gn in GUARDS]:
            A = np.vstack(FP['tranco_multilingual'][m][c])
            for s in pd.unique(scr):
                msk = scr == s; vals = A[:, msk].mean(1)
                PS.setdefault(s, {'n': int(msk.sum()), 'guard_flag_rate': {gn: float(GF[gn]['tranco_multilingual'][msk].mean()) for gn in GUARDS},
                                  'guard_flagged': {gn: int(GF[gn]['tranco_multilingual'][msk].sum()) for gn in GUARDS}}).setdefault(m, {})[c] = {
                    'fpr_mean': float(vals.mean()), 'fpr_min': float(vals.min()), 'fpr_max': float(vals.max())}
    OUT['per_script'] = PS
else:
    OUT['per_script'] = None; OUT['tranco_meta'] = {'status': 'not run: Tranco file not available'}
OUT['runtime_s'] = time.time() - t0
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round12_pipeline.json'), 'w'), indent=1, default=float)
print(json.dumps({gn: {k: (v['flagged'], v['n']) for k, v in d.items()} for gn, d in OUT['guard_flags'].items()})); print(json.dumps({k: {m: {c: round(v['fpr_mean'], 4) for c, v in d.items() if c != 'incremental_guard'} for m, d in dd.items()} for k, dd in RES.items()}))
if OUT['per_script']: print(json.dumps({s: {'n': v['n'], 'guard': v['guard_flagged']} for s, v in OUT['per_script'].items()}))
log('DONE')
