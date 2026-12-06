"""
round8_analysis.py -- analyses requested in Round 8 review (no change to the v9 experiments).

 (1) Cross-dataset overlap after normalization (URL- and registrable-domain-level).
 (2) Dependence-robust inference: per-seed ASR and exact McNemar tests, domain-clustered
     bootstrap CIs, domain-level sign tests, and effective-n (distinct-domain) Clopper-Pearson
     bounds for zero-event cells.  Uses predictions_v9.csv.gz.
 (3) Paired clean-performance differences (P - none) with domain-clustered bootstrap CIs and the
     number of predictions P changes: Kaggle and within-external from predictions_v9; cross-dataset
     recomputed here (same models/seeds as v9, clean predictions only) incl. unseen-domain subset.
 (4) Latency for RF and HGB pipelines and idempotency, measured in this run.
"""
import os, re, sys, json, time, hashlib, random
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.metrics import f1_score, roc_auc_score
from urllib.parse import unquote
from common import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = [42, 123, 456, 789, 2024]; B = 1000; TEST_FRAC = 0.30
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
EXTERNAL = os.environ.get('EXTERNAL', '/home/claude/ext/dataset_phishing.csv')
OUT = {}
t0 = time.time()
def log(*a): print(*a, flush=True)
def cp_hi(k, n): return 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
def mcn(b, c): return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)

