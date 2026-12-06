"""
round14_unconditional.py -- identical to round10_analysis.py (same seeds, splits, models, attacks and canonicalizers) except that
the post-attack prediction is stored for EVERY phishing test URL, so that unconditional post-attack recall and miss rates
can be reported (Round 14 / Comment 2). The stored detected/evaded columns must reproduce results_round10.json exactly.

round10_analysis.py -- Round 10 review.

 (0) Re-derivation check: RF/HGB counts for none/naive/P are recomputed from scratch with the v9
     protocol and compared with results_v9.json (Kaggle and both cross-dataset variants).
 (1) Consistent unseen-domain subset: the external attacked variants are generated ONCE for the full
     external corpus with exactly the v9 random stream; the unseen-domain results are then a subset of
     those same variants and predictions (round 9 regenerated them on the subset with a different
     random sequence, which is why the RF alpha5 counts 25 vs 28 were not nested).
 (2) Stronger baselines: browser canonicalisation (WHATWG URL Standard, Node URL) as a defence, and
     adversarial training (training phishing URLs augmented with one alpha1..alpha5 variant each,
     independent random stream) for RF and HGB.
 (3) A different model family: character-level CNN on raw URL strings (charcnn.py).
 (4) Operating points: recall at fixed false-positive rates (1, 5, 10 %) on the external corpus and
     its unseen-domain subset, plus recall/FPR at the default 0.5 threshold.
 (5) Holm correction recomputed with the corrected unseen-domain sign tests.
"""
import os, re, sys, json, time, random, subprocess, hashlib
from urllib.parse import unquote
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.model_selection import GroupShuffleSplit
from sklearn.metrics import f1_score, roc_auc_score
from common import *  # noqa
from charcnn import CharCNN

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = [int(s) for s in os.environ.get('SEEDS', '42,123,456,789,2024').split(',')]
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
EXTERNAL = os.environ.get('EXTERNAL', '/home/claude/ext/dataset_phishing.csv')
CNN_EPOCHS = int(os.environ.get('CNN_EPOCHS', '6'))
t0 = time.time()
def log(*a): print(f'[{time.time()-t0:6.0f}s]', *a, flush=True)
def cp(k, n):
    if n == 0: return (float('nan'), float('nan'))
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def mcn(b, c): return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)

