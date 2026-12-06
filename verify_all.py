"""
verify_all.py -- independent verification of every pooled attack count reported in the manuscript, from raw
per-URL predictions, plus independent re-implementations of the statistics and an optional re-execution check.

 V1  v9 (Kaggle, within-external): evaded/detected recomputed from predictions_v9.csv.gz vs results_v9.json
 V2  Round 10 (Kaggle, PhiUSIIL, cross-dataset): from predictions/round10/*.csv.gz vs results_round10.json
 V3  Round 11 (adaptive, combined, held-out AT): from predictions/round11/*.csv.gz vs results_round11.json
 V4  Round 12 statistics: pooled counts in results_round12_stats.json vs Round 11 raw outcomes
 V5  Exact Clopper-Pearson bounds re-implemented by bisection on the binomial CDF (math only, no SciPy)
     and compared with the SciPy beta-quantile values stored in the results files
 V6  Exact McNemar / sign-test p-values re-implemented with exact binomial sums (fractions) vs stored values
 V8  external guard validation: guards.py hash equals the freeze record; G1-G3 flags recomputed for every external name
 V9  unconditional post-attack recall: from the re-executed per-URL predictions (all post-attack predictions stored),
     (a) conditional evaded/detected must equal results_round10.json / results_round11.json, (b) clean and post-attack
     recall recomputed for every group vs results_round14_unconditional.json
 V10 controlled guard comparison: deployed-guard flags recomputed with guards.py for every presumed-benign IDN
     (Tranco, Majestic, Umbrella) and compared with results_round14c_guard_compare.json; registrable-domain counts
 V7  (RERUN=1) re-execution of round11_analysis.py for seed 42 in a scratch directory; per-seed counts compared
Writes results/verification_report.json and prints a summary. Exit code 1 on any mismatch.
"""
import os, json, math, subprocess, sys, shutil, tempfile
from fractions import Fraction
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, 'results', f)))
REP = {}; BAD = []
def chk(section, key, got, ref):
    ok = tuple(got) == tuple(ref)
    REP.setdefault(section, {'checked': 0, 'mismatches': []})
    REP[section]['checked'] += 1
    if not ok: REP[section]['mismatches'].append({'key': key, 'recomputed': list(got), 'reported': list(ref)}); BAD.append((section, key))

# V1 -------------------------------------------------------------------------------------------------------
V9 = J('results_v9.json'); P9 = pd.read_csv(os.path.join(HERE, 'predictions', 'predictions_v9.csv.gz'), low_memory=False)
P9 = P9[P9.attack != 'clean']
for (st, m, a, c), g in P9.groupby(['set', 'model', 'attack', 'cond']):
    s = g[(g.applicable == True) & (g.detected_clean == True)]
    chk('V1_v9', f'{st}/{m}/{a}/{c}', (int((s.pred_attacked == 0).sum()), len(s)), (V9[st]['asr'][m][a][c]['evaded'], V9[st]['asr'][m][a][c]['detected']))
# V2 -------------------------------------------------------------------------------------------------------
R10 = J('results_round10.json')['asr']
for st in ('kaggle', 'phi_within', 'cross_as_is', 'cross_scheme_stripped', 'cross_phi'):
    O = pd.read_csv(os.path.join(HERE, 'predictions', 'round10', f'outcomes_{st}.csv.gz'))
    for (m, c, a), g in O[O.detected == 1].groupby(['model', 'cond', 'attack']):
        chk('V2_round10', f'{st}/{m}/{a}/{c}', (int(g.evaded.sum()), len(g)), (R10[st][m][a][c]['evaded'], R10[st][m][a][c]['detected']))
# V3 -------------------------------------------------------------------------------------------------------
R11 = J('results_round11.json')['asr']; O11 = pd.read_csv(os.path.join(HERE, 'predictions', 'round11', 'outcomes_kaggle_round11.csv.gz'))
for (m, c, a), g in O11[O11.detected == 1].groupby(['model', 'cond', 'attack']):
    chk('V3_round11', f'{m}/{a}/{c}', (int(g.evaded.sum()), len(g)), (R11[m][a][c]['evaded'], R11[m][a][c]['detected']))
# V4 -------------------------------------------------------------------------------------------------------
ST = J('results_round12_stats.json')['pooled']
for m in ST:
    for a in ST[m]:
        for c, d in ST[m][a].items():
            if c in R11.get(m, {}).get(a, {}):
                chk('V4_round12_stats', f'{m}/{a}/{c}', (d['evaded'], d['detected']), (R11[m][a][c]['evaded'], R11[m][a][c]['detected']))
# V5: Clopper-Pearson by bisection --------------------------------------------------------------------------
def binom_cdf(k, n, p):
    if p <= 0: return 1.0
    if p >= 1: return 1.0 if k >= n else 0.0
    lp, lq = math.log(p), math.log1p(-p); s = 0.0
    for i in range(0, k + 1): s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(s, 1.0)
def cp_bisect(k, n, alpha=0.05):
    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(80):
            mid = (lo + hi) / 2
            if f(mid): hi = mid
            else: lo = mid
        return (lo + hi) / 2
    lower = 0.0 if k == 0 else solve(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2)
    upper = 1.0 if k == n else solve(lambda p: binom_cdf(k, n, p) <= alpha / 2)
    return lower, upper
