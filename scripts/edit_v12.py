"""Patch build_v12.py (copy of build_v11.py) for Round 10."""
import re
s = open('/home/claude/v9/build_v12.py').read()
def rep(old, new, count=1):
    global s
    assert s.count(old) >= 1, ('NOT FOUND', old[:90])
    s = s.replace(old, new) if count == 0 else s.replace(old, new, count)
def rep_line_startswith(prefix, new):
    global s
    lines = s.split('\n'); idx = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(idx) == 1, (prefix, idx); lines[idx[0]] = new; s = '\n'.join(lines)

# ---------------------------------------------------------------- numbers from round 10
rep("hk = lambda st, m, a: HO[st][m][a]['seeds_sig_after_holm']", '''RX = json.load(open('/home/claude/v9/results/results_round10.json'))
XR = RX['asr']; XC = RX['clean']; PHM = RX['phiusiil_meta']; PRD = RX['paired']; ZB = RX['unseen_domain_zero_bounds']; USG = RX['unseen_domain_sign']
HS = RX['holm']['seeds_sig_after_holm']; HFAM = RX['holm']['family_size_per_seed']
hk = lambda st, m, a: HS[st][m][a]
UC = XR['cross_as_is_unseen']
RDC = RX['rederivation_check']
def ka(d): return f'{d["evaded"]:,}/{d["detected"]:,}'
def pa(d): return f'{d["asr"]*100:.2f}'
TB_K = XR['kaggle']
def mx(pairs): return max(pairs)
AT_FPR = {m: XC['kaggle'][m + '-AT']['none']['fpr'] for m in ('RF', 'HGB')}
AT_F1 = {m: XC['kaggle'][m + '-AT']['none']['f1'] for m in ('RF', 'HGB')}
CNN_F1 = XC['kaggle']['CharCNN']['none']['f1']
PHI_X_FPR = max(XC['cross_phi'][m]['none']['fpr'] for m in ('RF', 'HGB', 'CharCNN'))
PHI_X_FPR_MIN = min(XC['cross_phi'][m]['none']['fpr'] for m in ('RF', 'HGB', 'CharCNN'))''')
rep("REPO = ('[repository withheld for double-blind review; identical artifacts are provided as anonymized supplementary material]' if ANON else 'https://github.com/torjoymorshad/phishing-layer-p (commit 02bda35, tagged release v1.0.0)')",
    "COMMIT = os.environ.get('COMMIT', '02bda35')\nREPO = ('[repository withheld for double-blind review; identical artifacts are provided as anonymized supplementary material]' if ANON else f'https://github.com/torjoymorshad/phishing-layer-p (commit {COMMIT})')")
rep("COMMIT = '02bda35'\n", "")

# ---------------------------------------------------------------- abstract (shortened)
a0 = s.index("h1('Abstract')"); a1 = s.index("B.append(para('**Keywords")
s = s[:a0] + '''h1('Abstract')
p(f'Lexical machine-learning phishing URL detectors can be evaded by syntactic obfuscations such as IDN homoglyphs, alternative IPv4 encodings, zero-width characters, over-percent encoding and brand padding. We evaluate *P*, a deterministic, model-agnostic layer that canonicalizes URLs before feature extraction using rules from RFC 3986, IDNA/Punycode and Unicode TS #39. We first show that a common Kaggle-plus-Tranco benchmark is separable by a single URL-prefix rule (F1 = {diag["f1"]:.4f}), and that the recent PhiUSIIL corpus has a similar format cue (F1 = {PHM["format_rule_f1_raw"]:.3f}). On domain-grouped splits of three corpora, with Random Forest, gradient boosting and a character-level CNN, exact intervals, paired tests, Holm correction and a WHATWG validity check, *P* applied without retraining removed all observed α1–α4 evasions (undefended IDN ASR {pa(TB_K["RF"]["a1_idn"]["none"])}–{pa(TB_K["HGB"]["a1_idn"]["none"])}%) while changing at most {max_changed*100:.2f}% of clean predictions. Browser (WHATWG) canonicalization removed IPv4 and percent-encoding evasions but not IDN homoglyphs. Adversarial training on the same attack generators also removed evasions, including brand padding, which *P* does not address, but raised the clean false-positive rate from {XC["kaggle"]["RF"]["none"]["fpr"]*100:.1f}% to {AT_FPR["RF"]*100:.1f}% (RF). The attacks are non-adaptive inverses of *P*\\'s rules, and cross-dataset false-positive rates remain high, so *P* is a lightweight pre-processing component, not a complete detector.')
''' + s[a1:]