# ------------------------------------------------------------------ browser canonicalisation (cached)
_BC = {}
def browser_batch(urls):
    need = [u for u in dict.fromkeys(urls) if u not in _BC]
    if need:
        inp = '\n'.join(json.dumps({'i': i, 'u': u}) for i, u in enumerate(need))
        out = [l for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_canon.js')], input=inp, capture_output=True, text=True, check=True).stdout.split('\n') if l]
        assert len(out) == len(need)
        for l in out: r = json.loads(l); _BC[need[r['i']]] = r['c']
    return [_BC[u] for u in urls]
def canon(c, urls):
    if c == 'browser': return browser_batch(urls)
    return [DEF[c](u) for u in urls]

def validity(orig, atk):
    flat = [(a, j) for a in ATTACKS for j in range(len(orig))]
    inp = '\n'.join(json.dumps({'i': i, 'a': orig[j], 'b': atk[a][j]}) for i, (a, j) in enumerate(flat))
    out = [json.loads(l) for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_check.js')], input=inp, capture_output=True, text=True, check=True).stdout.split('\n') if l]
    assert len(out) == len(flat)
    app = {}
    for a in ATTACKS:
        v = np.array([out[k]['ok_a'] and out[k]['ok_b'] for k, (aa, j) in enumerate(flat) if aa == a])
        app[a] = np.array([x != u for x, u in zip(atk[a], orig)]) & v
    return app

# ------------------------------------------------------------------ data (identical to v9)
kag = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = kag.groupby('URL')['Label'].nunique(); kag = kag[~kag.URL.isin(amb[amb > 1].index)]
kag['y'] = (kag.Label == 'bad').astype(int)
df = pd.concat([kag[kag.y == 1].sample(25000, random_state=0), kag[kag.y == 0].sample(25000, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)
ex = pd.read_csv(EXTERNAL)[['url', 'status']].rename(columns={'url': 'URL'}).drop_duplicates('URL')
ex['y'] = (ex.status == 'phishing').astype(int); ex = ex.reset_index(drop=True); ex['dom'] = ex.URL.map(domain_key)
unseen = (~ex.dom.isin(set(df.dom))).values
log('kaggle', len(df), 'external', len(ex), 'unseen', int(unseen.sum()))

PHI = os.environ.get('PHIUSIIL', '/home/claude/phi/PhiUSIIL_Phishing_URL_Dataset.csv')
phr = pd.read_csv(PHI, usecols=['URL', 'label'], encoding='utf-8-sig').drop_duplicates('URL')
phr['y'] = (phr.label == 0).astype(int)            # PhiUSIIL: label 1 = legitimate, 0 = phishing
PHI_META = {'sha256': hashlib.sha256(open(PHI, 'rb').read()).hexdigest(), 'rows_dedup': len(phr), 'phishing': int(phr.y.sum()), 'legitimate': int((phr.y == 0).sum())}
def fmt_stats(frame): return {int(c): {'https': float(g.URL.str.match(r'https://').mean()), 'www': float(g.URL.str.match(r'(https?://)?www\.').mean()),
                               'bare_homepage': float(g.URL.str.fullmatch(r'https?://[^/]+/?').mean()), 'mean_len': float(g.URL.str.len().mean())} for c, g in frame.groupby('y')}
PHI_META['format_raw'] = fmt_stats(phr)
_rule = phr.URL.str.fullmatch(r'https://www\.[^/]+')            # "legitimate" iff bare https://www. homepage
PHI_META['format_rule_f1_raw'] = float(f1_score(phr.y, (~_rule).astype(int)))
phi = pd.concat([phr[phr.y == 1].sample(10000, random_state=0), phr[phr.y == 0].sample(10000, random_state=0)]).reset_index(drop=True)
phi['raw'] = phi.URL
phi['URL'] = phi.URL.map(lambda u: re.sub(r'/$', '', re.sub(r'^https?://(www\.)?', '', u)))   # remove format cues from both classes
phi = phi.drop_duplicates('URL').reset_index(drop=True); phi['dom'] = phi.URL.map(domain_key)
_rule2 = phi.URL.str.fullmatch(r'[^/?#]+')
PHI_META.update({'sample': len(phi), 'sample_phishing': int(phi.y.sum()), 'format_rule_f1_stripped': float(f1_score(phi.y, (~_rule2).astype(int))),
                 'format_stripped': fmt_stats(phi), 'domain_overlap_with_kaggle': int(phi.dom.isin(set(df.dom)).sum()),
                 'phishing_domains_unseen_in_kaggle': int((~phi[phi.y == 1].dom.isin(set(df.dom))).sum())})
phi_unseen = (~phi.dom.isin(set(df.dom))).values
log('phiusiil', PHI_META)

FEAT_MODELS = {'RF': 'RF', 'HGB': 'HGB', 'RF-AT': 'RF', 'HGB-AT': 'HGB'}
CONDS = {'RF': ('none', 'naive', 'browser', 'P'), 'HGB': ('none', 'naive', 'browser', 'P'),
         'RF-AT': ('none', 'P'), 'HGB-AT': ('none', 'P'), 'CharCNN': ('none', 'browser', 'P')}
ALLC = ('none', 'naive', 'browser', 'P')

def augment(urls, seed):
    """Adversarial training set: one variant per attack for every training phishing URL (independent stream)."""
    r = random.Random(seed * 13 + 5); out = []
    for a, fn in ATTACKS.items():
        for u in urls:
            x = fn(u, r)
            if x != u: out.append(x)
    return out

def fit_models(dtr, seed):
    trU, ytr = dtr.URL.tolist(), dtr.y.values
    feat = Featurizer().fit(trU); Xtr = feat.transform(trU)
    aug = augment([u for u, y in zip(trU, ytr) if y == 1], seed)
    trA = trU + aug; yA = np.concatenate([ytr, np.ones(len(aug), int)])
    featA = Featurizer().fit(trA); XA = featA.transform(trA)
    M = {'RF': (MODELS['RF'](seed).fit(Xtr, ytr), feat), 'HGB': (MODELS['HGB'](seed).fit(Xtr, ytr), feat),
         'RF-AT': (MODELS['RF'](seed).fit(XA, yA), featA), 'HGB-AT': (MODELS['HGB'](seed).fit(XA, yA), featA)}
    tc = time.time(); M['CharCNN'] = (CharCNN(seed=seed, epochs=CNN_EPOCHS).fit(trU, ytr), None)
    return M, len(aug), time.time() - tc

def score(M, te_urls_by_cond, atk_by_ac):
    """Returns probs[(m,c)] on clean test URLs and attacked preds[(m,a,c)] (bool phishing) on the phishing subset."""
    cache = {}
    def X(fid, feat, key, urls):
        k = (fid, key)
        if k not in cache: cache[k] = feat.transform(urls)
        return cache[k]
    probs, preds = {}, {}
    for m, (clf, feat) in M.items():
        fid = 'AT' if m.endswith('-AT') else 'base'
        for c in CONDS[m]:
            if m == 'CharCNN':
                probs[(m, c)] = clf.predict_proba(te_urls_by_cond[c])[:, 1]
                for a in ATTACKS: preds[(m, a, c)] = clf.predict(atk_by_ac[(a, c)]) == 1
            else:
                probs[(m, c)] = clf.predict_proba(X(fid, feat, ('clean', c), te_urls_by_cond[c]))[:, 1]
                for a in ATTACKS: preds[(m, a, c)] = clf.predict(X(fid, feat, (a, c), atk_by_ac[(a, c)])) == 1
    return probs, preds

OUT = {'phiusiil_meta': PHI_META, 'meta': {'seeds': SEEDS, 'cnn_epochs': CNN_EPOCHS, 'kaggle_sha256': hashlib.sha256(open(KAGGLE, 'rb').read()).hexdigest(),
                'external_sha256': hashlib.sha256(open(EXTERNAL, 'rb').read()).hexdigest()}}
ROWS = []  # compact per-URL attack outcomes
def record(setting, seed, ph_idx, y, probs, preds, app, doms):
    for (m, c), p in probs.items():
        det = p[ph_idx] >= 0.5
        for a in ATTACKS:
            ev = det & ~preds[(m, a, c)]
            ROWS.append(pd.DataFrame({'setting': setting, 'seed': seed, 'model': m, 'cond': c, 'attack': a,
                                      'url_idx': ph_idx, 'dom': doms[ph_idx], 'applicable': app[a].astype(np.int8),
                                      'detected': det.astype(np.int8), 'evaded': ev.astype(np.int8),
                                      'post_detected': preds[(m, a, c)].astype(np.int8)}))

def counts(sub):
    """sub: frame for one (setting, model, cond, attack) -> pooled counts over seeds."""
    s = sub[(sub.applicable == 1) & (sub.detected == 1)]
    k, n = int(s.evaded.sum()), int(len(s)); lo, hi = cp(k, n)
    return {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan'), 'cp_lo': lo, 'cp_hi': hi,
            'per_seed': {int(sd): [int(g.evaded.sum()), int(len(g))] for sd, g in s.groupby('seed')}}

CLEAN = {}
def clean_metrics(setting, seed, y, probs, mask=None):
    for (m, c), p in probs.items():
        yy, pp = (y, p) if mask is None else (y[mask], p[mask]); d = (pp >= 0.5).astype(int)
        neg = pp[yy == 0]; pos = pp[yy == 1]
        rec_at = {}
        for f in (0.01, 0.05, 0.10):
            thr = np.quantile(neg, 1 - f, method='higher') if len(neg) else 1.0
            rec_at[f'{int(f*100)}'] = {'recall': float((pos > thr).mean()), 'fpr_realised': float((neg > thr).mean()), 'thr': float(thr)}
        CLEAN.setdefault(setting, {}).setdefault(m, {}).setdefault(c, []).append({
            'seed': seed, 'f1': float(f1_score(yy, d)), 'recall': float(d[yy == 1].mean()), 'fpr': float(d[yy == 0].mean()),
            'auc': float(roc_auc_score(yy, pp)), 'recall_at_fpr': rec_at, 'n_pos': int((yy == 1).sum()), 'n_neg': int((yy == 0).sum())})

import pickle
CKPT = os.path.join(HERE, 'results', 'round14_ckpt.pkl')
if os.environ.get('RESUME') and os.path.exists(CKPT):
    ROWS, CLEAN, TRAIN_INFO = pickle.load(open(CKPT, 'rb')); log('resumed from checkpoint')
else:
    # ================================================================== Kaggle
    TRAIN_INFO = []
    for seed in SEEDS:
        tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
        dtr, dte = df.iloc[tr_i], df.iloc[te_i]
        M, n_aug, t_cnn = fit_models(dtr, seed); TRAIN_INFO.append({'setting': 'kaggle', 'seed': seed, 'n_aug': n_aug, 'cnn_train_s': t_cnn})
        te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
        rng = random.Random(seed * 7 + 1)
        atk = {a: [fn(u, rng) for u in phu] for a, fn in ATTACKS.items()}
        app = validity(phu, atk)
        te_c = {c: canon(c, te) for c in ALLC}; atk_c = {(a, c): canon(c, atk[a]) for a in ATTACKS for c in ALLC}
        probs, preds = score(M, te_c, atk_c)
        record('kaggle', seed, ph, y, probs, preds, app, dte.dom.values); clean_metrics('kaggle', seed, y, probs)
        log('kaggle seed', seed, 'done; aug', n_aug, 'cnn %.0fs' % t_cnn)

    # ================================================================== within PhiUSIIL (2024 corpus, format cues removed)
    for seed in SEEDS:
        tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(phi, phi.y, phi.dom))
        dtr, dte = phi.iloc[tr_i], phi.iloc[te_i]
        M, n_aug, t_cnn = fit_models(dtr, seed); TRAIN_INFO.append({'setting': 'phi_within', 'seed': seed, 'n_aug': n_aug, 'cnn_train_s': t_cnn})
        te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
        rng = random.Random(seed * 7 + 1)
        atk = {a: [fn(u, rng) for u in phu] for a, fn in ATTACKS.items()}
        app = validity(phu, atk)
        te_c = {c: canon(c, te) for c in ALLC}; atk_c = {(a, c): canon(c, atk[a]) for a in ATTACKS for c in ALLC}
        probs, preds = score(M, te_c, atk_c)
        record('phi_within', seed, ph, y, probs, preds, app, dte.dom.values); clean_metrics('phi_within', seed, y, probs)
        log('phi_within seed', seed, 'done')

    # ================================================================== cross-dataset (train on full Kaggle sample)
    for seed in SEEDS:
        M, n_aug, t_cnn = fit_models(df, seed); TRAIN_INFO.append({'setting': 'cross', 'seed': seed, 'n_aug': n_aug, 'cnn_train_s': t_cnn})
        for var, tf in [('as_is', lambda s: s), ('scheme_stripped', lambda s: re.sub(r'^https?://', '', s))]:
            te = [tf(u) for u in ex.URL]; y = ex.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
            rng = random.Random(seed * 7 + 1)                     # exactly the v9 stream over the FULL external corpus
            atk = {a: [fn(u, rng) for u in phu] for a, fn in ATTACKS.items()}
            app = validity(phu, atk)
            te_c = {c: canon(c, te) for c in ALLC}; atk_c = {(a, c): canon(c, atk[a]) for a in ATTACKS for c in ALLC}
            probs, preds = score(M, te_c, atk_c)
            record(f'cross_{var}', seed, ph, y, probs, preds, app, ex.dom.values)
            clean_metrics(f'cross_{var}', seed, y, probs); clean_metrics(f'cross_{var}_unseen', seed, y, probs, mask=unseen)
        # Kaggle-trained models on the 2024 PhiUSIIL sample (format cues removed)
        te = phi.URL.tolist(); y = phi.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
        rng = random.Random(seed * 7 + 1)
        atk = {a: [fn(u, rng) for u in phu] for a, fn in ATTACKS.items()}
        app = validity(phu, atk)
        te_c = {c: canon(c, te) for c in ALLC}; atk_c = {(a, c): canon(c, atk[a]) for a in ATTACKS for c in ALLC}
        probs, preds = score(M, te_c, atk_c)
        record('cross_phi', seed, ph, y, probs, preds, app, phi.dom.values)
        clean_metrics('cross_phi', seed, y, probs); clean_metrics('cross_phi_unseen', seed, y, probs, mask=phi_unseen)
        log('cross seed', seed, 'done')

    pickle.dump((ROWS, CLEAN, TRAIN_INFO), open(CKPT, 'wb'))
R = pd.concat(ROWS, ignore_index=True)
for col in ('setting', 'model', 'cond', 'attack', 'dom'): R[col] = R[col].astype('category')
R.to_csv(os.path.join(HERE, 'predictions', 'predictions_round14_unconditional.csv.gz'), index=False, compression='gzip')
# consistency with Round 10: conditional counts must be identical
R10 = json.load(open(os.path.join(HERE, 'results', 'results_round10.json')))['asr']
mism = []; nchk = 0
for (st, m, c, a), g in R.groupby(['setting', 'model', 'cond', 'attack'], observed=True):
    s_ = g[(g.applicable == 1) & (g.detected == 1)]; k, n = int(s_.evaded.sum()), int(len(s_)); nchk += 1
    o = R10[st][m][a][c]
    if (k, n) != (o['evaded'], o['detected']): mism.append([st, m, a, c, k, n, o['evaded'], o['detected']])
json.dump({'checked': nchk, 'mismatches': mism, 'clean': CLEAN, 'train_info': TRAIN_INFO}, open(os.path.join(HERE, 'results', 'round14_rerun_check.json'), 'w'), indent=1, default=float)
log('consistency with round 10:', nchk, 'groups checked,', len(mism), 'mismatches')
