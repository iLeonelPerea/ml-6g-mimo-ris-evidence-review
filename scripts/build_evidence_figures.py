#!/usr/bin/env python3
"""Draws the evidence figures of the review from the included works of the charting form."""
import datetime as dt
import json
from statistics import NormalDist

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.text import Text
import figstyle as fs
from survey_protocol import AREAS as AREA_NAMES, CRITERIA, ROOT, THRESHOLD, read_csv

OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
rows = [r for r in read_csv(ROOT / "data" / "assistant" / "ft_results.csv") if r["decision"] == "include"]
Q = CRITERIA
QLAB = ["Standard\nor measured\nchannel", "Tests in\nnew\nconditions", "Classical\nand learned\nbaselines",
        "Reported\ncomplexity", "Open code\nor data"]
AREAS = [str(k) for k in AREA_NAMES]
ALAB = [name.replace(" for federated", "\nfor federated") for _, name in AREA_NAMES.values()]
EXPORT = json.loads((ROOT / "data" / "search" / "log_summary.json").read_text())["export"]
SEARCH_DATE = dt.date.fromisoformat(EXPORT[-10:])
YEARS = sorted({int(r["year"]) for r in rows})
if len(YEARS) > len(fs.YEAR_RAMP):
    raise SystemExit(f"{len(YEARS)} years of publication and only {len(fs.YEAR_RAMP)} colors in figstyle.YEAR_RAMP")
PARTIAL = f"{SEARCH_DATE.year}, to {SEARCH_DATE.day} {SEARCH_DATE:%b}."

FS = 9
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "Times New Roman", "Times"], "mathtext.fontset": "stix",
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "axes.formatter.use_mathtext": True, "axes.unicode_minus": False,
    "font.size": FS, "axes.labelsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS, "legend.fontsize": FS,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "hatch.linewidth": 0.5,
})
EDGE = dict(edgecolor=fs.ROLE["edge"], linewidth=0.6)
SAVE = dict(bbox_inches="tight", metadata={"CreationDate": None})
LINES = 1.0
COLUMN = 3.36
GAP = 1.0
INK_CONTRAST = 4.5
MAP = LinearSegmentedColormap.from_list("survey_blue", ["#FFFFFF", fs.TINT["system_light"], fs.PALETTE["system"]])
figures = []


def grid(ax):
    ax.yaxis.grid(True, color=fs.ROLE["grid"], linewidth=0.5)
    ax.set_axisbelow(True)


def share(rs):
    return [100 * np.mean([int(r[q]) for r in rs]) for q in Q]


def mean(rs):
    return np.mean([int(r["score"]) for r in rs])


def ink_contrast(rgba):
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgba[:3]]
    y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return (y + 0.05) / 0.05


dark_cells = []


def fit_width(fig, width=COLUMN):
    inner = width - 2 * plt.rcParams["savefig.pad_inches"]
    for _ in range(4):
        tight = fig.get_tightbbox(fig.canvas.get_renderer())
        fig.set_size_inches(fig.get_size_inches()[0] + inner - tight.width, fig.get_size_inches()[1])


def layout_problems(name, fig):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    pad = GAP * fig.dpi / 72
    near = lambda a, b, p: a.x0 - p < b.x1 and b.x0 - p < a.x1 and a.y0 - p < b.y1 and b.y0 - p < a.y1
    legends = [ax.get_legend() for ax in fig.axes if ax.get_legend()]
    own = {id(t) for lg in legends for t in lg.get_texts()}
    shown = [t for t in fig.findobj(Text) if t.get_visible() and t.get_text().strip()]
    texts = [(t.get_text().replace("\n", " "), t.get_window_extent(r), id(t) in own) for t in shown]
    bars = [p.get_window_extent(r) for ax in fig.axes for p in ax.patches]
    wide = lambda t: not isinstance(t.get_linespacing(), (int, float)) or t.get_linespacing() > LINES
    out = [f"{name}: the lines of '{t.get_text()}' are spaced wider than LINES" for t in shown
           if "\n" in t.get_text() and wide(t)]
    for i, (a, ba, _) in enumerate(texts):
        out += [f"{name}: '{a}' and '{b}' closer than {GAP} pt" for b, bb, _ in texts[i + 1:] if near(ba, bb, pad)]
        out += [f"{name}: '{a}' falls on a bar" for bb in bars if near(ba, bb, 0)]
    for lg in legends:
        box = lg.get_window_extent(r)
        out += [f"{name}: the legend falls on a bar" for bb in bars if near(box, bb, 0)]
        out += [f"{name}: the legend falls on '{a}'" for a, ba, inside in texts if not inside and near(box, ba, 0)]
    return out