# ------------------------------------------------------------------ data (identical construction to v9)
kag_full = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = kag_full.groupby('URL')['Label'].nunique(); kag_full = kag_full[~kag_full.URL.isin(amb[amb > 1].index)]
kag_full['y'] = (kag_full.Label == 'bad').astype(int)
df = pd.concat([kag_full[kag_full.y == 1].sample(25000, random_state=0), kag_full[kag_full.y == 0].sample(25000, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)
ex = pd.read_csv(EXTERNAL)[['url', 'status']].rename(columns={'url': 'URL'}).drop_duplicates('URL')
ex['y'] = (ex.status == 'phishing').astype(int); ex = ex.reset_index(drop=True); ex['dom'] = ex.URL.map(domain_key)
strip = lambda s: re.sub(r'^https?://', '', s)
exs = ex.copy(); exs['URL'] = exs.URL.map(strip)

# ------------------------------------------------------------------ (1) overlap
Pf = URLPreprocessor()
def norm(u):
    u = strip(u.strip()).lower()
    u = re.sub(r'^www\.', '', u)
    return u.rstrip('/')
def overlap(a_urls, b_urls, b_lab, a_lab):
    out = {}
    for name, f in [('raw_exact', lambda s: s), ('scheme_case_www_slash_normalized', norm),
                    ('P_canonical_then_normalized', lambda s: norm(Pf.canonicalize(s)))]:
        A = {}
        for u, l in zip(a_urls, a_lab): A.setdefault(f(u), set()).add(l)
        hits = [(f(u), l) for u, l in zip(b_urls, b_lab) if f(u) in A]
        out[name] = {'external_urls_matched': len(hits),
                     'label_agree': int(sum(l in A[k] for k, l in hits)),
                     'label_conflict': int(sum(l not in A[k] for k, l in hits))}
    return out
OV = {}
for nm, a in [('kaggle_sample_50k', df), ('kaggle_full_deduplicated', kag_full)]:
    o = overlap(a.URL.tolist(), ex.URL.tolist(), ex.y.tolist(), a.y.tolist())
    adom = set(a.URL.map(domain_key)) if nm != 'kaggle_sample_50k' else set(df.dom)
    exdom = set(ex.dom)
    shared = exdom & adom
    o['registrable_domain'] = {'external_domains': len(exdom), 'shared_domains': len(shared),
        'external_urls_on_shared_domains': int(ex.dom.isin(shared).sum()),
        'external_phish_on_shared': int((ex.dom.isin(shared) & (ex.y == 1)).sum()),
        'external_benign_on_shared': int((ex.dom.isin(shared) & (ex.y == 0)).sum())}
    OV[nm] = o
OUT['overlap'] = OV
log('overlap', json.dumps(OV, indent=0)); log(f'({time.time()-t0:.0f}s)')

# ------------------------------------------------------------------ (2) dependence-robust inference
pr = pd.read_csv(os.path.join(HERE, 'predictions', 'predictions_v9.csv.gz'), low_memory=False)
DOM = {'kaggle': df.dom.values, 'within_external': exs.dom.values}
ROB = {}
rng = np.random.RandomState(0)
for st in ['kaggle', 'within_external']:
    sub = pr[(pr.set == st) & (pr.attack != 'clean')]
    for (m, a), g in sub.groupby(['model', 'attack']):
        rec = {'per_seed': []}
        seed_arrays = []
        for sd, gs in g.groupby('seed'):
            C = {c: gs[gs.cond == c].sort_values('url_idx').reset_index(drop=True) for c in ['none', 'naive', 'P']}
            app = C['none'].applicable.values.astype(bool)
            dom = DOM[st][C['none'].url_idx.values]
            ev = {c: (C[c].detected_clean.values.astype(bool) & (C[c].pred_attacked.values == 0)) for c in C}
            det = {c: C[c].detected_clean.values.astype(bool) for c in C}
            row = {'seed': int(sd)}
            for c in ['none', 'P']:
                mk = app & det[c]
                row[f'k_{c}'] = int(ev[c][mk].sum()); row[f'n_{c}'] = int(mk.sum())
                row[f'domains_{c}'] = int(len(set(dom[mk])))
            pm = app & det['none'] & det['P']
            b = int((ev['none'] & ~ev['P'] & pm).sum()); cc = int((~ev['none'] & ev['P'] & pm).sum())
            row['mcnemar_p'] = mcn(b, cc)
            # domain-level sign test: domains where none-evasions > P-evasions vs reverse
            dd = pd.DataFrame({'d': dom[pm], 'x': ev['none'][pm].astype(int) - ev['P'][pm].astype(int)}).groupby('d').x.sum()
            row['domain_sign_pos'] = int((dd > 0).sum()); row['domain_sign_neg'] = int((dd < 0).sum())
            row['domain_sign_p'] = mcn(row['domain_sign_pos'], row['domain_sign_neg'])
            rec['per_seed'].append(row)
            mk = app & det['none']
            seed_arrays.append((dom[mk], ev['none'][mk].astype(float)))
        # domain-clustered bootstrap of seed-averaged undefended ASR
        boots = []
        prep = []
        for d_, e_ in seed_arrays:
            u, inv = np.unique(d_, return_inverse=True)
            ks = np.bincount(inv, weights=e_); ns = np.bincount(inv)
            prep.append((ks, ns))
        for _ in range(B):
            vals = []
            for ks, ns in prep:
                idx = rng.randint(0, len(ns), len(ns)); vals.append(ks[idx].sum() / max(ns[idx].sum(), 1))
            boots.append(np.mean(vals))
        ps = rec['per_seed']
        rec['asr_none_seed_mean'] = float(np.mean([r['k_none'] / r['n_none'] for r in ps if r['n_none']])) if any(r['n_none'] for r in ps) else 0.0
        rec['asr_none_seed_min'] = float(min(r['k_none'] / r['n_none'] for r in ps if r['n_none'])) if any(r['n_none'] for r in ps) else 0.0
        rec['asr_none_seed_max'] = float(max(r['k_none'] / r['n_none'] for r in ps if r['n_none'])) if any(r['n_none'] for r in ps) else 0.0
        rec['asr_none_cluster_lo'] = float(np.percentile(boots, 2.5)); rec['asr_none_cluster_hi'] = float(np.percentile(boots, 97.5))
        kP = sum(r['k_P'] for r in ps)
        rec['asr_P_total_evaded'] = kP
        # conservative: one independent trial per distinct domain in the smallest seed
        neff = min(r['domains_P'] for r in ps)
        rec['asr_P_effective_n_min_seed_domains'] = neff
        rec['asr_P_upper_single_seed_domain_cp'] = cp_hi(0, neff) if kP == 0 else None
        rec['mcnemar_p_max_over_seeds'] = max(r['mcnemar_p'] for r in ps)
        rec['domain_sign_p_max_over_seeds'] = max(r['domain_sign_p'] for r in ps)
        rec['seeds_significant_domain_level'] = int(sum(r['domain_sign_p'] < 0.05 for r in ps))
        ROB.setdefault(st, {}).setdefault(m, {})[a] = rec
OUT['dependence_robust'] = ROB
log('robust done', f'({time.time()-t0:.0f}s)')

# ------------------------------------------------------------------ (3) paired clean differences
def clean_paired(groups):
    """groups: list per seed of (y, p_none, p_P, dom). Returns deltas with domain-clustered bootstrap."""
    def mets(y, pn, pp):
        dn, dp = (pn >= 0.5).astype(int), (pp >= 0.5).astype(int)
        fpr = lambda d: ((d == 1) & (y == 0)).sum() / max((y == 0).sum(), 1)
        rec = lambda d: ((d == 1) & (y == 1)).sum() / max((y == 1).sum(), 1)
        return {'f1': f1_score(y, dp) - f1_score(y, dn), 'fpr': fpr(dp) - fpr(dn), 'recall': rec(dp) - rec(dn),
                'roc_auc': (roc_auc_score(y, pp) - roc_auc_score(y, pn)) if len(set(y)) > 1 else 0.0}
    pt = [mets(y, pn, pp) for y, pn, pp, d in groups]
    out = {k: {'delta_mean': float(np.mean([x[k] for x in pt]))} for k in pt[0]}
    changed = sum(int(((pn >= 0.5) != (pp >= 0.5)).sum()) for y, pn, pp, d in groups)
    total = sum(len(y) for y, *_ in groups)
    flips_to_phish = sum(int(((pn < 0.5) & (pp >= 0.5)).sum()) for y, pn, pp, d in groups)
    prep = []
    for y, pn, pp, d in groups:
        u, inv = np.unique(d, return_inverse=True); idx_by = [np.where(inv == i)[0] for i in range(len(u))]
        prep.append((y, pn, pp, idx_by))
    bs = {k: [] for k in pt[0]}
    r = np.random.RandomState(1)
    for _ in range(300):
        vals = []
        for y, pn, pp, idx_by in prep:
            pick = r.randint(0, len(idx_by), len(idx_by)); ix = np.concatenate([idx_by[i] for i in pick])
            vals.append(mets(y[ix], pn[ix], pp[ix]))
        for k in bs: bs[k].append(np.mean([v[k] for v in vals]))
    for k in out: out[k]['cluster_lo'] = float(np.percentile(bs[k], 2.5)); out[k]['cluster_hi'] = float(np.percentile(bs[k], 97.5))
    out['predictions_changed'] = changed; out['predictions_total'] = total; out['changed_benign_to_phish'] = flips_to_phish
    out['changed_phish_to_benign'] = changed - flips_to_phish
    return out
CP = {}
for st in ['kaggle', 'within_external']:
    sub = pr[(pr.set == st) & (pr.attack == 'clean')]
    for m, g in sub.groupby('model'):
        groups = [(gs.y.values.astype(int), gs.prob_none.values, gs.prob_P.values, DOM[st][gs.url_idx.values]) for _, gs in g.groupby('seed')]
        CP.setdefault(st, {})[m] = clean_paired(groups)
log('clean paired (kaggle, within) done', f'({time.time()-t0:.0f}s)')

# cross-dataset: retrain exactly as in v9 (training set = full Kaggle sample, seed-specific models)
seen = set(df.dom)
feat = Featurizer().fit(df.URL.tolist()); Xtr = feat.transform(df.URL.tolist()); ytr = df.y.values
XV = {}
Pc = URLPreprocessor().canonicalize
for var, frame in [('cross_scheme_stripped', exs), ('cross_as_is', ex)]:
    u = frame.URL.tolist(); XV[var] = {'none': feat.transform(u), 'P': feat.transform([Pc(x) for x in u])}
unseen_mask = ~ex.dom.isin(seen).values
CROSS_UNSEEN = {}
grp = {}
for sd in SEEDS:
    for m, mk in MODELS.items():
        clf = mk(sd).fit(Xtr, ytr)
        for var in XV:
            pn = clf.predict_proba(XV[var]['none'])[:, 1]; pp = clf.predict_proba(XV[var]['P'])[:, 1]
            grp.setdefault((var, m), []).append((ex.y.values, pn, pp, ex.dom.values))
    log(f'  cross seed {sd} done ({time.time()-t0:.0f}s)')
for (var, m), groups in grp.items():
    CP.setdefault(var, {})[m] = clean_paired(groups)
    y = ex.y.values
    f_all = [f1_score(y, (pn >= 0.5).astype(int)) for _, pn, _, _ in groups]
    f_uns = [f1_score(y[unseen_mask], (pn[unseen_mask] >= 0.5).astype(int)) for _, pn, _, _ in groups]
    fpr_uns = [(((pn[unseen_mask] >= 0.5) & (y[unseen_mask] == 0)).sum() / max((y[unseen_mask] == 0).sum(), 1)) for _, pn, _, _ in groups]
    CROSS_UNSEEN.setdefault(var, {})[m] = {'f1_all': float(np.mean(f_all)), 'f1_unseen_domains': float(np.mean(f_uns)),
        'fpr_unseen_domains': float(np.mean(fpr_uns)), 'n_unseen': int(unseen_mask.sum()), 'n_all': int(len(y))}
OUT['clean_paired'] = CP; OUT['cross_unseen_domains'] = CROSS_UNSEEN
log('cross done', json.dumps(CROSS_UNSEEN))

# ------------------------------------------------------------------ (4) latency RF + HGB, idempotency
from sklearn.model_selection import GroupShuffleSplit
tr_i, te_i = next(GroupShuffleSplit(1, test_size=TEST_FRAC, random_state=42).split(df, df.y, df.dom))
dtr, dte = df.iloc[tr_i], df.iloc[te_i]
f42 = Featurizer().fit(dtr.URL.tolist()); X42 = f42.transform(dtr.URL.tolist())
rf = MODELS['RF'](42).fit(X42, dtr.y.values); rf.set_params(n_jobs=1)
hgb = MODELS['HGB'](42).fit(X42, dtr.y.values)
sample = dte.URL.tolist()[:2000]
lat = {k: [] for k in ['P', 'naive', 'features', 'rf_infer', 'hgb_infer', 'full_rf', 'full_hgb']}
for u in sample:
    t1 = time.perf_counter(); cu = Pc(u); t2 = time.perf_counter(); unquote(u); t3 = time.perf_counter()
    x = f42.transform([cu]); t4 = time.perf_counter(); rf.predict(x); t5 = time.perf_counter(); hgb.predict(x); t6 = time.perf_counter()
    lat['P'].append(t2 - t1); lat['naive'].append(t3 - t2); lat['features'].append(t4 - t3)
    lat['rf_infer'].append(t5 - t4); lat['hgb_infer'].append(t6 - t5)
    lat['full_rf'].append((t2 - t1) + (t4 - t3) + (t5 - t4)); lat['full_hgb'].append((t2 - t1) + (t4 - t3) + (t6 - t5))
OUT['latency_ms'] = {k: {'mean': float(np.mean(v) * 1e3), 'p50': float(np.median(v) * 1e3), 'p99': float(np.percentile(v, 99) * 1e3)} for k, v in lat.items()}
OUT['latency_ms']['n_urls'] = len(sample)
OUT['latency_ms']['note'] = 'Measured in round8_analysis.py; single-URL calls, single thread, time.perf_counter; RF n_jobs=1.'
te = dte.URL.tolist(); r_ = random.Random(42 * 7 + 1)
ph = dte[dte.y == 1].URL.tolist()
te_all = te + [fn(u, r_) for fn in ATTACKS.values() for u in ph]
PP = URLPreprocessor()
OUT['idempotency'] = {'n': len(te_all), 'n_clean': len(te), 'n_attacked': len(te_all) - len(te),
                      'idempotent': int(sum(Pc(Pc(u)) == Pc(u) for u in te_all)),
                      'converged': int(sum(PP.canonicalize_checked(u)[1] for u in te_all))}
OUT['runtime_s'] = time.time() - t0
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round8.json'), 'w'), indent=1, default=float)
log('latency', json.dumps(OUT['latency_ms'])); log('DONE', f'{OUT["runtime_s"]:.0f}s')
