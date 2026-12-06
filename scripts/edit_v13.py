s = open('/home/claude/v9/build_v13.py').read()
def rep(a, b):
    global s
    assert a in s, a[:80]; s = s.replace(a, b, 1)
rep("DST = '/home/claude/v9/unpacked_v12'", "DST = '/home/claude/v9/unpacked_v13'")
rep("RDC = RX['rederivation_check']", """RDC = RX['rederivation_check']
R11 = json.load(open('/home/claude/v9/results/results_round11.json')); A11 = R11['asr']; G11 = R11['guard']
def r11(m, a, c):
    d = A11[m][a].get(c); return '—' if d is None else f'{d["asr"]*100:.2f}'
def r11rng(a, c): v = [A11[m][a][c]['asr'] * 100 for m in ('RF', 'HGB', 'CharCNN')]; return f'{min(v):.2f}–{max(v):.2f}'""")
# abstract
rep("The attacks are non-adaptive inverses of *P*\\'s rules, and cross-dataset false-positive rates remain high, so *P* is a lightweight pre-processing component, not a complete detector.')",
    "An adaptive attacker using look-alike characters outside *P*\\'s table still evaded it (RF ASR {r11(\"RF\",\"a1A_adaptive\",\"P\")}% vs. {r11(\"RF\",\"a1A_adaptive\",\"none\")}% undefended); a host-script check on *P*\\'s output removed these evasions while flagging {G11[\"latin_ext_or_mixed\"][\"benign_flagged\"]} of {G11[\"latin_ext_or_mixed\"][\"benign\"]:,} benign URLs, whereas adversarial training did not transfer to a held-out tactic family. Cross-dataset false-positive rates remain high, so *P* is a lightweight pre-processing component, not a complete detector.')")
NEW = '''h2('6.9  Beyond P\\'s Rules: Adaptive and Combined Attacks')
p(f'Because the main attacks are inverses of P\\'s rules, zero residual ASR there is partly expected by construction. We therefore evaluated three harder settings on the same Kaggle splits (round11_analysis.py, round11b_guard.py; Tables «TADA» and «THELD»). **Adaptive homoglyphs (α1A).** An attacker who knows P\\'s 18-entry table substitutes only look-alikes outside it (U+0251, U+0261, U+0131, U+04CF, U+0578, U+0585, U+057D, U+03BA). P then no longer restores the host: RF ASR falls only from {r11("RF","a1A_adaptive","none")}% to {r11("RF","a1A_adaptive","P")}% and HGB from {r11("HGB","a1A_adaptive","none")}% to {r11("HGB","a1A_adaptive","P")}%, and for the CharCNN it rises from {r11("CharCNN","a1A_adaptive","none")}% to {r11("CharCNN","a1A_adaptive","P")}%, because decoding Punycode into rare Unicode characters removes the xn-- token the model associates with phishing. A guard on the host of P\\'s output that flags only mixed scripts (the UTS #39 single-script test) misses look-alikes that are themselves Latin and leaves {r11rng("a1A_adaptive","P+guard_mixed_script")}% ASR; flagging mixed scripts or any non-ASCII Latin letter removed all observed α1A evasions for all three models while flagging {G11["latin_ext_or_mixed"]["benign_flagged"]} of {G11["latin_ext_or_mixed"]["benign"]:,} benign test URLs. This rule leaves single-script non-Latin IDNs (e.g. Hangul) unflagged but would flag legitimate Latin IDNs with diacritics, which are rare in our corpora but not in all deployments. **Combined tactics.** For α1+α3, α1+α4, α4+α3 and α2+α3, P\\'s fixpoint iteration restores the canonical form and no evasion was observed for any model; for α5+α1 the residual ASR under P ({r11rng("c_a5+a1","P")}%) is that of brand padding alone. **Held-out-tactic adversarial training.** AT on all five tactics also removed the α1A evasions, so it generalizes within the homoglyph family; with a family held out it did not: without α1, HGB-AT reached {r11("HGB-AT-no-a1","a1_idn","none")}% α1 ASR, above the undefended {r11("HGB","a1_idn","none")}%, and without α3 RF-AT and HGB-AT kept {r11("RF-AT-no-a3","a3_noise","none")}% and {r11("HGB-AT-no-a3","a3_noise","none")}% α3 ASR. P fails on characters missing from its rules, AT on tactic families missing from its training data.')
AK = [('a1A_adaptive', 'α1A'), ('c_a1A+a3', 'α1A+α3'), ('c_a1+a3', 'α1+α3'), ('c_a1+a4', 'α1+α4'), ('c_a4+a3', 'α4+α3'), ('c_a2+a3', 'α2+α3'), ('c_a5+a1', 'α5+α1')]
rows = []
for m in ('RF', 'HGB', 'CharCNN'):
    for i, (c, lab) in enumerate([('none', 'none'), ('browser', 'browser'), ('P', 'P'), ('P+guard_mixed_script', 'P + mixed-script guard'), ('P+guard_latin_ext_or_mixed', 'P + script guard'), ('P+guard_non_ascii', 'P + non-ASCII guard')]):
        rows.append([m if i == 0 else '', lab] + [r11(m, a, c) for a, _ in AK])
table(['Model', 'Defense'] + [l for _, l in AK], rows, [500, 1060, 490, 490, 490, 490, 490, 490, 500],
      f'Table «TADA»: Attacks beyond P\\'s rules (Kaggle, 5 seeds pooled; ASR %). α1A uses only look-alikes outside P\\'s table; combined attacks apply two tactics in sequence. Guards inspect the host of P(u): mixed scripts; mixed scripts or a non-ASCII Latin letter (script guard); any non-ASCII letter. They flagged {G11["mixed_script"]["benign_flagged"]}, {G11["latin_ext_or_mixed"]["benign_flagged"]} and {G11["non_ascii"]["benign_flagged"]} of {G11["non_ascii"]["benign"]:,} benign test URLs.', size=13, first_left=True)
rows = []
for b in ('RF', 'HGB'):
    for i, (m, c, lab) in enumerate([(b, 'none', 'no defense'), (b, 'P', 'P (no retraining)'), (f'{b}-AT-all', 'none', 'AT, all α1–α5'), (f'{b}-AT-no-a1', 'none', 'AT without α1'), (f'{b}-AT-no-a3', 'none', 'AT without α3')]):
        rows.append([b if i == 0 else '', lab, f'{R11["clean"][m][c]["fpr"]*100:.1f}'] + [r11(m, a, c) for a in ('a1_idn', 'a3_noise', 'a1A_adaptive')])
table(['Model', 'Defense', 'FPR %', 'α1 ASR %', 'α3 ASR %', 'α1A ASR %'], rows, [600, 1400, 700, 760, 760, 780],
      'Table «THELD»: Held-out-tactic adversarial training (Kaggle, 5 seeds).', size=15, first_left=True)
h2('6.10  Latency (RQ5)')'''
rep("h2('6.9  Latency (RQ5)')", NEW)
rep("bullet('**Adversarial-training comparison:** AT was trained and tested with the same generators. Its robustness to tactics or parameters absent from training, and the clean cost of other augmentation ratios, were not measured.')",
    "bullet('**Adversarial-training comparison:** one augmentation ratio was tested, and held-out-tactic AT only for α1 and α3 (Section 6.9).')")
open('/home/claude/v9/build_v13.py', 'w').write(s)
print('ok')
