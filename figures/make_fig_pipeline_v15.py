"""Pipeline diagram with the host-script guard G3 (Version 15)."""
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
plt.rcParams['font.family'] = 'DejaVu Sans'
fig, ax = plt.subplots(figsize=(11.5, 3.6), dpi=200); ax.set_xlim(0, 116); ax.set_ylim(0, 36); ax.axis('off')
INK, FILL, BLUE, ORANGE = '#1f2937', '#eef1f5', '#dbe7f6', '#fdecd8'
def box(x, y, w, h, text, fc=FILL, bold=False, fs=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.25,rounding_size=1.2', fc=fc, ec=INK, lw=1.6))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=INK, fontweight='bold' if bold else 'normal', linespacing=1.4)
def arrow(x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=14, lw=1.6, color=INK, shrinkA=0, shrinkB=0))
Y = 20; H = 11
box(1, Y, 11, H, 'Incoming\nURL u')
box(16, Y, 22, H, 'Layer P\nM1→M3→M2→M4\n(canonical view)', fc=BLUE, bold=True)
box(42, Y, 15, H, 'Feature\nextractor Φ')
box(61, Y, 15, H, 'Classifier\ng(·; θ)')
box(84, 13, 9, 9, 'OR', fc='#ffffff', bold=True, fs=11)
box(97, 13, 18, 9, 'Decision\nbenign / phishing', fs=9.6)
box(16, 1.5, 52, 12, 'Host-script guard G3 (UTS #39-inspired, with a custom Latin rule)\nreads the host of P(u) with confusable folding disabled;\nflags disallowed script mixes or IPA-type Latin letters', fc=ORANGE, fs=8.4)
arrow(12, Y + H / 2, 16, Y + H / 2); arrow(38, Y + H / 2, 42, Y + H / 2); arrow(57, Y + H / 2, 61, Y + H / 2)
arrow(76, Y + H / 2, 84, 19.5); arrow(68, 7.5, 84, 15.5); arrow(93, 17.5, 97, 17.5)
ax.plot([6.5, 6.5], [Y, 7.5], color=INK, lw=1.6); arrow(6.5, 7.5, 16, 7.5)
ax.text(57.5, 34.2, 'P\'s output is used only as classifier input; it is never used to fetch the resource. The URL is flagged if the classifier or G3 flags it.',
        ha='center', fontsize=8.8, style='italic', color='#1d4e89')
plt.savefig('fig2_pipeline_v15.png', bbox_inches='tight', facecolor='white'); print('ok')
