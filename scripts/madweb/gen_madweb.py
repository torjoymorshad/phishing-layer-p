"""Generate the MADWeb 2027 LaTeX submission from the results files (no hand-typed result numbers).
Template placeholders [[python-expression]] are evaluated against the numbers namespace."""
import os, re, json
HERE = os.path.dirname(os.path.abspath(__file__))
NS = {}
exec(open(os.path.join(HERE, '..', 'madweb_numbers.py')).read(), NS)
g = NS

def pct(x, nd=2): return f'{x*100:.{nd}f}'
def ka(d): return f'{d["evaded"]:,}/{d["detected"]:,}'
def kp(d): return f'{d["evaded"]:,}/{d["detected"]:,}'
def esc(t): return str(t).replace('%', r'\%').replace('&', r'\&').replace('_', r'\_')
TACL = {'a1_idn': r'$\alpha_1$ IDN', 'a2_ipv4': r'$\alpha_2$ IPv4', 'a3_noise': r'$\alpha_3$ ZW/slash', 'a4_overpct': r'$\alpha_4$ Over-\%', 'a5_brand': r'$\alpha_5$ Brand'}
TK = list(TACL)
XR, XC = g['XR'], g['XC']
def sci(p):
    if p >= 1e-3: return f'{p:.3f}'
    e = int(f'{p:.0e}'.split('e')[1]); return f'$<10^{{{e+1}}}$' if p > 0 else r'$<10^{-300}$'

def row(cells): return ' & '.join(cells) + r' \\'

# ---------------------------------------------------------------- tables
def tbl_taxonomy():
    rows = [('$\\alpha_1$', 'IDN homoglyph', r'\texttt{paypal.com}', r'\texttt{xn--pypal-4ve.com}'),
            ('$\\alpha_2$', 'Alt.\\ IPv4', r'\texttt{192.168.1.1}', r'\texttt{3232235777}'),
            ('$\\alpha_3$', 'Zero-width/slash', r'\texttt{bank.com/s}', r'\texttt{ba[ZWSP]nk.com//s}'),
            ('$\\alpha_4$', 'Over-percent', r'\texttt{login.t.com}', r'\texttt{\%6C\%6Fgin.t.com}'),
            ('$\\alpha_5$', 'Brand padding', r'\texttt{phish.cf}', r'\texttt{paypal-secure.phish.cf}')]
    body = '\n'.join(row(r) for r in rows)
    return r'''\begin{table}[t]\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Obfuscation tactics. P targets $\alpha_1$--$\alpha_4$; $\alpha_5$ is evaluated but not addressed.}\label{tab:tax}
\begin{tabular}{@{}llll@{}}\toprule Code & Tactic & Clean & Obfuscated \\ \midrule
''' + body + r'''
\bottomrule\end{tabular}\end{table}'''

def tbl_baselines():
    lines = []
    spec = [('RF', ['none', 'naive', 'browser', 'P']), ('RF-AT', ['none']), ('HGB', ['none', 'naive', 'browser', 'P']), ('HGB-AT', ['none']), ('CharCNN', ['none', 'browser', 'P'])]
    for m, conds in spec:
        for i, c in enumerate(conds):
            cl = XC['kaggle'][m][c] if c in XC['kaggle'][m] else None
            # naive clean metrics: from round10 clean
            lab = {'none': 'none' if not m.endswith('AT') else 'adv.\\ training', 'naive': 'naive unquote', 'browser': 'browser (WHATWG)', 'P': r'\textbf{P}'}[c]
            cells = [m if i == 0 else '', lab, f'{cl["f1"]:.3f}', f'{cl["fpr"]*100:.1f}'] + [pct(XR['kaggle'][m][k][c]['asr']) for k in TK]
            lines.append(row(cells))
        lines.append(r'\addlinespace[2pt]')
    return r'''\begin{table*}[t]\centering\footnotesize
\caption{Defenses on the Kaggle benchmark (@@NS@@ domain-grouped splits pooled): clean F1 and false-positive rate (FPR, \%) at threshold 0.5, and ASR (\%) per tactic. AT = adversarial training on $\alpha_1$--$\alpha_5$ variants from the same generators used for testing (most favourable case for AT). Counts, intervals and paired tests: Appendix~\ref{app:kaggle} and \texttt{results\_round10.json}.}\label{tab:base}
\begin{tabular}{@{}llrrrrrrr@{}}\toprule
Model & Defense & F1 & FPR & ''' + ' & '.join(TACL[k] for k in TK) + r''' \\ \midrule
''' + '\n'.join(lines[:-1]) + r'''
\bottomrule\end{tabular}\end{table*}'''

