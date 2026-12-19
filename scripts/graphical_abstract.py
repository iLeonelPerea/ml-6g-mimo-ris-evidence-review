#!/usr/bin/env python3
"""Draws the graphical abstract of the review."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import figstyle as fs
from survey_protocol import AREAS, CRITERIA, ROOT, THRESHOLD, read_csv

W, H, DPI = 660, 295, 100
PX = 72 / DPI
FONT = 17 * PX
rows = [r for r in read_csv(ROOT / "data" / "assistant" / "ft_results.csv") if r["decision"] == "include"]
crit = [100 * np.mean([int(r[q]) for r in rows]) for q in CRITERIA]
CLAB = ["Standard channel", "New conditions", "Two baselines", "Complexity", "Code or data"]
SHORT = {1: "MIMO detection", 2: "Channel est.", 3: "Beamforming/RIS", 4: "OTFS", 5: "ISAC", 6: "NTN", 7: "OTA-FL"}
means = sorted(((np.mean([int(r["score"]) for r in rows if r["area"] == str(a)]), SHORT[a]) for a in AREAS),
               reverse=True)
best = sum(1 for r in rows if int(r["score"]) >= THRESHOLD)
if len(rows) != 1003 or len(CLAB) != len(CRITERIA):
    raise SystemExit(f"{len(rows)} included works and {len(CLAB)} labels for {len(CRITERIA)} criteria")

plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
                     "font.size": FONT, "axes.linewidth": 0.8, "svg.fonttype": "none"})
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ink = fs.ROLE["edge"]
fig.text(0.5, 0.955, f"{len(rows):,} ML works for the 6G physical layer, 14 journals, 2024–2026",
         ha="center", va="top", fontsize=FONT, fontweight="bold", color=ink)


def panel(rect, labels, values, top, color, fmt, title):
    ax = fig.add_axes(rect)
    y = np.arange(len(values))[::-1]
    ax.barh(y, values, height=0.62, color=color, edgecolor=ink, linewidth=0.6)
    for yi, v in zip(y, values):
        ax.text(v + top * 0.02, yi, fmt(v), va="center", ha="left", fontsize=FONT, color=ink)
    ax.set_yticks(y, labels, fontsize=FONT, color=ink)
    ax.set_xlim(0, top * 1.28)
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=4)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set_title(title, fontsize=FONT, color=ink, pad=3, loc="left")
    return ax


panel([0.215, 0.17, 0.245, 0.60], CLAB, crit, 100, fs.PALETTE["system"], lambda v: f"{v:.0f}%",
      "Works meeting each criterion")
panel([0.745, 0.09, 0.17, 0.68], [m[1] for m in means], [m[0] for m in means], 5, fs.PALETTE["algo"],
      lambda v: f"{v:.2f}", "Mean score of 0–5")
fig.text(0.02, 0.03, f"{best} best-supported works meet {THRESHOLD} or more criteria", ha="left", va="bottom",
         fontsize=FONT, color=ink)
out = ROOT / "figures" / "gagraphic.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out, dpi=DPI, metadata={"Software": None})
print(f"wrote {out.name}: {W} x {H} px, {out.stat().st_size:,} bytes; criteria " +
      ", ".join(f"{v:.1f}%" for v in crit) + "; means " + ", ".join(f"{n} {m:.2f}" for m, n in means) +
      f"; best-supported {best}")