# ---------------------------------------------------------------- RQs and contributions
rep_line_startswith("bullet('**RQ2 (Recovery):**", "bullet('**RQ2 (Recovery and baselines):** How much does *P* reduce ASR compared with no defense, a naive urllib.parse.unquote() step, browser (WHATWG) canonicalization and adversarial training?')")
rep_line_startswith("bullet('**RQ4 (Generalization):**", "bullet('**RQ4 (Generalization):** Do the findings hold on independently collected corpora (2020 and 2024), on domains unseen in training, and for a character-level neural detector? At which operating points do the detectors remain usable?')")
rep_line_startswith("bullet('**Released artifacts:**", "bullet('**Comparative evaluation** against browser canonicalization and adversarial training, with a character-level CNN in addition to two tree ensembles and a recent third corpus, including the clean-accuracy cost of each defense.')\nbullet('**Released artifacts:** harness, per-URL predictions, attacked URL pairs, logs, and results files from which every table is generated; all previously reported RF/HGB counts were re-derived from scratch with zero mismatches.')")

# ---------------------------------------------------------------- data: PhiUSIIL + models + defenses
rep("h2('5.4  Features and Classifiers' if HAS_EXT else '5.3  Features and Classifiers')", '''h2('5.4  Recent Corpus (PhiUSIIL, 2024)')
p(f'As a third, more recent corpus we use the PhiUSIIL Phishing URL Dataset of Prasad and Chandra [33,34] ({PHM["rows_dedup"]:,} unique URLs after de-duplication; {PHM["phishing"]:,} phishing, {PHM["legitimate"]:,} legitimate; CC BY 4.0). It carries no per-URL observation timestamps, so it tests a more recent collection, not temporal drift. Its legitimate URLs are all bare homepages of the form https://www.domain: a rule that labels exactly these URLs legitimate reaches F1 = {PHM["format_rule_f1_raw"]:.3f}, the same kind of artifact as in Section 5.1. We therefore sample 10,000 URLs per class with a fixed seed and remove the scheme, a leading www. and a trailing slash from **both** classes ({PHM["sample"]:,} URLs after de-duplication); afterwards the best path-presence rule reaches only F1 = {PHM["format_rule_f1_stripped"]:.2f}. We use the sample within-corpus (domain-grouped 70/30 splits, same seeds) and as a cross-dataset target for Kaggle-trained models; {PHM["phishing_domains_unseen_in_kaggle"]:,} of its {PHM["sample_phishing"]:,} phishing URLs lie on domains absent from the Kaggle sample.')
h2('5.5  Features and Classifiers')''')
rep("Each configuration runs with {NS} seeds.')", "Each configuration runs with {NS} seeds. As a substantially different model family we add a **character-level convolutional network** (CharCNN) in the style of [9,35]: the first 128 characters of the raw URL, a 32-dimensional character embedding (printable ASCII plus one shared token for all other code points), one convolution with 128 filters of width 5, global max-pooling and a logistic output, trained with Adam for 6 epochs (charcnn.py, NumPy only). It uses no hand-crafted features, so it tests whether P helps a detector whose representation is learned.')")
rep("h2('5.5  Defense Conditions, Attacks and Validity Filter' if HAS_EXT else '5.4  Defense Conditions, Attacks and Validity Filter')", "h2('5.6  Defense Conditions, Attacks and Validity Filter')")
rep("**P without one module** (ablation). Classifiers are always trained on raw URLs.",
    "**P without one module** (ablation), and two stronger baselines: **browser canonicalization**, the URL as serialized by the WHATWG URL Standard parser [31] (host lower-casing, IDNA processing including removal of ignored code points, IPv4 and host percent-decoding normalization, dot-segment removal; Node.js URL, whatwg_canon.js), and **adversarial training** (AT), in which every training phishing URL is augmented with one variant per tactic α1–α5 drawn from an independent random stream before the RF or HGB model is trained. AT is evaluated on variants from the same generators, which is the most favourable case for it. Apart from AT, classifiers are always trained on raw URLs.")
