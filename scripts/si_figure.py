"""Draft SI figure: the Lorenz lens for food and for refugee departures.

Usage: python scripts/si_figure.py origins_hazards.json out.png
"""
import json, sys
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lorenzlens import lorenz, dual, gini

oh = json.load(open(sys.argv[1]))
out = sys.argv[2] if len(sys.argv) > 2 else "figureS_lens_food_vs_refugees.png"
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"], "font.size": 13})
LO, HI, INK = "#257de0", "#e0601f", "#191919"
C_WAR, C_CON, C_DRY = "#6a4ce2", "#5c5f66", "#00a383"
fig, axs = plt.subplots(1, 3, figsize=(17, 5.6), gridspec_kw={"width_ratios": [1, 1, 1.25]})
pct = ["0", "25%", "50%", "75%", "100%"]


def lens(ax, name, xl, yl, tag):
    d = json.load(open(ROOT / "site" / "data" / f"{name}.json"))
    s, v = np.array(d["units"]).T
    lx, ly = lorenz(s, v); dx, dy = dual(s, v)
    xs = np.linspace(0, 1, 1001)
    ax.fill_between(xs, np.interp(xs, lx, ly), np.interp(xs, dx, dy), color="#8a93a6", alpha=0.18, lw=0)
    ax.plot([0, 1], [0, 1], ls=(0, (3, 4)), color="#888", lw=1)
    ax.plot(xs, np.interp(xs, dx, dy), color=HI, lw=2.2); ax.plot(xs, np.interp(xs, lx, ly), color=LO, lw=2.2)
    ax.text(0.04, 0.95, f"G = {gini(s, v):.2f}", transform=ax.transAxes, fontsize=14, va="top", weight="bold")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
    for setter in (ax.set_xticks, ax.set_yticks): setter([0, .25, .5, .75, 1])
    ax.set_xticklabels(pct); ax.set_yticklabels(pct)
    ax.set_xlabel(xl); ax.set_ylabel(yl)
    ax.text(-0.22, 1.04, tag, transform=ax.transAxes, fontsize=18, weight="bold")
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    return d, s, v


# (a) food
d, s, v = lens(axs[0], "food", "Harvested grain area struck (share)", "Grain calories in footprint (share)", "a")
for e in d["events"]:
    ex, ey = e["size"] / s.sum(), e["value"] / v.sum()
    axs[0].plot(ex, ey, "o", ms=6, color=INK, mec="white", mew=1.2, zorder=5)
    off = {"Great Drought 1876": (6, -3), "China 1959": (6, -3), "Laki 1783": (8, 0)}.get(e["name"])
    if off: axs[0].annotate(e["name"], (ex, ey), xytext=off, textcoords="offset points", fontsize=11)
axs[0].set_title("Food: historical footprints", fontsize=13, loc="left")

# (b) refugee departures, pooled 2000-2020
d, s, v = lens(axs[1], "refugee_flows_origin", "Population of the countries (share)", "Refugee and asylum departures (share)", "b")
for k, lab, off in [("War (≥1,000 deaths) in 5+ of the 21 years", "War in ≥5 years", (8, 2)),
                    ("War (≥1,000 deaths) in 10+ of the 21 years", "War in ≥10 years", (8, -12))]:
    p = oh["pooled"][k]
    axs[1].plot(p["x"], p["y"], "o", ms=7, color=C_WAR, mec="white", mew=1.2, zorder=5)
    axs[1].annotate(lab, (p["x"], p["y"]), xytext=off, textcoords="offset points", fontsize=11, color=INK)
axs[1].set_title("Refugees: departures 2000–2020", fontsize=13, loc="left")

# (c) yearly position in the lens
ax = axs[2]
yr = {}
for r in oh["yearly"]:
    yr.setdefault(r["kind"], []).append((r["year"], r["pos"]))
for k, c, lab in [("conflict", C_CON, "Conflict (≥25 deaths)"), ("war", C_WAR, "War (≥1,000 deaths)"), ("drought", C_DRY, "Drought (≥50% of land)")]:
    t, p = zip(*sorted(yr[k]))
    ax.plot(t, p, "-o", color=c, lw=2, ms=5, mec="white", mew=1)
    ax.annotate(lab, (t[-1], p[-1]), xytext=(8, 0), textcoords="offset points", va="center", fontsize=11, color=INK)
ax.axhline(1, color=HI, lw=1.5); ax.axhline(0, color=LO, lw=1.5)
ax.text(2000, 1.02, "upper bound (dual Lorenz curve)", fontsize=10.5, color=HI, va="bottom")
ax.text(2000, -0.02, "lower bound (Lorenz curve)", fontsize=10.5, color=LO, va="top")
ax.set_ylim(-0.08, 1.08); ax.set_xlim(1999.5, 2020.5)
ax.set_xticks([2000, 2005, 2010, 2015, 2020])
ax.set_ylabel("Position in that year's lens")
ax.set_xlabel("Year")
ax.text(-0.15, 1.04, "c", transform=ax.transAxes, fontsize=18, weight="bold")
ax.set_title("Where real hazards fall, year by year", fontsize=13, loc="left")
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.set_box_aspect(1)
fig.tight_layout(w_pad=2)
pos = ax.get_position(); ax.set_position([pos.x0 - 0.02, pos.y0, pos.width, pos.height])
fig.savefig(out, dpi=200)
print(out)
