"""
run_experiments_v9.py -- Round 6 harness.

Adds to v8 (helpers in common.py are unchanged from v8):
  * 5 seeds; stratified bootstrap B = 1000 for clean metrics.
  * ASR reported with pooled counts (evaded / detected) and exact Clopper-Pearson
    95% CIs (valid when no evasions are observed), plus per-seed counts.
  * Paired none-vs-P and none-vs-naive comparison with exact McNemar tests.
  * Functional-equivalence check of every attacked URL against the original with the
    WHATWG URL Standard parser (Node.js `URL`), see whatwg_check.js.
  * Optional external validation on an independently collected corpus
    (EXTERNAL csv with columns url,status in {legitimate, phishing}):
      (a) cross-dataset: train on Kaggle, test on external;
      (b) within-external: domain-grouped split on the external corpus.
"""
import os, re, sys, json, time, random, hashlib, platform, subprocess
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (precision_score, recall_score, f1_score, roc_auc_score, average_precision_score)
from common import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = [int(s) for s in os.environ.get('SEEDS', '42,123,456,789,2024').split(',')]
N_BOOT = int(os.environ.get('NBOOT', 1000))
N_PER_CLASS = int(os.environ.get('NPC', 25_000))
TEST_FRAC = 0.30
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
EXTERNAL = os.environ.get('EXTERNAL', '/mnt/user-data/uploads/dataset_phishing.csv')
OUT = os.path.join(HERE, 'results'); PRED = os.path.join(HERE, 'predictions')
os.makedirs(OUT, exist_ok=True); os.makedirs(PRED, exist_ok=True)
LOG = open(os.path.join(OUT, 'run_log_v9.txt'), 'w')
def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()

def cp_ci(k, n, a=0.05):
    if n == 0: return (float('nan'), float('nan'))
    lo = 0.0 if k == 0 else beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else beta.ppf(1 - a / 2, k + 1, n - k)
    return float(lo), float(hi)

def mcnemar(b, c):
    return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)

def strat_boot(groups, stat, B=N_BOOT, seed=0):
    rng = np.random.RandomState(seed); vals = []
    for _ in range(B):
        vs = []
        for g in groups:
            n = len(g[0]); idx = rng.randint(0, n, n); vs.append(stat(*[a[idx] for a in g]))
        vals.append(np.nanmean(vs))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