areas = [(lab, [r for r in rows if r["area"] == a]) for a, lab in zip(AREAS, ALAB)]
areas.sort(key=lambda x: -mean(x[1]))
groups = areas + [("All areas", rows)]
mat = np.array([share(g) for _, g in groups])
fig, ax = plt.subplots(figsize=(5.9, 3.2))
ax.imshow(mat, cmap=MAP, vmin=0, vmax=100, aspect="auto")
ax.vlines(np.arange(0.5, 4.5), -0.5, len(groups) - 0.5, color="white", lw=1.2)
ax.hlines(np.arange(0.5, len(groups) - 1), -0.5, 4.5, color="white", lw=1.2)
for i in range(mat.shape[0]):
    weight = "bold" if i == len(groups) - 1 else "normal"
    for j in range(5):
        ax.text(j, i, f"{mat[i, j]:.0f}", ha="center", va="center", weight=weight, color="black")
        if ink_contrast(MAP(mat[i, j] / 100)) < INK_CONTRAST:
            dark_cells.append(f"evidence_map: the black text of the cell {mat[i, j]:.0f} reaches only "
                              f"{ink_contrast(MAP(mat[i, j] / 100)):.1f}:1, below {INK_CONTRAST}:1")
    ax.text(5.1, i, f"{mean(groups[i][1]):.2f}", ha="center", va="center", weight=weight)
ax.text(5.1, -0.62, "Mean\nscore", ha="center", va="bottom", linespacing=LINES)
ax.set_xlim(-0.5, 5.55)
ax.set_xticks(range(5)); ax.set_xticklabels(QLAB, linespacing=LINES)
ax.xaxis.tick_top()
ax.set_yticks(range(len(groups)))
ax.set_yticklabels([f"{lab} ({len(g):,})" for lab, g in groups], linespacing=LINES)
ax.get_yticklabels()[-1].set_fontweight("bold")
ax.axhline(len(areas) - 0.5, color="black", lw=0.8)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
figures.append(("evidence_map", fig))

cnt = [sum(1 for r in rows if int(r["score"]) == s) for s in range(6)]
cols = [fs.ROLE["best"] if s >= THRESHOLD else fs.ROLE["bar"] for s in range(6)]
fig, ax = plt.subplots(figsize=(3.0, 1.9))
ax.bar(range(6), cnt, 0.65, color=cols, **EDGE)
grid(ax)
for s, c in enumerate(cnt):
    ax.text(s, c + 0.01 * max(cnt), str(c), ha="center", va="bottom", color=fs.text_shade(cols[s]))
ax.axvline(THRESHOLD - 0.5, color=fs.ROLE["edge"], lw=0.8, ls="--")
ax.text(THRESHOLD - 0.38, 0.86 * max(cnt), f"Best-supported, {sum(cnt[THRESHOLD:])}", ha="left", va="top",
        color=fs.text_shade(fs.ROLE["best"]))
ax.set_xticks(range(6)); ax.set_xlabel("Score (criteria met, out of 5)")
ax.set_ylabel("Number of works"); ax.set_ylim(0, 1.12 * max(cnt))
fit_width(fig)
figures.append(("score_hist", fig))

QLAB_ROW = ["Standard or\nmeasured channel", "Tests in new\nconditions", "Classical and\nlearned baselines",
            "Reported\ncomplexity", "Open code\nor data"]
ris = [r for r in rows if r["ris"] == "1"]; nris = [r for r in rows if r["ris"] == "0"]
fig, ax = plt.subplots(figsize=(2.8, 2.5))
y = np.arange(5)[::-1]; h = 0.38
ax.barh(y + h / 2, share(nris), h, color=fs.ROLE["no_ris"], **EDGE, label=f"Without RIS ({len(nris)})")
ax.barh(y - h / 2, share(ris), h, color=fs.ROLE["ris"], hatch=fs.RIS_HATCH, **EDGE, label=f"With RIS ({len(ris)})")
ax.xaxis.grid(True, color=fs.ROLE["grid"], linewidth=0.5); ax.set_axisbelow(True)
for ys, vals, col in ((y + h / 2, share(nris), fs.ROLE["no_ris"]), (y - h / 2, share(ris), fs.ROLE["ris"])):
    for yi, v in zip(ys, vals):
        ax.text(v + 1.5, yi, f"{v:.0f}", ha="left", va="center", color=fs.text_shade(col))