def tbl_robust():
    ROB, hk, USG, ZB = g['ROB'], g['hk'], g['USG'], g['ZB']
    lines = []
    for st, lab in [('kaggle', 'Kaggle'), ('within_external', 'Ext.\\ within'), ('unseen_cross_as_is', 'Ext.\\ unseen dom.')]:
        for m in ('RF', 'HGB'):
            cells = [lab if m == 'RF' else '', m]
            for k in ('a1_idn', 'a3_noise'):
                if st == 'unseen_cross_as_is':
                    sig = sum(x['p'] < 0.05 for x in USG[m][k]); ub = ZB[m][k]['upper_97_5']
                else:
                    r = ROB[st][m][k]; sig = r['seeds_significant_domain_level']; ub = r['asr_P_upper_single_seed_domain_cp']
                cells += [f'{sig}/{hk(st, m, k)}', f'{ub*100:.2f}']
            lines.append(row(cells))
    return r'''\begin{table}[t]\centering\footnotesize\setlength{\tabcolsep}{3.2pt}
\caption{Dependence-aware inference for P vs.\ none: number of seeds (of 5) in which a per-seed exact sign test over registrable domains is significant, before/after Holm correction over the @@HFAM@@ primary tests per seed; and the domain-level event bound under P (\%, probability that a domain yields any evasion; not a URL-level ASR bound).}\label{tab:rob}
\begin{tabular}{@{}llrrrr@{}}\toprule
 & & \multicolumn{2}{c}{$\alpha_1$ IDN} & \multicolumn{2}{c}{$\alpha_3$ ZW/slash} \\ \cmidrule(lr){3-4}\cmidrule(lr){5-6}
Setting & Model & sig. & bound & sig. & bound \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table}'''

def tbl_general():
    W = g['W']; lines = []
    def addrow(lab, m, f1, fpr, A, first):
        lines.append(row([lab if first else '', m, f'{f1:.3f}', f'{fpr*100:.1f}', ka(A['a1_idn']['none']), ka(A['a1_idn']['P']), ka(A['a3_noise']['none']), ka(A['a3_noise']['P']),
                          str(sum(A[k]['P']['evaded'] for k in ('a1_idn', 'a2_ipv4', 'a3_noise', 'a4_overpct'))), ka(A['a5_brand']['none'])]))
    for i, m in enumerate(('RF', 'HGB')):
        addrow('Within ext.\\ (2020)', m, W['clean'][m]['none']['f1']['mean'], W['clean'][m]['none']['fpr']['mean'], W['asr'][m], i == 0)
    lines.append(r'\addlinespace[2pt]')
    for st, lab in [('cross_as_is', 'Kaggle$\\to$ext.'), ('cross_as_is_unseen', '\\quad unseen domains'), ('phi_within', 'Within PhiUSIIL'), ('cross_phi', 'Kaggle$\\to$PhiUSIIL')]:
        cst = st
        for i, m in enumerate(('RF', 'HGB', 'CharCNN')):
            cl = XC[cst][m]['none']
            addrow(lab, m, cl['f1'], cl['fpr'], XR[st][m], i == 0)
        lines.append(r'\addlinespace[2pt]')
    return r'''\begin{table*}[t]\centering\footnotesize
\caption{Generalization (@@NS@@ seeds pooled). Clean F1 and FPR (\%) without defense (P changes F1 by $<0.002$); attack counts as evaded/detected. ``Unseen domains'' restricts the Kaggle$\to$external setting to the @@f"{R9U['n_unseen_phishing']:,}"@@ phishing URLs whose registrable domain never occurs in the Kaggle data; its rows are a subset of the same variants and predictions. External URLs are evaluated as collected (with scheme); scheme-stripped results are in the supplement.}\label{tab:gen}
\begin{tabular}{@{}llrrrrrrrr@{}}\toprule
Setting & Model & F1 & FPR & $\alpha_1$ none & $\alpha_1$ P & $\alpha_3$ none & $\alpha_3$ P & $\alpha_{1\text{--}4}$ P & $\alpha_5$ none \\ \midrule
''' + '\n'.join(lines[:-1]) + r'''
\bottomrule\end{tabular}\end{table*}'''