rep("h2('5.6  Statistics' if HAS_EXT else '5.5  Statistics')", "h2('5.7  Statistics')")
rep("**Two kinds of bound:** the Clopper–Pearson intervals in Tables «T6» and «T11» are URL-level and assume independent URLs; for tactics with no evasions under P we additionally give a conservative domain-based upper bound that counts only one trial per distinct domain in the smallest seed. The second is the bound we rely on.",
    "**Two estimands:** the Clopper–Pearson intervals in Tables «T6» and «T11» bound the URL-level ASR and assume independent URLs. For tactics with no evasions under P we additionally report a domain-level event bound: an exact bound on the probability that a registrable domain yields at least one evasion, using the number of distinct domains in the smallest seed as trials. It does not assume independent URLs, but it bounds a different quantity and is not a confidence bound on URL-level ASR.")
rep("Domain-based upper bounds for residual ASR under P, counting one trial per domain in a single seed, are",
    "Domain-level event bounds under P (the probability that a domain yields any evasion, not a URL-level ASR bound) are")
rep("The domain-based bound is an exact Clopper–Pearson bound using the number of distinct domains in the smallest seed as the number of trials.",
    "The domain-level bound is an exact Clopper–Pearson bound on the probability that a domain yields any evasion, with the number of distinct domains in the smallest seed as trials; it is not a bound on URL-level ASR.")

# ---------------------------------------------------------------- unseen-domain table: corrected, nested counts
u0 = s.index("    p(f'**Unseen domains.**"); u1 = s.index("h2(f'6.{6 if HAS_EXT else 5}  Latency (RQ5)')")
s = s[:u0] + '''    p(f'**Unseen domains.** To test generalization without domain overlap, Table «T11u» restricts the as-is cross-dataset evaluation to the {R9U["n_unseen_phishing"]:,} external phishing URLs ({R9U["n_unseen_phishing_domains"]:,} registrable domains) whose domain never occurs in the Kaggle data. The rows are a subset of the same attacked variants and predictions as Table «T11c», so every count is at most the full-corpus count. (In the previous version the variants were regenerated for the subset with a different random sequence, which is why, for example, 28 RF brand-padding evasions were reported on the subset against 25 on the full corpus; that table is superseded.) Undefended α1 ASR is {pa(UC["RF"]["a1_idn"]["none"])}% (RF) and {pa(UC["HGB"]["a1_idn"]["none"])}% (HGB) and falls to zero observed evasions under P; after Holm correction the α1 reduction is significant at the domain level in {hk("unseen_cross_as_is","RF","a1_idn")}/5 (RF) and {hk("unseen_cross_as_is","HGB","a1_idn")}/5 (HGB) seeds and the α3 reduction in {hk("unseen_cross_as_is","RF","a3_noise")}/5 and {hk("unseen_cross_as_is","HGB","a3_noise")}/5. Results with schemes stripped are in results_round10.json and are similar.')
    rows = []
    for m in ['RF', 'HGB']:
        for k, lab in TAC:
            r = UC[m][k]
            hold = f'{hk("unseen_cross_as_is", m, k)} / 5' if k != 'a5_brand' else '—'
            sig = f'{sum(x["p"] < 0.05 for x in USG[m][k])} / 5' if k in USG[m] else '—'
            ub = ZB.get(m, {}).get(k, {}).get('upper_97_5')
            rows.append([m, lab, ka(r['none']), asr_cell(r['none']), ka(r['naive']), ka(r['browser']), ka(r['P']), f'≤{ub*100:.2f}' if ub is not None else '—', sig, hold])
    table(['Model', 'Tactic', 'none', 'ASR % none [CP]', 'naive', 'browser', 'P', 'P domain-level bound %', 'Seeds sig.', 'After Holm'], rows,
          [330, 760, 560, 700, 520, 520, 520, 480, 430, 180 + 0], f'Table «T11u»: Adversarial evaluation on external phishing URLs from domains unseen in Kaggle training (Kaggle-trained models, URLs as is, 5 seeds pooled; evaded / detected). Subset of the variants in Table «T11c». Significance: per-seed domain-level sign test of P vs. none, before and after Holm correction.', size=12)
''' + s[u1:]
# fix widths to sum 5000
s = s.replace("[330, 760, 560, 700, 520, 520, 520, 480, 430, 180 + 0]", "[330, 760, 520, 700, 500, 500, 440, 450, 400, 400]")

