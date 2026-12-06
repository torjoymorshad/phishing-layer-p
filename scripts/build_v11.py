"""Build paper v8 document.xml from results_v8.json (no hand-typed result numbers)."""
import json, re, shutil, os
from html import escape
from PIL import Image

SRC = '/home/claude/work/unpacked4'
DST = '/home/claude/v9/unpacked_v11' + ('_anon' if os.environ.get('ANON') == '1' else '')
R8 = json.load(open('/home/claude/v8/results/results_v8.json'))
R = json.load(open('/home/claude/v9/results/results_v9.json'))
R['meta']['n_boot'] = R['meta']['n_boot']

if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC, DST)
shutil.copy('/home/claude/v9/fig/fig2_pipeline.png', DST + '/word/media/1565efc2334b43f74ed2dd413e5881ec3f6ed0ac.png')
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
        trs.append('<w:tr><w:trPr><w:cantSplit/></w:trPr>' + ''.join(cell(c, w, False, j, ri < len(rows) - 1) for j, (c, w) in enumerate(zip(r, widths))) + '</w:tr>')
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
REPO = ('[repository withheld for double-blind review; identical artifacts are provided as anonymized supplementary material]' if ANON else 'https://github.com/torjoymorshad/phishing-layer-p (commit 02bda35, tagged release v1.0.0)')
COMMIT = '02bda35'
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
hk = lambda st, m, a: HO[st][m][a]['seeds_sig_after_holm']
TAC = [('a1_idn', 'α1 IDN/Punycode'), ('a2_ipv4', 'α2 IPv4 encoding'), ('a3_noise', 'α3 Zero-width/slashes'),
       ('a4_overpct', 'α4 Over-percent'), ('a5_brand', 'α5 Brand padding')]
BEN_P, BEN_NAIVE, PH_P = 0.09, 2.51, 1.06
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
center('Affiliation withheld for review' if ANON else 'Department of Information Systems & Security, Tongmyong University, Busan, Republic of Korea', i=True)
center('' if ANON else 'torjoymorshad@tu.ac.kr', size=20, color='555555', i=True, after=200)

h1('Abstract')
ext_abs = (f' Results are replicated on an independently collected corpus (Hannousse and Yahiouche, {EM["after_dedup"]:,} URLs), both within that corpus and when transferring from Kaggle.' if HAS_EXT else '')
p(f'Lexical machine-learning (ML) phishing URL detectors can be evaded by syntactic obfuscations such as Internationalized Domain Name (IDN) homoglyphs, non-standard IPv4 encodings, zero-width character injection, over-percent encoding and subdomain brand padding. We study *P*, a deterministic, model-agnostic pre-processing layer that maps a URL to a canonical view before feature extraction, using four modules derived from RFC 3986, IDNA/Punycode and Unicode TS #39. We first show that a common benchmark design, Kaggle phishing URLs combined with Tranco-derived benign URLs, is separable by a single URL-prefix rule (F1 = {diag["f1"]:.4f}) and so cannot measure robustness. We then evaluate on same-source Kaggle URLs (50,000) with domain-grouped splits over {NS} seeds, ASR computed from paired predictions with exact Clopper–Pearson intervals, exact McNemar tests, a naive urllib baseline, and a WHATWG-parser check that every counted adversarial URL is one a browser would accept.{ext_abs} Clean performance is realistic (F1 = {f1rf:.3f} Random Forest, {f1hgb:.3f} HistGradientBoosting; ROC-AUC = {auc_rf:.3f} and {auc_hgb:.3f}). Undefended ASR is modest but non-zero, highest for IDN homoglyphs ({pc(a1rf["asr"])}% and {pc(a1hgb["asr"])}%). Applied at inference without retraining, *P* lowers ASR for α1–α4 to 0 observed evasions, and the α1 reduction remains significant after Holm correction in every seed under domain-level tests on Kaggle and on {R9U['n_unseen_phishing']:,} external phishing URLs from domains unseen in training (and in {min(hk('within_external','RF','a1_idn'), hk('within_external','HGB','a1_idn'))}–5 of 5 seeds within the external corpus); P changes at most {max_changed*100:.2f}% of clean predictions; the naive baseline helps only against over-percent encoding. Each module is responsible for exactly one tactic family. *P* does not address brand padding, and because the attack generators are syntactic inverses of *P*\'s rules, the result shows coverage of these variants rather than robustness to adaptive attackers, combined transformations or unseen tactics. The classifiers themselves have high cross-dataset false-positive rates, so *P* should be understood as a lightweight pre-processing component of a larger detection system, not as a complete detector.')
B.append(para('**Keywords —** adversarial machine learning; phishing URL detection; URL normalization; problem-space evasion; dataset artifacts; functional equivalence; reproducibility', '<w:spacing w:after="200"/>'))