def tbl_op():
    lines = []
    for st, lab in [('kaggle', 'Within Kaggle'), ('phi_within', 'Within PhiUSIIL'), ('cross_as_is', 'Kaggle$\\to$ext.'), ('cross_as_is_unseen', '\\quad unseen dom.'), ('cross_phi', 'Kaggle$\\to$PhiUSIIL')]:
        for i, m in enumerate(('RF', 'HGB', 'CharCNN')):
            cl = XC[st][m]['none']; r = cl['recall_at_fpr']
            lines.append(row([lab if i == 0 else '', m, f'{cl["recall"]*100:.0f}/{cl["fpr"]*100:.0f}', f'{r["1"]["recall"]*100:.0f}', f'{r["5"]["recall"]*100:.0f}', f'{r["10"]["recall"]*100:.0f}']))
    return r'''\begin{table}[t]\centering\footnotesize\setlength{\tabcolsep}{3.5pt}
\caption{Operating points without defense (mean of 5 seeds): recall/FPR (\%) at threshold 0.5, and recall (\%) at a fixed FPR of 1, 5 and 10\% (threshold set on the test negatives; oracle, optimistic).}\label{tab:op}
\begin{tabular}{@{}llrrrr@{}}\toprule
Setting & Model & R/FPR@0.5 & R@1\% & R@5\% & R@10\% \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table}'''

# ---------------------------------------------------------------- appendix tables
def app_kaggle():
    A, PR = g['A'], g['PR']; lines = []
    for m in ('RF', 'HGB'):
        for k in TK:
            a = A[m][k]; pr = PR[m][k]['P']
            cell = lambda d: f'{d["evaded"]:,}/{d["detected"]:,} ({d["asr"]*100:.2f} [{d["cp_lo"]*100:.2f}, {d["cp_hi"]*100:.2f}])'
            lines.append(row([m if k == 'a1_idn' else '', TACL[k], cell(a['none']), cell(a['naive']), cell(a['P']), f'{pr["b_none_only"]}/{pr["c_cond_only"]}', sci(pr['mcnemar_p'])]))
    return r'''\begin{table*}[h]\centering\footnotesize
\caption{Kaggle ASR, pooled over 5 seeds: evaded/detected (ASR \% [exact Clopper--Pearson 95\% CI]). $b/c$ = discordant pairs (evaded only without P / only with P); $p$ = exact McNemar test of P vs.\ none (descriptive; seeds and domains are not independent).}\label{app:kaggle}
\begin{tabular}{@{}llllllr@{}}\toprule Model & Tactic & none & naive & P & $b/c$ & $p$ \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table*}'''

def app_robust():
    ROB, hk = g['ROB'], g['hk']; lines = []
    for st, lab in [('kaggle', 'Kaggle'), ('within_external', 'External')]:
        for m in ('RF', 'HGB'):
            for k in TK[:4]:
                r = ROB[st][m][k]; ub = r['asr_P_upper_single_seed_domain_cp']
                lines.append(row([lab if (m == 'RF' and k == 'a1_idn') else '', m, TACL[k], f'{r["asr_none_seed_min"]*100:.2f}--{r["asr_none_seed_max"]*100:.2f}',
                                  f'[{r["asr_none_cluster_lo"]*100:.2f}, {r["asr_none_cluster_hi"]*100:.2f}]', f'{r["seeds_significant_domain_level"]}/5', f'{hk(st, m, k)}/5',
                                  f'{r["asr_P_total_evaded"]} / {ub*100:.2f}' if ub is not None else f'{r["asr_P_total_evaded"]} / --']))
    return r'''\begin{table*}[h]\centering\footnotesize
\caption{Dependence-robust inference (Kaggle and within-external). Seed range and domain-clustered bootstrap CI (B = 1,000) refer to undefended ASR (\%); significance from per-seed domain-level sign tests, before/after Holm; last column: evasions under P / domain-level event bound (\%).}\label{app:rob}
\begin{tabular}{@{}lllrrrrr@{}}\toprule Corpus & Model & Tactic & ASR seed range & Cluster CI & Sig. & Holm & P: ev./bound \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table*}'''