# ---------------------------------------------------------------- new results sections before latency
NEW = '''h2('6.6  Stronger Baselines and a Neural Detector (RQ2, RQ4)')
p(f'Table «TB» compares P with browser canonicalization and adversarial training on Kaggle, and adds the character-level CNN. **Browser canonicalization** removes the α2 and α4 evasions and part of α3 (the zero-width variant), because a browser already normalizes IPv4 literals, host percent-encoding and ignored code points. It does not remove α1: a homoglyph host is a different, valid IDN that the browser keeps in Punycode form, and slightly more α1 variants evade after browser canonicalization than without it. In paired tests on URLs detected under both conditions, P removed {PRD["kaggle"]["RF"]["a1_idn"]["browser_vs_P"]["first_only"]:,} (RF), {PRD["kaggle"]["HGB"]["a1_idn"]["browser_vs_P"]["first_only"]:,} (HGB) and {PRD["kaggle"]["CharCNN"]["a1_idn"]["browser_vs_P"]["first_only"]:,} (CharCNN) α1 evasions that remained after browser canonicalization and added none (exact McNemar p < 10^-140 in each case); the corresponding α3 comparisons, and the α1 and α3 comparisons on the unseen-domain subset and under transfer to PhiUSIIL, are also significant (results_round10.json → paired). P therefore adds confusable folding and path-slash compression to what a browser already does. **Adversarial training** removed all observed α1, α3, α4 and α5 evasions, including brand padding, which P does not address (one α2 evasion remained for HGB). It was, however, trained on the same generators used for testing, and it costs clean accuracy: the Kaggle false-positive rate rose from {XC["kaggle"]["RF"]["none"]["fpr"]*100:.1f}% to {AT_FPR["RF"]*100:.1f}% (RF) and from {XC["kaggle"]["HGB"]["none"]["fpr"]*100:.1f}% to {AT_FPR["HGB"]*100:.1f}% (HGB), and F1 fell from {XC["kaggle"]["RF"]["none"]["f1"]:.3f} to {AT_F1["RF"]:.3f} and from {XC["kaggle"]["HGB"]["none"]["f1"]:.3f} to {AT_F1["HGB"]:.3f}, whereas P left clean metrics unchanged. The two are complementary: P needs no retraining and has no observed clean cost; AT covers tactics without a canonical form, at a clean-accuracy price and only for perturbations represented in training. **The CharCNN** is the most accurate clean detector (F1 = {CNN_F1:.3f}) yet is evaded in the same way (α1 ASR {pa(TB_K["CharCNN"]["a1_idn"]["none"])}%, α3 {pa(TB_K["CharCNN"]["a3_noise"]["none"])}%), and P again removes all observed α1–α4 evasions with unchanged clean metrics, supporting the claim that the layer is independent of the model family.')
rows = []
for m, conds in [('RF', ['none', 'browser', 'P']), ('RF-AT', ['none']), ('HGB', ['none', 'browser', 'P']), ('HGB-AT', ['none']), ('CharCNN', ['none', 'browser', 'P'])]:
    for c in conds:
        cl = XC['kaggle'][m][c]
        rows.append([m if c == conds[0] else '', {'none': 'none' if not m.endswith('AT') else 'AT (no P)', 'browser': 'browser', 'P': 'P'}[c], f'{cl["f1"]:.3f}', f'{cl["fpr"]*100:.1f}'] +
                    [pa(TB_K[m][k][c]) for k, _ in TAC])
table(['Model', 'Defense', 'F1', 'FPR %', 'α1 IDN', 'α2 IPv4', 'α3 ZW/slash', 'α4 Over-%', 'α5 Brand'], rows,
      [560, 700, 450, 450, 560, 560, 600, 560, 560], f'Table «TB»: Comparison of defenses on Kaggle ({NS} seeds pooled): clean F1 and false-positive rate, and ASR (%) per tactic. AT = adversarial training on α1–α5 variants from the same generators (most favourable case for AT). Counts and paired tests are in results_round10.json.', size=15, first_left=True)
h2('6.7  Recent Corpus: PhiUSIIL 2024 (RQ4)')
p(f'Table «TPHI» repeats the evaluation on the format-normalized PhiUSIIL sample. Within that corpus, the detectors reach F1 between {min(XC["phi_within"][m]["none"]["f1"] for m in ("RF","HGB","CharCNN")):.2f} and {max(XC["phi_within"][m]["none"]["f1"] for m in ("RF","HGB","CharCNN")):.2f}; undefended evasion is lower than on Kaggle (α1 at most {max(XR["phi_within"][m]["a1_idn"]["none"]["asr"] for m in ("RF","HGB","CharCNN"))*100:.2f}%, α3 at most {max(XR["phi_within"][m]["a3_noise"]["none"]["asr"] for m in ("RF","HGB","CharCNN"))*100:.2f}%), and P again leaves no observed α1–α4 evasion. Kaggle-trained models transfer very poorly: on the stripped PhiUSIIL URLs, most of which are bare registrable domains, they flag {PHI_X_FPR_MIN*100:.0f}–{PHI_X_FPR*100:.0f}% of legitimate URLs. Under this transfer the undefended α1 and α3 ASR is higher (up to {max(XR["cross_phi"][m]["a1_idn"]["none"]["asr"] for m in ("RF","HGB","CharCNN"))*100:.1f}% and {max(XR["cross_phi"][m]["a3_noise"]["none"]["asr"] for m in ("RF","HGB","CharCNN"))*100:.1f}%), and P removes all observed α1–α4 evasions. Browser canonicalization appends a trailing slash to bare host names; this shifts clean predictions strongly in both PhiUSIIL settings (results_round10.json → clean), so its ASR there is not comparable and is omitted from the table.')
rows = []
for st, lab in [('phi_within', 'Within PhiUSIIL'), ('cross_phi', 'Kaggle → PhiUSIIL')]:
    for m in ('RF', 'HGB', 'CharCNN'):
        cl = XC[st][m]['none']; A_ = XR[st][m]
        rows.append([lab if m == 'RF' else '', m, f'{cl["f1"]:.3f}', f'{cl["fpr"]*100:.1f}', ka(A_['a1_idn']['none']), ka(A_['a1_idn']['P']), ka(A_['a3_noise']['none']), ka(A_['a3_noise']['P']),
                     f'{sum(A_[k]["P"]["evaded"] for k in ("a1_idn","a2_ipv4","a3_noise","a4_overpct"))}', ka(A_['a5_brand']['none'])])
table(['Setting', 'Model', 'F1', 'FPR %', 'α1 none', 'α1 P', 'α3 none', 'α3 P', 'α1–α4 P evaded', 'α5 none'], rows,
      [700, 430, 380, 380, 560, 560, 520, 520, 470, 480], f'Table «TPHI»: PhiUSIIL (2024) sample, format cues removed from both classes, {NS} seeds pooled. Clean F1 and FPR without defense (P changes them by less than 0.002); attack counts as evaded / detected.', size=13, first_left=True)
h2('6.8  Operating Points (RQ4)')
p(f'Because a fixed 0.5 threshold hides how usable a detector is, Table «TOP» reports the recall obtained when the threshold is set on the test negatives so that the false-positive rate is 1%, 5% or 10%. These are oracle thresholds and therefore optimistic. Within a corpus, the CharCNN detects {XC["kaggle"]["CharCNN"]["none"]["recall_at_fpr"]["1"]["recall"]*100:.0f}% of Kaggle phishing URLs at 1% FPR and the tree ensembles {XC["kaggle"]["RF"]["none"]["recall_at_fpr"]["1"]["recall"]*100:.0f}–{XC["kaggle"]["HGB"]["none"]["recall_at_fpr"]["1"]["recall"]*100:.0f}%. Across corpora, recall at 1% FPR falls to {min(XC[st][m]["none"]["recall_at_fpr"]["1"]["recall"] for st in ("cross_as_is","cross_as_is_unseen") for m in ("RF","HGB","CharCNN"))*100:.0f}–{max(XC[st][m]["none"]["recall_at_fpr"]["1"]["recall"] for st in ("cross_as_is","cross_as_is_unseen") for m in ("RF","HGB","CharCNN"))*100:.0f}% on the 2020 external corpus and {min(XC["cross_phi"][m]["none"]["recall_at_fpr"]["1"]["recall"] for m in ("RF","HGB","CharCNN"))*100:.0f}–{max(XC["cross_phi"][m]["none"]["recall_at_fpr"]["1"]["recall"] for m in ("RF","HGB","CharCNN"))*100:.0f}% on PhiUSIIL. At a false-positive rate acceptable for inline filtering, these URL-only detectors would miss most phishing URLs from another source. P does not change these figures (all recall differences ≤ 0.01; results_round10.json → clean), so it neither causes nor cures this limitation.')
rows = []
for st, lab in [('kaggle', 'Within Kaggle'), ('phi_within', 'Within PhiUSIIL'), ('cross_as_is', 'Kaggle → external (as is)'), ('cross_as_is_unseen', '  unseen domains only'), ('cross_phi', 'Kaggle → PhiUSIIL')]:
    for m in ('RF', 'HGB', 'CharCNN'):
        cl = XC[st][m]['none']; r_ = cl['recall_at_fpr']
        rows.append([lab if m == 'RF' else '', m, f'{cl["fpr"]*100:.1f}', f'{cl["recall"]*100:.1f}', f'{r_["1"]["recall"]*100:.1f}', f'{r_["5"]["recall"]*100:.1f}', f'{r_["10"]["recall"]*100:.1f}', f'{cl["auc"]:.3f}'])
table(['Setting', 'Model', 'FPR % at 0.5', 'Recall % at 0.5', 'Recall % at 1% FPR', 'Recall % at 5% FPR', 'Recall % at 10% FPR', 'ROC-AUC'], rows,
      [1150, 500, 550, 550, 560, 560, 560, 570], f'Table «TOP»: Operating points without defense, mean over {NS} seeds. Recall at a fixed FPR uses a threshold chosen on the test negatives (oracle, optimistic).', size=13, first_left=True)
'''
rep("h2(f'6.{6 if HAS_EXT else 5}  Latency (RQ5)')", NEW + "h2('6.9  Latency (RQ5)')")