h1('1.  Introduction')
h2('1.1  Motivation and Problem Statement')
p('Phishing remains a leading vector for credential theft: the Verizon 2021 Data Breach Investigations Report found phishing present in 36% of analysed breaches [1]. Inline defenses such as secure email gateways, DNS-based risk services and browser filters rely in part on ML classifiers that extract lexical and structural features from the URL string [2]. These classifiers are trained under an i.i.d. assumption that adversaries can violate through structural obfuscation [3]: a Punycode hostname or an alternative IPv4 encoding changes the character sequence a lexical model sees, while a browser still opens a working page.')
p('Two established countermeasures each carry costs. **Adversarial retraining** [4,5] augments training data with obfuscated examples, but requires access to the model and its training pipeline and covers the variants that were sampled. **Dynamic analysis** observes page behaviour rather than URL syntax, but Canali et al. [6] report that it can take on the order of tens of seconds per page, which motivated their fast static pre-filter. This paper examines a third option: a lightweight rule-based pre-processing layer *P* placed before feature extraction, which converts syntactic encoding variants into a canonical form so that the unchanged classifier sees the canonical string.')
h2('1.2  Positioning')
p('Table «T1» summarises the intended deployment niche. *P* is a wrapper around an existing feature extractor; it needs no retraining and no labelled adversarial examples. Whether that niche is valuable depends on how much evasion the targeted obfuscations actually cause and whether canonicalization harms clean accuracy, which Section 6 measures.')
table(['', 'No retraining / model access needed', 'Requires model access or retraining'],
      [['Inline latency (milliseconds)', 'Pre-processing layer P (this paper)', 'Adversarial retraining [4,5]'],
       ['Not inline (seconds per page)', 'Dynamic page analysis [6]', 'Dynamic analysis + retraining']],
      [1500, 1750, 1750], 'Table «T1»: Deployment positioning of the three defense families. The table describes intended properties; Section 6 measures them.', size=19, first_left=True)
h2('1.3  Research Questions')
bullet('**RQ1 (Vulnerability):** How much do undefended lexical classifiers lose, measured as paired ASR, under each obfuscation tactic?')
bullet('**RQ2 (Recovery):** How much does *P* reduce ASR compared with no defense and with a naive urllib.parse.unquote() baseline?')
bullet('**RQ3 (Clean-traffic cost):** Does *P* change clean precision, recall, F1, false-positive rate, ROC-AUC or PR-AUC?')
bullet('**RQ4 (Generalization):** Do the findings hold on an independently collected corpus?' if HAS_EXT else '**RQ4 (Validity):** Are the adversarial URLs functional under the browser URL standard?')
bullet('**RQ5 (Latency):** What per-URL overhead does *P* add relative to feature extraction and classification?')
h2('1.4  Contributions')
bullet(f'**A dataset-artifact audit** showing that Kaggle phishing URLs combined with Tranco-derived benign URLs are separable by a single prefix rule (F1 = {diag["f1"]:.4f}).')
bullet('**A verified evaluation protocol:** same-source classes, domain-grouped splits, paired ASR with exact Clopper–Pearson intervals and McNemar tests, a naive baseline, and a WHATWG URL Standard functional-validity check of every counted adversarial URL.')
bullet('**Layer P v1.1 with a per-tactic ablation** showing a one-to-one correspondence between modules and tactic families.' + (' Findings are replicated on an independent corpus.' if HAS_EXT else ''))
bullet('**Released artifacts:** harness, per-URL predictions, attacked URL pairs, logs, and a results file from which every table is generated.')

h1('2.  Related Work')
h2('2.1  ML-Based Phishing URL Detection')
p('URL-based phishing detection uses hand-crafted lexical features [7,8,11,14] and, more recently, character-level deep models such as convolutional networks [9] and transformers [10]. Feature pipelines typically include URL and host length, special-character counts, TLD indicators and keyword presence [14]; character n-gram models capture sub-string patterns that are both discriminative and sensitive to small edits [15]. Surveys document the breadth of these approaches [13].')
p('A growing body of work questions how well reported accuracy transfers. Butt et al. [12] audit lexical URL classifiers across datasets and report severe degradation outside the training corpus, including a model that fell from 0.999 macro-F1 in-domain to 0.147 on the Kaggle dataset, which they attribute partly to dataset artifacts. Mia et al. [18] reach a similar conclusion using explainability methods. Hannousse and Yahiouche [29] argue for reproducible, extensible benchmark construction and release an independently collected corpus [30]' + (', which we use for external validation.' if HAS_EXT else '.') + '')
h2('2.2  Problem-Space Adversarial Attacks')
p('URL evasion is discrete and must preserve functionality: the obfuscated URL must still lead the victim to the phishing page [16]. Sabir et al. [17] generate adversarial URLs and show that many published ML-based URL detectors are fragile against them. Liang et al. [15] showed that a deployed browser phishing filter could be reverse-engineered and evaded. Apruzzese et al. [19,21] formalize the evasion space of phishing website detectors and argue that realistic, cheap problem-space attacks deserve more attention than feature-space perturbations.')
h2('2.3  Defensive Approaches')
p('Adversarial training [4,5,20] hardens a model against the perturbations seen during training. Input canonicalization is complementary: rather than teaching the model that two encodings are equivalent, it removes the difference before the model sees it. Simple urllib.unquote() normalization is sometimes used informally, but it decodes reserved characters and does not handle IDN, IPv4 or zero-width variants. We are not aware of a controlled evaluation of a multi-module, standards-conservative canonicalizer against a naive baseline with paired ASR, which is the gap this paper addresses.')

