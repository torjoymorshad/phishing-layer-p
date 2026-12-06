"""
round14b_unconditional.py -- identical to round11_analysis.py (same seeds, splits, models, attacks) except that (i) the
post-attack prediction is stored for EVERY phishing test URL and (ii) the guards are the frozen G1-G3 of guards.py,
so that unconditional post-attack recall can be reported for P + guard. Classifier-only counts must reproduce
results_round11.json exactly.

round11_analysis.py -- attacks beyond P's rules (Kaggle, same 5 domain-grouped splits as v9/round 10).

 (1) Adaptive homoglyph attack a1A: substitutes only look-alike characters that are NOT in P's 18-entry
     confusable table (Latin-extended, Cyrillic, Greek, Armenian), so P cannot fold them back.
 (2) Combined attacks: two tactics applied in sequence (a1+a3, a1+a4, a4+a3, a2+a3, a5+a1).
 (3) Held-out-tactic adversarial training: AT on all five tactics (as in round 10) and AT with a1 or a3
     held out of training; all evaluated on every attack above.
 (4) Host-script guard: flags a URL whose host (after Punycode decoding) mixes scripts (UTS #39
     single-script check) or contains any non-ASCII letter; reported as an add-on to P, with its
     clean false-positive cost.
Models: RF, HGB (+ AT variants), CharCNN. Defences: none, browser, P (+ guard).
"""
import os, re, json, time, random, subprocess, hashlib, unicodedata
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from sklearn.model_selection import GroupShuffleSplit
from common import *  # noqa
from charcnn import CharCNN
from url_preprocessor import _CONFUSABLES

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = [int(s) for s in os.environ.get('SEEDS', '42,123,456,789,2024').split(',')]
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
CNN_EPOCHS = int(os.environ.get('CNN_EPOCHS', '6'))
t0 = time.time()
def log(*a): print(f'[{time.time()-t0:6.0f}s]', *a, flush=True)
def cp(k, n):
    if n == 0: return (float('nan'), float('nan'))
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def mcn(b, c): return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)

# ------------------------------------------------------------------ adaptive homoglyphs outside P's table
ADAPT = {'a': 'ɑ', 'g': 'ɡ', 'i': 'ı', 'l': 'ӏ', 'n': 'ո', 'o': 'օ', 'u': 'ս', 'k': 'κ'}
assert not set(ADAPT.values()) & set(_CONFUSABLES)
def a1_adaptive(u, r):
    h = host_of(u); lab = h.split('.')
    if len(lab) < 2: return u
    cand = [i for i in range(len(lab) - 1) if any(c in ADAPT for c in lab[i])]
    if not cand: return u
    i = r.choice(cand)
    new = ''.join(ADAPT[c] if c in ADAPT and r.random() < 0.6 else c for c in lab[i])
    if new == lab[i]:
        j = next(k for k, c in enumerate(lab[i]) if c in ADAPT); new = lab[i][:j] + ADAPT[lab[i][j]] + lab[i][j + 1:]
    try: lab[i] = new.encode('idna').decode('ascii')
    except Exception: return u
    return with_host(u, '.'.join(lab))

def combo(f1, f2):
    return lambda u, r: f2(f1(u, r), r)
ATK = {'a1_idn': a1_idn, 'a3_noise': a3_noise, 'a1A_adaptive': a1_adaptive,
       'c_a1+a3': combo(a1_idn, a3_noise), 'c_a1+a4': combo(a1_idn, a4_overpct), 'c_a4+a3': combo(a4_overpct, a3_noise),
       'c_a2+a3': combo(a2_ipv4, a3_noise), 'c_a5+a1': combo(a5_brand, a1_idn), 'c_a1A+a3': combo(a1_adaptive, a3_noise)}

# ------------------------------------------------------------------ host-script guard
def _script(c):
    try: return unicodedata.name(c).split()[0]
    except ValueError: return 'UNKNOWN'
def host_unicode(u):
    h = host_of(u)
    out = []
    for lab in h.lower().split('.'):
        if lab.startswith('xn--'):
            try: lab = lab[4:].encode('ascii').decode('punycode')
            except Exception: pass
        out.append(lab)
    return '.'.join(out)