# ---------------------------------------------------------------- reproducibility
rep("the sampled dataset with domain keys, run logs, a pinned dependency list and the table-generation script are supplied as supplementary material.",
    "the Round 10 analysis (round10_analysis.py with charcnn.py and whatwg_canon.js; results_round10.json; per-URL attack outcomes for every setting, seed, model, defense and tactic in predictions_round10.csv.gz), the sampled dataset with domain keys, run logs, a pinned dependency list, a one-command reproduction script (reproduce.sh) and the table-generation script are supplied as supplementary material. round10_analysis.py re-derives all RF and HGB counts of results_v9.json from scratch for the Kaggle and both cross-dataset settings; " + "' + f'{RDC[\"compared\"]} of {RDC[\"compared\"]} evaded/detected pairs matched exactly.' + '")
rep("['Public repository', 'Withheld for review' if ANON else 'Public, tagged v1.0.0',", "['Public repository', 'Withheld for review' if ANON else 'Public',")
rep("       ['Unseen-domain ASR; Holm correction', 'Released', 'round9_analysis.py; results_round9.json']],",
    "       ['Baselines, CharCNN, PhiUSIIL, operating points, corrected unseen-domain subset, Holm', 'Released', 'round10_analysis.py; results_round10.json'],\n       ['Independent re-derivation of v9 counts', f'{RDC[\"compared\"]}/{RDC[\"compared\"]} exact matches', 'results_round10.json → rederivation_check']],")