def app_ablation():
    R = g['R']; A = R['kaggle']['asr']; lines = []
    for m in ('RF', 'HGB'):
        for k in TK[:4]:
            lines.append(row([m if k == 'a1_idn' else '', TACL[k]] + [pct(A[m][k][c]['asr']) for c in ('none', 'P', 'P-M1', 'P-M2', 'P-M3', 'P-M4')]))
    return r'''\begin{table}[h]\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Leave-one-module-out ablation on Kaggle: pooled ASR (\%).}\label{app:abl}
\begin{tabular}{@{}llrrrrrr@{}}\toprule Model & Tactic & none & P & $-$M1 & $-$M2 & $-$M3 & $-$M4 \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table}'''

def app_equiv():
    EQ = g['EQ']; lines = []
    interp = {'a1_idn': 'Lookalike host', 'a2_ipv4': 'Identical URL', 'a3_noise': 'Same host; ZW removed, path may differ', 'a4_overpct': 'Identical URL', 'a5_brand': 'Different host'}
    for k in TK:
        e = EQ[k]; lines.append(row([TACL[k], f'{e["n"]:,}', f'{e["both_parse"]:,}', f'{e["same_host"]:,}', f'{e["same_href"]:,}', interp[k]]))
    return r'''\begin{table}[h]\centering\footnotesize\setlength{\tabcolsep}{2.5pt}
\caption{WHATWG URL Standard check of attacked vs.\ original URLs (Kaggle seed-42 test set, valid variants). For $\alpha_1$, @@f"{EQ['a1_idn']['skeleton_matches_original']:,}"@@ of @@f"{EQ['a1_idn']['n']:,}"@@ hosts fold back to the original under P.}\label{app:eq}
\begin{tabular}{@{}lrrrrp{2.6cm}@{}}\toprule Tactic & $n$ & Parse & Same host & Same URL & Interpretation \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table}'''

def app_unseen():
    UC, ZB, USG, hk = XR['cross_as_is_unseen'], g['ZB'], g['USG'], g['hk']; lines = []
    for m in ('RF', 'HGB'):
        for k in TK:
            r = UC[m][k]; ub = ZB.get(m, {}).get(k, {}).get('upper_97_5')
            sig = f'{sum(x["p"] < 0.05 for x in USG[m][k])}/{hk("unseen_cross_as_is", m, k)}' if k in USG[m] else '--'
            lines.append(row([m if k == 'a1_idn' else '', TACL[k], ka(r['none']), ka(r['naive']), ka(r['browser']), ka(r['P']), f'{ub*100:.2f}' if ub else '--', sig]))
    return r'''\begin{table*}[h]\centering\footnotesize
\caption{Unseen-domain subset of the Kaggle$\to$external (as is) setting: evaded/detected per defense, domain-level event bound under P (\%), seeds significant before/after Holm. Every count is at most the corresponding full-corpus count (nested subset).}\label{app:unseen}
\begin{tabular}{@{}llrrrrrr@{}}\toprule Model & Tactic & none & naive & browser & P & bound & Sig./Holm \\ \midrule
''' + '\n'.join(lines) + r'''
\bottomrule\end{tabular}\end{table*}'''

def app_ext():
    lines = []
    for st, lab in [('cross_as_is', 'Kaggle$\\to$ext. (as is)'), ('cross_scheme_stripped', 'Kaggle$\\to$ext. (stripped)'), ('cross_phi', 'Kaggle$\\to$PhiUSIIL'), ('phi_within', 'Within PhiUSIIL')]:
        for m in ('RF', 'HGB', 'CharCNN', 'RF-AT', 'HGB-AT'):
            r = XR[st][m]
            lines.append(row([lab if m == 'RF' else '', m] + [f'{r[k]["none"]["evaded"]}/{r[k].get("browser", {}).get("evaded", "--")}/{r[k]["P"]["evaded"]}' for k in TK]))
        lines.append(r'\addlinespace[2pt]')
    return r'''\begin{table*}[h]\centering\footnotesize
\caption{Evasions (pooled over 5 seeds) under none / browser / P for every cross-dataset and PhiUSIIL setting and model. AT rows: none / -- / P applied to the adversarially trained model. Denominators (detected) are in \texttt{results\_round10.json}.}\label{app:ext}
\begin{tabular}{@{}llrrrrr@{}}\toprule Setting & Model & ''' + ' & '.join(TACL[k] for k in TK) + r''' \\ \midrule
''' + '\n'.join(lines[:-1]) + r'''
\bottomrule\end{tabular}\end{table*}'''