def guard_mixed(u):      # UTS #39 single-script check on letters of the host of P(u) (Common/digits ignored)
    h = host_unicode(P['full'].canonicalize(u))
    for lab in h.split('.'):
        sc = {_script(c) for c in lab if c.isalpha()}
        if len(sc) > 1: return True
    return False
def guard_nonascii(u):   # stricter: any non-ASCII letter in the host of P(u)
    return any(ord(c) > 127 and c.isalpha() for c in host_unicode(P['full'].canonicalize(u)))
GUARDS = {'mixed_script': guard_mixed, 'non_ascii': guard_nonascii}
import sys as _s; _s.path.insert(0, HERE)
from guards import GUARDS

# ------------------------------------------------------------------ helpers shared with round 10
_BC = {}
def browser_batch(urls):
    need = [u for u in dict.fromkeys(urls) if u not in _BC]
    if need:
        inp = '\n'.join(json.dumps({'i': i, 'u': u}) for i, u in enumerate(need))
        out = [l for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_canon.js')], input=inp, capture_output=True, text=True, check=True).stdout.split('\n') if l]
        assert len(out) == len(need)
        for l in out: r = json.loads(l); _BC[need[r['i']]] = r['c']
    return [_BC[u] for u in urls]
def canon(c, urls): return browser_batch(urls) if c == 'browser' else [DEF[c](u) for u in urls]
def validity(orig, atk):
    flat = [(a, j) for a in atk for j in range(len(orig))]
    inp = '\n'.join(json.dumps({'i': i, 'a': orig[j], 'b': atk[a][j]}) for i, (a, j) in enumerate(flat))
    out = [json.loads(l) for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_check.js')], input=inp, capture_output=True, text=True, check=True).stdout.split('\n') if l]
    assert len(out) == len(flat)
    app = {}
    for a in atk:
        v = np.array([out[k]['ok_a'] and out[k]['ok_b'] for k, (aa, j) in enumerate(flat) if aa == a])
        app[a] = np.array([x != u for x, u in zip(atk[a], orig)]) & v
    return app
def augment(urls, seed, tactics):
    r = random.Random(seed * 13 + 5); out = []
    for a, fn in ATTACKS.items():
        for u in urls:
            x = fn(u, r)                       # same random stream as round 10, so AT-all is identical
            if x != u and a in tactics: out.append(x)
    return out

kag = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = kag.groupby('URL')['Label'].nunique(); kag = kag[~kag.URL.isin(amb[amb > 1].index)]
kag['y'] = (kag.Label == 'bad').astype(int)
df = pd.concat([kag[kag.y == 1].sample(25000, random_state=0), kag[kag.y == 0].sample(25000, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)

AT_SETS = {'AT-all': set(ATTACKS), 'AT-no-a1': set(ATTACKS) - {'a1_idn'}, 'AT-no-a3': set(ATTACKS) - {'a3_noise'}}
ROWS, CLEAN, GUARD = [], [], []
for seed in SEEDS:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
    dtr, dte = df.iloc[tr_i], df.iloc[te_i]
    trU, ytr = dtr.URL.tolist(), dtr.y.values
    feat = Featurizer().fit(trU); Xtr = feat.transform(trU)
    M = {'RF': (MODELS['RF'](seed).fit(Xtr, ytr), feat, ('none', 'browser', 'P')),
         'HGB': (MODELS['HGB'](seed).fit(Xtr, ytr), feat, ('none', 'browser', 'P'))}
    phtr = [u for u, y in zip(trU, ytr) if y == 1]
    for name, tac in AT_SETS.items():
        aug = augment(phtr, seed, tac); trA = trU + aug; yA = np.concatenate([ytr, np.ones(len(aug), int)])
        fA = Featurizer().fit(trA); XA = fA.transform(trA)
        for b in ('RF', 'HGB'): M[f'{b}-{name}'] = (MODELS[b](seed).fit(XA, yA), fA, ('none',))
    M['CharCNN'] = (CharCNN(seed=seed, epochs=CNN_EPOCHS).fit(trU, ytr), None, ('none', 'browser', 'P'))
    log('seed', seed, 'models trained')

    te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
    rng = random.Random(seed * 11 + 3)
    atk = {a: [fn(u, rng) for u in phu] for a, fn in ATK.items()}
    app = validity(phu, atk)
    te_c = {c: canon(c, te) for c in ('none', 'browser', 'P')}
    atk_c = {(a, c): canon(c, atk[a]) for a in ATK for c in ('none', 'browser', 'P')}
    cache = {}
    def proba(m, clf, f, key, urls):
        if f is None: return clf.predict_proba(urls)[:, 1]
        k = (id(f), key)
        if k not in cache: cache[k] = f.transform(urls)
        return clf.predict_proba(cache[k])[:, 1]
    g_clean = {gn: np.array([g(u) for u in te]) for gn, g in GUARDS.items()}
    g_atk = {(gn, a): np.array([g(u) for u in atk[a]]) for gn, g in GUARDS.items() for a in ATK}
    for m, (clf, f, conds) in M.items():
        for c in conds:
            pc = proba(m, clf, f, ('clean', c), te_c[c]); det = pc[ph] >= 0.5
            d = (pc >= 0.5)
            CLEAN.append({'seed': seed, 'model': m, 'cond': c, 'fpr': float(d[y == 0].mean()), 'recall': float(d[y == 1].mean())})
            for a in ATK:
                pa = proba(m, clf, f, (a, c), atk_c[(a, c)]) >= 0.5
                ROWS.append(pd.DataFrame({'seed': seed, 'model': m, 'cond': c, 'attack': a, 'url_idx': ph, 'dom': dte.dom.values[ph],
                                          'applicable': app[a].astype(np.int8), 'detected': det.astype(np.int8), 'evaded': (det & ~pa).astype(np.int8), 'post_detected': pa.astype(np.int8)}))
                if c == 'P':
                    for gn in GUARDS:   # P + guard: detected if classifier OR guard flags
                        detg = det | g_clean[gn][ph]; evg = detg & ~(pa | g_atk[(gn, a)])
                        ROWS.append(pd.DataFrame({'seed': seed, 'model': m, 'cond': f'P+{gn}', 'attack': a, 'url_idx': ph, 'dom': dte.dom.values[ph],
                                                  'applicable': app[a].astype(np.int8), 'detected': detg.astype(np.int8), 'evaded': evg.astype(np.int8), 'post_detected': (pa | g_atk[(gn, a)]).astype(np.int8)}))
            if c == 'P':
                for gn in GUARDS:
                    dg = d | g_clean[gn]
                    CLEAN.append({'seed': seed, 'model': m, 'cond': f'P+{gn}', 'fpr': float(dg[y == 0].mean()), 'recall': float(dg[y == 1].mean())})
    for gn in GUARDS:
        GUARD.append({'seed': seed, 'guard': gn, 'benign_flagged': int(g_clean[gn][y == 0].sum()), 'benign': int((y == 0).sum()),
                      **{f'flag_rate_{a}': float(g_atk[(gn, a)][app[a]].mean()) if app[a].any() else None for a in ATK}})
    log('seed', seed, 'done')

R = pd.concat(ROWS, ignore_index=True)
for col in ('model', 'cond', 'attack', 'dom'): R[col] = R[col].astype('category')
R.to_csv(os.path.join(HERE, 'predictions', 'predictions_round14b_unconditional.csv.gz'), index=False, compression='gzip')
R11 = json.load(open(os.path.join(HERE, 'results', 'results_round11.json')))['asr']
mism = []; nchk = 0
for (m, c, a), g in R.groupby(['model', 'cond', 'attack'], observed=True):
    if c.startswith('P+'): continue
    s_ = g[(g.applicable == 1) & (g.detected == 1)]; k, n = int(s_.evaded.sum()), int(len(s_)); nchk += 1
    o = R11[m][a][c]
    if (k, n) != (o['evaded'], o['detected']): mism.append([m, a, c, k, n, o['evaded'], o['detected']])
json.dump({'checked': nchk, 'mismatches': mism, 'clean': CLEAN}, open(os.path.join(HERE, 'results', 'round14b_rerun_check.json'), 'w'), indent=1, default=float)
log('consistency with round 11:', nchk, 'groups checked,', len(mism), 'mismatches')