maxdiff = 0.0; n_cp = 0
for st in ('kaggle', 'cross_as_is_unseen', 'phi_within', 'cross_phi'):
    for m, d in R10[st].items():
        for a, dd in d.items():
            for c, x in dd.items():
                if x['detected'] and x['detected'] <= 60000:
                    lo, hi = cp_bisect(x['evaded'], x['detected']); maxdiff = max(maxdiff, abs(lo - x['cp_lo']), abs(hi - x['cp_hi'])); n_cp += 1
REP['V5_clopper_pearson'] = {'checked': n_cp, 'max_abs_difference': maxdiff, 'mismatches': [] if maxdiff < 1e-6 else ['difference > 1e-6']}
if maxdiff >= 1e-6: BAD.append(('V5', maxdiff))
# V6: exact two-sided binomial test (McNemar / sign) with fractions -----------------------------------------
def exact_two_sided(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); tail = sum(Fraction(math.comb(n, i), 2 ** n) for i in range(0, k + 1))
    return float(min(Fraction(1), 2 * tail)) if b != c else 1.0
S12 = J('results_round12_stats.json')['tests']; n6 = 0; md6 = 0.0
for lab, e in S12.items():
    for x in e['per_seed'] + [e['pooled']]:
        if x['dom_pos'] + x['dom_neg'] <= 3000:
            md6 = max(md6, abs(exact_two_sided(x['dom_pos'], x['dom_neg']) - x['domain_sign_p'])); n6 += 1
        if x['first_only'] + x['second_only'] <= 3000:
            md6 = max(md6, abs(exact_two_sided(x['first_only'], x['second_only']) - x['mcnemar_p'])); n6 += 1
REP['V6_exact_tests'] = {'checked': n6, 'max_abs_difference': md6, 'mismatches': [] if md6 < 1e-9 else ['difference > 1e-9']}
if md6 >= 1e-9: BAD.append(('V6', md6))
# V7: re-execution ------------------------------------------------------------------------------------------
if os.environ.get('RERUN') == '1':
    tmp = tempfile.mkdtemp(prefix='verify_rerun_')
    for f in ('round11_analysis.py', 'common.py', 'charcnn.py', 'url_preprocessor.py', 'whatwg_canon.js', 'whatwg_check.js'):
        shutil.copy(os.path.join(HERE, f), tmp)
    os.makedirs(os.path.join(tmp, 'results')); os.makedirs(os.path.join(tmp, 'predictions'))
    subprocess.run([sys.executable, 'round11_analysis.py'], cwd=tmp, env={**os.environ, 'SEEDS': '42'}, check=True, capture_output=True)
    RR = json.load(open(os.path.join(tmp, 'results', 'results_round11.json')))['asr']
    for m in RR:
        for a in RR[m]:
            for c, x in RR[m][a].items():
                ref = O11[(O11.model == m) & (O11.attack == a) & (O11.cond == c) & (O11.seed == 42) & (O11.detected == 1)]
                chk('V7_rerun_seed42', f'{m}/{a}/{c}', (x['evaded'], x['detected']), (int(ref.evaded.sum()), len(ref)))
    shutil.rmtree(tmp)
else:
    REP['V7_rerun_seed42'] = {'checked': 0, 'note': 'not run (set RERUN=1)', 'mismatches': []}
# V8 -------------------------------------------------------------------------------------------------------
import hashlib
FR = J('g3_freeze_record.json'); X = J('results_round13_external_idn.json')
chk('V8_external_guards', 'guards.py sha256 == freeze record', (hashlib.sha256(open(os.path.join(HERE, 'guards.py'), 'rb').read()).hexdigest(),), (FR['sha256']['guards.py'],))
sys.path.insert(0, HERE)
from guards import GUARDS
N = pd.read_csv(os.path.join(HERE, 'predictions', 'round13_external_idn_names.csv'))
for gn, gf in GUARDS.items():
    rec = [bool(gf(n)) for n in N.n]
    chk('V8_external_guards', f'{gn} per-name flags', (sum(a == bool(b) for a, b in zip(rec, N[gn])),), (len(N),))
    chk('V8_external_guards', f'{gn} total', (sum(rec), len(rec)), (X['per_script_unique_names']['ALL_IDN'][gn]['flagged'], X['per_script_unique_names']['ALL_IDN']['n']))
    for sc, g in N.groupby('script'):
        chk('V8_external_guards', f'{gn}/{sc}', (int(sum(gf(n) for n in g.n)), len(g)), (X['per_script_unique_names'][sc][gn]['flagged'], X['per_script_unique_names'][sc]['n']))