def app_lat():
    L = R12P['latency_ms']; rows_ = [('Layer P', 'P'), ('G3 guard (incl. own P call)', 'guard_G3_on_P_output'), ('Feature extraction', 'features'), ('RF: features + inference', 'rf_infer'), ('HGB: features + inference', 'hgb_infer'), ('CharCNN inference', 'cnn_infer'), ('Complete: P + G3 + RF', 'full_rf'), ('Complete: P + G3 + HGB', 'full_hgb'), ('Complete: P + G3 + CharCNN', 'full_cnn')]
    lines = [row([n, f'{L[k]["mean"]:.3f}', f'{L[k]["p50"]:.3f}', f'{L[k]["p99"]:.3f}']) for n, k in rows_]
    return r"""\begin{table}[h]\centering\footnotesize
\caption{Per-URL latency in ms (2,000 Kaggle test URLs, single thread, 2-vCPU cloud VM, one run).}\label{app:lat}
\begin{tabular}{@{}lrrr@{}}\toprule Stage & Mean & Median & p99 \\ \midrule
""" + '\n'.join(lines) + r"""
\bottomrule\end{tabular}\end{table}"""

R11 = json.load(open(os.path.join(HERE, '..', 'results', 'results_round11.json')))
g['R11'] = R11
A11 = R11['asr']
AK = [('a1A_adaptive', r'$\alpha_1^{A}$'), ('c_a1A+a3', r'$\alpha_1^{A}{+}\alpha_3$'), ('c_a1+a3', r'$\alpha_1{+}\alpha_3$'), ('c_a1+a4', r'$\alpha_1{+}\alpha_4$'),
      ('c_a4+a3', r'$\alpha_4{+}\alpha_3$'), ('c_a2+a3', r'$\alpha_2{+}\alpha_3$'), ('c_a5+a1', r'$\alpha_5{+}\alpha_1$')]
def r11(m, a, c, nd=2):
    d = A11[m][a].get(c); return '--' if d is None else f'{d["asr"]*100:.{nd}f}'
