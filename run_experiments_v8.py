"""
run_experiments_v8.py -- corrected experiment harness (Round 5 audit).

Changes vs. the v7 harness (run_experiments_final.py):
  * Benign and phishing URLs come from the SAME source (Kaggle 'good'/'bad'),
    so both classes share URL formatting. The v7 benign set
    ('http://www.' + Tranco domain + '/') was trivially separable by its
    prefix; that is reproduced here only as a diagnostic.
  * No synthetic timestamps. The dataset has no observation dates, so the
    split is a domain-grouped random split (GroupShuffleSplit), re-drawn per
    seed. No domain appears in both train and test.
  * Attacks are applied ONLY to phishing test URLs, and ASR is computed from
    paired predictions:  ASR = |{u : f(u)=1 and f(T(u))=0}| / |{u : f(u)=1}|
    restricted to URLs the attack actually modifies (applicable URLs).
    Each defence condition uses its own detected set f = g o Phi o D.
  * The naive baseline (urllib.parse.unquote) is actually implemented.
  * ROC-AUC and PR-AUC are reported; full-pipeline latency is timed.
  * Every per-URL prediction is written to predictions/*.csv.gz.
"""
import os, re, sys, json, time, random, hashlib, platform
from urllib.parse import unquote
import numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import (precision_score, recall_score, f1_score,
                             roc_auc_score, average_precision_score, confusion_matrix)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from url_preprocessor import URLPreprocessor

SEEDS = [int(s) for s in os.environ.get("SEEDS", "42,123,456").split(",")]
N_BOOT = 500
N_PER_CLASS = int(os.environ.get("NPC", 25_000))
TEST_FRAC = 0.30
KAGGLE = '/mnt/user-data/uploads/phishing_site_urls.csv'
TRANCO = '/mnt/user-data/uploads/tranco_Y82ZG-1m_csv.zip'
OUT = os.path.join(HERE, 'results'); PRED = os.path.join(HERE, 'predictions')
os.makedirs(OUT, exist_ok=True); os.makedirs(PRED, exist_ok=True)
LOG = open(os.path.join(OUT, 'run_log.txt'), 'w')
def log(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); LOG.write(s + '\n'); LOG.flush()

# ---------------------------------------------------------------- URL helpers
_SPLIT = re.compile(r'^([A-Za-z][A-Za-z0-9+.-]*://)?([^/?#]*)(.*)$', re.S)
def split_url(url):
    m = _SPLIT.match(url); return m.group(1) or '', m.group(2), m.group(3)
def host_of(url):
    _, auth, _ = split_url(url)
    h = auth.rsplit('@', 1)[-1]
    if not h.startswith('['): h = h.split(':')[0]
    return h
def with_host(url, new_host):
    sch, auth, rest = split_url(url)
    ui, sep, hp = auth.rpartition('@')
    port = ''
    if ':' in hp and not hp.startswith('['): port = ':' + hp.split(':', 1)[1]
    return sch + (ui + '@' if sep else '') + new_host + port + rest
_SLD = {'co', 'com', 'net', 'org', 'gov', 'ac', 'edu', 'or', 'ne', 'go'}
def domain_key(url):
    h = host_of(url).lower().strip('.')
    if re.fullmatch(r'[\d.]+', h): return h
    lab = h.split('.')
    if len(lab) >= 3 and lab[-2] in _SLD and len(lab[-1]) == 2: return '.'.join(lab[-3:])
    return '.'.join(lab[-2:])

# ---------------------------------------------------------------- features
def lexical(url):
    u = url.lower(); h = host_of(url); L = max(len(url), 1)
    return [any(u.endswith(t) or ('.' + t.strip('.') + '/') in u for t in
                ['.xyz', '.cf', '.tk', '.gq', '.ml', '.top', '.pw', '.cc']),
            bool(re.fullmatch(r'[\d.]+', h)), '@' in u, u.count('.'), u.count('-'),
            u.count('/'), u.count('?'), u.count('='), u.count('&'), u.count('%'),
            len(url), len(h), len(url) - len(h),
            sum(c.isdigit() for c in h) / max(len(h), 1), u.startswith('https'),
            h.count('.'), 'xn--' in h.lower(),
            any(c in url for c in '​‌‍﻿'), '//' in split_url(url)[2],
            sum(c.isupper() for c in url) / L]
