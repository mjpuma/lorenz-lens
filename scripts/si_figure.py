import json, sys
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from lorenzlens import lorenz, dual, gini, lens_position
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Nimbus Sans", "Arial", "DejaVu Sans"], "font.size": 13})
LO, HI = "#257de0", "#e0601f"
fig, axs = plt.subplots(1, 2, figsize=(11, 5.3))
panels = [("food", "a", "Harvested grain area struck", "Grain calories in footprint", None),
          ("refugee_flows_host", "b", "Population of host countries", "Refugee and asylum arrivals", None)]
lab_food = {"Great Drought 1876", "China 1959", "Laki 1783"}
for ax, (name, tag, xl, yl, _) in zip(axs, panels):
    d = json.load(open(f"site/data/{name}.json"))
    s, v = np.array(d["units"]).T
    lx, ly = lorenz(s, v); dx, dy = dual(s, v)
    xs = np.linspace(0, 1, 1001)
    lo, hi = np.interp(xs, lx, ly), np.interp(xs, dx, dy)
    ax.fill_between(xs, lo, hi, color="#8a93a6", alpha=0.18, lw=0)
    ax.plot([0, 1], [0, 1], ls=(0, (3, 4)), color="#888", lw=1)
    ax.plot(xs, hi, color=HI, lw=2.2); ax.plot(xs, lo, color=LO, lw=2.2)
    for e in d["events"]:
        ex, ey = e["size"] / s.sum(), e["value"] / v.sum()
        ax.plot(ex, ey, "o", ms=6, color="#191919", mec="white", mew=1.2, zorder=5)
        if name != "food" or e["name"] in lab_food:
            nm = e["name"].replace("European Union (27)", "EU").replace("Eastern and Southern Africa", "E. & S. Africa").replace("Middle East and North Africa", "MENA").replace("West and Central Africa", "W. & C. Africa").replace("Asia and the Pacific", "Asia-Pacific")
            dxo, dyo = {"The Americas": (6, 4), "EU": (-3, 9), "E. & S. Africa": (8, -12),
                        "MENA": (8, -2), "W. & C. Africa": (8, -10), "Laki 1783": (8, 0)}.get(nm, (6, -3))
            ax.annotate(nm, (ex, ey), xytext=(dxo, dyo), textcoords="offset points", fontsize=11, ha="right" if dxo < 0 else "left")
    ax.text(0.03, 0.95, f"G = {gini(s, v):.2f}", transform=ax.transAxes, fontsize=14, va="top", weight="bold")
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect("equal")
    ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_yticks([0, .25, .5, .75, 1]); ax.set_yticklabels(["0", "25%", "50%", "75%", "100%"])
    ax.set_xlabel(xl + " (share)"); ax.set_ylabel(yl + " (share)")
    ax.text(-0.2, 1.04, tag, transform=ax.transAxes, fontsize=18, weight="bold")
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
fig.tight_layout()
out = sys.argv[1] if len(sys.argv) > 1 else "figureS_lens_food_vs_refugees.png"
fig.savefig(out, dpi=200)
print(out)