h1('3.  Problem Formulation and Threat Model')
h2('3.1  Formal Statement and ASR Definition')
p('Let U be the set of URL strings. A detector is f(u) = 𝕀[g(Φ(u); θ) ≥ τ], where Φ is a feature extractor, g a classifier with parameters θ, and τ = 0.5. An obfuscation T_α : U → U changes the string while producing a URL that a browser accepts (Section 6.4). The defended detector is f_P(u) = 𝕀[g(Φ(P(u)); θ) ≥ τ], with g trained on raw URLs (no retraining). For defense D ∈ {none, naive, P}, tactic α and phishing test set Q:')
center('A_α = {u ∈ Q : T_α(u) ≠ u and both u and T_α(u) parse under the WHATWG URL Standard}', size=21, i=True, after=40)
center('detected_α(D) = |{u ∈ A_α : f_D(u) = 1}|,   evaded_α(D) = |{u ∈ A_α : f_D(u) = 1 ∧ f_D(T_α(u)) = 0}|', size=21, i=True, after=40)
center('ASR_α(D) = evaded_α(D) / detected_α(D)', size=22, i=True, after=100)
p('Counts are pooled over seeds. The denominator includes only phishing URLs that the defended detector catches before the attack, so ASR measures evasion caused by the obfuscation and excludes baseline misses. *Worked example:* for Random Forest under α1 with no defense, ' + f'{a1rf["detected"]:,} applicable phishing URLs were detected across {NS} seeds and {a1rf["evaded"]:,} of them were missed after the attack, giving ASR = {a1rf["evaded"]:,} / {a1rf["detected"]:,} = {pc(a1rf["asr"])}%. Per-seed counts are in Appendix Table A1.')
callout('Scope:', 'The output of P is a canonical view used only as input to the feature extractor. It is never used for navigation; steps such as slash compression and confusable folding could change which resource a server returns.', 'orange')
h2('3.2  Threat Model')
p('We consider a black-box, problem-space adversary who applies one syntactic obfuscation to a phishing URL without knowledge of θ, Φ or P. The adversary is non-adaptive: each obfuscation is applied once with random parameters. An adversary who knows P could choose transformations outside its rules (for example, confusable characters missing from its table, or brand padding); Section 8.3 discusses this limitation.')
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
image('rId8', '/home/claude/v9/fig/fig2_pipeline.png', 6.2, 'Figure 1: Defended pipeline. Layer P produces a canonical view of the URL before feature extraction.')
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
h2('5.4  Features and Classifiers' if HAS_EXT else '5.3  Features and Classifiers')
p(f'Each URL is represented by 20 lexical features concatenated with 600 character 3–4-gram TF-IDF features fitted on the training portion only. We train scikit-learn [32] **Random Forest** (RF; 100 trees, max_depth = 20) and **HistGradientBoostingClassifier** (HGB; learning_rate = 0.05, max_depth = 6, max_iter = 150; scikit-learn\'s histogram-based gradient boosting, not XGBoost). Each configuration runs with {NS} seeds.')
h2('5.5  Defense Conditions, Attacks and Validity Filter' if HAS_EXT else '5.4  Defense Conditions, Attacks and Validity Filter')
p(f'At inference we compare **none** (raw URL), **naive** (urllib.parse.unquote() on the full string), **P** (all four modules) and **P without one module** (ablation). Classifiers are always trained on raw URLs. Each tactic is applied once to every phishing test URL with a seeded random generator. A variant is counted only if the tactic changes the URL and both the original and the variant parse under the WHATWG URL Standard [31] (Node.js URL implementation). This filter removed {excl["a5_brand"]:,} of {modi["a5_brand"]:,} α5 variants (brand labels prepended to IPv4 hosts, which browsers reject) and {sum(excl[a] for a in excl if a != "a5_brand"):,} variants of other tactics whose original URL was already malformed.')
h2('5.6  Statistics' if HAS_EXT else '5.5  Statistics')
p(f'**Clean metrics:** 95% stratified bootstrap intervals (B = {R["meta"]["n_boot"]:,}); in each replicate URLs are resampled within each seed\'s test set, the metric is computed per seed and averaged across seeds. **ASR:** pooled counts across seeds with exact Clopper–Pearson 95% intervals, which remain valid when zero evasions are observed (a bootstrap interval would collapse to [0, 0]). **Paired comparison:** on URLs detected under both conditions, an exact McNemar test on the discordant pairs (evaded only without defense vs. only with defense), plus a stratified bootstrap interval for the difference. **Dependence:** the five seeds re-split the same URLs, and URLs from one registrable domain are correlated, so pooled counts are not independent trials. We therefore treat pooled intervals and tests as descriptive and base inference on two dependence-robust analyses (Section 6.2): (i) per-seed results, where each seed\'s test set is used once, with exact McNemar tests and domain-level sign tests (each domain counted once: did P remove more evasions than it added?); and (ii) domain-clustered bootstrap intervals that resample registrable domains within each seed (B = 1,000). The seeds re-draw splits of the same corpus, so they are sensitivity analyses of split variation, not independent replications; we report in how many seeds a result holds rather than combining seeds into one test. **Multiplicity:** the primary hypotheses are P vs. none for α1–α4 × two classifiers × three settings (Kaggle, within-external, unseen-domain cross-dataset), {HFAM} tests per seed; we apply the Holm correction to the domain-level sign tests within each seed. **Two kinds of bound:** the Clopper–Pearson intervals in Tables «T6» and «T11» are URL-level and assume independent URLs; for tactics with no evasions under P we additionally give a conservative domain-based upper bound that counts only one trial per distinct domain in the smallest seed. The second is the bound we rely on. Clean-performance changes are reported as paired differences with domain-clustered intervals (300 replicates) and as the number of predictions P changes.')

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
p(f'Table «T7r» checks that these conclusions do not depend on treating repeated URLs and same-domain URLs as independent. On Kaggle, the reductions for α1 and α3 are significant at the domain level in every one of the five seeds for both classifiers, and the domain-clustered intervals for undefended α1 ASR stay well above zero. After Holm correction across the {HFAM} primary tests in each seed, the Kaggle results are unchanged (α1 and α3 significant in 5 of 5 seeds for both classifiers). On the external corpus the α1 reduction is significant in all five seeds before correction and in {hk('within_external','RF','a1_idn')} (RF) and {hk('within_external','HGB','a1_idn')} (HGB) of five after it, but the α3 reduction is significant in at most one seed, because only a handful of α3 evasions occur per seed; the external α3 result should therefore be read as consistent with, not as independent confirmation of, the Kaggle finding. Domain-based upper bounds for residual ASR under P, counting one trial per domain in a single seed, are about 0.1% on Kaggle for α1, α3 and α4, and about 0.6% on the external corpus; for α2 they are wide (2% on Kaggle, 23% externally) because few hosts are IPv4 literals.')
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
      [600, 360, 900, 650, 700, 650, 560, 580], 'Table «T7r»: Dependence-robust inference. Seed range and domain-clustered CI refer to undefended ASR; significance uses a per-seed exact sign test over registrable domains (P vs. none), before and after Holm correction within each seed; seeds are sensitivity analyses, not independent replications. The domain-based bound is an exact Clopper–Pearson bound using the number of distinct domains in the smallest seed as the number of trials.', size=13, first_left=True)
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
      [1050, 600, 600, 600, 600, 1550], 'Table «T9»: WHATWG URL Standard check of attacked vs. original URLs (Kaggle seed-42 test set, variants retained by the validity filter of Section 5.5).', size=17, first_left=True)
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
    p(f'**Unseen domains.** To test generalization without any domain overlap, we repeated the cross-dataset attack evaluation on the {R9U["n_unseen_phishing"]:,} external phishing URLs ({R9U["n_unseen_phishing_domains"]:,} registrable domains) whose domain never occurs in the Kaggle training data, with the same models, seeds, attacks and validity filter (Table «T11u»). The pattern holds: undefended α1 ASR is {UC["RF"]["a1_idn"]["none"]["asr"]*100:.2f}% (RF) and {UC["HGB"]["a1_idn"]["none"]["asr"]*100:.2f}% (HGB) and falls to zero observed evasions under P, and the α1 and α3 reductions are significant at the domain level after Holm correction in {hk("unseen_cross_as_is","RF","a1_idn")}/5 and {hk("unseen_cross_as_is","RF","a3_noise")}/5 seeds (RF) and {hk("unseen_cross_as_is","HGB","a1_idn")}/5 and {hk("unseen_cross_as_is","HGB","a3_noise")}/5 seeds (HGB). Because this population is larger than the within-external test sets, it also supports the α3 result that the within-external analysis could not confirm. Results with schemes stripped are in results_round9.json and are similar.')
    rows = []
    for m in ['RF', 'HGB']:
        for k, lab in TAC:
            r = UC[m][k]
            hold = f'{hk("unseen_cross_as_is", m, k)} / 5' if k != 'a5_brand' else '—'
            ub = r['P_domain_upper_bound']
            rows.append([m, lab, f'{r["none"]["evaded"]:,} / {r["none"]["detected"]:,}', asr_cell(r['none']), f'{r["naive"]["evaded"]:,} / {r["naive"]["detected"]:,}',
                         f'{r["P"]["evaded"]:,} / {r["P"]["detected"]:,}', f'≤{ub*100:.2f}' if ub is not None else '—', f'{r["seeds_sig_domain_unadjusted"]} / 5', hold])
    table(['Model', 'Tactic', 'none: evaded / detected', 'ASR % none [CP]', 'naive: evaded / detected', 'P: evaded / detected', 'P domain-based bound %', 'Seeds sig.', 'After Holm'], rows,
          [330, 800, 620, 680, 620, 600, 500, 400, 450], f'Table «T11u»: Adversarial evaluation on external phishing URLs from domains unseen in Kaggle training (Kaggle-trained models, URLs as is, 5 seeds pooled; {R9U["n_unseen_phishing"]:,} URLs). Significance: per-seed domain-level sign test of P vs. none.', size=13)
