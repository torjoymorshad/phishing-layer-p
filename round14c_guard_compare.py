"""round14c_guard_compare.py -- controlled comparison of host-script rules on common host representations (Round 14,
Comment 4). guards.py is NOT modified; its frozen hash is checked.

Factor 1, rule (applied per host label):
  G1     mixed script (script approximated by the first word of the Unicode character name, letters only)
  G2     G1, or any non-ASCII Latin letter
  G3     the frozen G3 rule: Highly-Restrictive-style script sets (name-based) + custom Latin rule
  HR     UTS #39 Section 5.1-5.3: resolved script set from the Script_Extensions property (ICU in Node.js, Unicode 17),
         restriction level must be at most Highly Restrictive, and no mixed decimal-digit systems.
         Identifier profiles (Section 3) are not applied: IdentifierStatus.txt is not available in this environment.
  HR+L   HR plus the custom Latin rule of G3 (isolates the contribution of that rule)
Factor 2, host representation (same for every rule):
  folded    host of P(u) with confusable folding (as G1/G2 in the paper)
  unfolded  host of P(u) without confusable folding (as G3 in the paper)
Evaluated on presumed-benign IDNs (Tranco development set, Majestic Million and Cisco Umbrella external sets, Kaggle
legitimate URLs) and on attacked phishing URLs (alpha1 and alpha1A families, all 5 seeds, applicable variants).
Equivalence check: (G1, folded), (G2, folded) and (G3, unfolded) must reproduce guards.py exactly.
Uncertainty: exact Clopper-Pearson for names (descriptive), and a registrable-domain cluster bootstrap (10,000
resamples) plus the registrable-domain-level rate (a domain counts as flagged if any of its names is flagged)."""
import os, sys, json, hashlib, subprocess, random, unicodedata
import numpy as np, pandas as pd
from scipy.stats import beta
from sklearn.model_selection import GroupShuffleSplit
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
FREEZE = json.load(open(os.path.join(HERE, 'results', 'g3_freeze_record.json')))
assert hashlib.sha256(open(os.path.join(HERE, 'guards.py'), 'rb').read()).hexdigest() == FREEZE['sha256']['guards.py']
import guards
from guards import GUARDS, _labels, _scripts, script_of, _ok_latin, _ALLOWED
from common import domain_key
src = open(os.path.join(HERE, 'round11_analysis.py')).read()
g = {'__file__': os.path.join(HERE, 'round11_analysis.py')}; exec(src[:src.index('AT_SETS =')], g)
df, SEEDS, ATK = g['df'], g['SEEDS'], g['ATK']
def cp(k, n): return (0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1)), 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k)))

# ---------------------------------------------------------------- rules on a list of labels
def r_g1(L): return any(len(_scripts(l)) > 1 for l in L)
def latin_ext(l): return any(c.isalpha() and script_of(c) == 'LATIN' and ord(c) > 127 for c in l)
def r_g2(L): return any(len(_scripts(l)) > 1 or latin_ext(l) for l in L)
def latin_bad(l): return any(c.isalpha() and script_of(c) == 'LATIN' and not _ok_latin(c) for c in l)
def r_g3(L):
    for l in L:
        sc = _scripts(l)
        if latin_bad(l): return True
        if len(sc) <= 1: continue
        rest = sc - {'LATIN'}
        if len(rest) <= 1 and len(sc) == 2 and rest <= {'HAN', 'KANA', 'BOPOMOFO', 'HANGUL'}: continue
        if any(rest <= a for a in _ALLOWED): continue
        return True
    return False
LEVEL = {}
def mixed_numbers(l): return len({ord(c) - unicodedata.decimal(c) for c in l if unicodedata.category(c) == 'Nd'}) > 1
def r_hr(L): return any(LEVEL[l] == 'moderately_restrictive_or_less' or mixed_numbers(l) for l in L)
def r_hrl(L): return r_hr(L) or any(latin_bad(l) for l in L)
RULES = {'G1': r_g1, 'G2': r_g2, 'G3': r_g3, 'HR': r_hr, 'HR+L': r_hrl}
REPS = {'folded': True, 'unfolded': False}

# ---------------------------------------------------------------- data
SETS = {}
tr = pd.read_csv(os.environ.get('TRANCO', '/home/claude/tranco/top-1m.csv'), header=None, names=['rank', 'domain'])
SETS['tranco_dev_idn'] = tr[tr.domain.str.contains('xn--', na=False)].domain.tolist()
SETS['majestic_external'] = pd.read_csv(os.path.join(HERE, 'predictions', 'round13b_majestic_idn_names.csv'), keep_default_na=False).n.tolist()
SETS['umbrella_external'] = pd.read_csv(os.path.join(HERE, 'predictions', 'round13_external_idn_names.csv'), keep_default_na=False).n.tolist()
SETS['kaggle_legitimate'] = df[df.y == 0].URL.tolist()
ATT = {}
for seed in SEEDS:
    tr_i, te_i = next(GroupShuffleSplit(1, test_size=0.3, random_state=seed).split(df, df.y, df.dom))
    dte = df.iloc[te_i]; te = dte.URL.tolist(); y = dte.y.values; ph = np.where(y == 1)[0]; phu = [te[i] for i in ph]
    rng = random.Random(seed * 11 + 3); atk = {a: [fn(u, rng) for u in phu] for a, fn in ATK.items()}
    app = g['validity'](phu, atk)
    for a in ATK:
        if 'a1' not in a: continue
        for j in np.where(app[a])[0]: ATT.setdefault(a, []).append((atk[a][j], dte.dom.values[ph[j]], seed))