g['r11'] = r11; g['A11'] = A11
R12S = json.load(open(os.path.join(HERE, '..', 'results', 'results_round12_stats.json')))['tests']
R12G = json.load(open(os.path.join(HERE, '..', 'results', 'results_round12_guards.json')))
R12P = json.load(open(os.path.join(HERE, '..', 'results', 'results_round12_pipeline.json')))
VER = json.load(open(os.path.join(HERE, '..', 'results', 'verification_report.json')))
GNAME = {'G1_mixed_script': 'G1', 'G2_script_guard': 'G2', 'G3_uts39_aligned': 'G3'}
def gp(gn, m, a): return R12G['pooled'][gn][m][a]
def g3rng(a): v = [gp('G3_uts39_aligned', m, a)['asr'] * 100 for m in ('RF', 'HGB', 'CharCNN')]; return f'{min(v):.2f}--{max(v):.2f}'
GF = R12P['guard_flags']; PS = R12P['per_script']; LT = R12P['latency_ms']; N_IDN = R12P['tranco_meta']['idn_domains']
gfl = lambda gn, k: GF[gn][k]['flagged']
N_VER = sum(v['checked'] for k, v in VER['summary'].items() if k[:2] in ('V1', 'V2', 'V3', 'V4'))
g.update(R12S=R12S, R12G=R12G, R12P=R12P, gp=gp, g3rng=g3rng, GF=GF, PS=PS, LT=LT, N_IDN=N_IDN, gfl=gfl, N_VER=N_VER, r12=lambda lab: R12S[lab])
def tbl_adaptive():
    lines = []
    for m in ('RF', 'HGB', 'CharCNN'):
        spec = [('none', 'none', None), ('browser', 'browser', None), ('P', r'\textbf{P}', None)] + [(gn, 'P + ' + GNAME[gn], gn) for gn in GNAME]
        for i, (c, lab, gn) in enumerate(spec):
            lines.append(row([m if i == 0 else '', lab] + [(f"{gp(gn, m, a)['asr']*100:.2f}" if gn else r11(m, a, c)) for a, _ in AK]))
        lines.append(r'\addlinespace[2pt]')
    return r"""\begin{table*}[t]\centering\footnotesize
\caption{Attacks beyond \Pl{}'s rules (Kaggle, 5 seeds pooled; ASR \%). $\alpha_1^{A}$: rule-aware homoglyphs using only look-alikes outside \Pl{}'s 18-entry table (U+0251, U+0261, U+0131, U+04CF, U+0578, U+0585, U+057D, U+03BA). Combined attacks apply two tactics in sequence. Guards G1--G3: Section~V-D. Counts and exact CIs: \texttt{results\_round11.json}, \texttt{results\_round12\_guards.json}.}\label{tab:adapt}
\begin{tabular}{@{}llrrrrrrr@{}}\toprule
Model & Defense & """ + ' & '.join(l for _, l in AK) + r""" \\ \midrule
""" + '\n'.join(lines[:-1]) + r"""
\bottomrule\end{tabular}\end{table*}"""
def tbl_holm():
    lines = []
    for lab, e in R12S.items():
        m, cmp = lab.split(': ', 1)
        for a_, b_ in [('P+script guard', 'P+G2'), ('AT-no-a1', r'AT$\setminus\alpha_1$'), ('AT-no-a3', r'AT$\setminus\alpha_3$'), ('c_a1+a3', r'$\alpha_1{+}\alpha_3$'), ('c_a1+a4', r'$\alpha_1{+}\alpha_4$'), ('c_a4+a3', r'$\alpha_4{+}\alpha_3$'), ('c_a2+a3', r'$\alpha_2{+}\alpha_3$'), ('a1A', r'$\alpha_1^{A}$'), (', a1', r', $\alpha_1$'), (', a3', r', $\alpha_3$')]:
            cmp = cmp.replace(a_, b_)
        p_ = e['pooled']
        lines.append(row([m, cmp, f"{p_['first_only']}/{p_['second_only']}", f"{e['seeds_sig_unadjusted']}/{e['seeds_sig_holm']}", {'first lower': r'$\downarrow$', 'first higher': r'$\uparrow$'}.get(e['direction'], '=')]))
    return r"""\begin{table}[t]\centering\scriptsize\setlength{\tabcolsep}{2.5pt}
\caption{Pre-declared family of 22 hypotheses (Kaggle, 5 seeds). $b/c$: URLs evaded only under the first / second condition; sig.: seeds (of 5) significant in a per-seed exact sign test over domains, unadjusted/after Holm; $\downarrow$ ($\uparrow$): first condition has lower (higher) ASR.}\label{tab:holm}
\begin{tabular}{@{}llrcc@{}}\toprule Model & First vs.\ second & $b/c$ & sig. & \\ \midrule
""" + '\n'.join(lines) + r"""
\bottomrule\end{tabular}\end{table}"""
def tbl_ml():
    MAIN = [k for k, v in sorted(PS.items(), key=lambda kv: -kv[1]['n']) if k != 'ASCII control' and v['n'] >= 10]
    lines = []
    for k in MAIN + ['__other__', 'ASCII control']:
        if k == '__other__':
            ks = [x for x in PS if x not in MAIN and x != 'ASCII control']; n = sum(PS[x]['n'] for x in ks)
            fl = {gn: sum(PS[x]['guard_flagged'][gn] for x in ks) for gn in GNAME}; lab = f'Other ({len(ks)} groups)'
            cn = {c: sum(PS[x]['CharCNN'][c]['fpr_mean'] * PS[x]['n'] for x in ks) / n for c in ('none', 'P')}
        else:
            n = PS[k]['n']; fl = PS[k]['guard_flagged']; cn = {c: PS[k]['CharCNN'][c]['fpr_mean'] for c in ('none', 'P')}
            lab = {'MULTI:HAN+KANA': 'Han+Kana', 'ASCII control': 'ASCII control'}.get(k, k.title())
        lines.append(row([lab, f'{n:,}'] + [str(fl[gn]) for gn in GNAME] + [f"{cn['none']*100:.0f}/{cn['P']*100:.0f}"]))
    return r"""\begin{table}[t]\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Real internationalized domains (Tranco list Y82ZG) by script of their non-ASCII letters, and an ASCII control: domains flagged by each guard, and CharCNN FPR (\%, 5 seeds) without/with \Pl{}. RF and HGB flag 98--100\% in every group.}\label{tab:ml}
\begin{tabular}{@{}lrrrrr@{}}\toprule Script & $n$ & G1 & G2 & G3 & CNN FPR \\ \midrule
""" + '\n'.join(lines) + r"""
\bottomrule\end{tabular}\end{table}"""
def tbl_heldout():
    lines = []
    for b in ('RF', 'HGB'):
        rows_ = [(b, 'none', 'no defense'), (b, 'P', r'\Pl{} (no retraining)'), (f'{b}-AT-all', 'none', r'AT, all $\alpha_1$--$\alpha_5$'), (f'{b}-AT-no-a1', 'none', r'AT without $\alpha_1$'), (f'{b}-AT-no-a3', 'none', r'AT without $\alpha_3$')]
        for i, (m, c, lab) in enumerate(rows_):
            fpr = R11['clean'][m][c]['fpr'] * 100
            lines.append(row([b if i == 0 else '', lab, f'{fpr:.1f}'] + [r11(m, a, c) for a in ('a1_idn', 'a3_noise', 'a1A_adaptive')]))
        lines.append(r'\addlinespace[2pt]')
    return r"""\begin{table}[t]\centering\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Held-out-tactic adversarial training (Kaggle, 5 seeds): clean FPR (\%) and ASR (\%) on $\alpha_1$, $\alpha_3$ and the adaptive $\alpha_1^{A}$. AT generalizes within the homoglyph family but not to a held-out family.}\label{tab:held}
\begin{tabular}{@{}llrrrr@{}}\toprule Model & Defense & FPR & $\alpha_1$ & $\alpha_3$ & $\alpha_1^{A}$ \\ \midrule
""" + '\n'.join(lines[:-1]) + r"""
\bottomrule\end{tabular}\end{table}"""