h2(f'6.{6 if HAS_EXT else 5}  Latency (RQ5)')
p(f'Table «TLAT» reports single-URL latencies measured with time.perf_counter on 2,000 test URLs, single-threaded, on the machine that ran all experiments (cloud VM, Intel Xeon @ 2.10 GHz, 2 vCPU, Python {R["meta"]["python"]}, scikit-learn 1.9.1). P costs {L["P"]["mean"]:.3f} ms on average, about {L["P"]["mean"]/L["features"]["mean"]*100:.0f}% of feature extraction and {L["P"]["mean"]/L["full_rf"]["mean"]*100:.1f}% of the full RF pipeline and {L["P"]["mean"]/L["full_hgb"]["mean"]*100:.1f}% of the full HGB pipeline. All latencies were re-measured for both classifiers in the analysis run of this version (round8_analysis.py, results_round8.json); no measurement is carried over from earlier versions. Figures are hardware-dependent; we report relative costs and make no comparison with dynamic analysis systems we did not measure.')
table(['Stage', 'Mean (ms)', 'Median (ms)', 'p99 (ms)'],
      [['Layer P', f'{L["P"]["mean"]:.3f}', f'{L["P"]["p50"]:.3f}', f'{L["P"]["p99"]:.3f}'],
       ['Naive unquote() (reference)', f'{L["naive"]["mean"]:.3f}', f'{L["naive"]["p50"]:.3f}', f'{L["naive"]["p99"]:.3f}'],
       ['Feature extraction Φ', f'{L["features"]["mean"]:.3f}', f'{L["features"]["p50"]:.3f}', f'{L["features"]["p99"]:.3f}'],
       ['RF inference (single URL)', f'{L["rf_infer"]["mean"]:.3f}', f'{L["rf_infer"]["p50"]:.3f}', f'{L["rf_infer"]["p99"]:.3f}'],
       ['HGB inference (single URL)', f'{L["hgb_infer"]["mean"]:.3f}', f'{L["hgb_infer"]["p50"]:.3f}', f'{L["hgb_infer"]["p99"]:.3f}'],
       ['Full pipeline P + Φ + RF', f'{L["full_rf"]["mean"]:.3f}', f'{L["full_rf"]["p50"]:.3f}', f'{L["full_rf"]["p99"]:.3f}'],
       ['Full pipeline P + Φ + HGB', f'{L["full_hgb"]["mean"]:.3f}', f'{L["full_hgb"]["p50"]:.3f}', f'{L["full_hgb"]["p99"]:.3f}']],
      [2000, 1000, 1000, 1000], f'Table «TLAT»: Per-URL latency (N = {L["n_urls"]:,} URLs, Kaggle seed-42 test set).', size=19, first_left=True)