METRICS = {'precision': lambda y, p, d: precision_score(y, d, zero_division=0),
           'recall': lambda y, p, d: recall_score(y, d), 'f1': lambda y, p, d: f1_score(y, d),
           'fpr': lambda y, p, d: float(((d == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)),
           'roc_auc': lambda y, p, d: roc_auc_score(y, p), 'pr_auc': lambda y, p, d: average_precision_score(y, p)}
def clean_summary(store):
    out = {}
    for k, fn in METRICS.items():
        pts = [fn(*g) for g in store]; lo, hi = strat_boot(store, fn)
        out[k] = {'mean': float(np.mean(pts)), 'lo': lo, 'hi': hi, 'sd': float(np.std(pts, ddof=1)) if len(pts) > 1 else 0.0,
                  'per_seed': [float(x) for x in pts]}
    return out

# ------------------------------------------------------------------ core evaluation
VALIDITY = {}
def evaluate(dtr, dte, seed, tag, conds=tuple(DEF), counts=None, pairs=None, cstore=None, rows=None, equiv=None):
    feat = Featurizer().fit(dtr.URL.tolist())
    Xtr = feat.transform(dtr.URL.tolist()); ytr = dtr.y.values
    te = dte.URL.tolist(); yte = dte.y.values
    Xc = {c: feat.transform([DEF[c](u) for u in te]) for c in conds}
    ph = np.where(yte == 1)[0]; phu = [te[i] for i in ph]
    rng = random.Random(seed * 7 + 1)
    atk = {a: [fn(u, rng) for u in phu] for a, fn in ATTACKS.items()}
    app = {a: np.array([x != u for x, u in zip(atk[a], phu)]) for a in ATTACKS}
    # functional-validity filter: both the original and the attacked URL must parse under the
    # WHATWG URL Standard (what a browser would accept); otherwise the variant is not counted.
    flat = [(a, j) for a in ATTACKS for j in range(len(phu))]
    inp = '\n'.join(json.dumps({'i': i, 'a': phu[j], 'b': atk[a][j]}) for i, (a, j) in enumerate(flat))
    res = [json.loads(l) for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_check.js')], input=inp,
                                                 capture_output=True, text=True, check=True).stdout.splitlines()]
    for a in ATTACKS:
        valid = np.array([res[k]['ok_a'] and res[k]['ok_b'] for k, (aa, j) in enumerate(flat) if aa == a])
        VALIDITY.setdefault(tag, {}).setdefault(a, []).append({'seed': seed, 'modified': int(app[a].sum()),
            'excluded_invalid': int((app[a] & ~valid).sum())})
        app[a] = app[a] & valid
    if equiv is not None: equiv.extend((a, u, x) for a in ATTACKS for u, x, m in zip(phu, atk[a], app[a]) if m)
    Xa = {(a, c): feat.transform([DEF[c](u) for u in atk[a]]) for a in ATTACKS for c in conds}
    for m, mk in MODELS.items():
        clf = mk(seed).fit(Xtr, ytr)
        det, ev = {}, {}
        for c in conds:
            prob = clf.predict_proba(Xc[c])[:, 1]; pred = (prob >= 0.5).astype(int)
            if c in ('none', 'P'): cstore.setdefault((m, c), []).append((yte, prob, pred))
            det[c] = pred[ph] == 1
            for a in ATTACKS:
                pa = clf.predict(Xa[(a, c)])
                ev[(a, c)] = det[c] & (pa == 0)
                msk = det[c] & app[a]
                k, n = int(ev[(a, c)][msk].sum()), int(msk.sum())
                counts.setdefault((m, a, c), []).append({'seed': seed, 'phish_test': len(ph), 'applicable': int(app[a].sum()),
                                                         'detected': n, 'evaded': k})
                if rows is not None and c in ('none', 'naive', 'P'):
                    rows.append(pd.DataFrame({'set': tag, 'seed': seed, 'model': m, 'attack': a, 'cond': c,
                                              'url_idx': dte.index.values[ph], 'applicable': app[a],
                                              'detected_clean': det[c], 'pred_attacked': pa}))
        for a in ATTACKS:
            for c in ('naive', 'P'):
                if c not in conds: continue
                msk = app[a] & det['none'] & det[c]
                b = int((ev[(a, 'none')] & ~ev[(a, c)] & msk).sum()); cc = int((~ev[(a, 'none')] & ev[(a, c)] & msk).sum())
                pairs.setdefault((m, a, c), []).append({'seed': seed, 'n_paired': int(msk.sum()), 'b_none_only': b, 'c_cond_only': cc,
                    'ev_none': ev[(a, 'none')][msk].astype(float), 'ev_c': ev[(a, c)][msk].astype(float)})
        if rows is not None:
            rows.append(pd.DataFrame({'set': tag, 'seed': seed, 'model': m, 'attack': 'clean', 'cond': 'none/P',
                                      'url_idx': dte.index.values, 'y': yte,
                                      'prob_none': cstore[(m, 'none')][-1][1], 'prob_P': cstore[(m, 'P')][-1][1]}))
    return feat

