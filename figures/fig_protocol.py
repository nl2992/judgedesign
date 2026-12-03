"""JB-v3 protocol overview (process figure). Layout and look follow the figures4papers miscellaneous schematics
(RNAGenScape_schematic, ImmunoStruct_schematic, VIGIL_teaser): lettered panels, pastel fill + darker edge per component,
light block arrows for the main flow, dashed boxes and arrows for side signals and feedback. Numbers: docs/protocol_judgebench_v3.md."""
from pathlib import Path
import sys
from matplotlib.patches import FancyBboxPatch
sys.path.insert(0, str(Path(__file__).parent))
from figstyle import PALETTE as P, TINTS, apply_style, block_arrow, box, canvas, line_arrow, panel_letter, save

apply_style(12)
W, H = 13.0, 8.8
fig, ax = canvas(W, H, figsize=(W, H))
FS, FT = 12, 12.5
GREYLINE = "#6F6F6F"
DY = 0.0
_t, _box, _ba, _la, _pl = None, box, block_arrow, line_arrow, panel_letter


def box(ax, x, y, *a, **k): return _box(ax, x, y + DY, *a, **k)
def block_arrow(ax, x0, y0, x1, y1, *a, **k): return _ba(ax, x0, y0 + DY, x1, y1 + DY, *a, **k)
def line_arrow(ax, x0, y0, x1, y1, *a, **k): return _la(ax, x0, y0 + DY, x1, y1 + DY, *a, **k)
def panel_letter(ax_, x, y, *a, **k): return _pl(ax_, x, y + DY, *a, **k)


def t(x, y, s, size=FS, color=None, weight="normal", ha="center", style="normal", va="center"):
    ax.text(x, y + DY, s, fontsize=size, color=color or P["ink"], weight=weight, ha=ha, va=va, style=style, linespacing=1.25)


# ---------------- a: data and cell space ----------------
DY = 0.8
panel_letter(ax, 0.05, 7.95, "a", 22)
t(0.4, 7.45, "Data and cell space", FT, TINTS["teal"][2], "bold", ha="left")
box(ax, 0.35, 5.35, 1.75, 1.45, "JudgeBench\n620 pairs\n(619 usable)", "grey", fontsize=FS)
block_arrow(ax, 2.2, 6.08, 2.85, 6.08, "grey", width=0.22, head=0.5, head_len=0.3)
box(ax, 2.95, 5.35, 2.1, 1.45, "527 units\none pair per\nquestion text", "teal", fontsize=FS)
t(4.0, 7.05, "display order\nre-randomised", 11, TINTS["teal"][2], style="italic")
block_arrow(ax, 5.15, 6.08, 5.75, 6.08, "teal", width=0.22, head=0.5, head_len=0.3)
gx, gy, cw, ch, gap = 5.95, 5.5, 0.36, 0.42, 0.04
jt = ["blue", "yellow", "violet"]
for k in range(6):
    for o in range(2):
        box(ax, gx + k * (cw + gap), gy + (1 - o) * (ch + gap), cw, ch, "", jt[k % 3], round_=0.05, lw=1.1)
    t(gx + k * (cw + gap) + cw / 2, gy - 0.2, ["J1", "J2", "J3"][k % 3], 10.5, TINTS[jt[k % 3]][2], "bold")
span = 3 * (cw + gap) - gap
for r, x0 in (("R1", gx), ("R2", gx + 3 * (cw + gap))):
    ax.plot([x0, x0 + span], [6.62 + DY, 6.62 + DY], color=GREYLINE, lw=1.0)
    t(x0 + span / 2, 6.8, r, 10.5)
t(gx + 1.15, 7.2, "12 cells per unit", FT, TINTS["blue"][2], "bold")
t(gx + 6 * (cw + gap) + 0.05, gy + ch + 0.25, "o0", 10.5, ha="left"); t(gx + 6 * (cw + gap) + 0.05, gy + 0.21, "o1", 10.5, ha="left")
t(7.05, 4.88, "a cell returns a pick, A or B;\nno label is used at prediction", 11, style="italic")

# ---------------- b: stages ----------------
panel_letter(ax, 8.7, 7.95, "b", 22)
t(9.15, 7.45, "Stages with hard call caps", FT, TINTS["grey"][2], "bold", ha="left")
stages = [("A", "5 units", "60 calls (cap 80)", "yellow"), ("B", "25 units", "300 calls (cap 360)", "yellow"),
          ("C", "497 units", "5,964 calls (cap 6,300)", "blue"), ("D", "120 repeats", "1,440 calls (cap 1,500)", "grey")]
for i, (n, u, c, tint) in enumerate(stages):
    y = 6.45 - i * 0.7
    box(ax, 9.15, y, 0.55, 0.56, n, tint, fontsize=15, weight="bold", round_=0.1)
    t(9.85, y + 0.28, u, 11.5, ha="left", weight="bold"); t(11.0, y + 0.28, c, 11, ha="left")
