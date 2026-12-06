"""
round9_analysis.py -- Round 9 review: adversarial evaluation on unseen external domains and
multiplicity-corrected, dependence-aware inference. Experiments of v9/round 8 are not changed.

 (1) Cross-dataset ASR (Kaggle-trained RF/HGB, same 5 seeds as v9) on external phishing URLs whose
     registrable domain never occurs in the Kaggle sample. Both URL formats (as is / scheme stripped).
     Same attacks, WHATWG validity filter, defences none / naive / P. Pooled counts + Clopper-Pearson,
     per-seed exact McNemar and per-seed domain-level sign tests.
 (2) Holm correction of the per-seed domain-level sign tests over the family of
     {settings} x {RF, HGB} x {alpha1..alpha4} primary hypotheses (P vs none), applied within each seed.
"""
import os, re, json, time, random, subprocess
import numpy as np, pandas as pd
from scipy.stats import beta, binomtest
from common import *  # noqa

HERE = os.path.dirname(os.path.abspath(__file__))
SEEDS = [42, 123, 456, 789, 2024]
KAGGLE = os.environ.get('KAGGLE', '/mnt/user-data/uploads/phishing_site_urls.csv')
EXTERNAL = os.environ.get('EXTERNAL', '/home/claude/ext/dataset_phishing.csv')
t0 = time.time()
def cp(k, n):
    if n == 0: return (float('nan'), float('nan'))
    return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))
def mcn(b, c): return 1.0 if b + c == 0 else float(binomtest(min(b, c), b + c, 0.5).pvalue)

kag = pd.read_csv(KAGGLE).drop_duplicates('URL')
amb = kag.groupby('URL')['Label'].nunique(); kag = kag[~kag.URL.isin(amb[amb > 1].index)]
kag['y'] = (kag.Label == 'bad').astype(int)
df = pd.concat([kag[kag.y == 1].sample(25000, random_state=0), kag[kag.y == 0].sample(25000, random_state=0)]).reset_index(drop=True)
df['dom'] = df.URL.map(domain_key)
ex = pd.read_csv(EXTERNAL)[['url', 'status']].rename(columns={'url': 'URL'}).drop_duplicates('URL')
ex['y'] = (ex.status == 'phishing').astype(int); ex = ex.reset_index(drop=True); ex['dom'] = ex.URL.map(domain_key)
unseen = ~ex.dom.isin(set(df.dom))
ph = ex[(ex.y == 1) & unseen].reset_index(drop=True)
print(f'unseen external URLs {int(unseen.sum())}, unseen phishing {len(ph)}, unseen phishing domains {ph.dom.nunique()}', flush=True)

feat = Featurizer().fit(df.URL.tolist()); Xtr = feat.transform(df.URL.tolist()); ytr = df.y.values
strip = lambda s: re.sub(r'^https?://', '', s)
OUT = {'n_unseen_external': int(unseen.sum()), 'n_unseen_phishing': len(ph), 'n_unseen_phishing_domains': int(ph.dom.nunique())}
CONDS = ('none', 'naive', 'P')
res = {}
for var, tf in [('as_is', lambda s: s), ('scheme_stripped', strip)]:
    urls = [tf(u) for u in ph.URL]; dom = ph.dom.values
    Xc = {c: feat.transform([DEF[c](u) for u in urls]) for c in CONDS}
    for sd in SEEDS:
        rng = random.Random(sd * 7 + 1)
        atk = {a: [fn(u, rng) for u in urls] for a, fn in ATTACKS.items()}
        flat = [(a, j) for a in ATTACKS for j in range(len(urls))]
        inp = '\n'.join(json.dumps({'i': i, 'a': urls[j], 'b': atk[a][j]}) for i, (a, j) in enumerate(flat))
        out = [json.loads(l) for l in subprocess.run(['node', os.path.join(HERE, 'whatwg_check.js')], input=inp, capture_output=True, text=True, check=True).stdout.splitlines()]
        app = {}
        for a in ATTACKS:
            valid = np.array([out[k]['ok_a'] and out[k]['ok_b'] for k, (aa, j) in enumerate(flat) if aa == a])
            app[a] = np.array([x != u for x, u in zip(atk[a], urls)]) & valid
        Xa = {(a, c): feat.transform([DEF[c](u) for u in atk[a]]) for a in ATTACKS for c in CONDS}
        for m, mk in MODELS.items():
            clf = mk(sd).fit(Xtr, ytr)
            det = {c: clf.predict(Xc[c]) == 1 for c in CONDS}
            for a in ATTACKS:
                ev = {c: det[c] & (clf.predict(Xa[(a, c)]) == 0) for c in CONDS}
                r = res.setdefault(var, {}).setdefault(m, {}).setdefault(a, {'per_seed': []})
                row = {'seed': sd, 'modified_valid': int(app[a].sum())}
                for c in CONDS:
                    mk_ = app[a] & det[c]; row[f'evaded_{c}'] = int(ev[c][mk_].sum()); row[f'detected_{c}'] = int(mk_.sum())
                pm = app[a] & det['none'] & det['P']
                b = int((ev['none'] & ~ev['P'] & pm).sum()); cc = int((~ev['none'] & ev['P'] & pm).sum())
                row['b'], row['c'], row['mcnemar_p'] = b, cc, mcn(b, cc)
                dd = pd.DataFrame({'d': dom[pm], 'x': ev['none'][pm].astype(int) - ev['P'][pm].astype(int)}).groupby('d').x.sum()
                row['dom_pos'], row['dom_neg'] = int((dd > 0).sum()), int((dd < 0).sum())
                row['domain_sign_p'] = mcn(row['dom_pos'], row['dom_neg'])
                row['domains_P'] = int(len(set(dom[app[a] & det['P']])))
                r['per_seed'].append(row)
        print(f'  {var} seed {sd} done ({time.time()-t0:.0f}s)', flush=True)