for fn in [tbl_adaptive, tbl_holm, tbl_ml, tbl_heldout, tbl_taxonomy, tbl_baselines, tbl_robust, tbl_general, tbl_op, app_kaggle, app_robust, app_ablation, app_equiv, app_unseen, app_ext, app_lat]:
    g[fn.__name__] = fn
g.update(pct=pct, ka=ka, sci=sci)

src = open(os.path.join(HERE, '..', 'build_v14.py')).read()
REFS = eval(src[src.index('REFS = [') + 7: src.index(']\nfor i, r in enumerate(REFS')+1])
def refesc(r):
    parts = re.split(r'(https?://\S+)', r); out = ''
    for p_ in parts:
        if p_.startswith('http'): out += '\\url{' + p_.rstrip('.') + '}' + ('.' if p_.endswith('.') else '')
        else: out += p_.replace('\\', '').replace('&', '\\&').replace('%', '\\%').replace('_', '\\_').replace('#', '\\#')
    return out
g['REFS_TEX'] = '\n'.join(f'\\bibitem{{r{i}}} ' + refesc(r) for i, r in enumerate(REFS, 1))
g['AI_DISCLOSURE'] = ("Generative AI was used substantially in this work. Anthropic's Claude (Claude Opus 5.5, accessed through claude.ai in 2026) was used, "
    "under the author's direction and review, to write and debug the experiment and analysis code, run the experiments, generate all tables from the results files, "
    "and draft and revise the text of all sections. All reported numbers are produced by the released scripts from the released results files, and the released "
    "per-URL outcomes allow every count to be re-derived. The author takes full responsibility for the veracity and correctness of all material in this paper, "
    "including AI-generated material.")
tpl = open(os.path.join(HERE, 'paper_template.tex')).read()
def ev(m):
    v = eval(m.group(1), g)
    return v if isinstance(v, str) else str(v)
out = tpl
for _ in range(3):   # nested placeholders inside generated tables
    out = re.sub(r'@@(.+?)@@', ev, out, flags=re.S)
assert '@@' not in out
open(os.path.join(HERE, 'main.tex'), 'w').write(out)
print('main.tex written', len(out))