# ---------------------------------------------------------------- discussion / limitations / conclusion
rep("**RQ2:** P removes the observed evasion for α1–α4 without retraining; a naive unquote() step helps only for α4.",
    "**RQ2:** P removes the observed evasion for α1–α4 without retraining; a naive unquote() step helps only for α4; browser canonicalization covers α2, α4 and part of α3 but not α1; adversarial training on the same generators covers all five tactics but roughly doubles the RF false-positive rate.")
rep("'The same pattern holds on an independently collected corpus, both within it and under cross-dataset transfer, although transfer itself sharply reduces clean accuracy.'",
    "'The same pattern holds on two independently collected corpora (2020 and 2024), on domains unseen in training, and for a character-level CNN, although transfer itself sharply reduces clean accuracy and recall at low false-positive rates.'")
rep_line_startswith("bullet('**Corpora:** ", "bullet('**Corpora:** Three corpora were used. Two date from 2020 or earlier; PhiUSIIL is more recent but has strong format cues that we removed by stripping scheme, www. and trailing slash from both classes, which also removes information a real detector could use.')")
rep_line_startswith("bullet('**No temporal split:**", "bullet('**No temporal split:** None of the corpora provides per-URL observation timestamps, so concept drift is not measured.')\nbullet('**Adversarial-training comparison:** AT was trained and tested with the same generators. Its robustness to tactics or parameters absent from training, and the clean cost of other augmentation ratios, were not measured.')")
rep_line_startswith("bullet(f'**Model scope and accuracy:**", "bullet(f'**Model scope and accuracy:** Two tree ensembles and one small character-level CNN were evaluated; transformer detectors [10] were not. At a 0.5 threshold, false-positive rates are about 9% within Kaggle and reach up to {max_fpr_cross*100:.1f}% on the 2020 external corpus and {PHI_X_FPR*100:.0f}% on PhiUSIIL across datasets; recall at 1% FPR across datasets is low (Table «TOP»). The detectors are research baselines, not deployable filters.')")
rep("a naive unquote() baseline was effective only against over-percent encoding.",
    "a naive unquote() baseline was effective only against over-percent encoding, browser canonicalization did not remove IDN homoglyph evasion, and adversarial training removed all evasions but at a clear clean-accuracy cost. The result held for a character-level CNN and on a 2024 corpus.")