def summarise(counts, pairs, cstore):
    S = {'clean': {}, 'asr': {}, 'paired': {}}
    for (m, c), st in cstore.items(): S['clean'].setdefault(m, {})[c] = clean_summary(st)
    for (m, a, c), lst in counts.items():
        k = sum(d['evaded'] for d in lst); n = sum(d['detected'] for d in lst); lo, hi = cp_ci(k, n)
        S['asr'].setdefault(m, {}).setdefault(a, {})[c] = {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan'),
            'cp_lo': lo, 'cp_hi': hi, 'per_seed': [{x: d[x] for x in d} for d in lst],
            'seed_mean': float(np.mean([d['evaded'] / d['detected'] for d in lst if d['detected']])) if any(d['detected'] for d in lst) else float('nan')}
    for (m, a, c), lst in pairs.items():
        b = sum(d['b_none_only'] for d in lst); cc = sum(d['c_cond_only'] for d in lst); n = sum(d['n_paired'] for d in lst)
        groups = [(d['ev_none'], d['ev_c']) for d in lst if d['n_paired']]
        lo, hi = strat_boot(groups, lambda x, y: y.mean() - x.mean()) if groups else (0.0, 0.0)
        S['paired'].setdefault(m, {}).setdefault(a, {})[c] = {'n_paired': n, 'b_none_only': b, 'c_cond_only': cc,
            'delta_pp': 100 * (cc - b) / n if n else 0.0, 'boot_lo_pp': 100 * lo, 'boot_hi_pp': 100 * hi, 'mcnemar_p': mcnemar(b, cc)}
    return S

# ================================================================== Kaggle (primary)
t0 = time.time()
sha = hashlib.sha256(open(KAGGLE, 'rb').read()).hexdigest()
df = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = df.groupby('URL')['Label'].nunique(); df = df[~df.URL.isin(amb[amb > 1].index)]
df['y'] = (df.Label == 'bad').astype(int)
df = pd.concat([df[df.y == 1].sample(N_PER_CLASS, random_state=0), df[df.y == 0].sample(N_PER_CLASS, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)
log(f'Kaggle sha256={sha}  sample={len(df):,}  seeds={SEEDS}  B={N_BOOT}')
R = {'meta': {'kaggle_sha256': sha, 'seeds': SEEDS, 'n_boot': N_BOOT, 'n_per_class': N_PER_CLASS,
              'python': sys.version.split()[0], 'platform': platform.platform()}}
counts, pairs, cstore, rows, equiv, splits = {}, {}, {}, [], [], []
for seed in SEEDS:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=TEST_FRAC, random_state=seed).split(df, df.y, df.dom))
    dtr, dte = df.iloc[tr_i], df.iloc[te_i]
    splits.append({'seed': seed, 'train': len(dtr), 'train_phish': int(dtr.y.sum()), 'test': len(dte),
                   'test_phish': int(dte.y.sum()), 'test_benign': int((dte.y == 0).sum()),
                   'domain_overlap': len(set(dtr.dom) & set(dte.dom))})
    log('split', splits[-1])
    evaluate(dtr, dte, seed, 'kaggle', counts=counts, pairs=pairs, cstore=cstore, rows=rows,
             equiv=equiv if seed == SEEDS[0] else None)
    log(f'  seed {seed} done  ({time.time()-t0:.0f}s)')
R['splits'] = splits
R['kaggle'] = summarise(counts, pairs, cstore)

# ------------------------------------------------------------------ functional equivalence (WHATWG)
inp = '\n'.join(json.dumps({'i': i, 'a': u, 'b': x}) for i, (_, u, x) in enumerate(equiv))
outp = subprocess.run(['node', os.path.join(HERE, 'whatwg_check.js')], input=inp, capture_output=True, text=True, check=True).stdout
res = [json.loads(l) for l in outp.splitlines()]
EQ = {}
for (a, u, x), r in zip(equiv, res):
    e = EQ.setdefault(a, {'n': 0, 'both_parse': 0, 'same_host': 0, 'same_href': 0, 'same_host_diff_path': 0})
    e['n'] += 1
    if r['ok_a'] and r['ok_b']:
        e['both_parse'] += 1
        if r['host_a'] == r['host_b']:
            e['same_host'] += 1
            if r['href_a'] == r['href_b']: e['same_href'] += 1
            else: e['same_host_diff_path'] += 1
