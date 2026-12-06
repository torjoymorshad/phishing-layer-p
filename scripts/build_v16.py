"""Build paper v8 document.xml from results_v8.json (no hand-typed result numbers)."""
import json, re, shutil, os
from html import escape
from PIL import Image

SRC = '/home/claude/work/unpacked4'
DST = '/home/claude/v9/unpacked_v16' + ('_anon' if os.environ.get('ANON') == '1' else '')
R8 = json.load(open('/home/claude/v8/results/results_v8.json'))
R = json.load(open('/home/claude/v9/results/results_v9.json'))
R['meta']['n_boot'] = R['meta']['n_boot']

if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC, DST)
shutil.copy('/home/claude/v9/fig/fig2_pipeline_v15.png', DST + '/word/media/1565efc2334b43f74ed2dd413e5881ec3f6ed0ac.png')
shutil.copy('/home/claude/v9/fig/fig3_protocol.png', DST + '/word/media/c7e1bc687af89bd534df344e6e6554069a684cd0.png')

FONT = '<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>'

def runs(text, size=24, color='1f2937', base_b=False, base_i=False):
    """**bold**, *italic* inline markup -> w:r elements."""
    out = []
    for part in re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*)', text):
        if not part: continue
        b, i, t = base_b, base_i, part
        if part.startswith('**'): b, t = True, part[2:-2]
        elif part.startswith('*'): i, t = True, part[1:-1]
        rpr = FONT + ('<w:b/><w:bCs/>' if b else '') + ('<w:i/><w:iCs/>' if i else '') + \
              f'<w:color w:val="{color}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(t, quote=False)}</w:t></w:r>')
    return ''.join(out)

def para(text, ppr, **kw): return f'<w:p><w:pPr>{ppr}</w:pPr>{runs(text, **kw)}</w:p>'
B = []
def title(t): B.append(para(t, '<w:spacing w:after="60" w:before="120"/><w:jc w:val="center"/>', size=34, color='1d4e89', base_b=True))
def center(t, size=24, color='1f2937', b=False, i=False, after=40):
    B.append(para(t, f'<w:spacing w:after="{after}"/><w:jc w:val="center"/>', size=size, color=color, base_b=b, base_i=i))
def rule(): B.append('<w:p><w:pPr><w:pBdr><w:bottom w:val="single" w:color="4472c4" w:sz="8"/></w:pBdr><w:spacing w:after="120"/></w:pPr></w:p>')
def h1(t): B.append(para(t, '<w:keepNext/><w:pBdr><w:bottom w:val="single" w:color="d0d8e8" w:sz="4"/></w:pBdr><w:spacing w:after="140" w:before="300"/>', size=28, color='1d4e89', base_b=True))
def h2(t): B.append(para(t, '<w:keepNext/><w:spacing w:after="80" w:before="180"/>', size=24, color='2c5f9e', base_b=True))
def h3(t): B.append(para(t, '<w:keepNext/><w:spacing w:after="60" w:before="140"/>', size=24, base_b=True, base_i=True))
def p(t): B.append(para(t, '<w:spacing w:after="100"/><w:jc w:val="both"/>'))
def bullet(t): B.append(para(t, '<w:pStyle w:val="ListParagraph"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="70"/><w:ind w:left="360"/><w:jc w:val="both"/>'))
def callout(label, t, kind='blue'):
    if kind == 'blue': bd, lc, fill, c1, c2 = '9db8df', '1d4e89', 'e8f0fb', '0d2b5e', '0d2b5e'
    else: bd, lc, fill, c1, c2 = 'e6c88a', 'e6881a', 'fff3e0', '7b3400', '3d1a00'
    ppr = (f'<w:pBdr><w:top w:val="single" w:color="{bd}" w:sz="2"/><w:left w:val="single" w:color="{lc}" w:sz="14"/>'
           f'<w:bottom w:val="single" w:color="{bd}" w:sz="2"/></w:pBdr><w:shd w:fill="{fill}" w:val="clear"/>'
           f'<w:spacing w:after="140" w:before="80"/><w:ind w:left="300" w:right="300"/><w:jc w:val="both"/>')
    B.append(f'<w:p><w:pPr>{ppr}</w:pPr>{runs(label + "  ", 20, c1, base_b=True)}{runs(t, 20, c2)}</w:p>')
def caption(t): B.append(para(t, '<w:keepLines/><w:spacing w:after="180" w:before="60"/><w:jc w:val="center"/>', size=20, color='555555', base_i=True))
def ref(t): B.append(para(t, '<w:spacing w:after="70"/><w:ind w:left="431" w:hanging="431"/>', size=20))