for a, v in ATT.items(): SETS[f'attack_{a}'] = [x[0] for x in v]

# ---------------------------------------------------------------- labels and HR levels
LAB = {(s, r): [_labels(u, fold=f) for u in SETS[s]] for s in SETS for r, f in REPS.items()}
uniq = sorted({l for v in LAB.values() for L in v for l in L})
out = subprocess.run(['node', os.path.join(HERE, 'uts39_hr.js'), os.path.join(HERE, 'results', 'unicode_script_names.json')],
                     input=json.dumps(uniq), capture_output=True, text=True, check=True).stdout
for l, r in zip(uniq, json.loads(out)): LEVEL[l] = r['level']

# ---------------------------------------------------------------- equivalence with frozen guards.py
EQ = {}
for s in SETS:
    for (rule, rep, gn) in (('G1', 'folded', 'G1_mixed_script'), ('G2', 'folded', 'G2_script_guard'), ('G3', 'unfolded', 'G3_uts39_aligned')):
        a = [RULES[rule](L) for L in LAB[(s, rep)]]; b = [bool(GUARDS[gn](u)) for u in SETS[s]]
        EQ[f'{s}/{rule}/{rep}'] = int(sum(x != z for x, z in zip(a, b)))
assert all(v == 0 for v in EQ.values()), EQ

# ---------------------------------------------------------------- flags, intervals
def cluster_keys(s):
    if s.startswith('attack_'): return [f'{sd}:{d}' for _, d, sd in ATT[s[7:]]]
    if s == 'kaggle_legitimate': return df[df.y == 0].dom.astype(str).tolist()
    return [domain_key(u) for u in SETS[s]]
def cluster_boot(flags, keys, B=10000, seed=0):
    d = pd.DataFrame({'f': flags, 'k': keys}).groupby('k').f.agg(['sum', 'count'])
    s, c = d['sum'].values, d['count'].values; rng = np.random.default_rng(seed); n = len(d)
    idx = rng.integers(0, n, size=(B, n)); r = s[idx].sum(1) / c[idx].sum(1)
    return [float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))], int(n), int((s > 0).sum())
RES = {}; FLAGS = {}
for s in SETS:
    keys = cluster_keys(s)
    for rep in REPS:
        for rule, fn in RULES.items():
            f = np.array([fn(L) for L in LAB[(s, rep)]], dtype=bool); FLAGS[(s, rule, rep)] = f
            k, n = int(f.sum()), len(f); boot, ncl, kcl = cluster_boot(f, keys)
            RES.setdefault(s, {}).setdefault(rule, {})[rep] = {'flagged': k, 'n': n, 'rate': k / n, 'cp95_names': cp(k, n),
                'cluster_boot95': boot, 'clusters': ncl, 'clusters_flagged': kcl, 'cp95_clusters': cp(kcl, ncl)}
# folding effect per rule: names whose flag changes between representations
FOLD = {s: {rule: {'flag_only_folded': int((FLAGS[(s, rule, 'folded')] & ~FLAGS[(s, rule, 'unfolded')]).sum()),
                   'flag_only_unfolded': int((~FLAGS[(s, rule, 'folded')] & FLAGS[(s, rule, 'unfolded')]).sum())} for rule in RULES} for s in SETS}
HRL = {l: LEVEL[l] for l in uniq}
OUT = {'meta': {'guards_sha256': FREEZE['sha256']['guards.py'], 'node_icu': subprocess.run(['node', '-e', 'console.log(process.versions.icu+" "+process.versions.unicode)'], capture_output=True, text=True).stdout.strip(),
                'python_unicodedata': unicodedata.unidata_version, 'seeds': SEEDS, 'bootstrap_resamples': 10000,
                'not_implemented': 'UTS #39 identifier profiles (Identifier_Status / Identifier_Type) and confusable skeletons',
                'set_sizes': {s: len(v) for s, v in SETS.items()}},
       'equivalence_with_guards_py': EQ, 'results': RES, 'folding_effect': FOLD,
       'examples_HR_vs_G3_unfolded': {s: {'G3_only': [SETS[s][i] for i in np.where(FLAGS[(s, 'G3', 'unfolded')] & ~FLAGS[(s, 'HR', 'unfolded')])[0][:8]],
                                          'HR_only': [SETS[s][i] for i in np.where(~FLAGS[(s, 'G3', 'unfolded')] & FLAGS[(s, 'HR', 'unfolded')])[0][:8]]} for s in SETS}}
json.dump(OUT, open(os.path.join(HERE, 'results', 'results_round14c_guard_compare.json'), 'w'), indent=1, ensure_ascii=False)
for s in SETS:
    print(s, len(SETS[s]), {r: {rep: f"{RES[s][r][rep]['flagged']}" for rep in REPS} for r in RULES})
print('fold effect', json.dumps(FOLD))