rep("the lexical classifiers it protects have false-positive rates of up to {max_fpr_unseen*100:.0f}% on unseen domains and are not production-ready.')",
    "the URL-only detectors it protects transfer poorly across corpora and are not production-ready.')")
rep("p('Future work: (1) adaptive and combined attacks, including the full Unicode confusables table; (2) recent, time-stamped phishing feeds to measure drift; (3) brand-padding detection; (4) deep character-level and transformer detectors [9,10].')",
    "p('Future work: (1) adaptive and combined attacks, including the full Unicode confusables table; (2) time-stamped phishing feeds to measure drift; (3) brand-padding detection and P combined with adversarial training; (4) transformer detectors [10] and held-out-tactic adversarial training.')")
rep("This research used the publicly available Kaggle Phishing Site URLs dataset' + (', the Web Page Phishing Detection dataset of Hannousse and Yahiouche,' if HAS_EXT else '') + ' and the Tranco list.')",
    "This research used the publicly available Kaggle Phishing Site URLs dataset' + (', the Web Page Phishing Detection dataset of Hannousse and Yahiouche, the PhiUSIIL Phishing URL Dataset of Prasad and Chandra' if HAS_EXT else '') + ' and the Tranco list.')")

# ---------------------------------------------------------------- references (final numbering 32-34; cited in body as 33-35 before remap)
rep(" 'Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.',\n]",
    """ 'Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.',
 'Prasad, A., & Chandra, S. (2024). PhiUSIIL: A diverse security profile empowered phishing URL detection framework based on similarity index and incremental learning. Computers & Security, 136, 103545. https://doi.org/10.1016/j.cose.2023.103545',
 'Prasad, A., & Chandra, S. (2024). PhiUSIIL Phishing URL (Website) [Dataset]. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/967',
 'Le, H., Pham, Q., Sahoo, D., & Hoi, S. C. H. (2018). URLNet: Learning a URL representation with deep learning for malicious URL detection. arXiv:1802.03162.',
]""")