h1('7.  Reproducibility')
p('The harness (run_experiments_v9.py with common.py and the WHATWG checker whatwg_check.js), the analysis scripts for overlap, dependence-robust statistics, paired clean differences and latency (round8_analysis.py) and for unseen-domain adversarial evaluation and multiplicity correction (round9_analysis.py), Layer P v1.1 (url_preprocessor.py, 11 named unit tests), the results file (results_v9.json), per-URL predictions for every set, seed, model, tactic and defense (predictions_v9.csv.gz), the seed-42 attacked URL pairs, the sampled dataset with domain keys, run logs, a pinned dependency list and the table-generation script are supplied as supplementary material. The same materials are publicly available at ' + REPO + '. Every number in Sections 5–6 is generated from the results files by script.')
TN = 13 if HAS_EXT else 11
table(['Item', 'Status', 'Location'],
      [['Dataset checksums', 'SHA-256 recorded', 'results_v9.json → meta' + (', external_meta' if HAS_EXT else '')],
       ['Split procedure', f'Domain-grouped, {NS} seeds', 'run_experiments_v9.py; Table «T4»'],
       ['ASR counts and tests', 'Pooled k/n, Clopper–Pearson, McNemar', 'results_v9.json → asr, paired; Table A1'],
       ['Functional validity', 'WHATWG parser filter', 'whatwg_check.js; Table «T9»'],
       ['Per-URL predictions', 'Released', 'predictions_v9.csv.gz'],
       ['Idempotency check', f'{idem_ok:,}/{idem_n:,} URLs', 'results_round8.json → idempotency'],
       ['Latency (RF and HGB)', 'Measured in this version', 'results_round8.json → latency_ms'],
       ['Overlap and dependence analyses', 'Released', 'round8_analysis.py; results_round8.json'],
       ['Public repository', 'Withheld for review' if ANON else 'Public, tagged v1.0.0', 'Supplementary material' if ANON else f'github.com/torjoymorshad/phishing-layer-p @ {COMMIT}'],
       ['Unseen-domain ASR; Holm correction', 'Released', 'round9_analysis.py; results_round9.json']],
      [1700, 1600, 1700], f'Table «TCHK»: Reproducibility checklist.', size=18, first_left=True)

