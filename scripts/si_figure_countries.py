"""Draft SI figure: refugee departures 2000-2020 by country of origin, inside the
Lorenz lens drawn in absolute units on log axes (AgRichter style).

Usage: python scripts/si_figure_countries.py origins_hazards.json out.png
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
out = sys.argv[2] if len(sys.argv) > 2 else "figureS_refugee_lens_countries.png"
war = set(oh["pooled"]["War (≥1,000 deaths) in 5+ of the 21 years"]["members"])
d = json.load(open(ROOT / "site" / "data" / "refugee_flows_origin.json"))
s, v = np.array(d["units"]).T
names = np.array(d["unit_names"])
iso = np.array(d.get("unit_iso", [""] * len(s)))
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "Helvetica", "DejaVu Sans"], "font.size": 14})
LO, HI, INK, WAR, GREY = "#257de0", "#e0601f", "#191919", "#6a4ce2", "#9a9da3"

lx, ly = lorenz(s, v, shares=False); dx, dy = dual(s, v, shares=False)
xs = np.logspace(4, np.log10(s.sum()), 600)
lo, hi = np.interp(xs, lx, ly), np.interp(xs, dx, dy)
ymin = 1e2
fig, ax = plt.subplots(figsize=(9, 7.6))
ax.fill_between(xs, np.maximum(lo, ymin), hi, color="#8a93a6", alpha=0.18, lw=0)
ax.plot(xs, hi, color=HI, lw=2.4)
ax.plot(xs, np.where(lo > ymin, lo, np.nan), color=LO, lw=2.4)
ax.plot(xs, xs * v.sum() / s.sum(), ls=(0, (3, 4)), color="#888", lw=1)
m = v > 0
war_iso = war
iso_of = {n: i for n, i in zip(names, d.get("unit_iso", []))}
isw = np.array([iso_of.get(n) in war_iso for n in names])
for sel, c, z, lab in [(~isw & m, GREY, 3, "Other countries"), (isw & m, WAR, 4, "At war (≥1,000 deaths) in 5+ years, 2000–2020")]:
    ax.scatter(s[sel], v[sel], s=34, color=c, edgecolor="white", lw=0.8, zorder=z, label=lab)
label = set(names[np.argsort(-v)[:8]]) | {"China", "India", "United States of America", "Nigeria", "Pakistan", "Brazil"}
short = {"Syrian Arab Rep.": "Syria", "Venezuela (Bolivarian Republic of)": "Venezuela", "Dem. Rep. of the Congo": "DR Congo",
         "United States of America": "USA", "Iran (Islamic Rep. of)": "Iran"}
for i in np.where(np.isin(names, list(label)))[0]:
    if v[i] <= 0: continue
    nm = short.get(names[i], names[i])
    off = {"Venezuela": (-6, 4), "Somalia": (-6, 0), "Nigeria": (-6, 0), "Afghanistan": (6, -10)}.get(nm, (6, -4))
    ax.annotate(nm, (s[i], v[i]), xytext=off, textcoords="offset points", fontsize=12, color=INK,
                ha="right" if off[0] < 0 else "left", va="center" if off[0] < 0 else "baseline")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlim(1e5, 1.2e10); ax.set_ylim(ymin, 1e8)
ax.set_xlabel("Population of the countries hit (people)")
ax.set_ylabel("Refugee and asylum departures, 2000–2020 (people)")
ax.text(2e8, 6.5e7, "dual Lorenz curve: most possible", color=HI, fontsize=12, ha="right")
ax.text(1.0e10, 3e3, "Lorenz curve:\nleast possible", color=LO, fontsize=12, ha="right")
ax.text(0.03, 0.97, f"G = {gini(s, v):.2f}", transform=ax.transAxes, fontsize=15, weight="bold", va="top")
ax.legend(loc="upper left", frameon=False, fontsize=12, bbox_to_anchor=(0.0, 0.93))
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
fig.tight_layout()
fig.savefig(out, dpi=200)
print(out)