t(11.05, 4.1, "total 7,764 planned, cap 8,240", 11.5, TINTS["blue"][2], "bold")
t(11.05, 3.82, "gates A and B are technical only", 11, style="italic")

# ---------------- c: cross-fitting ----------------
DY = 0.0
panel_letter(ax, 0.05, 4.45, "c", 22)
t(0.4, 4.1, "5-fold cross-fitting by question", FT, TINTS["blue"][2], "bold", ha="left")
for f in range(5):
    box(ax, 0.35 + f * 0.62, 3.2, 0.56, 0.46, "", "green" if f == 4 else "grey", round_=0.06, lw=1.2)
    t(0.35 + f * 0.62 + 0.28, 3.43, "held\nout" if f == 4 else str(f + 1), 9.5, TINTS["green" if f == 4 else "grey"][2], "bold")
ax.add_patch(FancyBboxPatch((0.3, 3.15), 2.45, 0.56, boxstyle="round,pad=0,rounding_size=0.1", fc="none", ec="#4D4D4D", lw=1.3, ls=(0, (4, 3))))
t(1.55, 2.9, "train: 4 folds", 11, style="italic")
block_arrow(ax, 1.55, 2.72, 1.55, 2.3, "grey", width=0.2, head=0.45, head_len=0.22)
box(ax, 0.3, 1.4, 1.35, 0.85, "60 labelled\nanchors", "blue", fontsize=11.5)
box(ax, 1.75, 1.4, 1.35, 0.85, "unlabelled\nvotes", "grey", fontsize=11.5)
t(1.7, 1.12, "fresh anchors at every fit", 10.5, style="italic")
for y, tx, tint in [(2.75, "P2 cyclic panel (no data)\nP4 order consistency", "grey"),
                    (1.65, "A*: P3 greedy or P5 stacker,\nchosen by inner 5-fold CV", "blue"),
                    (0.55, "P6 sequential: add cells\nuntil margin >= m", "blue")]:
    box(ax, 3.7, y, 2.9, 0.88, tx, tint, fontsize=11, round_=0.12)
line_arrow(ax, 3.1, 2.0, 3.65, 2.1, color=GREYLINE)
line_arrow(ax, 3.1, 1.6, 3.65, 1.0, color=GREYLINE)
line_arrow(ax, 3.1, 2.25, 3.65, 3.1, color=GREYLINE)
block_arrow(ax, 6.7, 1.95, 7.3, 1.95, "green", width=0.22, head=0.5, head_len=0.3)
box(ax, 7.35, 1.2, 1.15, 1.5, "score on\nheld-out\nfold", "green", fontsize=11)
line_arrow(ax, 7.9, 2.7, 7.9, 3.88, color="#8B1E1E", dashed=True, style="-")
line_arrow(ax, 7.9, 3.88, 1.55, 3.88, color="#8B1E1E", dashed=True, style="-")
line_arrow(ax, 1.55, 3.88, 1.55, 3.72, color="#8B1E1E")
t(5.0, 3.75, "x5 fold assignments, averaged per unit", 11, "#8B1E1E", style="italic")

# ---------------- d: decisions ----------------
panel_letter(ax, 8.7, 4.45, "d", 22)
t(9.15, 4.1, "Decision, one 3 pp threshold", FT, TINTS["blue"][2], "bold", ha="left")
for i, s in enumerate(["A* - P2", "A* - P4", "P6 - cost-matched A*"]):
    box(ax, 8.85, 3.05 - i * 0.5, 1.95, 0.42, s, "grey", fontsize=10.5, round_=0.08)
block_arrow(ax, 10.88, 2.8, 11.25, 2.8, "grey", width=0.2, head=0.45, head_len=0.22)
box(ax, 11.3, 2.2, 1.6, 1.3, "full-pipeline\nbootstrap\nHolm + IUT", "blue", fontsize=11)
for x, s, tint in [(8.85, "Superior\n>= 3 pp,\nbound > 0", "green"), (10.2, "Inconclusive", "grey"), (11.55, "Futile\nupper bound\n< 3 pp", "red")]:
    box(ax, x, 0.85, 1.3, 0.95, s, tint, fontsize=10.5, round_=0.1)
for x in (9.5, 10.85, 12.2):
    line_arrow(ax, 12.1, 2.15, x, 1.85, color=GREYLINE)
t(10.9, 0.5, "O1 both superior   O2 (i) only   O3 both futile   O4 unresolved", 10.5, style="italic")
t(10.9, 0.22, "stop the method claim only at O3", 10.5, TINTS["red"][2], "bold")
save(fig, Path(__file__).parent / "out" / "fig_protocol", pad=0.1)
print("saved")