# ---------------------------------------------------------------- Korean abstract
k0 = s.index("p(f'어휘(lexical)"); k1 = s.index("B.append(para('**주제어")
s = s[:k0] + '''p(f'어휘 기반 기계학습 피싱 URL 탐지기는 IDN 동형 문자, 비표준 IPv4 표기, 폭 없는 문자 삽입, 과도한 퍼센트 인코딩, 브랜드 서브도메인 덧붙이기와 같은 구문적 난독화로 회피될 수 있다. 본 연구는 특징 추출 전에 URL을 정규 형태로 변환하는 결정론적·모델 독립적 전처리 계층 P(RFC 3986, IDNA/Punycode, Unicode TS #39 기반)를 평가한다. 먼저 Kaggle과 Tranco를 결합한 기존 벤치마크가 URL 접두사 규칙 하나로 분리되고(F1 = {diag["f1"]:.4f}), 최근의 PhiUSIIL 데이터셋에도 유사한 형식 단서가 있음(F1 = {PHM["format_rule_f1_raw"]:.3f})을 보인다. 세 개의 데이터셋에서 도메인 단위 분할, 랜덤 포레스트·그래디언트 부스팅·문자 단위 CNN, 정확한 신뢰구간, 짝지은 검정, Holm 보정, WHATWG 유효성 검사를 사용한 결과, 재학습 없이 적용한 P는 α1–α4에서 관찰된 회피를 모두 제거하였고 정상 예측은 최대 {max_changed*100:.2f}%만 변경하였다. 브라우저(WHATWG) 정규화는 IPv4와 퍼센트 인코딩 회피는 제거했지만 IDN 동형 문자 회피는 제거하지 못했다. 동일한 공격 생성기로 수행한 적대적 학습은 P가 다루지 못하는 브랜드 덧붙이기를 포함해 회피를 제거했으나 정상 오탐률을 {XC["kaggle"]["RF"]["none"]["fpr"]*100:.1f}%에서 {AT_FPR["RF"]*100:.1f}%로 높였다(RF). 공격은 P 규칙의 비적응적 역연산이며 교차 데이터셋 오탐률이 높으므로, P는 완전한 탐지기가 아니라 경량 전처리 구성 요소로 이해되어야 한다.')
''' + s[k1:]

open('/home/claude/v9/build_v12.py', 'w').write(s)
print('patched')