class Featurizer:
    def __init__(self):
        self.tf = TfidfVectorizer(analyzer='char', ngram_range=(3, 4),
                                  max_features=600, lowercase=True, dtype=np.float32)
    def fit(self, urls): self.tf.fit(urls); return self
    def transform(self, urls):
        return np.hstack([np.asarray([lexical(u) for u in urls], dtype=np.float32),
                          self.tf.transform(urls).toarray()])

# ---------------------------------------------------------------- attacks
CONF = {'a': 'а', 'e': 'е', 'o': 'о', 'p': 'р',
        'c': 'с', 'x': 'х', 'y': 'у', 'i': 'і'}
def a1_idn(u, r):
    h = host_of(u); lab = h.split('.')
    if len(lab) < 2: return u
    i = r.randint(0, len(lab) - 2)            # never the TLD
    new = ''.join(CONF[c] if c in CONF and r.random() < 0.6 else c for c in lab[i])
    if new == lab[i]: return u
    try: lab[i] = new.encode('idna').decode('ascii')
    except Exception: return u
    return with_host(u, '.'.join(lab))
def a2_ipv4(u, r):
    m = re.fullmatch(r'(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})', host_of(u))
    if not m: return u
    o = [int(x) for x in m.groups()]
    if max(o) > 255: return u
    d = (o[0] << 24) | (o[1] << 16) | (o[2] << 8) | o[3]
    return with_host(u, str(d) if r.random() < 0.5 else hex(d))
def a3_noise(u, r):
    if r.random() < 0.5:
        h = host_of(u)
        if len(h) < 2: return u
        p = r.randint(1, len(h) - 1)
        return with_host(u, h[:p] + '​' + h[p:])
    sch, auth, rest = split_url(u)
    if '/' not in rest: return u
    return sch + auth + rest.replace('/', '//', 1)
def a4_overpct(u, r):
    h = host_of(u)
    new = ''.join('%{:02X}'.format(ord(c)) if c.isalpha() and r.random() < 0.8 else c for c in h)
    return u if new == h else with_host(u, new)
BRANDS = ['paypal', 'apple', 'microsoft', 'google', 'amazon', 'netflix']
def a5_brand(u, r):
    return with_host(u, BRANDS[r.randint(0, 5)] + '-secure.' + host_of(u))
ATTACKS = {'a1_idn': a1_idn, 'a2_ipv4': a2_ipv4, 'a3_noise': a3_noise,
           'a4_overpct': a4_overpct, 'a5_brand': a5_brand}

# ---------------------------------------------------------------- defences
P = {'full': URLPreprocessor(("M1", "M2", "M3", "M4")),
     '-M1': URLPreprocessor(("M2", "M3", "M4")), '-M2': URLPreprocessor(("M1", "M3", "M4")),
     '-M3': URLPreprocessor(("M1", "M2", "M4")), '-M4': URLPreprocessor(("M1", "M2", "M3"))}
DEF = {'none': lambda u: u, 'naive': lambda u: unquote(u), 'P': P['full'].canonicalize}
for k in ['-M1', '-M2', '-M3', '-M4']: DEF['P' + k] = P[k].canonicalize

MODELS = {'RF': lambda s: RandomForestClassifier(n_estimators=100, max_depth=20, n_jobs=2, random_state=s),
          'HGB': lambda s: HistGradientBoostingClassifier(learning_rate=0.05, max_depth=6, max_iter=150, random_state=s)}

def strat_boot(groups, stat, B=N_BOOT, seed=0):
    """groups: list of per-seed arrays/tuples; stat(per-seed sample) -> float.
    Resample within each seed, average across seeds."""
    rng = np.random.RandomState(seed); vals = []
    for _ in range(B):
        vs = []
        for g in groups:
            n = len(g[0]); idx = rng.randint(0, n, n)
            vs.append(stat(*[a[idx] for a in g]))
        vals.append(np.nanmean(vs))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