def table(headers, rows, widths, cap, size=19, first_left=False):
    """widths in fiftieths of a percent (sum 5000)."""
    assert sum(widths) == 5000, widths
    grid = ''.join(f'<w:gridCol w:w="{int(9360 * w / 5000)}"/>' for w in widths)
    def cell(t, w, head, j, keep=True):
        fill = 'dbe5f1' if head else 'FFFFFF'
        jc = 'left' if (first_left and j == 0 and not head) else 'center'
        return (f'<w:tc><w:tcPr><w:tcW w:type="pct" w:w="{w}"/><w:shd w:fill="{fill}" w:val="clear"/>'
                f'<w:tcMar><w:top w:w="30" w:type="dxa"/><w:bottom w:w="30" w:type="dxa"/></w:tcMar></w:tcPr>'
                f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="0"/><w:jc w:val="{jc}"/></w:pPr>{runs(str(t), size, base_b=head)}</w:p></w:tc>')
    trs = ['<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' + ''.join(cell(h, w, True, j) for j, (h, w) in enumerate(zip(headers, widths))) + '</w:tr>']
    for ri, r in enumerate(rows):
        trs.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' + ''.join(cell(c, w, False, j, True) for j, (c, w) in enumerate(zip(r, widths))) + '</w:tr>')
    B.append('<w:tbl><w:tblPr><w:tblW w:type="pct" w:w="5000"/><w:tblBorders><w:top w:val="single" w:color="4472c4" w:sz="6"/>'
             '<w:left w:val="none"/><w:bottom w:val="single" w:color="4472c4" w:sz="6"/><w:right w:val="none"/>'
             '<w:insideH w:val="single" w:color="auto" w:sz="4"/><w:insideV w:val="single" w:color="auto" w:sz="4"/>'
             f'</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{"".join(trs)}</w:tbl>')
    caption(cap)

_img_id = [10]
def image(rid, path, width_in, cap):
    w, h = Image.open(path).size
    cx = int(width_in * 914400); cy = int(cx * h / w); _img_id[0] += 1; i = _img_id[0]
    B.append(f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="40" w:before="120"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
             f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent t="0" r="0" b="0" l="0"/>'
             f'<wp:docPr id="{i}" name="Figure {i}" descr="{escape(cap)}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
             f'<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
             f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{i}" name="fig{i}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
             f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
             f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
             f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    caption(cap)

# ------------------------------------------------------------------ numbers
pc = lambda x: f'{x*100:.2f}'

# ------------------------------------------------------------------ numbers (v9)
pc = lambda x: f'{x*100:.2f}'
K = R['kaggle']; C = K['clean']; A = K['asr']; PR = K['paired']; S = R['splits']; NS = len(S)
R10 = json.load(open('/home/claude/v9/results/results_round8.json'))
R9U = json.load(open('/home/claude/v9/results/results_round9.json'))
ANON = os.environ.get('ANON') == '1'
COMMIT = os.environ.get('COMMIT', '02bda35')
REPO = ('[repository withheld for double-blind review; identical artifacts are provided as anonymized supplementary material]' if ANON else f'https://github.com/torjoymorshad/phishing-layer-p (commit {COMMIT})')
L = R10['latency_ms']; EQ = R['functional_equivalence']; VF = R['validity_filter']
fmt = R8['meta']['format_stats']; diag = R8['diagnostic']['v7_design_one_rule_classifier']
HAS_EXT = 'within_external' in R
def cm(c, k, nd=3, s=1, src=None):
    d = (src or C)[c][k]; return f'{d["mean"]*s:.{nd}f} ({d["lo"]*s:.{nd}f}, {d["hi"]*s:.{nd}f})'
def asr_cell(d): return f'{d["asr"]*100:.2f} [{d["cp_lo"]*100:.2f}, {d["cp_hi"]*100:.2f}]'
def kn(d): return f'{d["evaded"]:,} / {d["detected"]:,}'
def pfmt(p):
    if p >= 0.001: return f'{p:.3f}'
    e = int(f'{p:.0e}'.split('e')[1]); return f'< 10^{e+1}' if e > -300 else '< 10^-300'
f1rf, f1hgb = C['RF']['none']['f1']['mean'], C['HGB']['none']['f1']['mean']
auc_rf, auc_hgb = C['RF']['none']['roc_auc']['mean'], C['HGB']['none']['roc_auc']['mean']
a1rf, a1hgb = A['RF']['a1_idn']['none'], A['HGB']['a1_idn']['none']
a3rf, a3hgb = A['RF']['a3_noise']['none'], A['HGB']['a3_noise']['none']
idem_n = R10['idempotency']['n']
idem_ok = R10['idempotency']['idempotent']
OV = R10['overlap']['kaggle_sample_50k']; OVF = R10['overlap']['kaggle_full_deduplicated']
ROB = R10['dependence_robust']; CPD = R10['clean_paired']; UNS = R10['cross_unseen_domains']
max_changed = max(v['predictions_changed'] / v['predictions_total'] for st in CPD.values() for v in st.values())
max_fpr_cross = max(R[k]['clean'][m]['none']['fpr']['mean'] for k in ('cross_scheme_stripped', 'cross_as_is') for m in ('RF', 'HGB'))
max_fpr_unseen = max(v[m]['fpr_unseen_domains'] for v in UNS.values() for m in v)
UC = R9U['unseen_cross']['as_is']; UCS = R9U['unseen_cross']['scheme_stripped']; HO = R9U['holm']['results']; HFAM = R9U['holm']['family_size_per_seed']
RX = json.load(open('/home/claude/v9/results/results_round10.json'))
XR = RX['asr']; XC = RX['clean']; PHM = RX['phiusiil_meta']; PRD = RX['paired']; ZB = RX['unseen_domain_zero_bounds']; USG = RX['unseen_domain_sign']
HS = RX['holm']['seeds_sig_after_holm']; HFAM = RX['holm']['family_size_per_seed']
hk = lambda st, m, a: HS[st][m][a]
UC = XR['cross_as_is_unseen']
RDC = RX['rederivation_check']
R11 = json.load(open('/home/claude/v9/results/results_round11.json')); A11 = R11['asr']; G11 = R11['guard']
def r11(m, a, c):
    d = A11[m][a].get(c); return '—' if d is None else f'{d["asr"]*100:.2f}'
R12S = json.load(open('/home/claude/v9/results/results_round12_stats.json'))['tests']
R12G = json.load(open('/home/claude/v9/results/results_round12_guards.json'))
R12P = json.load(open('/home/claude/v9/results/results_round12_pipeline.json'))
VER = json.load(open('/home/claude/v9/results/verification_report.json'))
GN = {'G1_mixed_script': 'G1 mixed-script', 'G2_script_guard': 'G2 script guard', 'G3_uts39_aligned': 'G3 UTS #39-inspired'}
def gp(gn, m, a): return R12G['pooled'][gn][m][a]
def gpa(gn, m, a): return f'{gp(gn, m, a)["asr"]*100:.2f}'
def g3rng(a): v = [gp('G3_uts39_aligned', m, a)['asr'] * 100 for m in ('RF', 'HGB', 'CharCNN')]; return f'{min(v):.2f}–{max(v):.2f}'
GF = R12P['guard_flags']; PS = R12P['per_script']; LT = R12P['latency_ms']; TRM = R12P['tranco_meta']
N_IDN = TRM['idn_domains']
gfl = lambda gn, k: GF[gn][k]['flagged']
VSUM = VER['summary']; N_VER = sum(v['checked'] for k, v in VSUM.items() if k.startswith('V') and k[1] in '1234')
def r12(lab): return R12S[lab]
R13 = json.load(open('/home/claude/v9/results/results_round13_external_idn.json'))
GC = json.load(open('/home/claude/v9/results/results_round14c_guard_compare.json')); GCR = GC['results']
def gcv(st, rule, rep): return GCR[st][rule][rep]
def gcp(st, rule, rep): v = gcv(st, rule, rep); return v['rate'] * 100
U14 = json.load(open('/home/claude/v9/results/results_round14_unconditional.json'))
UC10, UC11 = U14['round10_conditions'], U14['round11_conditions']
def uc(st, m, c, a): return UC10[f'{st}|{m}|{c}|{a}']
def uc11(m, c, a): return UC11[f'{m}|{c}|{a}']
SEL10, SEL11 = U14['round10_selective'], U14['round11_selective']
def sel(st, m, c, t='any_a1-a4'): return SEL10[f'{st}|{m}|{c}|{t}']
def sel11(m, c, t): return SEL11[f'{m}|{c}|{t}']
ST4 = ('kaggle', 'cross_as_is', 'phi_within', 'cross_phi'); M3 = ('RF', 'HGB', 'CharCNN')
P_DIFF = max(abs(sel(st, m, 'P')['recall_selective'] - sel(st, m, 'P')['recall_clean']) for st in ST4 for m in M3)
P_BLIND = max(abs(uc(st, m, 'P', a)['recall_lost']) for st in ST4 for m in M3 for a in ('a1_idn', 'a2_ipv4', 'a3_noise', 'a4_overpct'))
DROP_K = {m: (sel('kaggle', m, 'none')['recall_clean'] - sel('kaggle', m, 'none')['recall_selective']) * 100 for m in M3}
RC_P = [sel(st, m, 'P')['recall_clean'] * 100 for st in ST4 for m in M3]
MJ = json.load(open('/home/claude/v9/results/results_round13b_majestic_idn.json'))
XM = MJ['per_script_unique_names']; MM = MJ['meta']
def ci(v): return f'{v["cp95"][0]*100:.1f}–{v["cp95"][1]*100:.1f}%'
def xm(gn): v = XM['ALL_IDN'][gn]; return f'{v["flagged"]}/{XM["ALL_IDN"]["n"]:,} ({v["rate"]*100:.1f}%; 95% CI {ci(v)})'
X13 = R13['per_script_unique_names']; XR13 = R13['per_script_one_per_registrable_domain']['ALL_IDN']; M13 = R13['meta']
def x13(gn, d=None): d = d or X13['ALL_IDN']; v = d[gn]; return f'{v["flagged"]}/{d["n"]} ({v["rate"]*100:.1f}%; 95% CI {v["cp95"][0]*100:.1f}–{v["cp95"][1]*100:.1f}%)'
def idn_fpr(m, c):
    ks = [k for k in PS if k != 'ASCII control']; return sum(PS[k][m][c]['fpr_mean'] * PS[k]['n'] for k in ks) / sum(PS[k]['n'] for k in ks)
def r11rng(a, c): v = [A11[m][a][c]['asr'] * 100 for m in ('RF', 'HGB', 'CharCNN')]; return f'{min(v):.2f}–{max(v):.2f}'
def ka(d): return f'{d["evaded"]:,}/{d["detected"]:,}'
def pa(d): return f'{d["asr"]*100:.2f}'
TB_K = XR['kaggle']
def mx(pairs): return max(pairs)
AT_FPR = {m: XC['kaggle'][m + '-AT']['none']['fpr'] for m in ('RF', 'HGB')}
AT_F1 = {m: XC['kaggle'][m + '-AT']['none']['f1'] for m in ('RF', 'HGB')}
CNN_F1 = XC['kaggle']['CharCNN']['none']['f1']
PHI_X_FPR = max(XC['cross_phi'][m]['none']['fpr'] for m in ('RF', 'HGB', 'CharCNN'))
PHI_X_FPR_MIN = min(XC['cross_phi'][m]['none']['fpr'] for m in ('RF', 'HGB', 'CharCNN'))
TAC = [('a1_idn', 'α1 IDN/Punycode'), ('a2_ipv4', 'α2 IPv4 encoding'), ('a3_noise', 'α3 Zero-width/slashes'),
       ('a4_overpct', 'α4 Over-percent'), ('a5_brand', 'α5 Brand padding')]
_SC = json.load(open('/home/claude/v9/results/results_round12_string_changes.json'))
BEN_P, BEN_NAIVE, PH_P = _SC['benign']['changed_by_P_pct'], _SC['benign']['changed_by_naive_pct'], _SC['phishing']['changed_by_P_pct']
SEEDS_TXT = ', '.join(str(s['seed']) for s in S)
excl = {a: sum(d['excluded_invalid'] for d in VF['kaggle'][a]) for a, _ in TAC}
modi = {a: sum(d['modified'] for d in VF['kaggle'][a]) for a, _ in TAC}
if HAS_EXT:
    EM = R['external_meta']; W = R['within_external']; XS = R['cross_scheme_stripped']; XA = R['cross_as_is']
    ext_f1 = W['clean']['HGB']['none']['f1']['mean']; xs_f1 = XS['clean']['HGB']['none']['f1']['mean']

# ================================================================== CONTENT
title('Benefits and Limitations of Deterministic URL Normalization for Adversarial Robustness in Machine Learning-Based Phishing URL Detection')
rule()
center('Anonymous Author(s)' if ANON else 'Torjoy Golam Morshad', b=True)
center('Affiliation withheld for review' if ANON else 'Information System & Security, Busan International College, Tongmyong University, Busan, Republic of Korea', i=True)
center('' if ANON else 'golammorshadturjoy@gmail.com', size=20, color='555555', i=True, after=200)

h1('Abstract')
p(f'Lexical machine-learning phishing URL detectors can be evaded by syntactic obfuscations such as IDN homoglyphs, alternative IPv4 encodings, zero-width characters, over-percent encoding and brand padding. We empirically evaluate *P*, a deterministic layer that applies standard URL canonicalization (RFC 3986, IDNA/Punycode, Unicode TS #39) before feature extraction, and host-script guards that extend it; the contribution is the evaluation, not a new algorithm. A Kaggle-plus-Tranco benchmark is separable by a URL-prefix rule (F1 = {diag["f1"]:.4f}) and PhiUSIIL has a similar format cue (F1 = {PHM["format_rule_f1_raw"]:.3f}). On domain-grouped splits of three corpora with Random Forest, gradient boosting and a character-level CNN, P applied without retraining removed all observed evasions of the four families it inverts and of the four evaluated pairwise combinations, changing at most {max_changed*100:.2f}% of clean predictions. Post-attack recall under P therefore equals clean recall ({sel("kaggle","RF","P")["recall_clean"]*100:.0f}–{sel("kaggle","CharCNN","P")["recall_clean"]*100:.0f}% on Kaggle), whereas a selective attacker lowers undefended recall by {min(DROP_K.values()):.1f}–{max(DROP_K.values()):.1f} points; the remaining misses are baseline misses. Browser canonicalization did not remove IDN homoglyphs; adversarial training raised the Random Forest false-positive rate from {XC["kaggle"]["RF"]["none"]["fpr"]*100:.1f}% to {AT_FPR["RF"]*100:.1f}% and did not reliably transfer to held-out tactics. Look-alikes outside P\'s table still evaded P (RF ASR {r11("RF","a1A_adaptive","P")}% vs. {r11("RF","a1A_adaptive","none")}%). A UTS #39-inspired guard with a custom Latin rule reduced these evasions to {g3rng("a1A_adaptive")}% and flagged {gfl("G3_uts39_aligned","tranco_multilingual")} of {N_IDN:,} Tranco IDNs used in its design, {XM["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} of {XM["ALL_IDN"]["n"]:,} unseen Majestic Million domains and {X13["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} of {X13["ALL_IDN"]["n"]} Cisco Umbrella names (one registrable domain). A controlled comparison shows that the high benign flag rates of simpler guards ({gfl("G2_script_guard","tranco_multilingual")/N_IDN*100:.0f}% and {XM["ALL_IDN"]["G2_script_guard"]["rate"]*100:.0f}%) arise mainly from inspecting hosts after confusable folding. The classifiers still flag {PS["ASCII control"]["CharCNN"]["none"]["fpr_mean"]*100:.0f}–{PS["ASCII control"]["RF"]["none"]["fpr_mean"]*100:.0f}% of popular domains and generalize poorly, so P and the guard are pre-processing components, not a deployable detector.')
B.append(para('**Keywords —** adversarial machine learning; phishing URL detection; URL normalization; problem-space evasion; dataset artifacts; multilingual domains; reproducibility', '<w:spacing w:after="200"/>'))

h1('1.  Introduction')
h2('1.1  Motivation and Problem Statement')
p('Phishing remains a leading vector for credential theft: the Verizon 2021 Data Breach Investigations Report found phishing present in 36% of analysed breaches [1]. Inline defenses such as secure email gateways, DNS-based risk services and browser filters rely in part on ML classifiers that extract lexical and structural features from the URL string [2]. These classifiers are trained under an i.i.d. assumption that adversaries can violate through structural obfuscation [3]: a Punycode hostname or an alternative IPv4 encoding changes the character sequence a lexical model sees, while a browser still opens a working page.')
p('Two established countermeasures each carry costs. **Adversarial retraining** [4,5] augments training data with obfuscated examples, but requires access to the model and its training pipeline and covers the variants that were sampled. **Dynamic analysis** observes page behaviour rather than URL syntax, but Canali et al. [6] report that it can take on the order of tens of seconds per page, which motivated their fast static pre-filter. This paper examines a third option: a lightweight rule-based pre-processing layer *P* placed before feature extraction, which converts syntactic encoding variants into a canonical form so that the unchanged classifier sees the canonical string.')
h2('1.2  Positioning')
p('**What is new and what is not.** Each operation of *P* applies an existing standard (RFC 3986 percent-decoding, IDNA/Punycode decoding, Unicode normalization and confusables, IPv4 address forms), and zero residual ASR is expected, by construction, for attack generators that *P* inverts exactly. The contribution of this paper is therefore not a new normalization algorithm. It is a systematic empirical evaluation of what such a layer does and does not buy: dataset-artifact audits that change how the clean task should be set up; paired, dependence-aware attack statistics with unconditional post-attack recall; a comparison with browser canonicalization, naive decoding and adversarial training; attacks outside the layer\'s rules; and a controlled multilingual safety analysis of host-script guards on development and external data.')
p('Table «T1» summarises the intended deployment niche. *P* is a wrapper around an existing feature extractor; it needs no retraining and no labelled adversarial examples. Whether that niche is valuable depends on how much evasion the targeted obfuscations actually cause and whether canonicalization harms clean accuracy, which Section 6 measures.')
table(['', 'No retraining / model access needed', 'Requires model access or retraining'],
      [['Inline latency (milliseconds)', 'Pre-processing layer P (this paper)', 'Adversarial retraining [4,5]'],
       ['Not inline (seconds per page)', 'Dynamic page analysis [6]', 'Dynamic analysis + retraining']],
      [1500, 1750, 1750], 'Table «T1»: Deployment positioning of the three defense families. The table describes intended properties; Section 6 measures them.', size=19, first_left=True)
h2('1.3  Research Questions')
bullet('**RQ1 (Vulnerability):** How much do undefended lexical classifiers lose, measured as paired ASR, under each obfuscation tactic?')
bullet('**RQ2 (Recovery and baselines):** How much does *P* reduce ASR compared with no defense, a naive urllib.parse.unquote() step, browser (WHATWG) canonicalization and adversarial training?')
bullet('**RQ3 (Clean-traffic cost):** Does *P* change clean precision, recall, F1, false-positive rate, ROC-AUC or PR-AUC?')
bullet('**RQ4 (Generalization):** Do the findings hold on independently collected corpora (2020 and 2024), on domains unseen in training, and for a character-level neural detector? At which operating points do the detectors remain usable?')
bullet('**RQ5 (Latency):** What per-URL overhead do *P* and the complete extended pipeline add relative to feature extraction and classification?')
bullet('**RQ6 (Beyond P\'s rules):** How do *P*, adversarial training and host-script guards perform against a rule-aware attacker who uses look-alikes outside *P*\'s table, against combined tactics, and against tactic families held out of training?')
bullet('**RQ7 (Multilingual safety):** How many legitimate internationalized domains does the extended pipeline flag, per Unicode script?')
h2('1.4  Contributions')
bullet(f'**Dataset-artifact audits** of two public URL benchmarks, separable by format rules alone (F1 = {diag["f1"]:.4f} and {PHM["format_rule_f1_raw"]:.3f}).')
bullet('**An evaluation protocol** with domain-grouped splits, paired ASR with exact Clopper–Pearson intervals, McNemar and domain-level sign tests with Holm correction, and a WHATWG validity filter for every counted adversarial URL.')
bullet('**A comparative evaluation of an open, standards-based canonicalization layer** (Layer P v1.1; the object of study, not a new algorithm) with a leave-one-module-out ablation and a comparison against browser canonicalization and adversarial training on three corpora and three model families, including clean-accuracy costs and operating points.')
bullet('**An evaluation beyond P\'s own rules:** a rule-aware homoglyph attacker, combined tactics and held-out-tactic adversarial training, tested as a pre-declared family of 22 hypotheses with Holm correction.')
bullet(f'**A controlled multilingual safety analysis** of host-script guards on {N_IDN:,} real internationalized domains and, for the frozen guard, on {MM["final_unique_names"]:,} Majestic Million and {M13["final_unique_names"]} Cisco Umbrella names that are domain-disjoint from the development set. Comparing script rules on a common host representation shows that confusable folding, not the script rule, causes most benign flags of simple guards; a UTS #39-inspired guard flags {gfl("G3_uts39_aligned","tranco_multilingual")} and {XM["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} names respectively, reported with registrable-domain-level and clustered intervals.')
bullet(f'**Released artifacts with author-conducted verification:** code, per-URL outcomes, logs and a one-command script; a separate verification script written for this purpose recomputes {N_VER:,} reported counts from raw predictions (0 mismatches), re-implements the statistics and re-executes one seed. These checks were run by the author; no other researcher has yet reproduced the experiments.')

h1('2.  Related Work')
h2('2.1  ML-Based Phishing URL Detection')
p('URL-based phishing detection uses hand-crafted lexical features [7,8,11,14] and, more recently, character-level deep models such as convolutional networks [9] and transformers [10]. Feature pipelines typically include URL and host length, special-character counts, TLD indicators and keyword presence [14]; character n-gram models capture sub-string patterns that are both discriminative and sensitive to small edits [15]. Surveys document the breadth of these approaches [13].')
p('A growing body of work questions how well reported accuracy transfers. Butt et al. [12] audit lexical URL classifiers across datasets and report severe degradation outside the training corpus, including a model that fell from 0.999 macro-F1 in-domain to 0.147 on the Kaggle dataset, which they attribute partly to dataset artifacts. Mia et al. [18] reach a similar conclusion using explainability methods. Hannousse and Yahiouche [29] argue for reproducible, extensible benchmark construction and release an independently collected corpus [30]' + (', which we use for external validation.' if HAS_EXT else '.') + '')
h2('2.2  Problem-Space Adversarial Attacks')
p('URL evasion is discrete and must preserve functionality: the obfuscated URL must still lead the victim to the phishing page [16]. Sabir et al. [17] generate adversarial URLs and show that many published ML-based URL detectors are fragile against them. Liang et al. [15] showed that a deployed browser phishing filter could be reverse-engineered and evaded. Apruzzese et al. [19,21] formalize the evasion space of phishing website detectors and argue that realistic, cheap problem-space attacks deserve more attention than feature-space perturbations.')
h2('2.3  Defensive Approaches')
p('Adversarial training [4,5,20] hardens a model against the perturbations seen during training. Input canonicalization is complementary: rather than teaching the model that two encodings are equivalent, it removes the difference before the model sees it. Simple urllib.unquote() normalization is sometimes used informally, but it decodes reserved characters and does not handle IDN, IPv4 or zero-width variants. We are not aware of a controlled evaluation of a multi-module, standards-conservative canonicalizer against naive decoding, browser canonicalization and adversarial training with paired ASR, unconditional post-attack recall and a multilingual safety analysis; this empirical gap, rather than a new canonicalization technique, is what this paper addresses.')

h1('3.  Problem Formulation and Threat Model')
h2('3.1  Formal Statement and ASR Definition')
p('Let U be the set of URL strings. A detector is f(u) = 𝕀[g(Φ(u); θ) ≥ τ], where Φ is a feature extractor, g a classifier with parameters θ, and τ = 0.5. An obfuscation T_α : U → U changes the string while producing a URL that a browser accepts (Section 6.4). The defended detector is f_P(u) = 𝕀[g(Φ(P(u)); θ) ≥ τ], with g trained on raw URLs (no retraining). For defense D ∈ {none, naive, browser, P}, tactic α and phishing test set Q:')
center('A_α = {u ∈ Q : T_α(u) ≠ u and both u and T_α(u) parse under the WHATWG URL Standard}', size=21, i=True, after=40)
center('detected_α(D) = |{u ∈ A_α : f_D(u) = 1}|,   evaded_α(D) = |{u ∈ A_α : f_D(u) = 1 ∧ f_D(T_α(u)) = 0}|', size=21, i=True, after=40)
center('ASR_α(D) = evaded_α(D) / detected_α(D)', size=22, i=True, after=100)
p('Counts are pooled over seeds. The denominator includes only phishing URLs that the defended detector catches before the attack, so ASR measures evasion caused by the obfuscation and excludes baseline misses. *Worked example:* for Random Forest under α1 with no defense, ' + f'{a1rf["detected"]:,} applicable phishing URLs were detected across {NS} seeds and {a1rf["evaded"]:,} of them were missed after the attack, giving ASR = {a1rf["evaded"]:,} / {a1rf["detected"]:,} = {pc(a1rf["asr"])}%. Per-seed counts are in Appendix Table A1.')
p('Conditional ASR does not say how many phishing URLs are caught: a defense can have zero ASR while the detector still misses many phishing URLs that it missed before the attack. We therefore also report the **unconditional post-attack recall** over all phishing test URLs Q, with the attacker submitting T_α(u) when the tactic yields a valid URL and u otherwise, and the corresponding **miss rate**:')
center('R_post,α(D) = |{u ∈ Q : f_D(T̃_α(u)) = 1}| / |Q|,   T̃_α(u) = T_α(u) if u ∈ A_α, else u;   miss rate = 1 − R_post,α(D)', size=21, i=True, after=40)
p('Post-attack recall is bounded by the clean recall R_clean(D) of the same defended detector; the difference R_clean − R_post is the recall lost to the attack.')
callout('Scope:', 'The output of P is a canonical view used only as input to the feature extractor. It is never used for navigation; steps such as slash compression and confusable folding could change which resource a server returns.', 'orange')
h2('3.2  Threat Model')
p('We consider two black-box, problem-space adversaries that do not query the classifier. **A1 (non-adaptive)** applies one obfuscation α1–α5 to a phishing URL with random parameters, without knowledge of θ, Φ or P. **A2 (rule-aware)** knows P\'s rules, including its 18-entry confusable table, and substitutes only look-alike characters outside that table (α1A), possibly combined with a second tactic. In both cases the obfuscated URL must parse under the WHATWG URL Standard. Attackers that optimize against the classifier itself (for example, by querying it) are out of scope (Section 8.3).')
h2('3.3  Obfuscation Taxonomy')
table(['Code', 'Tactic', 'Clean URL', 'Obfuscated URL', 'Reference'],
      [['α1', 'IDN homoglyph / Punycode', 'paypal.com/login', 'xn--pypal-4ve.com/login', 'RFC 3492 [24], UTS #39 [25]'],
       ['α2', 'Non-standard IPv4', '192.168.1.1/auth', '3232235777/auth', 'WHATWG URL Standard [31]'],
       ['α3', 'Zero-width / slash injection', 'bank.com/secure', 'ba[U+200B]nk.com//secure', 'UTS #39 [25]'],
       ['α4', 'Over-percent encoding', 'login.target.com/', '%6C%6F%67in.target.com/', 'RFC 3986 §2 [23]'],
       ['α5', 'Subdomain brand padding', 'phish.cf/', 'paypal-secure.phish.cf/', '—']],
      [450, 1150, 1050, 1300, 1050], 'Table «T2»: Obfuscation tactics evaluated. P targets α1–α4; α5 is evaluated but not addressed (Section 8.2).', size=18)

h1('4.  Pre-Processing Layer P')
h2('4.1  Design Principles')
bullet('**Model-agnostic:** P operates on the URL string before feature extraction and needs no access to Φ, θ or τ.')
bullet('**Standards-conservative:** Percent-decoding is limited to unreserved characters (RFC 3986 §2.3), so reserved characters such as %2F and %3F are never decoded.')
bullet('**Targeted coverage:** Each module addresses the syntactic variants of one tactic family as defined by the referenced standard and as implemented; coverage is limited by the implementation (the confusable table contains 18 mappings).')
bullet(f'**Empirical idempotency:** P iterates its modules to a fixpoint, bounded at 10 passes. On {idem_n:,} clean and attacked test URLs, every input converged and satisfied P(P(u)) = P(u) ({idem_ok:,}/{idem_n:,}). This is an empirical property of converged inputs, not a proof for all strings.')
image('rId8', '/home/claude/v9/fig/fig2_pipeline_v15.png', 6.4, 'Figure 1: Extended pipeline. Layer P produces a canonical view of the URL for the unchanged classifier; the host-script guard G3 (Section 5.8) inspects the Punycode-decoded host without confusable folding, and the URL is flagged if either component flags it.')
h2('4.2  Module Specification')
h3('M1 — Unreserved-only percent decoding (targets α4)')
p('Percent-encoded octets are decoded only when they represent unreserved characters (A–Z, a–z, 0–9, -, ., _, ~), which RFC 3986 §2.3 defines as equivalent to their literal form. Percent-encoded control bytes and percent-encoded zero-width code points are removed. Reserved characters stay encoded.')
h3('M3 — Non-printable removal and path-slash compression (targets α3)')
p('Code points U+0000–U+001F, U+007F–U+009F, U+200B–U+200D, U+2060 and U+FEFF are removed, and repeated path slashes are collapsed. M3 runs before M2 so that injected characters do not break Punycode decoding.')
h3('M2 — NFC, Punycode decoding and confusable folding (targets α1)')
p('The URL is NFC-normalized, host labels beginning with xn-- are decoded (RFC 3492 [24]; IDNA protocol RFC 5891 [26]), the host is lower-cased, and an optional confusable-folding step maps listed Cyrillic and Greek look-alikes to ASCII following UTS #39 [25]. The implementation ships 18 mappings; a production system should load the full confusables table.')
h3('M4 — IPv4 canonical form (targets α2)')
p('Decimal (DWORD), hexadecimal, octal and mixed-radix host literals with one to four components are converted to dotted-decimal form, following the WHATWG URL Standard host parser.')
h3('Scheme-less inputs (v1.1)')
p('Many URLs in the Kaggle corpus omit the scheme (for example, example.com/login). Python\'s urlsplit() then reports no host, so host-level modules M2 and M4 silently did nothing in an earlier implementation. Version 1.1 parses scheme-less inputs with a temporary http:// prefix and removes it afterwards, so P never adds a scheme. All results use v1.1.')

h1('5.  Data and Experimental Setup')
h2('5.1  Dataset-Artifact Audit')
p(f'Earlier versions of this study, like several published designs, combined Kaggle phishing URLs [27] with benign URLs built from the Tranco list [28] as "http://www." + domain + "/". In the Kaggle phishing class only {fmt["1"]["has_scheme"]*100:.1f}% of URLs carry a scheme, whereas every Tranco-derived benign URL begins with "http://www.". A one-line rule that labels a URL as phishing unless it starts with "http://www." reaches F1 = {diag["f1"]:.4f} (precision {diag["precision"]:.3f}, recall {diag["recall"]:.4f}) on that design, so classifiers trained on it can score F1 ≈ 1.0 by learning source formatting. We do not use this design for any result in Section 6.')
table(['Statistic', 'Kaggle benign', 'Kaggle phishing', 'Tranco-derived benign (old design)'],
      [['URLs with a scheme (http/https)', f'{fmt["0"]["has_scheme"]*100:.1f}%', f'{fmt["1"]["has_scheme"]*100:.1f}%', '100%'],
       ['URLs starting with www.', f'{fmt["0"]["starts_www"]*100:.1f}%', f'{fmt["1"]["starts_www"]*100:.1f}%', '100%'],
       ['Mean URL length (characters)', f'{fmt["0"]["mean_len"]:.1f}', f'{fmt["1"]["mean_len"]:.1f}', '—'],
       ['Prefix-rule F1 vs. Kaggle phishing', '—', '—', f'{diag["f1"]:.4f}']],
      [1700, 1000, 1000, 1300], 'Table «T3»: Format statistics of the 50,000 sampled Kaggle URLs and of the earlier Tranco-derived benign set.', size=18, first_left=True)
h2('5.2  Primary Data, Split and Leakage Control')
p(f'We use the Kaggle "Phishing Site URLs" dataset [27] (549,346 rows; SHA-256 recorded in the results file). After removing duplicate URLs and URLs with conflicting labels, we sample 25,000 "bad" and 25,000 "good" URLs with a fixed seed. The dataset has no observation timestamps, so a chronological split is not possible and we make no temporal claim. We use a **domain-grouped random split** (70/30), grouping URLs by registrable domain so that no domain appears in both training and test data, re-drawn for each of {NS} seeds ({SEEDS_TXT}). Table «T4» reports the counts.')
table(['Seed', 'Train (phishing)', 'Test total', 'Test phishing', 'Test benign', 'Shared domains'],
      [[s['seed'], f'{s["train"]:,} ({s["train_phish"]:,})', f'{s["test"]:,}', f'{s["test_phish"]:,}', f'{s["test_benign"]:,}', s['domain_overlap']] for s in S],
      [550, 1100, 800, 900, 850, 800], 'Table «T4»: Domain-grouped split statistics per seed (Kaggle).', size=19)
if HAS_EXT:
    h2('5.3  Independent External Corpus')
    fs = EM['format_stats']
    p(f'For external validation we use the Web Page Phishing Detection dataset of Hannousse and Yahiouche [29,30], collected independently in 2020 (CC BY 4.0). It contains {EM["rows"]:,} labelled URLs ({EM["after_dedup"]:,} after de-duplication), balanced between phishing and legitimate, and shares no exact URL string with our Kaggle sample. Because exact comparison can hide overlap when formats differ, we also compared URLs after removing the scheme, lower-casing and removing a leading www. and trailing slash, and after applying P (Table «T3o»). {OV["P_canonical_then_normalized"]["external_urls_matched"]:,} external URLs ({OV["P_canonical_then_normalized"]["external_urls_matched"]/EM["after_dedup"]*100:.1f}%) then match a Kaggle-sample URL, all with the same label, and {OV["registrable_domain"]["external_urls_on_shared_domains"]:,} external URLs ({OV["registrable_domain"]["external_urls_on_shared_domains"]/EM["after_dedup"]*100:.0f}%) lie on {OV["registrable_domain"]["shared_domains"]:,} registrable domains that also occur in the Kaggle sample. We therefore also report cross-dataset results restricted to the {UNS["cross_as_is"]["RF"]["n_unseen"]:,} external URLs whose domain never occurs in the Kaggle training data (Section 6.5). Unlike Kaggle, its URLs carry a scheme in both classes (phishing {fs["1"]["has_scheme"]*100:.1f}%, legitimate {fs["0"]["has_scheme"]*100:.1f}%). We use it in two ways: (a) **within-corpus**, with the same domain-grouped split and protocol as Section 5.2; and (b) **cross-dataset**, training on the Kaggle sample and testing on the full external corpus. Because Kaggle URLs are almost all scheme-less, a scheme alone would mark external URLs as unfamiliar; we therefore strip the scheme from external URLs in the main analysis and also report the unstripped result.')
    table(['Compared with', 'Exact URL', 'Normalized URL', 'P-canonical URL', 'Shared domains', 'External URLs on shared domains'],
          [[nm, f'{o["raw_exact"]["external_urls_matched"]:,}', f'{o["scheme_case_www_slash_normalized"]["external_urls_matched"]:,}', f'{o["P_canonical_then_normalized"]["external_urls_matched"]:,}',
            f'{o["registrable_domain"]["shared_domains"]:,}', f'{o["registrable_domain"]["external_urls_on_shared_domains"]:,}'] for nm, o in [('Kaggle sample (50,000)', OV), ('Full Kaggle (deduplicated)', OVF)]],
          [1300, 650, 750, 750, 700, 850], f'Table «T3o»: Overlap between the external corpus ({EM["after_dedup"]:,} URLs on {OV["registrable_domain"]["external_domains"]:,} registrable domains) and Kaggle. Normalized = scheme removed, lower-cased, leading www. and trailing slash removed. Overlapping URLs carry the same label except {OVF["P_canonical_then_normalized"]["label_conflict"]} URL in the full Kaggle set.', size=16, first_left=True)
image('rId9', '/home/claude/v9/fig/fig3_protocol.png', 6.2, 'Figure 2: Evaluation protocol. Attacks are applied only to phishing test URLs; ASR is computed from paired predictions.')
h2('5.4  Recent Corpus (PhiUSIIL, 2024)')
p(f'As a third, more recent corpus we use the PhiUSIIL Phishing URL Dataset of Prasad and Chandra [33,34] ({PHM["rows_dedup"]:,} unique URLs after de-duplication; {PHM["phishing"]:,} phishing, {PHM["legitimate"]:,} legitimate; CC BY 4.0). It carries no per-URL observation timestamps, so it tests a more recent collection, not temporal drift. Its legitimate URLs are all bare homepages of the form https://www.domain: a rule that labels exactly these URLs legitimate reaches F1 = {PHM["format_rule_f1_raw"]:.3f}, the same kind of artifact as in Section 5.1. We therefore sample 10,000 URLs per class with a fixed seed and remove the scheme, a leading www. and a trailing slash from **both** classes ({PHM["sample"]:,} URLs after de-duplication); afterwards the best path-presence rule reaches only F1 = {PHM["format_rule_f1_stripped"]:.2f}. We use the sample within-corpus (domain-grouped 70/30 splits, same seeds) and as a cross-dataset target for Kaggle-trained models; {PHM["phishing_domains_unseen_in_kaggle"]:,} of its {PHM["sample_phishing"]:,} phishing URLs lie on domains absent from the Kaggle sample.')
h2('5.5  Features and Classifiers')
p(f'Each URL is represented by 20 lexical features concatenated with 600 character 3–4-gram TF-IDF features fitted on the training portion only. We train scikit-learn [32] **Random Forest** (RF; 100 trees, max_depth = 20) and **HistGradientBoostingClassifier** (HGB; learning_rate = 0.05, max_depth = 6, max_iter = 150; scikit-learn\'s histogram-based gradient boosting, not XGBoost). Each configuration runs with {NS} seeds. As a substantially different model family we add a **character-level convolutional network** (CharCNN) in the style of [9,35]: the first 128 characters of the raw URL, a 32-dimensional character embedding (printable ASCII plus one shared token for all other code points), one convolution with 128 filters of width 5, global max-pooling and a logistic output, trained with Adam for 6 epochs (charcnn.py, NumPy only). It uses no hand-crafted features, so it tests whether P helps a detector whose representation is learned.')
h2('5.6  Defense Conditions, Attacks and Validity Filter')
p(f'At inference we compare **none** (raw URL), **naive** (urllib.parse.unquote() on the full string), **P** (all four modules) and **P without one module** (ablation), and two stronger baselines: **browser canonicalization**, the URL as serialized by the WHATWG URL Standard parser [31] (host lower-casing, IDNA processing including removal of ignored code points, IPv4 and host percent-decoding normalization, dot-segment removal; Node.js URL, whatwg_canon.js), and **adversarial training** (AT), in which every training phishing URL is augmented with one variant per tactic α1–α5 drawn from an independent random stream before the RF or HGB model is trained. AT is evaluated on variants from the same generators, which is the most favourable case for it. Apart from AT, classifiers are always trained on raw URLs. Each tactic is applied once to every phishing test URL with a seeded random generator. A variant is counted only if the tactic changes the URL and both the original and the variant parse under the WHATWG URL Standard [31] (Node.js URL implementation). This filter removed {excl["a5_brand"]:,} of {modi["a5_brand"]:,} α5 variants (brand labels prepended to IPv4 hosts, which browsers reject) and {sum(excl[a] for a in excl if a != "a5_brand"):,} variants of other tactics whose original URL was already malformed.')
h2('5.7  Statistics')
p(f'**Clean metrics:** 95% stratified bootstrap intervals (B = {R["meta"]["n_boot"]:,}); in each replicate URLs are resampled within each seed\'s test set, the metric is computed per seed and averaged across seeds. **ASR:** pooled counts across seeds with exact Clopper–Pearson 95% intervals, which remain valid when zero evasions are observed (a bootstrap interval would collapse to [0, 0]). **Paired comparison:** on URLs detected under both conditions, an exact McNemar test on the discordant pairs (evaded only without defense vs. only with defense), plus a stratified bootstrap interval for the difference. **Dependence:** the five seeds re-split the same URLs, and URLs from one registrable domain are correlated, so pooled counts are not independent trials. We therefore treat pooled intervals and tests as descriptive and base inference on two dependence-robust analyses (Section 6.2): (i) per-seed results, where each seed\'s test set is used once, with exact McNemar tests and domain-level sign tests (each domain counted once: did P remove more evasions than it added?); and (ii) domain-clustered bootstrap intervals that resample registrable domains within each seed (B = 1,000). The seeds re-draw splits of the same corpus, so they are sensitivity analyses of split variation, not independent replications; we report in how many seeds a result holds rather than combining seeds into one test. **Multiplicity:** the primary hypotheses are P vs. none for α1–α4 × two classifiers × three settings (Kaggle, within-external, unseen-domain cross-dataset), {HFAM} tests per seed; we apply the Holm correction to the domain-level sign tests within each seed. **Two estimands:** the Clopper–Pearson intervals in Tables «T6» and «T11» bound the URL-level ASR and assume independent URLs. For tactics with no evasions under P we additionally report a domain-level event bound: an exact bound on the probability that a registrable domain yields at least one evasion, using the number of distinct domains in the smallest seed as trials. It does not assume independent URLs, but it bounds a different quantity and is not a confidence bound on URL-level ASR. Clean-performance changes are reported as paired differences with domain-clustered intervals (300 replicates) and as the number of predictions P changes. **Labelling.** Throughout, intervals marked "CP" or "pooled" are descriptive (they treat URLs or names as independent), whereas intervals marked "clustered" resample registrable domains (within seed where seeds exist, B = 1,000 for post-attack recall and 10,000 for guard flag rates). For the external multilingual samples we report both, together with the registrable-domain-level rate (a domain counts as flagged if any of its names is flagged).')

h2('5.8  Extended Pipeline, Guards and Multilingual Evaluation')
p(f'**Guards.** A host-script guard inspects the host after P has decoded Punycode and flags a URL as phishing; the extended pipeline flags a URL if the classifier or the guard does. **G1** flags a host label whose letters belong to more than one Unicode script; **G2** additionally flags any non-ASCII Latin letter. As deployed, both inspect the host after P\'s confusable folding. **G3** was specified after the multilingual analysis below showed that G1 and G2 flag legitimate Japanese, Korean, Cyrillic and accented-Latin domains. It is a UTS #39-inspired guard with custom restrictions, not a conforming implementation of the standard: its script-set rule follows the "Highly Restrictive" restriction level of UTS #39 [25], under which a label passes if its scripts are a single script or Latin combined with Han+Hiragana+Katakana, Han+Bopomofo or Han+Hangul; it is flagged otherwise, or if it contains a Latin letter outside ASCII, Latin-1 Supplement/Latin Extended-A and Latin Extended Additional (for example the IPA look-alikes U+0251 and U+0261); this Latin rule is our own addition. Unlike the standard, G3 approximates each character\'s script by the first word of its Unicode name, does not use the Script_Extensions property, the identifier profiles (Identifier_Status and Identifier_Type), mixed-number detection or confusable skeletons, and treats Hiragana and Katakana as one script. G3 inspects the host with confusable folding disabled, so that folding cannot turn a single-script Cyrillic label into a mixed one. **Controlled comparison.** Because G1/G2 and G3 differ in both their script rule and their host representation, we additionally apply every rule to both representations (host of P(u) with and without confusable folding) and add a standards-based baseline, **HR**: the UTS #39 restriction level computed from the resolved script set with the Unicode Script_Extensions property (ICU bundled with Node.js, Unicode 17.0), requiring at most Highly Restrictive, plus mixed-number detection (uts39_hr.js, round14c_guard_compare.py). HR does not apply identifier profiles, whose data file is not available in our environment, so it is closer to the standard but still not fully conforming. **HR+L** adds G3\'s custom Latin rule to HR. Equivalence with the deployed guards is checked: (G1, folded), (G2, folded) and (G3, unfolded) reproduce guards.py exactly on every evaluated name. G3 was evaluated on the same fixed attacks as G1 and G2; because it was designed after seeing benign multilingual data, its benign results are reported as descriptive (guards.py). **Multilingual benign domains.** From the Tranco list [28] (list ID Y82ZG, 1,000,000 domains, obtained 6 December 2026; SHA-256 in the results file) we take every domain with a Punycode label ({N_IDN:,} domains) and an equal-size random sample of ASCII domains as control. Each IDN is assigned the Unicode script(s) of its non-ASCII letters. Tranco ranks popular domains; we treat them as presumed benign, not verified legitimate, and report guard and classifier flag rates rather than false-positive rates for them. Kaggle-trained models (5 seeds) classify the bare domains without defense, with P, and with P plus each guard. **Latency** of every stage and of the complete pipeline is measured per URL (single thread, time.perf_counter, 2,000 Kaggle test URLs, RF with one job). **Statistics for the new experiments.** The hypotheses for the adaptive, combined and held-out-tactic experiments form a second pre-declared family of 22 tests per seed (P vs. none on α1A and on four combined attacks, P plus guard vs. P on α1A, for three models; held-out-tactic AT vs. no defense for two models), evaluated with exact domain-level sign tests and Holm correction within each seed (round12_stats.py). G3\'s attack-side tests are secondary and Holm-corrected over the three models.')

h1('6.  Results')
h2('6.1  Clean Performance and Clean-Traffic Cost (RQ3)')
p(f'Table «T5» reports clean-test metrics on Kaggle. Performance is realistic for a lexical-only model on same-source data: F1 = {f1rf:.3f} (RF) and {f1hgb:.3f} (HGB), ROC-AUC {auc_rf:.3f} and {auc_hgb:.3f}. The false-positive rate is about {C["RF"]["none"]["fpr"]["mean"]*100:.0f}%, too high for standalone deployment. Overlapping intervals alone do not establish equivalence, so Table «T5p» reports paired differences: P changed {CPD['kaggle']['RF']['predictions_changed']} (RF) and {CPD['kaggle']['HGB']['predictions_changed']} (HGB) of {CPD['kaggle']['RF']['predictions_total']:,} clean Kaggle predictions, and all paired differences are below 0.1 percentage points. Some ROC-AUC differences are statistically distinguishable from zero but are of the order of 0.01 points, so we describe the clean-traffic effect as no substantial observed change rather than as equivalence. P altered {BEN_P:.2f}% of benign and {PH_P:.2f}% of phishing URL strings, whereas the naive baseline altered {BEN_NAIVE:.2f}% of benign strings because it also decodes reserved characters.')
rows = []
for m in ['RF', 'HGB']:
    for c in ['none', 'P']:
        rows.append([m, c] + [cm(c, k, src=C[m]) if k != 'fpr' else cm(c, k, 2, 100, src=C[m]) for k in ['precision', 'recall', 'f1', 'fpr', 'roc_auc', 'pr_auc']])
table(['Model', 'Defense', 'Precision', 'Recall', 'F1', 'FPR %', 'ROC-AUC', 'PR-AUC'], rows,
      [380, 420, 700, 700, 700, 700, 700, 700], f'Table «T5»: Clean-test performance on Kaggle, mean over {NS} seeds with 95% stratified bootstrap CI. Phishing is the positive class.', size=15)
def _pd(d, k): x = d[k]; return f'{x["delta_mean"]*100:+.3f} ({x["cluster_lo"]*100:+.3f}, {x["cluster_hi"]*100:+.3f})'
rows = []
for st, lab in [('kaggle', 'Kaggle'), ('within_external', 'Within external'), ('cross_scheme_stripped', 'Kaggle → external (stripped)'), ('cross_as_is', 'Kaggle → external (as is)')]:
    for m in ['RF', 'HGB']:
        d = CPD[st][m]
        rows.append([lab if m == 'RF' else '', m, f'{d["predictions_changed"]:,} / {d["predictions_total"]:,}', _pd(d, 'f1'), _pd(d, 'recall'), _pd(d, 'fpr'), _pd(d, 'roc_auc')])
table(['Setting', 'Model', 'Predictions changed', 'Δ F1 (pp)', 'Δ Recall (pp)', 'Δ FPR (pp)', 'Δ ROC-AUC (pp)'], rows,
      [1050, 380, 760, 700, 700, 700, 710], 'Table «T5p»: Paired clean-performance differences, P minus none, in percentage points, mean over 5 seeds with 95% domain-clustered bootstrap intervals. "Predictions changed" counts test predictions (summed over seeds) whose label differs with and without P.', size=14, first_left=True)
p(f'These clean-traffic figures describe the three research corpora, which contain almost no legitimate internationalized domains. On IDN-heavy traffic P does change predictions, because it decodes Punycode before feature extraction: on the {N_IDN:,} Tranco IDNs, the CharCNN false-positive rate fell from {idn_fpr("CharCNN","none")*100:.1f}% to {idn_fpr("CharCNN","P")*100:.1f}% with P, while the HGB rate rose from {idn_fpr("HGB","none")*100:.1f}% to {idn_fpr("HGB","P")*100:.1f}% (Section 6.10).')
h2('6.2  Vulnerability and Recovery (RQ1, RQ2)')
p(f'Table «T6» reports pooled ASR with exact intervals, and Table «T7» the underlying counts. Without defense, IDN homoglyphs are the most effective tactic ({pc(a1rf["asr"])}% RF, {pc(a1hgb["asr"])}% HGB), followed by zero-width/slash injection ({pc(a3rf["asr"])}% and {pc(a3hgb["asr"])}%). IPv4 re-encoding applies to few URLs. Over-percent encoding and brand padding rarely cause evasion: percent signs and brand-like subdomains are themselves features these models associate with phishing.')
p('With P, no evasions were observed for α1–α4; the URL-level Clopper–Pearson upper bounds are at most 0.02% where many URLs apply and 0.30% for α2 (domain-based bounds, which do not assume independent URLs, are in Table «T7r»). In these pooled, descriptive tests the paired reductions for α1 and α3 are highly significant on both classifiers; the dependence-aware analysis below confirms them on Kaggle. For α2 and α4 the reductions are not significant for HGB, and α2 is not significant for RF, because too few evasions occur without defense to test against. The naive baseline matches P only for α4. P has no effect on α5.')
callout('Interpretation:', 'Our attack generators produce exactly the syntactic variants that P\'s rules invert, so zero residual ASR is expected by construction for α1–α4. The informative results are the size of the undefended ASR, the absence of clean-traffic cost, and the failure of the naive baseline on α1–α3. They do not imply robustness against attackers who adapt to P.', 'blue')
rows = []
for m in ['RF', 'HGB']:
    for k, lab in TAC:
        a = A[m][k]; pr = PR[m][k]['P']
        rows.append([m, lab, asr_cell(a['none']), asr_cell(a['naive']), asr_cell(a['P']),
                     f'{pr["delta_pp"]:+.2f} ({pr["boot_lo_pp"]:+.2f}, {pr["boot_hi_pp"]:+.2f})', pfmt(pr['mcnemar_p'])])
table(['Model', 'Tactic', 'ASR % none', 'ASR % naive', 'ASR % P', 'Δ P − none (pp)', 'McNemar p'], rows,
      [380, 1000, 760, 760, 760, 820, 520], f'Table «T6»: Attack success rate (%) by tactic, pooled over {NS} seeds, with exact Clopper–Pearson 95% intervals. Δ is the paired difference (bootstrap CI); p is the exact McNemar test of P vs. none.', size=15)
rows = []
for m in ['RF', 'HGB']:
    for k, lab in TAC:
        a = A[m][k]; pr = PR[m][k]['P']
        rows.append([m, lab, kn(a['none']), kn(a['naive']), kn(a['P']), f'{pr["n_paired"]:,}', f'{pr["b_none_only"]:,} / {pr["c_cond_only"]:,}'])
table(['Model', 'Tactic', 'none: evaded / detected', 'naive: evaded / detected', 'P: evaded / detected', 'Paired n', 'Discordant b / c'], rows,
      [380, 1000, 800, 800, 800, 560, 660], 'Table «T7»: Counts behind Table «T6». Detected = applicable, valid phishing URLs flagged before attack; b = evaded only without defense, c = evaded only with P.', size=15)
p(f'Table «T7r» checks that these conclusions do not depend on treating repeated URLs and same-domain URLs as independent. On Kaggle, the reductions for α1 and α3 are significant at the domain level in every one of the five seeds for both classifiers, and the domain-clustered intervals for undefended α1 ASR stay well above zero. After Holm correction across the {HFAM} primary tests in each seed, the Kaggle results are unchanged (α1 and α3 significant in 5 of 5 seeds for both classifiers). On the external corpus the α1 reduction is significant in all five seeds before correction and in {hk('within_external','RF','a1_idn')} (RF) and {hk('within_external','HGB','a1_idn')} (HGB) of five after it, but the α3 reduction is significant in at most one seed, because only a handful of α3 evasions occur per seed; the external α3 result should therefore be read as consistent with, not as independent confirmation of, the Kaggle finding. Domain-level event bounds under P (the probability that a domain yields any evasion, not a URL-level ASR bound) are about 0.1% on Kaggle for α1, α3 and α4, and about 0.6% on the external corpus; for α2 they are wide (2% on Kaggle, 23% externally) because few hosts are IPv4 literals.')
rows = []
for st, lab in [('kaggle', 'Kaggle'), ('within_external', 'External')]:
    for m in ['RF', 'HGB']:
        for k, tl in TAC[:4]:
            r = ROB[st][m][k]
            ub = r['asr_P_upper_single_seed_domain_cp']
            rows.append([lab if (m == 'RF' and k == 'a1_idn') else '', m, tl, f'{r["asr_none_seed_min"]*100:.2f}–{r["asr_none_seed_max"]*100:.2f}',
                         f'[{r["asr_none_cluster_lo"]*100:.2f}, {r["asr_none_cluster_hi"]*100:.2f}]', f'{r["seeds_significant_domain_level"]} / 5',
                         f'{hk(st, m, k)} / 5', f'0 / ≤{ub*100:.2f}' if ub is not None else f'{r["asr_P_total_evaded"]} / —'])
table(['Corpus', 'Model', 'Tactic', 'ASR % none, seed range', 'Domain-clustered 95% CI', 'Seeds sig. (domain sign test)', 'Seeds sig. after Holm', 'P: evasions / domain-based bound %'], rows,
      [600, 360, 900, 650, 700, 650, 560, 580], 'Table «T7r»: Dependence-robust inference. Seed range and domain-clustered CI refer to undefended ASR; significance uses a per-seed exact sign test over registrable domains (P vs. none), before and after Holm correction within each seed; seeds are sensitivity analyses, not independent replications. The domain-level bound is an exact Clopper–Pearson bound on the probability that a domain yields any evasion, with the number of distinct domains in the smallest seed as trials; it is not a bound on URL-level ASR.', size=13, first_left=True)
p(f'**Unconditional detection (Table «TUC»).** Conditional ASR counts only URLs detected before the attack. Table «TUC» therefore reports post-attack phishing recall over all phishing test URLs for the strongest attacker we can evaluate, one who applies any of α1–α4 to a URL only where it turns a detection into a miss (selective; per-URL oracle). Under P, post-attack recall equals the defended detector\'s clean recall in every setting and model (largest difference {P_DIFF*100:.2f} points), so the obfuscations remove nothing and the post-attack miss rate is the detector\'s baseline miss rate: on Kaggle {(1-sel("kaggle","RF","P")["recall_clean"])*100:.1f}% (RF), {(1-sel("kaggle","HGB","P")["recall_clean"])*100:.1f}% (HGB) and {(1-sel("kaggle","CharCNN","P")["recall_clean"])*100:.1f}% (CharCNN), and up to {max((1-sel(st,m,"P")["recall_clean"])*100 for st in ST4 for m in M3):.1f}% across settings. Without defense, the selective attacker lowers Kaggle recall by {min(DROP_K.values()):.1f}–{max(DROP_K.values()):.1f} points (RF {sel("kaggle","RF","none")["recall_clean"]*100:.1f}% → {sel("kaggle","RF","none")["recall_selective"]*100:.1f}%, domain-clustered 95% CI {sel("kaggle","RF","none")["recall_selective_cluster95"][0]*100:.1f}–{sel("kaggle","RF","none")["recall_selective_cluster95"][1]*100:.1f}%), and P restores these points; adversarially trained models lose no recall to the trained tactics but start from their own clean recall. Applied blindly to every URL, the obfuscations usually raise the recall of undefended detectors, because obfuscated URLs look unusual to them (for example over-percent encoding raises RF recall on Kaggle from {uc("kaggle","RF","none","a4_overpct")["recall_clean"]*100:.1f}% to {uc("kaggle","RF","none","a4_overpct")["recall_post_attack"]*100:.1f}%); under P blind application changes recall by at most {P_BLIND*100:.2f} points for α1–α4 (results_round14_unconditional.json). Zero ASR therefore means that P neutralizes these obfuscations, not that phishing is detected: after the attack, detection under P is bounded by clean recall, which ranges from {min(RC_P):.1f}% to {max(RC_P):.1f}% across settings and models. These numbers come from a re-execution that stores every post-attack prediction (round14_unconditional.py); it reproduced all {U14["round10_rerun_check"]["checked"]} conditional evaded/detected counts of the original run exactly.')
SETL = {'kaggle': 'Kaggle', 'cross_as_is': 'Kaggle → external', 'phi_within': 'Within PhiUSIIL', 'cross_phi': 'Kaggle → PhiUSIIL'}
rows = []
for m, c, lab in [(m, c, f'{m}, {c}') for m in M3 for c in ('none', 'browser', 'P')] + [('RF-AT', 'none', 'RF-AT (no P)'), ('HGB-AT', 'none', 'HGB-AT (no P)')]:
    rows.append([lab] + [f'{sel(st, m, c)["recall_clean"]*100:.1f} → {sel(st, m, c)["recall_selective"]*100:.1f}' for st in ST4])
table(['Model, defense'] + [SETL[st] for st in ST4], rows, [1200, 950, 950, 950, 950],
      'Table «TUC»: Phishing recall (%) before → after the attack, over all phishing test URLs (baseline misses included), pooled over 5 seeds. Attacker: applies any of α1–α4 to a URL where it turns a detection into a miss (selective). Miss rate = 100 − recall. Within PhiUSIIL the browser rows have high recall only because browser canonicalization of format-stripped URLs also makes the classifiers flag most legitimate URLs (Section 6.7). Domain-clustered intervals and per-tactic and blind values: results_round14_unconditional.json.', size=14, first_left=True)
h2('6.3  Per-Module Ablation')
p('Table «T8» reports ASR per tactic when one module is removed from P. Each removal restores the undefended ASR for exactly one tactic and leaves the others at zero: removing M2 restores α1, M4 restores α2, M3 restores α3 and M1 restores α4. Each module is therefore needed for its own family, and none substitutes for another on these tactics.')
rows = []
for m in ['RF', 'HGB']:
    for k, lab in TAC[:4]:
        a = A[m][k]
        rows.append([m, lab, pc(a['none']['asr'])] + [pc(a[c]['asr']) for c in ['P', 'P-M1', 'P-M2', 'P-M3', 'P-M4']])
table(['Model', 'Tactic', 'None', 'Full P', 'P − M1', 'P − M2', 'P − M3', 'P − M4'], rows,
      [450, 1150, 560, 560, 570, 570, 570, 570], f'Table «T8»: Leave-one-module-out ablation. Pooled ASR (%) per tactic over {NS} seeds.', size=17)
h2('6.4  Browser-Level URL Validity and Equivalence Analysis')
p(f'This analysis establishes what a browser would request; it does not establish that the destination resource exists or that a server responds identically, which would require fetching live URLs. To verify that the attacks are at least valid and browser-equivalent, we parsed every original and attacked URL retained from the Kaggle seed-42 test set with the WHATWG URL Standard [31] parser, the specification browsers implement (Table «T9»). For α2 and α4 the attacked URL parses to the *same* serialized URL as the original in every case (one α4 exception), so a browser would request the identical resource. For the zero-width variant of α3, the browser removes the zero-width character during host processing, again yielding the same URL; the double-slash variant keeps the host but changes the path, so whether the server returns the same page depends on the server. α1 and α5 deliberately produce a *different* host, which the attacker must register: for α1 we confirmed that {EQ["a1_idn"]["skeleton_matches_original"]:,} of {EQ["a1_idn"]["n"]:,} Punycode hosts are homoglyphs of the original (they fold back to it under P), so they are visually confusable lookalike domains rather than identical URLs.')
eqrows = []
note = {'a1_idn': 'Lookalike host (attacker-registered)', 'a2_ipv4': 'Identical URL', 'a3_noise': 'Identical (host) / same host, path changed',
        'a4_overpct': 'Identical URL', 'a5_brand': 'Different host; IP-host variants invalid'}
for k, lab in TAC:
    e = EQ[k]
    eqrows.append([lab, f'{e["n"]:,}', f'{e["both_parse"]:,}', f'{e["same_host"]:,}', f'{e["same_href"]:,}', note[k]])
table(['Tactic', 'Modified', 'Both parse', 'Same host', 'Same URL', 'Interpretation'], eqrows,
      [1050, 600, 600, 600, 600, 1550], 'Table «T9»: WHATWG URL Standard check of attacked vs. original URLs (Kaggle seed-42 test set, variants retained by the validity filter of Section 5.6).', size=17, first_left=True)
sec = 5
if HAS_EXT:
    sec = 6
    h2('6.5  External Validation (RQ4)')
    def gap(src, m): return src['clean'][m]['none']['f1']['mean']
    p(f'Table «T10» reports clean metrics on the independent corpus. Within that corpus, performance is similar to Kaggle (HGB F1 = {ext_f1:.3f}). Transferring a Kaggle-trained model to it is much harder (HGB F1 = {xs_f1:.3f} with schemes stripped, {XA["clean"]["HGB"]["none"]["f1"]["mean"]:.3f} without stripping), consistent with the cross-dataset degradation reported by Butt et al. [12]. Cross-dataset false-positive rates are high: up to {max_fpr_cross*100:.1f}% on the full external corpus and up to {max_fpr_unseen*100:.1f}% on the {UNS['cross_as_is']['RF']['n_unseen']:,} external URLs from domains never seen in training, where F1 is essentially unchanged (RF {UNS['cross_as_is']['RF']['f1_unseen_domains']:.3f} vs. {UNS['cross_as_is']['RF']['f1_all']:.3f}; HGB {UNS['cross_as_is']['HGB']['f1_unseen_domains']:.3f} vs. {UNS['cross_as_is']['HGB']['f1_all']:.3f}, as is). Domain overlap therefore does not explain the cross-dataset F1, but a Kaggle-trained lexical model flags many legitimate external URLs. P changes at most {max(CPD[k][m]['predictions_changed'] for k in ('within_external','cross_scheme_stripped','cross_as_is') for m in ('RF','HGB'))} external predictions in any setting (Table «T5p»). Table «T11» reports ASR: the pattern seen on Kaggle repeats, with IDN homoglyphs the most effective undefended tactic, no observed evasions for α1–α4 under P, and no benefit from the naive baseline except on α4. In these pooled, descriptive tests the α1 and α3 reductions appear significant in both settings; under the dependence-aware analysis (Table «T7r») the within-external α3 reduction is not significant in most seeds, and within the external corpus no α2 evasions occur, so α2 cannot be tested there.')
    rows = []
    for name, src in [('Within external', W), ('Kaggle → external (scheme stripped)', XS), ('Kaggle → external (as is)', XA)]:
        for m in ['RF', 'HGB']:
            for c in ['none', 'P']:
                rows.append([name if (m == 'RF' and c == 'none') else '', m, c, cm(c, 'f1', src=src['clean'][m]), cm(c, 'fpr', 2, 100, src=src['clean'][m]), cm(c, 'roc_auc', src=src['clean'][m])])
    table(['Setting', 'Model', 'Defense', 'F1', 'FPR %', 'ROC-AUC'], rows, [1300, 450, 450, 950, 900, 950],
          f'Table «T10»: Clean performance on the independent corpus [30], {NS} seeds, 95% bootstrap CI.', size=16, first_left=True)
    rows = []
    for name, src in [('Within external', W), ('Kaggle → external (stripped)', XS)]:
        for m in ['RF', 'HGB']:
            for k, lab in TAC:
                a = src['asr'][m][k]; pr = src['paired'][m][k]['P']
                rows.append([name if (m == 'RF' and k == 'a1_idn') else '', m, lab, asr_cell(a['none']), asr_cell(a['naive']), asr_cell(a['P']), pfmt(pr['mcnemar_p'])])
    table(['Setting', 'Model', 'Tactic', 'ASR % none', 'ASR % naive', 'ASR % P', 'McNemar p'], rows,
          [1050, 380, 950, 700, 700, 700, 520], 'Table «T11»: ASR (%) on the independent corpus with exact Clopper–Pearson 95% intervals; p is the exact McNemar test of P vs. none. Counts are in Table «T11c».', size=14, first_left=True)
    rows = []
    for name, src in [('Within external', W), ('Kaggle → external (stripped)', XS), ('Kaggle → external (as is)', XA)]:
        for m in ['RF', 'HGB']:
            for k, lab in TAC:
                a = src['asr'][m][k]; pr = src['paired'][m][k]['P']
                rows.append([name if (m == 'RF' and k == 'a1_idn') else '', m, lab, kn(a['none']), kn(a['naive']), kn(a['P']), f'{pr["b_none_only"]:,} / {pr["c_cond_only"]:,}'])
    table(['Setting', 'Model', 'Tactic', 'none: evaded / detected', 'naive: evaded / detected', 'P: evaded / detected', 'Discordant b / c'], rows,
          [1050, 380, 950, 700, 700, 700, 520], 'Table «T11c»: Counts behind Table «T11» (and the as-is cross-dataset setting), pooled over 5 seeds. b = evaded only without defense, c = evaded only with P.', size=13, first_left=True)
    p(f'**Unseen domains.** To test generalization without domain overlap, Table «T11u» restricts the as-is cross-dataset evaluation to the {R9U["n_unseen_phishing"]:,} external phishing URLs ({R9U["n_unseen_phishing_domains"]:,} registrable domains) whose domain never occurs in the Kaggle data. The rows are a subset of the same attacked variants and predictions as Table «T11c», so every count is at most the full-corpus count. Undefended α1 ASR is {pa(UC["RF"]["a1_idn"]["none"])}% (RF) and {pa(UC["HGB"]["a1_idn"]["none"])}% (HGB) and falls to zero observed evasions under P; after Holm correction the α1 reduction is significant at the domain level in {hk("unseen_cross_as_is","RF","a1_idn")}/5 (RF) and {hk("unseen_cross_as_is","HGB","a1_idn")}/5 (HGB) seeds and the α3 reduction in {hk("unseen_cross_as_is","RF","a3_noise")}/5 and {hk("unseen_cross_as_is","HGB","a3_noise")}/5. Results with schemes stripped are in results_round10.json and are similar.')
    rows = []
    for m in ['RF', 'HGB']:
        for k, lab in TAC:
            r = UC[m][k]
            hold = f'{hk("unseen_cross_as_is", m, k)} / 5' if k != 'a5_brand' else '—'
            sig = f'{sum(x["p"] < 0.05 for x in USG[m][k])} / 5' if k in USG[m] else '—'
            ub = ZB.get(m, {}).get(k, {}).get('upper_97_5')
            rows.append([m, lab, ka(r['none']), asr_cell(r['none']), ka(r['naive']), ka(r['browser']), ka(r['P']), f'≤{ub*100:.2f}' if ub is not None else '—', sig, hold])
    table(['Model', 'Tactic', 'none', 'ASR % none [CP]', 'naive', 'browser', 'P', 'P domain-level bound %', 'Seeds sig.', 'After Holm'], rows,
          [330, 760, 520, 700, 500, 500, 440, 450, 400, 400], f'Table «T11u»: Adversarial evaluation on external phishing URLs from domains unseen in Kaggle training (Kaggle-trained models, URLs as is, 5 seeds pooled; evaded / detected). Subset of the variants in Table «T11c». Significance: per-seed domain-level sign test of P vs. none, before and after Holm correction.', size=12)
h2('6.6  Stronger Baselines and a Neural Detector (RQ2, RQ4)')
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
h2('6.9  Beyond P\'s Rules: Adaptive and Combined Attacks (RQ6)')
p(f'Because the main attacks are inverses of P\'s rules, zero residual ASR there is partly expected by construction. Tables «TADA», «THOLM» and «THELD» therefore report three harder settings on the same Kaggle splits (round11_analysis.py, round12_stats.py, round12b_guard_attacks.py). **Rule-aware homoglyphs (α1A).** With look-alikes outside its table, P no longer restores the host: RF ASR falls only from {r11("RF","a1A_adaptive","none")}% to {r11("RF","a1A_adaptive","P")}% and HGB from {r11("HGB","a1A_adaptive","none")}% to {r11("HGB","a1A_adaptive","P")}% (significant at the domain level after Holm in {r12("RF: P vs none, a1A")["seeds_sig_holm"]}/5 and {r12("HGB: P vs none, a1A")["seeds_sig_holm"]}/5 seeds), and for the CharCNN ASR rises from {r11("CharCNN","a1A_adaptive","none")}% to {r11("CharCNN","a1A_adaptive","P")}% (an increase significant after Holm in {r12("CharCNN: P vs none, a1A")["seeds_sig_holm"]}/5 seeds), because decoding Punycode into rare Unicode characters removes the xn-- token the model associates with phishing. G1 leaves {r11rng("a1A_adaptive","P+guard_mixed_script")}% ASR because some look-alikes (U+0251, U+0261, U+0131) are themselves Latin. G2 removed all observed α1A evasions (significant after Holm in 5/5 seeds for every model). G3 left {gp("G3_uts39_aligned","RF","a1A_adaptive")["evaded"]}/{gp("G3_uts39_aligned","RF","a1A_adaptive")["detected"]:,} (RF), {gp("G3_uts39_aligned","HGB","a1A_adaptive")["evaded"]}/{gp("G3_uts39_aligned","HGB","a1A_adaptive")["detected"]:,} (HGB) and {gp("G3_uts39_aligned","CharCNN","a1A_adaptive")["evaded"]}/{gp("G3_uts39_aligned","CharCNN","a1A_adaptive")["detected"]:,} (CharCNN) evasions (95% CI upper bounds {gp("G3_uts39_aligned","RF","a1A_adaptive")["cp_hi"]*100:.3f}%, {gp("G3_uts39_aligned","HGB","a1A_adaptive")["cp_hi"]*100:.3f}% and {gp("G3_uts39_aligned","CharCNN","a1A_adaptive")["cp_hi"]*100:.3f}%): the residual variants use only the dotless ı (U+0131), a Latin Extended-A letter of Turkish that G3 deliberately allows. **Combined tactics.** For α1+α3 and α2+α3 the reductions under P are significant after Holm in 5/5 seeds for every model; for α1+α4 and α4+α3 few undefended evasions occur (Table «THOLM»), so significance varies, but no evasion under P was observed for any of the four combinations. For α5+α1, P removes the homoglyph part and the residual ASR ({r11rng("c_a5+a1","P")}%) is that of brand padding. **Held-out-tactic adversarial training.** AT on all five tactics also removed the α1A evasions, so it generalizes within the homoglyph family. With a family held out, results depended on the model: RF-AT without α1 still lowered α1 ASR ({r11("RF-AT-no-a1","a1_idn","none")}% vs. {r11("RF","a1_idn","none")}%; Holm {r12("RF: AT-no-a1 vs none, a1")["seeds_sig_holm"]}/5), whereas HGB-AT without α1 raised it ({r11("HGB-AT-no-a1","a1_idn","none")}% vs. {r11("HGB","a1_idn","none")}%; Holm {r12("HGB: AT-no-a1 vs none, a1")["seeds_sig_holm"]}/5); without α3, RF-AT showed no difference ({r11("RF-AT-no-a3","a3_noise","none")}% vs. {r11("RF","a3_noise","none")}%) and HGB-AT was worse ({r11("HGB-AT-no-a3","a3_noise","none")}% vs. {r11("HGB","a3_noise","none")}%; Holm {r12("HGB: AT-no-a3 vs none, a3")["seeds_sig_holm"]}/5). Rule-based canonicalization fails on characters missing from its rules; adversarial training fails, inconsistently across models, on tactic families missing from its training data.')
AK = [('a1A_adaptive', 'α1A'), ('c_a1A+a3', 'α1A+α3'), ('c_a1+a3', 'α1+α3'), ('c_a1+a4', 'α1+α4'), ('c_a4+a3', 'α4+α3'), ('c_a2+a3', 'α2+α3'), ('c_a5+a1', 'α5+α1')]
rows = []
for m in ('RF', 'HGB', 'CharCNN'):
    spec = [('none', 'none', None), ('browser', 'browser', None), ('P', 'P', None)] + [(gn, 'P + ' + GN[gn], gn) for gn in GN]
    for i, (c, lab, gn) in enumerate(spec):
        rows.append([m if i == 0 else '', lab] + [(gpa(gn, m, a) if gn else r11(m, a, c)) for a, _ in AK])
table(['Model', 'Defense'] + [l for _, l in AK], rows, [500, 1060, 490, 490, 490, 490, 490, 490, 500],
      f'Table «TADA»: Attacks beyond P\'s rules (Kaggle, 5 seeds pooled; ASR %). α1A uses only look-alikes outside P\'s table; combined attacks apply two tactics in sequence. Guards G1–G3 are defined in Section 5.8. Counts and exact 95% CIs are in results_round11.json and results_round12_guards.json.', size=13, first_left=True)
rows = []
for lab, e in R12S.items():
    pdl = e['pooled']
    rows.append([lab.split(':')[0], lab.split(': ', 1)[1].replace('P+script guard', 'P+G2').replace('a1A', 'α1A').replace('c_a', 'α').replace('+a', '+α').replace('a1', 'α1').replace('a3', 'α3'),
                 f'{pdl["first_only"]:,} / {pdl["second_only"]:,}', f'{pdl["dom_pos"]:,} / {pdl["dom_neg"]:,}', f'{e["seeds_sig_unadjusted"]}/5', f'{e["seeds_sig_holm"]}/5',
                 'lower' if e['direction'] == 'first lower' else ('higher' if e['direction'] == 'first higher' else 'equal')])
table(['Model', 'Comparison (first vs. second)', 'Discordant URLs b / c', 'Domains + / −', 'Seeds sig.', 'After Holm', 'First condition ASR'], rows,
      [620, 1540, 700, 640, 450, 450, 600], 'Table «THOLM»: Pre-declared family of 22 hypotheses (adaptive, combined and held-out-tactic experiments). b = URLs evaded only under the first condition, c = only under the second; domains + / − = registrable domains with more / fewer evasions under the first condition. Per-seed exact sign test over domains, Holm within each seed; pooled McNemar p-values in results_round12_stats.json.', size=12, first_left=True)
rows = []
for b in ('RF', 'HGB'):
    for i, (m, c, lab) in enumerate([(b, 'none', 'no defense'), (b, 'P', 'P (no retraining)'), (f'{b}-AT-all', 'none', 'AT, all α1–α5'), (f'{b}-AT-no-a1', 'none', 'AT without α1'), (f'{b}-AT-no-a3', 'none', 'AT without α3')]):
        rows.append([b if i == 0 else '', lab, f'{R11["clean"][m][c]["fpr"]*100:.1f}'] + [r11(m, a, c) for a in ('a1_idn', 'a3_noise', 'a1A_adaptive')])
table(['Model', 'Defense', 'FPR %', 'α1 ASR %', 'α3 ASR %', 'α1A ASR %'], rows, [600, 1400, 700, 760, 760, 780],
      'Table «THELD»: Held-out-tactic adversarial training (Kaggle, 5 seeds).', size=15, first_left=True)
p(f'**Unconditional detection under the rule-aware attack.** Over all phishing test URLs, a selective α1A attacker lowers RF recall from {sel11("RF","P","a1A_adaptive")["recall_clean"]*100:.1f}% to {sel11("RF","P","a1A_adaptive")["recall_selective"]*100:.1f}% under P, and to {sel11("RF","P+G3_uts39_aligned","a1A_adaptive")["recall_selective"]*100:.1f}% (clean {sel11("RF","P+G3_uts39_aligned","a1A_adaptive")["recall_clean"]*100:.1f}%) under P+G3; for HGB the values are {sel11("HGB","P","a1A_adaptive")["recall_selective"]*100:.1f}% and {sel11("HGB","P+G3_uts39_aligned","a1A_adaptive")["recall_selective"]*100:.1f}%, and for the CharCNN {sel11("CharCNN","P","a1A_adaptive")["recall_selective"]*100:.1f}% and {sel11("CharCNN","P+G3_uts39_aligned","a1A_adaptive")["recall_selective"]*100:.1f}% (re-execution with all post-attack predictions stored; round14b_unconditional.py, which reproduced all {U14["round11_rerun_check"]["checked"]} classifier-only counts of the original run).')
h2('6.10  Multilingual Benign-Domain Safety (RQ7)')
p(f'Table «TML» reports, per Unicode script, how many of the {N_IDN:,} Tranco IDNs each guard flags. G1 and G2 flag {gfl("G1_mixed_script","tranco_multilingual")} and {gfl("G2_script_guard","tranco_multilingual")} of them ({gfl("G2_script_guard","tranco_multilingual")/N_IDN*100:.0f}% for G2): almost all Cyrillic domains (because P\'s confusable folding turns Cyrillic labels into mixed Cyrillic/Latin ones before the check), every Japanese domain that combines Han and Kana, Korean and Chinese domains that combine Latin with Hangul or Han, and, for G2, every accented-Latin domain. As deployed, after confusable folding, G2 is therefore unsafe for multilingual traffic despite its low flag count on the research corpora; the controlled comparison below shows that folding, not the script rule, causes most of these flags. G3 flags {gfl("G3_uts39_aligned","tranco_multilingual")} of {N_IDN:,} IDNs (both Latin-script domains with characters outside the allowed Latin blocks) and 0 of {N_IDN:,} ASCII controls. On the research corpora, G3 flags {gfl("G3_uts39_aligned","kaggle_all_benign")} of {GF["G3_uts39_aligned"]["kaggle_all_benign"]["n"]:,} Kaggle benign URLs, {gfl("G3_uts39_aligned","external_benign")} of {GF["G3_uts39_aligned"]["external_benign"]["n"]:,} external legitimate URLs and {gfl("G3_uts39_aligned","phiusiil_benign_stripped")} of {GF["G3_uts39_aligned"]["phiusiil_benign_stripped"]["n"]:,} PhiUSIIL legitimate URLs (G2 flags the one legitimate IDN in the external corpus, a German domain with an umlaut). The classifiers themselves are the larger problem: trained on Kaggle, they flag {PS["ASCII control"]["RF"]["none"]["fpr_mean"]*100:.1f}% (RF), {PS["ASCII control"]["HGB"]["none"]["fpr_mean"]*100:.1f}% (HGB) and {PS["ASCII control"]["CharCNN"]["none"]["fpr_mean"]*100:.1f}% (CharCNN) of the ASCII control domains, because bare popular domains resemble Kaggle\'s phishing class more than its benign class. A guard\'s incremental false positives are therefore largely hidden behind the classifier\'s own (G3 added on average {R12P["benign_fpr"]["tranco_multilingual"]["CharCNN"]["incremental_guard"]["G3_uts39_aligned"]["mean_extra_flags_per_seed"]:.1f} flags per seed to the CharCNN on the Tranco set, G2 {R12P["benign_fpr"]["tranco_multilingual"]["CharCNN"]["incremental_guard"]["G2_script_guard"]["mean_extra_flags_per_seed"]:.1f}); the guard\'s own flag rate is the relevant safety measure for a deployment with a better-calibrated classifier.')
MAIN = [k for k, v in sorted(PS.items(), key=lambda kv: -kv[1]['n']) if k != 'ASCII control' and v['n'] >= 5]
rows = []
for k in MAIN + ['__other__', 'ASCII control']:
    if k == '__other__':
        ks = [x for x in PS if x not in MAIN and x != 'ASCII control']; n = sum(PS[x]['n'] for x in ks)
        fl = {gn: sum(PS[x]['guard_flagged'][gn] for x in ks) for gn in GN}
        cnn = {c: sum(PS[x]['CharCNN'][c]['fpr_mean'] * PS[x]['n'] for x in ks) / n for c in ('none', 'P', 'P+G3_uts39_aligned')}
        lab = f'Other scripts ({len(ks)} groups)'
    else:
        n = PS[k]['n']; fl = PS[k]['guard_flagged']; cnn = {c: PS[k]['CharCNN'][c]['fpr_mean'] for c in ('none', 'P', 'P+G3_uts39_aligned')}
        lab = {'MULTI:HAN+KANA': 'Han + Kana (Japanese)', 'ASCII control': 'ASCII control (non-IDN)'}.get(k, k.title())
    rows.append([lab, f'{n:,}'] + [f'{fl[gn]} ({fl[gn]/n*100:.0f}%)' for gn in GN] + [f'{cnn["none"]*100:.1f}', f'{cnn["P"]*100:.1f}', f'{cnn["P+G3_uts39_aligned"]*100:.1f}'])
table(['Script', 'n', 'G1 flagged', 'G2 flagged', 'G3 flagged', 'CharCNN flag % none', 'CharCNN flag % P', 'CharCNN flag % P+G3'], rows,
      [1100, 450, 600, 600, 600, 550, 550, 550], f'Table «TML»: Real internationalized domains from the Tranco list (ID Y82ZG), by Unicode script of their non-ASCII letters, and an equal-size ASCII control. Guard counts are deterministic; CharCNN flag rates on these presumed-benign domains are means over 5 Kaggle-trained seeds (RF and HGB flag {min(min(v[m]["none"]["fpr_mean"] for m in ("RF", "HGB")) for v in PS.values())*100:.0f}–{max(max(v[m]["none"]["fpr_mean"] for m in ("RF", "HGB")) for v in PS.values())*100:.0f}% in every group; results_round12_pipeline.json).', size=12, first_left=True)
FB = [gcp(st, r, 'folded') for st in ('tranco_dev_idn', 'majestic_external') for r in ('G1', 'G2', 'G3', 'HR', 'HR+L')]
NK = GC['meta']['set_sizes']
p(f'**Controlled comparison of the guards (Table «TGC»).** G1/G2 and G3 differ in two respects at once: the script rule and the host representation. Applying every rule to the same representation separates the two. With confusable folding, every rule, including the standards-based HR, flags {min(FB):.0f}–{max(FB):.0f}% of the Tranco and Majestic IDNs, because folding maps Cyrillic and Greek letters to Latin look-alikes and turns single-script labels into mixed-script ones; folding also hides the in-table homoglyphs of α1 from every rule (at most {max(gcp("attack_a1_idn", r, "folded") for r in ("G1", "G2", "G3", "HR", "HR+L")):.2f}% flagged). Without folding, G1 flags {gcv("tranco_dev_idn", "G1", "unfolded")["flagged"]} Tranco and {gcv("majestic_external", "G1", "unfolded")["flagged"]} Majestic names ({gcp("tranco_dev_idn", "G1", "unfolded"):.1f}% and {gcp("majestic_external", "G1", "unfolded"):.1f}%), all of them labels that combine Han with Kana or Latin, or Hangul with Latin, which UTS #39 allows; G2 still flags {gcp("tranco_dev_idn", "G2", "unfolded"):.1f}% and {gcp("majestic_external", "G2", "unfolded"):.1f}% because of accented Latin letters; HR flags none; and G3 flags {gcv("tranco_dev_idn", "G3", "unfolded")["flagged"]} and {gcv("majestic_external", "G3", "unfolded")["flagged"]}. On unfolded hosts every rule flags {gcp("attack_a1_idn", "G1", "unfolded"):.1f}% of the α1 variants. For the rule-aware α1A, the mixed-script rules G1 and HR flag {gcp("attack_a1A_adaptive", "HR", "unfolded"):.1f}%, because many of its look-alikes are Latin-script letters; G3\'s custom Latin rule raises this to {gcp("attack_a1A_adaptive", "G3", "unfolded"):.1f}%, and G2 reaches {gcp("attack_a1A_adaptive", "G2", "unfolded"):.1f}% only at the cost of its benign flags. G3\'s name-based script approximation gave exactly the same flags as the Script_Extensions-based HR+L on all three IDN sets (they differ only on {gcv("kaggle_legitimate", "G3", "unfolded")["flagged"] - gcv("kaggle_legitimate", "HR+L", "unfolded")["flagged"]} malformed Kaggle legitimate URLs). The high benign flag rates of G1 and G2 reported above are therefore mainly a consequence of applying them after folding, and the useful design choices are (i) checking scripts before folding and (ii) a restriction on IPA-type Latin letters, which neither mixed-script detection nor the restriction level of UTS #39 provides.')
rows = []
for rep in ('folded', 'unfolded'):
    for r in ('G1', 'G2', 'G3', 'HR', 'HR+L'):
        rows.append([f'{r}, {rep}'] + [f'{gcv(st, r, rep)["flagged"]:,} ({gcp(st, r, rep):.1f}%)' for st in ('tranco_dev_idn', 'majestic_external', 'umbrella_external')]
                    + [f'{gcp(st, r, rep):.2f}%' for st in ('kaggle_legitimate', 'attack_a1_idn', 'attack_a1A_adaptive')])
table(['Rule, host', f'Tranco IDNs (n = {NK["tranco_dev_idn"]:,})', f'Majestic (n = {NK["majestic_external"]:,})', f'Umbrella (n = {NK["umbrella_external"]})', f'Kaggle legit. (n = {NK["kaggle_legitimate"]:,})', f'α1 attacked (n = {NK["attack_a1_idn"]:,})', f'α1A attacked (n = {NK["attack_a1A_adaptive"]:,})'], rows,
      [800, 700, 700, 700, 700, 700, 700], 'Table «TGC»: Controlled comparison of host-script rules on a common host representation (host of P(u) with or without confusable folding). Benign columns: presumed-benign names flagged; attack columns: share of applicable attacked phishing URLs flagged by the rule alone (Kaggle, 5 seeds). Deployed guards are G1 and G2 folded and G3 unfolded. HR = UTS #39 restriction level from Script_Extensions (ICU, Unicode 17.0) with mixed-number detection, without identifier profiles; HR+L = HR plus G3\'s Latin rule (round14c_guard_compare.py).', size=12, first_left=True)
h2('6.11  External Validation of the Frozen Guard (RQ7)')
p(f'Because G3 was designed after inspecting the Tranco IDNs, we evaluated its frozen version on two further popularity lists. The guards were frozen first: the SHA-256 of guards.py was recorded at {M13["g3_frozen_at_utc"].replace("T", " ").replace("Z", " UTC")}, before any result on the new data was examined, and the evaluation scripts check this hash before running (round13b_majestic_idn.py, round13_external_idn.py). The primary sample is the Majestic Million [37], one million registrable domains ranked by referring subnets (file obtained 6 December 2026; SHA-256 {MM["sha256"][:16]}…; CC BY 3.0). Of its {MM["rows_with_punycode"]:,} Punycode domains, we excluded {MM["excluded_name_overlap_with_tranco_idn"]} whose normalized name (lower-cased, trailing dot and leading www. removed, Punycode decoded) occurs among the Tranco development IDNs; none had to be excluded for a shared registrable domain, failed to decode or lacked a non-ASCII letter, leaving {MM["final_unique_names"]:,} domains. The second sample is the Cisco Umbrella list [36], which also contains subdomains (obtained 6 December 2026; SHA-256 {M13["sha256"][:16]}…; free of charge without an open licence). Of its {M13["rows_with_punycode"]} names with a Punycode label ({M13["unique_normalised"]} after normalization), we excluded {M13["excluded_name_overlap_with_tranco_idn"]} by name and {M13["excluded_registrable_overlap_with_tranco_idn"]} by registrable-domain overlap with the development IDNs and {M13["excluded_no_nonascii_letter"]} without a non-ASCII letter, leaving {M13["final_unique_names"]} names on {M13["final_registrable_domains"]} registrable domains, none of which occurs in the Majestic sample. Both lists are inputs of Tranco, so the evaluation is domain-disjoint, not source-independent, and popularity-ranked names are presumed benign, not verified legitimate.')
p(f'Table «TEXT» reports per-script rates with exact 95% intervals. On Majestic, G3 flagged {xm("G3_uts39_aligned")} of the domains. All eight are variants of one name that replaces the letter a of a well-known cryptocurrency-exchange brand with U+0227 (a with dot above), a letter outside G3\'s allowed Latin ranges; whether they are legitimate is unknown. G3 flagged none of the {XM["CYRILLIC"]["n"]} Cyrillic (95% upper bound {XM["CYRILLIC"]["G3_uts39_aligned"]["cp95"][1]*100:.1f}%), {XM["HANGUL"]["n"]} Hangul ({XM["HANGUL"]["G3_uts39_aligned"]["cp95"][1]*100:.1f}%) or {XM["THAI"]["n"]} Thai domains, and {XM["LATIN"]["n"]-XM["LATIN"]["G3_uts39_aligned"]["flagged"]} of the {XM["LATIN"]["n"]} accented-Latin domains passed. On Umbrella, G3 flagged {x13("G3_uts39_aligned")} of the names, all subdomains of one directory site that mix Latin with single Cyrillic, Armenian or Greek look-alike letters (for example corp\u0585rate). G1 and G2 flagged {xm("G1_mixed_script")} and {xm("G2_script_guard")} of the Majestic domains and {X13["ALL_IDN"]["G1_mixed_script"]["rate"]*100:.0f}% and {X13["ALL_IDN"]["G2_script_guard"]["rate"]*100:.0f}% of the Umbrella names, confirming on unseen data that, as deployed after folding, they are unsafe for multilingual traffic. No guard flagged any of the {MJ["ascii_control"]["n"]:,} and {R13["ascii_control"]["n"]} ASCII control names. Rates for scripts with fewer than 20 domains are not informative. All rates in this section are flag rates on presumed-benign names, not verified false-positive rates.')
UD = {gn: gcv('umbrella_external', r, rep) for gn, (r, rep) in {'G1': ('G1', 'folded'), 'G2': ('G2', 'folded'), 'G3': ('G3', 'unfolded')}.items()}
p(f'**Registrable domains and clustered intervals.** Each Tranco and Majestic name is its own registrable domain, so their name-level intervals are already domain-level. Umbrella names cluster: its {UD["G3"]["n"]} names fall on {UD["G3"]["clusters"]} registrable domains, and all {UD["G3"]["flagged"]} G3 flags fall on one of them. At the registrable-domain level G3 flags {UD["G3"]["clusters_flagged"]} of {UD["G3"]["clusters"]} domains ({UD["G3"]["clusters_flagged"]/UD["G3"]["clusters"]*100:.1f}%; CP {UD["G3"]["cp95_clusters"][0]*100:.1f}–{UD["G3"]["cp95_clusters"][1]*100:.1f}%), G1 {UD["G1"]["clusters_flagged"]} and G2 {UD["G2"]["clusters_flagged"]}. A registrable-domain cluster bootstrap of the name-level rate gives {UD["G3"]["cluster_boot95"][0]*100:.1f}–{UD["G3"]["cluster_boot95"][1]*100:.1f}% for G3, wider than the name-level CP interval ({UD["G3"]["cp95_names"][0]*100:.1f}–{UD["G3"]["cp95_names"][1]*100:.1f}%), which treats the five same-site names as independent. For Majestic the clustered interval for G3 is {gcv("majestic_external", "G3", "unfolded")["cluster_boot95"][0]*100:.2f}–{gcv("majestic_external", "G3", "unfolded")["cluster_boot95"][1]*100:.2f}% (CP {gcv("majestic_external", "G3", "unfolded")["cp95_names"][0]*100:.2f}–{gcv("majestic_external", "G3", "unfolded")["cp95_names"][1]*100:.2f}%). Because Umbrella\'s per-script groups are small and clustered, the Majestic sample is the principal external result.')
SC = sorted(set(XM) | set(X13), key=lambda k: (k == 'ALL_IDN', -(XM.get(k, {}).get('n', 0) + X13.get(k, {}).get('n', 0))))
def cell(d, k, gn):
    if k not in d: return '–'
    v = d[k][gn]; f = lambda x: f'{x*100:.1f}' if (x < 0.1 or x > 0.9) and 0 < x < 1 else f'{x*100:.0f}'
    return f'{v["flagged"]} ({f(v["cp95"][0])}–{f(v["cp95"][1])}%)'
rows = []
for k in SC:
    lab = {'ALL_IDN': 'All external IDNs', 'MULTI:HAN+KANA': 'Han + Kana'}.get(k, k.title())
    rows.append([lab, f'{XM[k]["n"]:,}' if k in XM else '–'] + [cell(XM, k, gn) for gn in GN] + [f'{X13[k]["n"]}' if k in X13 else '–', cell(X13, k, 'G3_uts39_aligned')])
table(['Script', 'Majestic n', 'G1 (95% CI)', 'G2 (95% CI)', 'G3 (95% CI)', 'Umbrella n', 'G3 (95% CI)'], rows, [800, 600, 750, 750, 750, 600, 750],
      f'Table «TEXT»: External validation of the frozen guards on internationalized names that are domain-disjoint from the Tranco development IDNs: {MM["final_unique_names"]:,} Majestic Million domains and {M13["final_unique_names"]} Cisco Umbrella names ({M13["final_registrable_domains"]} registrable domains). Flag counts with exact Clopper–Pearson 95% intervals; presumed-benign names.', size=14, first_left=True)
h2('6.12  Latency and Incremental False Positives of the Complete Pipeline (RQ5, RQ7)')
p(f'Table «TLAT» reports per-URL latencies of every stage and of the complete pipeline (P, G3, features and model), measured in one run on the machine that ran all experiments (cloud VM, 2 vCPU, Python {R["meta"]["python"]}, scikit-learn 1.9.1, single thread). P costs {LT["P"]["mean"]:.3f} ms and the G3 guard (including its own call of P) {LT["guard_G3_on_P_output"]["mean"]:.3f} ms, together about {(LT["P"]["mean"]+LT["guard_G3_on_P_output"]["mean"])/LT["full_hgb"]["mean"]*100:.0f}% of the complete HGB pipeline and {(LT["P"]["mean"]+LT["guard_G3_on_P_output"]["mean"])/LT["full_rf"]["mean"]*100:.0f}% of the RF pipeline. A separate earlier measurement gave {L["P"]["mean"]:.3f} ms for P on the same hardware class; absolute timings vary with machine load, so we report relative costs. Incremental false positives of the guard over the classifier alone are reported in Section 6.10 and in results_round12_pipeline.json → benign_fpr; on the external and PhiUSIIL legitimate URLs G3 adds none.')
table(['Stage', 'Mean (ms)', 'Median (ms)', 'p99 (ms)'],
      [[nm, f'{LT[k]["mean"]:.3f}', f'{LT[k]["p50"]:.3f}', f'{LT[k]["p99"]:.3f}'] for nm, k in [('Layer P', 'P'), ('G3 guard (incl. its own P call)', 'guard_G3_on_P_output'), ('Feature extraction Φ', 'features'),
        ('RF: Φ + inference', 'rf_infer'), ('HGB: Φ + inference', 'hgb_infer'), ('CharCNN inference', 'cnn_infer'), ('Complete: P + G3 + Φ + RF', 'full_rf'), ('Complete: P + G3 + Φ + HGB', 'full_hgb'), ('Complete: P + G3 + CharCNN', 'full_cnn')]],
      [2200, 930, 930, 940], f'Table «TLAT»: Per-URL latency (N = {LT["n_urls"]:,} Kaggle seed-42 test URLs, single thread; RF with one job).', size=17, first_left=True)
h1('7.  Reproducibility')
p('The harness (run_experiments_v9.py with common.py and the WHATWG checker whatwg_check.js), the analysis scripts for overlap, dependence-robust statistics, paired clean differences and latency (round8_analysis.py) and for unseen-domain adversarial evaluation and multiplicity correction (round9_analysis.py), Layer P v1.1 (url_preprocessor.py, 11 named unit tests), the results file (results_v9.json), per-URL predictions for every set, seed, model, tactic and defense (predictions_v9.csv.gz), the seed-42 attacked URL pairs, the baseline and cross-corpus analysis (round10_analysis.py with charcnn.py and whatwg_canon.js; results_round10.json; per-URL attack outcomes for every setting, seed, model, defense and tactic in predictions_round10.csv.gz), the sampled dataset with domain keys, run logs, the adaptive-attack, statistics and pipeline analyses (round11_analysis.py, round11b_guard.py, round12_stats.py, round12_pipeline.py, round12b_guard_attacks.py, guards.py) with their results files and logs, the verification script verify_all.py, the external guard validation (round13b_majestic_idn.py and round13_external_idn.py, with the freeze record of guards.py), the unconditional-recall re-executions and guard comparison (round14_unconditional.py, round14b_unconditional.py, round14c_guard_compare.py, uts39_hr.js, round14_summarise.py), a reproduction protocol for third parties (REPRODUCTION_PROTOCOL.md), a pinned dependency list with the exact versions used, a one-command reproduction script (reproduce.sh) and the table-generation script are supplied as supplementary material. round10_analysis.py re-derives all RF and HGB counts of results_v9.json from scratch for the Kaggle and both cross-dataset settings; ' + f'{RDC["compared"]} of {RDC["compared"]} evaded/detected pairs matched exactly.' + ' The same materials are publicly available at ' + REPO + '. Every table in Sections 5–6 is generated from the results files by script. All reported counts were recomputed from the raw per-URL predictions by a separate verification script, and one experiment seed was re-executed from scratch, by the author; no other researcher has yet reproduced the experiments.')
TN = 13 if HAS_EXT else 11
table(['Item', 'Status', 'Location'],
      [['Dataset checksums', 'SHA-256 recorded', 'results_v9.json → meta' + (', external_meta' if HAS_EXT else '')],
       ['Split procedure', f'Domain-grouped, {NS} seeds', 'run_experiments_v9.py; Table «T4»'],
       ['ASR counts and tests', 'Pooled k/n, Clopper–Pearson, McNemar', 'results_v9.json → asr, paired; Table A1'],
       ['Functional validity', 'WHATWG parser filter', 'whatwg_check.js; Table «T9»'],
       ['Per-URL predictions', 'Released', 'predictions_v9.csv.gz'],
       ['Idempotency check', f'{idem_ok:,}/{idem_n:,} URLs', 'results_round8.json → idempotency'],
       ['Latency (RF and HGB)', 'Measured', 'results_round8.json → latency_ms'],
       ['Overlap and dependence analyses', 'Released', 'round8_analysis.py; results_round8.json'],
       ['Public repository', 'Withheld for review' if ANON else 'Public', 'Supplementary material' if ANON else f'github.com/torjoymorshad/phishing-layer-p @ {COMMIT}'],
       ['Baselines, CharCNN, PhiUSIIL, operating points, corrected unseen-domain subset, Holm', 'Released', 'round10_analysis.py; results_round10.json'],
       ['Third-party reproduction', 'Not yet performed (protocol and report template supplied)', 'REPRODUCTION_PROTOCOL.md'],
       ['External guard validation', f'{MM["final_unique_names"]:,} Majestic + {M13["final_unique_names"]} Umbrella names; guards frozen', 'round13b_majestic_idn.py; round13_external_idn.py; results_round13*.json; g3_freeze_record.json'],
       ['Unconditional post-attack recall', 'Re-executed with all post-attack predictions stored; conditional counts reproduced', 'round14_unconditional.py; round14b_unconditional.py; results_round14_unconditional.json'],
       ['Controlled guard comparison', '5 rules × 2 host representations; equivalence with guards.py checked', 'round14c_guard_compare.py; uts39_hr.js; results_round14c_guard_compare.json'],
       ['Verification from raw predictions (author-conducted)', f'{N_VER:,} counts, 0 mismatches; statistics re-implemented; seed 42 re-executed', 'verify_all.py; results/verification_report.json'],
       ['Separate re-derivation of main-experiment counts (author)', f'{RDC["compared"]}/{RDC["compared"]} exact matches', 'results_round10.json → rederivation_check']],
      [1700, 1600, 1700], f'Table «TCHK»: Reproducibility checklist.', size=18, first_left=True)

h1('8.  Discussion')
h2('8.1  Summary of Findings')
p(f'**RQ1:** Simple syntactic obfuscations cause modest but real evasion of lexical and character-level detectors, concentrated in IDN homoglyphs and zero-width/slash injection. **RQ2:** P removes the observed evasion for α1–α4 without retraining, so post-attack recall under P equals clean recall and the remaining misses are baseline misses; naive unquote() helps only for α4; browser canonicalization covers α2, α4 and part of α3 but not α1; adversarial training covers the trained tactics at roughly double the RF false-positive rate. **RQ3:** On the three research corpora P changes at most {max_changed*100:.2f}% of clean predictions, but it does change predictions on IDN-heavy traffic. **RQ4:** The pattern holds on two further corpora, on unseen domains and for a character-level CNN, although transfer itself sharply reduces accuracy. **RQ5:** P and the G3 guard add about {LT["P"]["mean"]+LT["guard_G3_on_P_output"]["mean"]:.2f} ms per URL. **RQ6:** A rule-aware attacker defeats P alone; a host-script guard closes most of that gap, P handles the four evaluated pairwise combinations, and adversarial training does not reliably transfer to held-out families. **RQ7:** Script guards applied after confusable folding flag most legitimate non-Latin and accented domains; applied before folding, mixed-script detection flags 1–3% and the UTS #39 restriction level none, but only a restriction on IPA-type Latin letters catches most out-of-table look-alikes; the UTS #39-inspired G3 flags {gfl("G3_uts39_aligned","tranco_multilingual")} of {N_IDN:,} development IDNs and {XM["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} of {XM["ALL_IDN"]["n"]:,} unseen Majestic Million domains. The deployment limitation remains: the Kaggle-trained classifiers flag {PS["ASCII control"]["CharCNN"]["none"]["fpr_mean"]*100:.0f}–{PS["ASCII control"]["RF"]["none"]["fpr_mean"]*100:.0f}% of popular ASCII domains and nearly all popular IDNs, so the full system is not deployable as is.')
p('A further lesson concerns evaluation design. A Tranco-derived benign set combined with Kaggle phishing makes the clean task trivially easy (Section 5.1), and an implementation that silently skips host-level modules on scheme-less URLs can make a defense appear to *increase* ASR; both effects come from the evaluation, not from the defense. Robustness studies on URL data should check for source-format shortcuts before interpreting adversarial results [12,18].')
h2('8.2  Brand Padding (α5)')
p('P does not address subdomain brand padding. No syntactic rule can decide whether a subdomain label is adversarial without knowing which organisation owns the brand; stripping subdomains would damage legitimate multi-level domains. In our data α5 rarely evaded the classifiers, but this may not hold for models that weight brand tokens differently. A brand-to-domain allowlist or a second-stage model are possible directions.')
h2('8.3  Limitations and Threats to Validity')
bullet('**Detection versus ASR:** Zero ASR means that no detected phishing URL was turned into a miss; it does not mean that phishing is detected. Post-attack recall is bounded by clean recall, which is low for some settings (Section 6.2).')
bullet('**Adaptive attackers:** The rule-aware attacker A2 knows P\'s table but does not query the classifier; classifier-aware optimization, and look-alikes that are legitimate letters of a single script (for example a whole-script Cyrillic spoof, or the dotless ı that G3 allows), remain open.')
bullet('**Combinations:** Only pairs of tactics were combined; longer chains were not evaluated.')
bullet(f'**Guard design and validation:** G3 was specified after observing G1 and G2 on the Tranco IDNs. Its frozen version was then evaluated on {MM["final_unique_names"]:,} Majestic Million and {M13["final_unique_names"]} Cisco Umbrella names that are domain-disjoint from the development set (Section 6.11); several scripts have few names, both lists also feed Tranco, and the names are presumed rather than verified benign. G3 is inspired by, but does not conform to, UTS #39; the closer HR baseline still omits identifier profiles.')
bullet('**Multilingual benign proxy:** Tranco, Majestic and Umbrella rank popular domains; popularity is not verified legitimacy, and both samples over-represent some scripts and include adult content. Script-level rates for scripts with fewer than 20 domains are unreliable.')
bullet('**Corpora:** Three corpora were used. Two date from 2020 or earlier; PhiUSIIL is more recent but has strong format cues that we removed by stripping scheme, www. and trailing slash from both classes, which also removes information a real detector could use.')
bullet('**No temporal split:** None of the corpora provides per-URL observation timestamps, so concept drift is not measured.')
bullet('**Adversarial-training comparison:** one augmentation ratio was tested, and held-out-tactic AT only for α1 and α3 (Section 6.9).')
bullet('**Server-side equivalence:** The WHATWG check establishes what a browser requests, not what a server returns; the double-slash variant of α3 may be served differently by some servers.')
bullet('**Statistical power and dependence:** α2 applies to few URLs and α4 rarely evades, so their reductions are not significant for all models; on the external corpus the α3 reduction is not significant in most seeds. Pooled intervals treat repeated and same-domain URLs as independent and are descriptive; inference rests on the per-seed and domain-clustered analyses.')
bullet(f'**Dataset overlap:** {OV["P_canonical_then_normalized"]["external_urls_matched"]} external URLs match Kaggle-sample URLs after normalization and {OV["registrable_domain"]["external_urls_on_shared_domains"]/EM["after_dedup"]*100:.0f}% share a registrable domain with it; results on unseen domains are reported separately and are similar.')
bullet(f'**Model scope and accuracy:** Two tree ensembles and one small character-level CNN were evaluated; transformer detectors [10] were not. At a 0.5 threshold, false-positive rates are about 9% within Kaggle, up to {max_fpr_cross*100:.1f}% on the 2020 external corpus and {PHI_X_FPR*100:.0f}% on PhiUSIIL across datasets, and Kaggle-trained models flag {PS["ASCII control"]["CharCNN"]["none"]["fpr_mean"]*100:.0f}–{PS["ASCII control"]["RF"]["none"]["fpr_mean"]*100:.0f}% of popular bare domains. The detectors are research baselines, not deployable filters.')
h2('8.4  Ethical Considerations')
p('All URLs come from public datasets and the public Tranco list. No URL was fetched or visited; the WHATWG check and the guards parse strings locally. No human subjects were involved. P is a defensive tool, and the attack generators implement only well-documented obfuscations; the rule-aware variant uses look-alike characters that are listed in public Unicode data.')

h1('9.  Conclusion')
p(f'We evaluated a deterministic, model-agnostic URL canonicalization layer and a host-script guard that extends it. On three corpora and three model families, the layer removed the observed evasion of the four syntactic obfuscation families it inverts and of the four evaluated pairwise combinations, with no observed clean cost on the research corpora and no retraining; it goes beyond browser canonicalization for IDN homoglyphs. Against a rule-aware attacker using look-alikes outside its table, P alone is not sufficient: a UTS #39-inspired script guard with custom Latin restrictions reduced those evasions to {g3rng("a1A_adaptive")}% while flagging {gfl("G3_uts39_aligned","tranco_multilingual")} of {N_IDN:,} development IDNs and {XM["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} of {XM["ALL_IDN"]["n"]:,} unseen, domain-disjoint Majestic Million domains, and {X13["ALL_IDN"]["G3_uts39_aligned"]["flagged"]} of {X13["ALL_IDN"]["n"]} Cisco Umbrella names (one registrable domain), whereas simpler guards applied after confusable folding flagged {gfl("G2_script_guard","tranco_multilingual")/N_IDN*100:.0f}% of the development IDNs and {XM["ALL_IDN"]["G2_script_guard"]["rate"]*100:.0f}% of the Majestic domains; a controlled comparison attributes most of this to folding rather than to the script rule. Because P only neutralizes obfuscations, post-attack detection under P equals the detector\'s clean recall. Adversarial training is complementary: it covers brand padding but costs clean accuracy and does not reliably transfer to held-out tactic families. The layer and guard add about {LT["P"]["mean"]+LT["guard_G3_on_P_output"]["mean"]:.2f} ms per URL. The underlying URL-only classifiers remain the main limitation: they flag most popular domains, including most internationalized ones, and generalize poorly across corpora. P and the guard are a lightweight pre-processing component for known encoding variants, not a deployable detector and not a defense against classifier-aware attackers.')
p('Future work: (1) the full Unicode confusables table and skeleton comparison against a brand list; (2) classifier-aware adaptive attacks; (3) a source-independent, verified-benign multilingual sample and a fully conforming UTS #39 implementation with identifier profiles; (4) time-stamped phishing feeds; (5) brand-padding detection; (6) P combined with adversarial training, and transformer detectors.')

h1('Use of Generative AI')
p("Generative AI was used substantially in this work. The tool was Anthropic\'s Claude, model Claude Opus 5.5, accessed through claude.ai in 2026. It was used, under the author\'s direction and review, to write and debug the experiment, analysis and verification code, run the experiments, generate all tables and figures from the results files, check references, and draft and revise the text. The sections generated with this tool are: the Abstract, Sections 1–9, the Appendix and the Korean abstract (all text), all tables and figures, and all code. The verification described in Section 7 was performed by the author with scripts written by the same tool; it is not an independent replication, and no other researcher has yet re-run the experiments. All reported numbers are produced by the released scripts from the released results files, and the released per-URL outcomes allow every count to be re-derived. The author takes full responsibility for the veracity and correctness of all material in this paper, including AI-generated material.")

h1('Acknowledgements')
if ANON: p('Omitted for double-blind review.')
else: p('The author thanks the faculty of Information System & Security, Busan International College, Tongmyong University, for guidance and support. This research used the publicly available Kaggle Phishing Site URLs dataset' + (', the Web Page Phishing Detection dataset of Hannousse and Yahiouche, the PhiUSIIL Phishing URL Dataset of Prasad and Chandra' if HAS_EXT else '') + ' and the Tranco list.')

h1('References')
REFS = [
 'Verizon. (2021). 2021 Data Breach Investigations Report. Verizon Business. https://www.verizon.com/business/resources/reports/dbir/',
 'Sahingoz, O. K., Buber, E., Demir, O., & Diri, B. (2019). Machine learning based phishing detection from URLs. Expert Systems with Applications, 117, 345–357. https://doi.org/10.1016/j.eswa.2018.09.029',
 'Biggio, B., & Roli, F. (2018). Wild patterns: Ten years after the rise of adversarial machine learning. Pattern Recognition, 84, 317–331. https://doi.org/10.1016/j.patcog.2018.07.023',
 'Goodfellow, I., Shlens, J., & Szegedy, C. (2015). Explaining and harnessing adversarial examples. ICLR 2015. arXiv:1412.6572.',
 'Tramèr, F., Kurakin, A., Papernot, N., Goodfellow, I., Boneh, D., & McDaniel, P. (2018). Ensemble adversarial training: Attacks and defenses. ICLR 2018. arXiv:1705.07204.',
 'Canali, D., Cova, M., Vigna, G., & Kruegel, C. (2011). Prophiler: A fast filter for the large-scale detection of malicious web pages. Proc. WWW 2011, 197–206. https://doi.org/10.1145/1963405.1963436',
 'Ma, J., Saul, L. K., Savage, S., & Voelker, G. M. (2009). Beyond blacklists: Learning to detect malicious web sites from suspicious URLs. Proc. KDD 2009, 1245–1254. https://doi.org/10.1145/1557019.1557153',
 'McGrath, D. K., & Gupta, M. (2008). Behind phishing: An examination of phisher modi operandi. Proc. 1st USENIX Workshop on Large-Scale Exploits and Emergent Threats (LEET 08). https://www.usenix.org/conference/leet-08/behind-phishing-examination-phisher-modi-operandi',
 'Aljofey, A., Jiang, Q., Qu, Q., Huang, M., & Niyigena, J.-P. (2020). An effective phishing detection model based on character level convolutional neural network from URL. Electronics, 9(9), 1514. https://doi.org/10.3390/electronics9091514',
 'Maneriker, P., Stokes, J. W., Garcia Lazo, E., Carutasu, D., Tajaddodianfar, F., & Gururajan, A. (2021). URLTran: Improving phishing URL detection using transformers. Proc. IEEE MILCOM 2021. arXiv:2106.05256.',
 'Blum, A., Wardman, B., Solorio, T., & Warner, G. (2010). Lexical feature based phishing URL detection using online learning. Proc. AISec 2010, 54–60. https://doi.org/10.1145/1866423.1866434',
 'Butt, A. U. R., Asif, M., Waris, M., Talib, A. M., Alshuhri, S., & Alomran, A. (2026). Does phishing detection transfer? A cross-dataset audit of lexical URL classifiers, dataset artifacts and calibrated abstention. International Journal of Advanced Computer Science and Applications, 17(11), 1170–1181.',
 'Khonji, M., Iraqi, Y., & Jones, A. (2013). Phishing detection: A literature survey. IEEE Communications Surveys & Tutorials, 15(4), 2091–2121. https://doi.org/10.1109/SURV.2013.032213.00009',
 'Mohammad, R. M., Thabtah, F., & McCluskey, L. (2014). Predicting phishing websites based on self-structuring neural network. Neural Computing and Applications, 25(2), 443–458. https://doi.org/10.1007/s00521-013-1490-z',
 'Liang, B., Su, M., You, W., Shi, W., & Yang, G. (2016). Cracking classifiers for evasion: A case study on the Google\'s phishing pages filter. Proc. WWW 2016, 345–356. https://doi.org/10.1145/2872427.2883060',
 'Apruzzese, G., Colajanni, M., Ferretti, L., & Marchetti, M. (2019). Addressing adversarial attacks against security systems based on machine learning. Proc. 11th Int. Conf. on Cyber Conflict (CyCon 2019), 1–18. https://doi.org/10.23919/CYCON.2019.8756865',
 'Sabir, B., Babar, M. A., Gaire, R., & Abuadbba, A. (2022). Reliability and robustness analysis of machine learning based phishing URL detectors. IEEE Transactions on Dependable and Secure Computing. https://doi.org/10.1109/TDSC.2022.3218043',
 'Mia, M., Derakhshan, D., & Pritom, M. M. A. (2024). Can features for phishing URL detection be trusted across diverse datasets? A case study with explainable AI. arXiv:2411.09813.',
 'Apruzzese, G., Conti, M., & Yuan, Y. (2022). SpacePhish: The evasion-space of adversarial attacks against phishing website detectors using machine learning. Proc. ACSAC 2022, 171–185. https://doi.org/10.1145/3564625.3567980',
 'Madry, A., Makelov, A., Schmidt, L., Tsipras, D., & Vladu, A. (2018). Towards deep learning models resistant to adversarial attacks. ICLR 2018. arXiv:1706.06083.',
 'Yuan, Y., Apruzzese, G., & Conti, M. (2024). Multi-SpacePhish: Extending the evasion-space of adversarial attacks against phishing website detectors using machine learning. Digital Threats: Research and Practice, 5(2), Article 16. https://doi.org/10.1145/3638253',
 'Berners-Lee, T., Fielding, R., & Masinter, L. (2005). RFC 3986: Uniform Resource Identifier (URI): Generic syntax. IETF. https://www.rfc-editor.org/rfc/rfc3986',
 'Costello, A. (2003). RFC 3492: Punycode: A Bootstring encoding of Unicode for IDNA. IETF. https://www.rfc-editor.org/rfc/rfc3492',
 'Davis, M., & Suignard, M. (2025). Unicode Technical Standard #39: Unicode security mechanisms (Version 17.0.0). Unicode Consortium. https://www.unicode.org/reports/tr39/',
 'Klensin, J. (2010). RFC 5891: Internationalized domain names in applications (IDNA): Protocol. IETF. https://doi.org/10.17487/RFC5891',
 'Tiwari, T. (2020). Phishing Site URLs [Dataset], Version 1. Kaggle. Database Contents License (DbCL) 1.0. https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls',
 'Le Pochat, V., Van Goethem, T., Tajalizadehkhoob, S., Korczyński, M., & Joosen, W. (2019). Tranco: A research-oriented top sites ranking hardened against manipulation. Proc. NDSS 2019. https://doi.org/10.14722/ndss.2019.23386',
 'Hannousse, A., & Yahiouche, S. (2021). Towards benchmark datasets for machine learning based website phishing detection: An experimental study. Engineering Applications of Artificial Intelligence, 104, 104347. https://doi.org/10.1016/j.engappai.2021.104347 (arXiv:2010.12847).',
 'Hannousse, A., & Yahiouche, S. (2020). Web page phishing detection [Dataset], Version 2. Mendeley Data. https://doi.org/10.17632/c2gw7fy2j4.2',
 'WHATWG. (n.d.). URL Standard (Living Standard). Retrieved 2026, from https://url.spec.whatwg.org/',
 'Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.',
 'Prasad, A., & Chandra, S. (2024). PhiUSIIL: A diverse security profile empowered phishing URL detection framework based on similarity index and incremental learning. Computers & Security, 136, 103545. https://doi.org/10.1016/j.cose.2023.103545',
 'Prasad, A., & Chandra, S. (2024). PhiUSIIL Phishing URL (Website) [Dataset]. UCI Machine Learning Repository. https://archive.ics.uci.edu/dataset/967',
 'Le, H., Pham, Q., Sahoo, D., & Hoi, S. C. H. (2018). URLNet: Learning a URL representation with deep learning for malicious URL detection. arXiv:1802.03162.',
 'Cisco. (2026). Cisco Umbrella Popularity List: Top 1 million domains [Dataset]. Retrieved 6 December 2026, from https://s3-us-west-1.amazonaws.com/umbrella-static/index.html',
 'Majestic. (2026). The Majestic Million [Dataset]. CC BY 3.0. Retrieved 6 December 2026, from https://majestic.com/reports/majestic-million',
]
for i, r in enumerate(REFS, 1):
    ref(f'[{i}]' + (' ' if i >= 10 else '  ') + r)

# ------------------------------------------------------------------ Appendix: per-seed counts
h1('Appendix A.  Per-Seed ASR Counts')
p('Table A1 lists, for the two tactics with the most evasions, the per-seed counts behind Tables «T6»–«T7» (Kaggle). All other tactics and conditions are in results_v9.json.')
rows = []
for m in ['RF', 'HGB']:
    for k, lab in TAC[:3:2]:
        for dn, dp in zip(A[m][k]['none']['per_seed'], A[m][k]['P']['per_seed']):
            rows.append([m, lab, dn['seed'], f'{dn["phish_test"]:,}', f'{dn["applicable"]:,}', f'{dn["evaded"]:,} / {dn["detected"]:,}', f'{dp["evaded"]:,} / {dp["detected"]:,}'])
table(['Model', 'Tactic', 'Seed', 'Phishing test', 'Modified', 'none: evaded / detected', 'P: evaded / detected'], rows,
      [450, 1000, 450, 650, 650, 900, 900], 'Table A1: Per-seed counts. "Modified" counts URLs the tactic changed before the validity filter; "detected" counts valid modified URLs flagged before attack.', size=15)

# ------------------------------------------------------------------ Korean abstract
B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
h1('국문 초록 (Korean Abstract)')
B.append(para('**결정론적 URL 정규화가 기계학습 기반 피싱 URL 탐지의 적대적 강건성에 미치는 효과와 한계**', '<w:keepNext/><w:spacing w:after="80"/><w:jc w:val="center"/>'))
p(f'어휘 기반 기계학습 피싱 URL 탐지기는 IDN 동형 문자, 비표준 IPv4 표기, 폭 없는 문자, 과도한 퍼센트 인코딩, 브랜드 서브도메인 덧붙이기와 같은 구문적 난독화로 회피될 수 있다. 본 연구는 특징 추출 전에 표준 URL 정규화(RFC 3986, IDNA/Punycode, Unicode TS #39)를 적용하는 결정론적 계층 P와 이를 확장하는 호스트 문자 체계(script) 검사기를 실증적으로 평가한다. 본 연구의 기여는 새로운 알고리즘이 아니라 평가 자체이다. Kaggle과 Tranco를 결합한 벤치마크는 URL 접두사 규칙 하나로 분리되고(F1 = {diag["f1"]:.4f}) PhiUSIIL에도 유사한 형식 단서가 있다(F1 = {PHM["format_rule_f1_raw"]:.3f}). 세 데이터셋에서 도메인 단위 분할과 랜덤 포레스트·그래디언트 부스팅·문자 단위 CNN을 사용한 결과, 재학습 없이 적용한 P는 자신이 역변환하는 네 가지 난독화와 평가한 네 가지 쌍별 결합에서 관찰된 회피를 모두 제거하였고 정상 예측은 최대 {max_changed*100:.2f}%만 변경하였다. 따라서 공격 후 P의 피싱 재현율은 정상 재현율과 같으며(Kaggle에서 {sel("kaggle","RF","P")["recall_clean"]*100:.0f}–{sel("kaggle","CharCNN","P")["recall_clean"]*100:.0f}%), 방어가 없을 때 선택적 공격자는 재현율을 {min(DROP_K.values()):.1f}–{max(DROP_K.values()):.1f}%p 낮춘다. 남은 미탐지는 공격 이전부터의 미탐지이다. 브라우저 정규화는 IDN 동형 문자 회피를 제거하지 못했고, 적대적 학습은 랜덤 포레스트의 오탐률을 {XC["kaggle"]["RF"]["none"]["fpr"]*100:.1f}%에서 {AT_FPR["RF"]*100:.1f}%로 높였으며 학습에서 제외된 공격 유형으로 일관되게 일반화되지 않았다. P의 표에 없는 유사 문자는 여전히 P를 회피하였다(RF ASR {r11("RF","a1A_adaptive","P")}% 대 {r11("RF","a1A_adaptive","none")}%). 사용자 정의 라틴 문자 규칙을 추가한 UTS #39 기반 검사기는 이 회피를 {g3rng("a1A_adaptive")}%로 줄였고, 설계에 사용한 Tranco IDN {N_IDN:,}개 중 {gfl("G3_uts39_aligned","tranco_multilingual")}개, 처음 보는 Majestic Million 도메인 {XM["ALL_IDN"]["n"]:,}개 중 {XM["ALL_IDN"]["G3_uts39_aligned"]["flagged"]}개, Cisco Umbrella 이름 {X13["ALL_IDN"]["n"]}개 중 {X13["ALL_IDN"]["G3_uts39_aligned"]["flagged"]}개(등록 도메인 1개)를 차단하였다. 통제 비교 결과, 단순한 검사기의 높은 정상 도메인 차단율({gfl("G2_script_guard","tranco_multilingual")/N_IDN*100:.0f}%, {XM["ALL_IDN"]["G2_script_guard"]["rate"]*100:.0f}%)은 주로 혼동 문자 변환 이후의 호스트를 검사하기 때문임이 확인되었다. 기반 분류기는 여전히 인기 도메인의 {PS["ASCII control"]["CharCNN"]["none"]["fpr_mean"]*100:.0f}–{PS["ASCII control"]["RF"]["none"]["fpr_mean"]*100:.0f}%를 피싱으로 판정하고 데이터셋 간 일반화가 약하므로, P와 검사기는 배포 가능한 탐지기가 아니라 전처리 구성 요소이다.')
B.append(para('**주제어 —** 적대적 기계학습; 피싱 URL 탐지; URL 정규화; 문제 공간 회피; 데이터셋 편향; 다국어 도메인; 재현성', '<w:spacing w:after="200"/>'))

# ------------------------------------------------------------------ write
body_xml = ''.join(B)
_order = []
for _m in re.finditer(r'Table «(T[0-9A-Za-z]+)»:', body_xml):
    if _m.group(1) not in _order: _order.append(_m.group(1))
_map = {k: str(i + 1) for i, k in enumerate(_order)}
body_xml = re.sub(r'«(T[0-9A-Za-z]+)»', lambda m: _map[m.group(1)], body_xml)
assert '«' not in body_xml
def _remap(m):
    nums = [int(n) for n in re.split(r',\s*', m.group(1))]
    return '[' + ','.join(str(n - 1 if n >= 23 else n) for n in nums) + ']'
_i = body_xml.index('>References<')
body_xml = re.sub(r'\[(\d+(?:,\s*\d+)*)\]', _remap, body_xml[:_i]) + body_xml[_i:]
doc = open(SRC + '/word/document.xml').read()
pre = doc[:doc.index('<w:body>') + len('<w:body>')]
sect = doc[doc.rindex('<w:sectPr'):doc.index('</w:body>')]
open(DST + '/word/document.xml', 'w').write(pre + body_xml + sect + '</w:body></w:document>')
print('elements:', len(B), 'external:', HAS_EXT)
if ANON:
    fp = DST + '/word/footer1.xml'; f = open(fp).read()
    open(fp, 'w').write(f.replace('Morshad, Tongmyong University 2026', 'Anonymous submission'))
    cp_ = DST + '/docProps/core.xml'; c = open(cp_).read()
    open(cp_, 'w').write(re.sub(r'<dc:creator>[^<]*', '<dc:creator>Anonymous', re.sub(r'<cp:lastModifiedBy>[^<]*', '<cp:lastModifiedBy>Anonymous', c)))