for var in res:
    for m in res[var]:
        for a, r in res[var][m].items():
            ps = r['per_seed']
            for c in CONDS:
                k = sum(x[f'evaded_{c}'] for x in ps); n = sum(x[f'detected_{c}'] for x in ps); lo, hi = cp(k, n)
                r[c] = {'evaded': k, 'detected': n, 'asr': k / n if n else float('nan'), 'cp_lo': lo, 'cp_hi': hi}
            b = sum(x['b'] for x in ps); cc = sum(x['c'] for x in ps)
            r['pooled_mcnemar_p'] = mcn(b, cc); r['b'], r['c'] = b, cc
            r['seeds_sig_domain_unadjusted'] = int(sum(x['domain_sign_p'] < 0.05 for x in ps))
            neff = min(x['domains_P'] for x in ps)
            r['P_domain_upper_bound'] = float(beta.ppf(0.975, 1, neff)) if r['P']['evaded'] == 0 and neff > 0 else None
OUT['unseen_cross'] = res

# ------------------------------------------------------------------ (2) Holm within each seed
R8 = json.load(open(os.path.join(HERE, 'results', 'results_round8.json')))['dependence_robust']
fam = []  # (setting, model, tactic, seed_index, p)
for st, lab in [('kaggle', 'kaggle'), ('within_external', 'within_external')]:
    for m in ('RF', 'HGB'):
        for a in ('a1_idn', 'a2_ipv4', 'a3_noise', 'a4_overpct'):
            for i, x in enumerate(R8[st][m][a]['per_seed']): fam.append((lab, m, a, i, x['domain_sign_p']))
for m in ('RF', 'HGB'):
    for a in ('a1_idn', 'a2_ipv4', 'a3_noise', 'a4_overpct'):
        for i, x in enumerate(res['as_is'][m][a]['per_seed']): fam.append(('unseen_cross_as_is', m, a, i, x['domain_sign_p']))
def holm(ps):
    order = np.argsort(ps); m = len(ps); adj = np.empty(m); run = 0.0
    for rank, idx in enumerate(order):
        run = max(run, min(1.0, (m - rank) * ps[idx])); adj[idx] = run
    return adj
H = {}
for i in range(len(SEEDS)):
    sub = [f for f in fam if f[3] == i]
    adj = holm(np.array([f[4] for f in sub]))
    for f, q in zip(sub, adj):
        h = H.setdefault(f[0], {}).setdefault(f[1], {}).setdefault(f[2], {'adj_p_per_seed': []})
        h['adj_p_per_seed'].append(float(q))
for st in H:
    for m in H[st]:
        for a, h in H[st][m].items():
            h['seeds_sig_after_holm'] = int(sum(q < 0.05 for q in h['adj_p_per_seed'])); h['max_adj_p'] = max(h['adj_p_per_seed'])
OUT['holm'] = {'family_size_per_seed': len([f for f in fam if f[3] == 0]),
               'family': '3 settings (Kaggle, within-external, unseen-domain cross as is) x 2 models x 4 tactics (alpha1-alpha4); P vs none; per-seed domain-level exact sign tests; Holm within each seed',
               'results': H}
OUT['runtime_s'] = time.time() - t0
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round9.json'), 'w'), indent=1, default=float)
for var in res:
    for m in res[var]:
        for a, r in res[var][m].items():
            print(var, m, a, {c: f"{r[c]['evaded']}/{r[c]['detected']}" for c in CONDS}, 'p=%.2g' % r['pooled_mcnemar_p'], 'seedsig', r['seeds_sig_domain_unadjusted'],
                  'holm', H.get('unseen_cross_as_is', {}).get(m, {}).get(a, {}).get('seeds_sig_after_holm') if var == 'as_is' else '')
for st in H:
    for m in H[st]:
        print('HOLM', st, m, {a: H[st][m][a]['seeds_sig_after_holm'] for a in H[st][m]})
print('DONE', f'{OUT["runtime_s"]:.0f}s')