# ================================================================ data
t_all = time.time()
sha = hashlib.sha256(open(KAGGLE, 'rb').read()).hexdigest()
df = pd.read_csv(KAGGLE)
log(f'Kaggle rows={len(df):,} sha256={sha}')
df = df.drop_duplicates('URL')
amb = df.groupby('URL')['Label'].nunique(); df = df[~df.URL.isin(amb[amb > 1].index)]
df['y'] = (df.Label == 'bad').astype(int)
df = pd.concat([df[df.y == 1].sample(N_PER_CLASS, random_state=0),
                df[df.y == 0].sample(N_PER_CLASS, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)
log(f'After dedup + balanced sample: {len(df):,} URLs, {df.dom.nunique():,} domains')
fmt = {c: {'has_scheme': float(d.URL.str.match(r'https?://').mean()),
           'starts_www': float(d.URL.str.match(r'(https?://)?www\.').mean()),
           'mean_len': float(d.URL.str.len().mean())} for c, d in df.groupby('y')}
log('Format stats (0=benign,1=phish):', json.dumps(fmt))

# ---------------------------------------------------- diagnostic: v7 design
import zipfile
with zipfile.ZipFile(TRANCO) as z, z.open('top-1m.csv') as f:
    tr = pd.read_csv(f, header=None, names=['rank', 'domain'])
old_ben = ['http://www.' + d + '/' for d in tr[tr['rank'] <= N_PER_CLASS].domain]
old_ph = df[df.y == 1].URL.tolist()
yo = np.r_[np.zeros(len(old_ben)), np.ones(len(old_ph))]
rule = np.array([0 if u.startswith('http://www.') else 1 for u in old_ben + old_ph])
diag = {'v7_design_one_rule_classifier': {
    'rule': "predict phishing iff URL does not start with 'http://www.'",
    'f1': float(f1_score(yo, rule)), 'precision': float(precision_score(yo, rule)),
    'recall': float(recall_score(yo, rule))}}
log('Diagnostic (v7 Tranco design, single prefix rule):', diag)

# ================================================================ main loop
R = {'meta': {'kaggle_sha256': sha, 'seeds': SEEDS, 'n_boot': N_BOOT,
              'n_per_class': N_PER_CLASS, 'test_frac': TEST_FRAC,
              'split': 'domain-grouped random split (GroupShuffleSplit), re-drawn per seed',
              'python': sys.version.split()[0], 'platform': platform.platform(),
              'cpu': platform.processor() or 'see lscpu',
              'format_stats': fmt},
     'diagnostic': diag}
clean_store = {m: [] for m in MODELS}           # per seed (y, prob, pred) for none / P
clean_store_P = {m: [] for m in MODELS}
asr_store = {}                                  # (model, attack, cond) -> list of per-seed arrays
pair_store = {}                                 # (model, attack, cond) -> list of (ev_none, ev_cond) on common set
split_info = []
pred_rows = []

for seed in SEEDS:
    log(f'\n=== seed {seed} ===')
    gss = GroupShuffleSplit(n_splits=1, test_size=TEST_FRAC, random_state=seed)
    tr_i, te_i = next(gss.split(df, df.y, df.dom))
    dtr, dte = df.iloc[tr_i], df.iloc[te_i]
    overlap = len(set(dtr.dom) & set(dte.dom))
    split_info.append({'seed': seed, 'train': len(dtr), 'train_phish': int(dtr.y.sum()),
                       'test': len(dte), 'test_phish': int(dte.y.sum()),
                       'test_benign': int((dte.y == 0).sum()), 'domain_overlap': overlap})
    log('split', split_info[-1])
    feat = Featurizer().fit(dtr.URL.tolist())
    Xtr = feat.transform(dtr.URL.tolist()); ytr = dtr.y.values
    te_urls = dte.URL.tolist(); yte = dte.y.values
    # defended views of the clean test set
    clean_views = {c: [DEF[c](u) for u in te_urls] for c in DEF}
    Xclean = {c: feat.transform(v) for c, v in clean_views.items()}
    ph_idx = np.where(yte == 1)[0]
    ph_urls = [te_urls[i] for i in ph_idx]
    rng = random.Random(seed * 7 + 1)
    attacked = {a: [fn(u, rng) for u in ph_urls] for a, fn in ATTACKS.items()}
    applic = {a: np.array([x != u for x, u in zip(attacked[a], ph_urls)]) for a in ATTACKS}
    Xatk = {(a, c): feat.transform([DEF[c](u) for u in attacked[a]]) for a in ATTACKS for c in DEF}

    for mname, mk in MODELS.items():
        t0 = time.time(); clf = mk(seed).fit(Xtr, ytr)
        log(f'  {mname} trained in {time.time()-t0:.1f}s')
        pc = {}
        for c in DEF:
            prob = clf.predict_proba(Xclean[c])[:, 1]; pred = (prob >= 0.5).astype(int); pc[c] = pred
            if c == 'none': clean_store[mname].append((yte, prob, pred))
            if c == 'P': clean_store_P[mname].append((yte, prob, pred))
        for i, u in enumerate(te_urls):
            pass
        pred_rows.append(pd.DataFrame({'seed': seed, 'model': mname, 'attack': 'clean',
                                       'url_idx': dte.index.values, 'y': yte,
                                       'prob_none': clean_store[mname][-1][1],
                                       'prob_P': clean_store_P[mname][-1][1]}))
        for a in ATTACKS:
            app = applic[a]
            for c in DEF:
                det = pc[c][ph_idx] == 1                    # f(u)=1 under this defence
                pa = clf.predict(Xatk[(a, c)])
                ev = det & (pa == 0)
                mask = det & app
                asr_store.setdefault((mname, a, c), []).append(ev[mask].astype(float))
                pred_rows.append(pd.DataFrame({'seed': seed, 'model': mname, 'attack': a,
                                               'cond': c, 'url_idx': dte.index.values[ph_idx],
                                               'applicable': app, 'detected_clean': det,
                                               'pred_attacked': pa}))
            # paired difference set: detected under none AND under c, applicable
            det_n = pc['none'][ph_idx] == 1
            ev_n = det_n & (clf.predict(Xatk[(a, 'none')]) == 0)
            for c in ['naive', 'P']:
                det_c = pc[c][ph_idx] == 1
                ev_c = det_c & (clf.predict(Xatk[(a, c)]) == 0)
                m = app & det_n & det_c
                pair_store.setdefault((mname, a, c), []).append(
                    (ev_n[m].astype(float), ev_c[m].astype(float)))
        log(f'  {mname} evaluated')

    # ------------------------------------------- latency (seed 42 only)
    if seed == SEEDS[0]:
        clf_rf = MODELS['RF'](seed).fit(Xtr, ytr); clf_rf.set_params(n_jobs=1)
        sample = te_urls[:2000]; lat = {k: [] for k in ['P', 'naive', 'features', 'rf_infer', 'full_P_pipeline']}
        for u in sample:
            t0 = time.perf_counter(); cu = P['full'].canonicalize(u); t1 = time.perf_counter()
            unquote(u); t2 = time.perf_counter()
            x = feat.transform([cu]); t3 = time.perf_counter()
            clf_rf.predict(x); t4 = time.perf_counter()
            lat['P'].append(t1 - t0); lat['naive'].append(t2 - t1)
            lat['features'].append(t3 - t2); lat['rf_infer'].append(t4 - t3)
            lat['full_P_pipeline'].append((t1 - t0) + (t4 - t2))
        R['latency_ms'] = {k: {'mean': float(np.mean(v) * 1e3), 'p50': float(np.percentile(v, 50) * 1e3),
                               'p99': float(np.percentile(v, 99) * 1e3)} for k, v in lat.items()}
        R['latency_ms']['n_urls'] = len(sample)
        R['latency_ms']['note'] = 'single-URL calls, single thread, time.perf_counter, RF n_jobs=1'
        log('latency', json.dumps(R['latency_ms']))
        conv = [P['full'].canonicalize_checked(u)[1] for u in te_urls]
        idem = [P['full'].canonicalize(P['full'].canonicalize(u)) == P['full'].canonicalize(u) for u in te_urls]
        R['idempotency'] = {'n': len(te_urls), 'converged': int(sum(conv)), 'idempotent': int(sum(idem))}
        allatk = [x for a in ATTACKS for x in attacked[a]]
        R['idempotency_attacked'] = {'n': len(allatk),
            'converged': int(sum(P['full'].canonicalize_checked(u)[1] for u in allatk)),
            'idempotent': int(sum(P['full'].canonicalize(P['full'].canonicalize(u)) == P['full'].canonicalize(u) for u in allatk))}
        log('idempotency', R['idempotency'], R['idempotency_attacked'])
        R['applicability_seed42'] = {a: {'applicable': int(applic[a].sum()), 'phish_test': len(ph_urls)} for a in ATTACKS}
        log('applicability', R['applicability_seed42'])

R['splits'] = split_info

# ================================================================ aggregate
def clean_metrics(store):
    out = {}
    fns = {'precision': lambda y, p, d: precision_score(y, d, zero_division=0),
           'recall': lambda y, p, d: recall_score(y, d),
           'f1': lambda y, p, d: f1_score(y, d),
           'fpr': lambda y, p, d: float(((d == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)),
           'roc_auc': lambda y, p, d: roc_auc_score(y, p),
           'pr_auc': lambda y, p, d: average_precision_score(y, p)}
    for k, fn in fns.items():
        pts = [fn(*g) for g in store]
        lo, hi = strat_boot(store, fn)
        out[k] = {'mean': float(np.mean(pts)), 'lo': lo, 'hi': hi, 'per_seed': [float(x) for x in pts]}
    fp = sum(int(((g[2] == 1) & (g[0] == 0)).sum()) for g in store)
    nb = sum(int((g[0] == 0).sum()) for g in store)
    out['fp_total'] = fp; out['benign_total'] = nb
    return out
R['clean'] = {m: {'none': clean_metrics(clean_store[m]), 'P': clean_metrics(clean_store_P[m])} for m in MODELS}

R['asr'] = {}
for (m, a, c), arrs in asr_store.items():
    pts = [x.mean() if len(x) else np.nan for x in arrs]
    lo, hi = strat_boot([(x,) for x in arrs if len(x)], lambda v: v.mean()) if any(len(x) for x in arrs) else (np.nan, np.nan)
    R['asr'].setdefault(m, {}).setdefault(a, {})[c] = {
        'asr': float(np.nanmean(pts)), 'lo': lo, 'hi': hi, 'n_eval': int(sum(len(x) for x in arrs)),
        'per_seed': [float(p) for p in pts]}
R['delta'] = {}
for (m, a, c), prs in pair_store.items():
    groups = [(n_, c_) for n_, c_ in prs if len(n_)]
    if not groups: continue
    d = float(np.mean([c_.mean() - n_.mean() for n_, c_ in groups]))
    lo, hi = strat_boot(groups, lambda n_, c_: c_.mean() - n_.mean())
    R['delta'].setdefault(m, {}).setdefault(a, {})[c] = {'delta_vs_none': d, 'lo': lo, 'hi': hi,
                                                         'n_paired': int(sum(len(g[0]) for g in groups))}
R['runtime_s'] = time.time() - t_all
json.dump(R, open(os.path.join(OUT, 'results_v8.json'), 'w'), indent=2, default=float)
pd.concat(pred_rows, ignore_index=True).to_csv(os.path.join(PRED, 'predictions_v8.csv.gz'), index=False, compression='gzip')
df[['URL', 'Label', 'dom']].to_csv(os.path.join(PRED, 'sampled_dataset_v8.csv.gz'), index=False, compression='gzip')
log(f'\nDONE in {R["runtime_s"]:.0f}s')