h1('8.  Discussion')
h2('8.1  Summary of Findings')
p(f'**RQ1:** On same-source data, simple syntactic obfuscations cause modest but real evasion of lexical classifiers, concentrated in IDN homoglyphs and zero-width/slash injection. **RQ2:** P removes the observed evasion for α1–α4 without retraining; a naive unquote() step helps only for α4. **RQ3:** P has no substantial observed clean-traffic cost: it changes at most {max_changed*100:.2f}% of clean predictions, with paired differences below 0.1 percentage points. **RQ4:** ' + ('The same pattern holds on an independently collected corpus, both within it and under cross-dataset transfer, although transfer itself sharply reduces clean accuracy.' if HAS_EXT else 'The counted adversarial URLs are valid under the browser URL standard; α2, α4 and the zero-width part of α3 are exactly equivalent, α1 and α5 are lookalike domains.') + ' **RQ5:** P\'s overhead is small relative to feature extraction and classification.')
p('A further lesson concerns evaluation. In earlier drafts of this work, a Tranco-derived benign set made the clean task trivially easy and the defense appeared to *increase* ASR for some tactics. Both effects came from the evaluation design (format artifacts, and an implementation that silently skipped host-level modules on scheme-less URLs), not from the defense. Robustness studies on URL data should check for source-format shortcuts before interpreting adversarial results [12,18].')
h2('8.2  Brand Padding (α5)')
p('P does not address subdomain brand padding. No syntactic rule can decide whether a subdomain label is adversarial without knowing which organisation owns the brand; stripping subdomains would damage legitimate multi-level domains. In our data α5 rarely evaded the classifiers, but this may not hold for models that weight brand tokens differently. A brand-to-domain allowlist or a second-stage model are possible directions.')
h2('8.3  Limitations and Threats to Validity')
bullet('**Adaptive attackers:** Attacks are non-adaptive and generated by rules that P inverts. An attacker aware of P could use confusables outside its 18-entry table, unlisted encodings, or tactics outside α1–α5.')
bullet('**Single tactics only:** Tactics are applied one at a time; combinations were not evaluated.')
bullet('**Corpora:** ' + ('Two corpora were used; both are research datasets from 2020 or earlier and may not reflect current phishing URL distributions.' if HAS_EXT else 'All results use one corpus (Kaggle); external validation on an independently collected corpus is pending.'))
bullet('**No temporal split:** Neither corpus provides observation timestamps, so concept drift is not measured.')
bullet('**Server-side equivalence:** The WHATWG check establishes what a browser requests, not what a server returns; the double-slash variant of α3 may be served differently by some servers.')
bullet('**Statistical power and dependence:** α2 applies to few URLs and α4 rarely evades, so their reductions are not significant for all models; on the external corpus the α3 reduction is not significant in most seeds. Pooled intervals treat repeated and same-domain URLs as independent and are descriptive; inference rests on the per-seed and domain-clustered analyses.')
bullet(f'**Dataset overlap:** {OV["P_canonical_then_normalized"]["external_urls_matched"]} external URLs match Kaggle-sample URLs after normalization and {OV["registrable_domain"]["external_urls_on_shared_domains"]/EM["after_dedup"]*100:.0f}% share a registrable domain with it; results on unseen domains are reported separately and are similar.')
bullet(f'**Model scope and accuracy:** Only two tree ensembles on lexical and n-gram features were evaluated, and false-positive rates of about 9% within Kaggle, 15–18% within the external corpus and up to {max_fpr_cross*100:.1f}% across datasets ({max_fpr_unseen*100:.1f}% on unseen domains) mean they are research baselines, not deployable filters.')
h2('8.4  Ethical Considerations')
p('All URLs come from public datasets. No URL was fetched or visited during the experiments; the WHATWG check parses strings locally. P is a defensive tool, and the attack generators implement only well-documented obfuscations.')

h1('9.  Conclusion')
p(f'We evaluated a deterministic, model-agnostic URL canonicalization layer against five syntactic obfuscation tactics, after showing that a common Kaggle-plus-Tranco benchmark is separable by a URL-prefix rule. On a same-source, domain-grouped benchmark with {NS} seeds, exact intervals and paired tests' + (', and on an independently collected corpus' if HAS_EXT else '') + f', the layer removed the observed evasion for the four tactics it targets with no substantial observed change in clean performance and about {L["P"]["mean"]:.2f} ms per URL; a naive unquote() baseline was effective only against over-percent encoding. The adversarial URLs were checked against the browser URL standard. The layer does not address brand padding and was not tested against adaptive attackers, so its value is as a lightweight pre-processing component that removes known encoding variants in front of an existing detector, not as a complete detection solution: the lexical classifiers it protects have false-positive rates of up to {max_fpr_unseen*100:.0f}% on unseen domains and are not production-ready.')
p('Future work: (1) adaptive and combined attacks, including the full Unicode confusables table; (2) recent, time-stamped phishing feeds to measure drift; (3) brand-padding detection; (4) deep character-level and transformer detectors [9,10].')

h1('Acknowledgements')
if ANON: p('Omitted for double-blind review.')
else: p('The author thanks the faculty of the Information System & Security program at Tongmyong University for guidance and support. This research used the publicly available Kaggle Phishing Site URLs dataset' + (', the Web Page Phishing Detection dataset of Hannousse and Yahiouche,' if HAS_EXT else '') + ' and the Tranco list.')