for tag, rf, pf in [('majestic', 'results_round13b_majestic_idn.json', 'round13b_majestic_idn_names.csv')]:
    X = J(rf); N = pd.read_csv(os.path.join(HERE, 'predictions', pf), keep_default_na=False)
    for gn, gf in GUARDS.items():
        rec = [bool(gf(n)) for n in N.n]
        chk('V8_external_guards', f'{tag} {gn} per-name flags', (sum(a == (str(b) == 'True') for a, b in zip(rec, N[gn])),), (len(N),))
        chk('V8_external_guards', f'{tag} {gn} total', (sum(rec), len(rec)), (X['per_script_unique_names']['ALL_IDN'][gn]['flagged'], X['per_script_unique_names']['ALL_IDN']['n']))
        for sc, g in N.groupby('script'):
            chk('V8_external_guards', f'{tag} {gn}/{sc}', (int(sum(gf(n) for n in g.n)), len(g)), (X['per_script_unique_names'][sc][gn]['flagged'], X['per_script_unique_names'][sc]['n']))
# V9 -------------------------------------------------------------------------------------------------------
import numpy as np
UC = J('results_round14_unconditional.json')
for tag, pf, keys, ref in [('r10', 'predictions_round14_unconditional.csv.gz', ['setting', 'model', 'cond', 'attack'], J('results_round10.json')['asr']),
                           ('r11', 'predictions_round14b_unconditional.csv.gz', ['model', 'cond', 'attack'], J('results_round11.json')['asr'])]:
    pp = os.path.join(HERE, 'predictions', pf)
    Q = pd.read_csv(pp if os.path.exists(pp) else pp[:-3] + '.xz')
    if tag == 'r11': Q = Q[Q.model.isin(['RF', 'HGB', 'CharCNN'])]
    Q['post_eff'] = np.where(Q.applicable == 1, Q.post_detected, Q.detected)
    # evaded must equal detected & not post_detected on applicable rows (internal consistency of the stored columns)
    a = Q[Q.applicable == 1]
    chk('V9_unconditional', f'{tag} evaded == detected & ~post', (int(((a.detected == 1) & (a.post_detected == 0)).sum()),), (int(a.evaded.sum()),))
    UCK = UC['round10_conditions' if tag == 'r10' else 'round11_conditions']
    for k, g in Q.groupby(keys, observed=True):
        k = tuple(map(str, k)); d = UCK['|'.join(k)]
        chk('V9_unconditional', f'{tag} {k} recall', (round(float(g.detected.mean()), 12), round(float(g.post_eff.mean()), 12)), (round(d['recall_clean'], 12), round(d['recall_post_attack'], 12)))
        s_ = g[(g.applicable == 1) & (g.detected == 1)]
        if tag == 'r10': o = ref[k[0]][k[1]][k[3]][k[2]]
        elif not k[1].startswith('P+'): o = ref[k[0]][k[2]][k[1]]
        else: continue
        chk('V9_unconditional', f'{tag} {k} conditional', (int(s_.evaded.sum()), len(s_)), (o['evaded'], o['detected']))
# V10 ------------------------------------------------------------------------------------------------------
GCJ = J('results_round14c_guard_compare.json')['results']
from common import domain_key
TRP = os.environ.get('TRANCO', '/home/claude/tranco/top-1m.csv')
if not os.path.exists(TRP):
    print('V10 skipped: set TRANCO=/path/to/top-1m.csv (Tranco list Y82ZG) to run it'); TR = None
else: TR = pd.read_csv(TRP, header=None, names=['r', 'd'])
SETS10 = {} if TR is None else {'tranco_dev_idn': TR[TR.d.str.contains('xn--', na=False)].d.tolist(),
          'majestic_external': pd.read_csv(os.path.join(HERE, 'predictions', 'round13b_majestic_idn_names.csv'), keep_default_na=False).n.tolist(),
          'umbrella_external': pd.read_csv(os.path.join(HERE, 'predictions', 'round13_external_idn_names.csv'), keep_default_na=False).n.tolist()}
for st, names in SETS10.items():
    for rule, rep, gn in (('G1', 'folded', 'G1_mixed_script'), ('G2', 'folded', 'G2_script_guard'), ('G3', 'unfolded', 'G3_uts39_aligned')):
        f = [bool(GUARDS[gn](u)) for u in names]; ref10 = GCJ[st][rule][rep]
        chk('V10_guard_compare', f'{st}/{rule}/{rep} names', (sum(f), len(f)), (ref10['flagged'], ref10['n']))
        dk = pd.DataFrame({'k': [domain_key(u) for u in names], 'f': f}).groupby('k').f.any()
        chk('V10_guard_compare', f'{st}/{rule}/{rep} registrable domains', (int(dk.sum()), len(dk)), (ref10['clusters_flagged'], ref10['clusters']))
REP['summary'] = {k: {'checked': v['checked'], 'mismatches': len(v['mismatches'])} for k, v in REP.items() if isinstance(v, dict) and 'checked' in v}
json.dump(REP, open(os.path.join(HERE, 'results', 'verification_report.json'), 'w'), indent=1, default=float)
for k, v in REP['summary'].items(): print(f'{k:22s} checked {v["checked"]:5d}  mismatches {v["mismatches"]}')
print('V5 max |CP difference|', REP['V5_clopper_pearson']['max_abs_difference'], '  V6 max |p difference|', REP['V6_exact_tests']['max_abs_difference'])
sys.exit(1 if BAD else 0)