# for alpha1: confirm the new host is a homoglyph of the original (skeleton under P's folding equals original)
P_full = URLPreprocessor()
a1 = [(u, x) for a, u, x in equiv if a == 'a1_idn']
EQ['a1_idn']['skeleton_matches_original'] = int(sum(host_of(P_full.canonicalize(x)).lower() == host_of(u).lower() for u, x in a1))
R['functional_equivalence'] = EQ
log('equivalence', json.dumps(EQ))

# ================================================================== external validation
ext_path = EXTERNAL if os.path.exists(EXTERNAL) else None
if ext_path:
    ex = pd.read_csv(ext_path)
    R['external_meta'] = {'file': os.path.basename(ext_path), 'sha256': hashlib.sha256(open(ext_path, 'rb').read()).hexdigest(),
                          'rows': len(ex), 'label_counts': ex['status'].value_counts().to_dict()}
    ex = ex[['url', 'status']].rename(columns={'url': 'URL'}).drop_duplicates('URL')
    ex['y'] = (ex.status == 'phishing').astype(int); ex = ex.reset_index(drop=True)
    ex['dom'] = ex.URL.map(domain_key)
    R['external_meta']['after_dedup'] = len(ex)
    R['external_meta']['format_stats'] = {int(c): {'has_scheme': float(d.URL.str.match(r'https?://').mean()),
        'https': float(d.URL.str.match(r'https://').mean()), 'starts_www': float(d.URL.str.match(r'(https?://)?www\.').mean()),
        'mean_len': float(d.URL.str.len().mean())} for c, d in ex.groupby('y')}
    overlap = len(set(ex.URL) & set(df.URL)); R['external_meta']['url_overlap_with_kaggle_sample'] = overlap
    log('external', R['external_meta'])
    # Kaggle URLs are almost all scheme-less; strip scheme from external URLs so that formatting
    # alone does not separate the corpora in the cross-dataset setting (reported both ways).
    for variant, transform in [('scheme_stripped', lambda s: re.sub(r'^https?://', '', s)), ('as_is', lambda s: s)]:
        exv = ex.copy(); exv['URL'] = exv.URL.map(transform)
        c2, p2, s2 = {}, {}, {}
        for seed in SEEDS:
            evaluate(df, exv, seed, f'cross_{variant}', conds=('none', 'naive', 'P'), counts=c2, pairs=p2, cstore=s2)
        R[f'cross_{variant}'] = summarise(c2, p2, s2); log(f'  cross {variant} done ({time.time()-t0:.0f}s)')
    exs = ex.copy(); exs['URL'] = exs.URL.map(lambda s: re.sub(r'^https?://', '', s))
    c3, p3, s3, sp3 = {}, {}, {}, []
    for seed in SEEDS:
        tr_i, te_i = next(GroupShuffleSplit(1, test_size=TEST_FRAC, random_state=seed).split(exs, exs.y, exs.dom))
        dtr, dte = exs.iloc[tr_i], exs.iloc[te_i]
        sp3.append({'seed': seed, 'train': len(dtr), 'test': len(dte), 'test_phish': int(dte.y.sum()),
                    'domain_overlap': len(set(dtr.dom) & set(dte.dom))})
        evaluate(dtr, dte, seed, 'within_external', counts=c3, pairs=p3, cstore=s3, rows=rows)
    R['within_external'] = summarise(c3, p3, s3); R['within_external']['splits'] = sp3
    log(f'  within-external done ({time.time()-t0:.0f}s)')
else:
    log('External dataset not found; skipping external validation.')

R['validity_filter'] = VALIDITY
R['runtime_s'] = time.time() - t0
json.dump(R, open(os.path.join(OUT, 'results_v9.json'), 'w'), indent=1, default=float)
pd.concat(rows, ignore_index=True).to_csv(os.path.join(PRED, 'predictions_v9.csv.gz'), index=False, compression='gzip')
pd.DataFrame(equiv, columns=['attack', 'original', 'attacked']).to_csv(os.path.join(PRED, 'attacked_pairs_seed42.csv.gz'), index=False, compression='gzip')
log(f'DONE in {R["runtime_s"]:.0f}s')