ax.set_yticks(y); ax.set_yticklabels(QLAB_ROW, linespacing=LINES); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Works meeting the criterion (%)"); ax.set_xlim(0, 100)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, handlelength=1.4,
          columnspacing=1.2, frameon=False)
fit_width(fig)
figures.append(("ris_compare", fig))

MIN_YEAR = 30
Z95 = NormalDist().inv_cdf(0.975)
pm = [[r for r in rows if int(r["year"]) == year] for year in YEARS]
if min(len(p) for p in pm) < MIN_YEAR:
    raise SystemExit(f"a year has fewer than {MIN_YEAR} works, too few for the normal interval of period_scores")
half = [Z95 * np.std([int(r["score"]) for r in p], ddof=1) / np.sqrt(len(p)) for p in pm]
fig, ax = plt.subplots(figsize=(3.6, 1.9))
for i, (year, p, color, h) in enumerate(zip(YEARS, pm, fs.YEAR_RAMP, half)):
    ax.bar(i, mean(p), 0.55, color=color, hatch=fs.PARTIAL_HATCH if year == SEARCH_DATE.year else None, **EDGE)
    for ink, width, cap in (("white", 2.4, 3.8), (fs.ROLE["edge"], 0.8, 3)):
        ax.errorbar(i, mean(p), yerr=h, fmt="none", ecolor=ink, elinewidth=width, capsize=cap, capthick=width)
    ax.text(i, mean(p) + h + 0.06, f"{mean(p):.2f}", ha="center", va="bottom", color=fs.text_shade(fs.ROLE["bar"]))
grid(ax)
ax.set_xticks(range(len(pm)))
ax.set_xticklabels([f"{PARTIAL if year == SEARCH_DATE.year else year}\n({len(p)} works)" for year, p in zip(YEARS, pm)],
                   linespacing=LINES)
ax.set_ylabel("Mean score"); ax.set_ylim(0, max(mean(p) + h for p, h in zip(pm, half)) + 0.5)
fit_width(fig)
figures.append(("period_scores", fig))

YLAB = {1: "MIMO detection", 2: "Channel estimation\nand feedback", 3: "Beamforming and\nRIS configuration",
        4: "OTFS for high\nmobility", 5: "ISAC", 6: "NTN", 7: "Over-the-air computation\nfor federated learning"}
if {k: v.replace("\n", " ") for k, v in YLAB.items()} != {k: name for k, (_, name) in AREA_NAMES.items()}:
    raise SystemExit("the labels of area_years differ from the names of the areas in survey_protocol.AREAS")
y = np.arange(len(AREAS))[::-1]
fig, ax = plt.subplots(figsize=(2.5, 2.75))
left = np.zeros(len(AREAS))
for year, color in zip(YEARS, fs.YEAR_RAMP):
    n = np.array([sum(1 for r in rows if r["area"] == a and int(r["year"]) == year) for a in AREAS])
    partial = year == SEARCH_DATE.year
    ax.barh(y, n, 0.62, left=left, color=color, hatch=fs.PARTIAL_HATCH if partial else None, **EDGE,
            label=PARTIAL if partial else str(year))
    left += n
for yi, total in zip(y, left):
    ax.text(total + 5, yi, f"{int(total)}", ha="left", va="center")
ax.xaxis.grid(True, color=fs.ROLE["grid"], linewidth=0.5); ax.set_axisbelow(True)
ax.set_yticks(y); ax.set_yticklabels([YLAB[int(a)] for a in AREAS], linespacing=LINES); ax.tick_params(axis="y", length=0)
ax.set_xlabel("Included works"); ax.set_xlim(0, 1.12 * left.max())
ax.legend(loc="lower center", bbox_to_anchor=(0.32, 1.0), ncol=len(YEARS), handlelength=1.2, handletextpad=0.4,
          columnspacing=0.8, frameon=False)
fit_width(fig)
figures.append(("area_years", fig))

problems = [p for name, fig in figures for p in layout_problems(name, fig)] + dark_cells
if problems:
    raise SystemExit(f"{len(problems)} problems in the layout of the figures; nothing written:\n  " + "\n  ".join(problems))
for name, fig in figures:
    fig.savefig(OUT / f"{name}.pdf", **SAVE); plt.close(fig)
print("wrote", ", ".join(f"{name}.pdf" for name, _ in figures), "in", OUT)