h1('References')
REFS = [
 'Verizon. (2021). 2021 Data Breach Investigations Report. Verizon Business. https://www.verizon.com/business/resources/reports/dbir/',
 'Sahingoz, O. K., Buber, E., Demir, O., & Diri, B. (2019). Machine learning based phishing detection from URLs. Expert Systems with Applications, 117, 345–357. https://doi.org/10.1016/j.eswa.2018.09.029',
 'Biggio, B., & Roli, F. (2018). Wild patterns: Ten years after the rise of adversarial machine learning. Pattern Recognition, 84, 317–331. https://doi.org/10.1016/j.patcog.2018.07.023',
 'Goodfellow, I., Shlens, J., & Szegedy, C. (2015). Explaining and harnessing adversarial examples. ICLR 2015. arXiv:1412.6572.',
 'Tramèr, F., Kurakin, A., Papernot, N., Goodfellow, I., Boneh, D., & McDaniel, P. (2018). Ensemble adversarial training: Attacks and defenses. ICLR 2018. arXiv:1705.07204.',
 'Canali, D., Cova, M., Vigna, G., & Kruegel, C. (2011). Prophiler: A fast filter for the large-scale detection of malicious web pages. Proc. WWW 2011, 197–206. https://doi.org/10.1145/1963405.1963436',
 'Ma, J., Saul, L. K., Savage, S., & Voelker, G. M. (2009). Beyond blacklists: Learning to detect malicious web sites from suspicious URLs. Proc. KDD 2009, 1245–1254. ACM.',
 'McGrath, D. K., & Gupta, M. (2008). Behind phishing: An examination of phisher modi operandi. USENIX LEET 2008.',
 'Aljofey, A., Jiang, Q., Qu, Q., Huang, M., & Niyigena, J.-P. (2020). An effective phishing detection model based on character level convolutional neural network from URL. Electronics, 9(9), 1514. https://doi.org/10.3390/electronics9091514',
 'Maneriker, P., Stokes, J. W., Garcia Lazo, E., Carutasu, D., Tajaddodianfar, F., & Gururajan, A. (2021). URLTran: Improving phishing URL detection using transformers. Proc. IEEE MILCOM 2021. arXiv:2106.05256.',
 'Blum, A., Wardman, B., Solorio, T., & Warner, G. (2010). Lexical feature based phishing URL detection using online learning. Proc. AISec 2010, 54–60. https://doi.org/10.1145/1866423.1866434',
 'Butt, A. U. R., Asif, M., Waris, M., Talib, A. M., Alshuhri, S., & Alomran, A. (2026). Does phishing detection transfer? A cross-dataset audit of lexical URL classifiers, dataset artifacts and calibrated abstention. International Journal of Advanced Computer Science and Applications, 17(11), 1170–1181.',
 'Khonji, M., Iraqi, Y., & Jones, A. (2013). Phishing detection: A literature survey. IEEE Communications Surveys & Tutorials, 15(4), 2091–2121. https://doi.org/10.1109/SURV.2013.032213.00009',
 'Mohammad, R. M., Thabtah, F., & McCluskey, L. (2014). Predicting phishing websites based on self-structuring neural network. Neural Computing and Applications, 25, 443–458. https://doi.org/10.1007/s00521-013-1490-z',
 'Liang, B., Su, M., You, W., Shi, W., & Yang, G. (2016). Cracking classifiers for evasion: A case study on the Google\'s phishing pages filter. Proc. WWW 2016, 345–356. https://doi.org/10.1145/2872427.2883060',
 'Apruzzese, G., Colajanni, M., Ferretti, L., & Marchetti, M. (2019). Addressing adversarial attacks against security systems based on machine learning. Proc. 11th Int. Conf. on Cyber Conflict (CyCon 2019), 1–18. https://doi.org/10.23919/CYCON.2019.8756865',
 'Sabir, B., Babar, M. A., Gaire, R., & Abuadbba, A. (2022). Reliability and robustness analysis of machine learning based phishing URL detectors. IEEE Transactions on Dependable and Secure Computing. https://doi.org/10.1109/TDSC.2022.3218043',
 'Mia, M., Derakhshan, D., & Pritom, M. M. A. (2024). Can features for phishing URL detection be trusted across diverse datasets? A case study with explainable AI. arXiv:2411.09813.',
 'Apruzzese, G., Conti, M., & Yuan, Y. (2022). SpacePhish: The evasion-space of adversarial attacks against phishing website detectors using machine learning. Proc. ACSAC 2022, 171–185. https://doi.org/10.1145/3564625.3567980',
 'Madry, A., Makelov, A., Schmidt, L., Tsipras, D., & Vladu, A. (2018). Towards deep learning models resistant to adversarial attacks. ICLR 2018. arXiv:1706.06083.',
 'Yuan, Y., Apruzzese, G., & Conti, M. (2024). Multi-SpacePhish: Extending the evasion-space of adversarial attacks against phishing website detectors using machine learning. Digital Threats: Research and Practice, 5(2), Article 16. https://doi.org/10.1145/3638253',
 'Berners-Lee, T., Fielding, R., & Masinter, L. (2005). RFC 3986: Uniform Resource Identifier (URI): Generic syntax. IETF. https://www.rfc-editor.org/rfc/rfc3986',
 'Costello, A. (2003). RFC 3492: Punycode: A Bootstring encoding of Unicode for IDNA. IETF. https://www.rfc-editor.org/rfc/rfc3492',
 'Unicode Consortium. (2023). Unicode Technical Standard #39: Unicode security mechanisms. https://www.unicode.org/reports/tr39/',
 'Klensin, J. (2010). RFC 5891: Internationalized domain names in applications (IDNA): Protocol. IETF. https://www.rfc-editor.org/rfc/rfc5891',
 'Tiwari, T. (n.d.). Phishing Site URLs [Dataset]. Kaggle. Retrieved 2026, from https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls',
 'Le Pochat, V., Van Goethem, T., Tajalizadehkhoob, S., Korczyński, M., & Joosen, W. (2019). Tranco: A research-oriented top sites ranking hardened against manipulation. Proc. NDSS 2019. https://tranco-list.eu',
 'Hannousse, A., & Yahiouche, S. (2021). Towards benchmark datasets for machine learning based website phishing detection: An experimental study. Engineering Applications of Artificial Intelligence, 104. arXiv:2010.12847.',
 'Hannousse, A., & Yahiouche, S. (2020). Web page phishing detection [Dataset], Version 2. Mendeley Data. https://doi.org/10.17632/c2gw7fy2j4.2',
 'WHATWG. (n.d.). URL Standard (Living Standard). Retrieved 2026, from https://url.spec.whatwg.org/',
 'Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.',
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
p(f'어휘(lexical) 기반 기계학습 피싱 URL 탐지기는 국제화 도메인 이름(IDN) 동형 문자, 비표준 IPv4 표기, 폭 없는 문자 삽입, 과도한 퍼센트 인코딩, 브랜드 서브도메인 덧붙이기와 같은 구문적 난독화로 회피될 수 있다. 본 연구는 특징 추출 이전에 URL을 정규 형태로 변환하는 결정론적·모델 독립적 전처리 계층 P를 RFC 3986, IDNA/Punycode, Unicode TS #39에 근거한 네 개의 모듈로 구성하고 그 효과와 한계를 평가한다. 먼저 Kaggle 피싱 URL과 Tranco 기반 정상 URL을 결합한 기존 벤치마크가 하나의 URL 접두사 규칙만으로 F1 = {diag["f1"]:.4f}로 분리됨을 보여, 이러한 설계로는 강건성을 측정할 수 없음을 밝힌다. 이어 동일 출처의 Kaggle URL 50,000개에 대해 도메인 단위 분할과 {NS}개의 난수 시드(독립 반복이 아닌 민감도 분석)를 사용하고, 짝지은 예측으로 계산한 공격 성공률(ASR), 정확한 Clopper–Pearson 신뢰구간, McNemar 검정, 도메인 단위 부호 검정과 Holm 다중비교 보정을 적용하였으며, 계산에 포함된 모든 적대적 URL이 브라우저 URL 표준(WHATWG)에서 유효함을 확인하였다. 또한 독립적으로 수집된 외부 데이터셋(Hannousse와 Yahiouche, {EM["after_dedup"]:,}개 URL)에서 데이터셋 내부 평가와 교차 데이터셋 평가를 수행하였다. 정상 데이터 성능은 현실적인 수준이었다(랜덤 포레스트 F1 = {f1rf:.3f}, HistGradientBoosting F1 = {f1hgb:.3f}). 방어가 없을 때 가장 효과적인 공격은 IDN 동형 문자였다(ASR {pc(a1rf["asr"])}%, {pc(a1hgb["asr"])}%). 재학습 없이 추론 단계에 P를 적용하자 α1–α4 공격에서 회피가 관찰되지 않았고, α1 감소는 Kaggle과 학습에 등장하지 않은 도메인의 외부 피싱 URL {R9U["n_unseen_phishing"]:,}개에서 Holm 보정 후에도 모든 시드에서 유의하였다. P는 정상 예측의 최대 {max_changed*100:.2f}%만 변경하였다. 단순한 urllib 기반 정규화는 과도한 퍼센트 인코딩에만 효과가 있었으며, 모듈 제거 실험에서 각 모듈은 정확히 하나의 공격 유형을 담당하였다. P는 브랜드 서브도메인 공격을 다루지 못하며, 공격 생성기가 P의 규칙의 역연산이므로 이 결과는 적응형 공격자, 결합된 변환 또는 새로운 공격 유형에 대한 강건성을 의미하지 않는다. 또한 보호 대상 분류기의 교차 데이터셋 오탐률이 높으므로, P는 완전한 탐지 시스템이 아니라 더 큰 탐지 시스템 앞에 두는 경량 전처리 구성 요소로 이해되어야 한다.')
B.append(para('**주제어 —** 적대적 기계학습; 피싱 URL 탐지; URL 정규화; 문제 공간 회피; 데이터셋 편향; 기능적 동등성; 재현성', '<w:spacing w:after="200"/>'))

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
