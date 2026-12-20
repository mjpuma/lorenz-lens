"""Where do real conflicts and droughts fall in the refugee-origins lens?

Units are countries of origin, size = population (UN WPP 2022), value = new
refugee and asylum departures (UNHCR flows: refugees + refugee-like + asylum
applications + OIP), as in the `unhcr_displacement` dataset of
RolesMigrationRefugees. For each year 2000-2020 a lens is built from that
year's departures and population, and three hazard footprints are placed in it:

  conflict  countries with >= 25 UCDP-GED battle deaths that year
  war       countries with >= 1,000 UCDP-GED deaths that year
  drought   countries with >= 50% of land in drought (SPEI-12 <= -1, annual
            mean extent, `drought12_ext` from build_spei_country.R)

Usage: python scripts/origins_hazards.py <RolesMigrationRefugees dir> [out.json]
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lorenzlens import bounds, gini, lens_position

root = Path(sys.argv[1]); raw = root / "data" / "raw"
out = sys.argv[2] if len(sys.argv) > 2 else "origins_hazards.json"
alias = pd.read_csv(root / "data_ref" / "country_name_crosswalk.csv").set_index("alias").iso3.to_dict()
ged = pd.read_csv(raw / "GEDEvent_v22_1.csv", usecols=["year", "country", "best"])
ged["iso3"] = ged.country.map(alias)
deaths = ged.groupby(["iso3", "year"]).best.sum()
sp = pd.read_csv(raw / "spei_country_year.csv").set_index(["iso3", "year"]).drought12_ext
f = pd.read_csv(raw / "unhcr_flows_latest.csv")
f = f[f.year.between(2000, 2020)]
f["n"] = f[["refugees", "refugee_like", "asylum_seekers", "oip"]].fillna(0).sum(axis=1)
dep = f.groupby(["coo_iso", "year"]).n.sum()
w = pd.read_csv(raw / "WPP2022_Demographic_Indicators_Medium.csv",
                usecols=["ISO3_code", "LocTypeID", "Variant", "Time", "TPopulation1July"], low_memory=False)
w = w[(w.LocTypeID == 4) & (w.Variant == "Medium")].dropna(subset=["ISO3_code"])
pop = w.set_index(["ISO3_code", "Time"]).TPopulation1July * 1000


def place(s, v, mask):
    xs, ys = s[mask].sum() / s.sum(), v[mask].sum() / v.sum()
    lo, hi = bounds(s, v, xs)
    return dict(n=int(mask.sum()), x=float(xs), y=float(ys), lo=float(lo), hi=float(hi),
                pos=float(lens_position(s, v, xs, ys)))


def year_sets(y):
    d = deaths.xs(y, level="year") if y in deaths.index.get_level_values(1) else pd.Series(dtype=float)
    e = sp.xs(y, level="year")
    return {"conflict": set(d[d >= 25].index), "war": set(d[d >= 1000].index), "drought": set(e[e >= 0.5].index)}


yearly = []
for y in range(2000, 2021):
    p = pop.xs(y, level="Time")
    v = dep.xs(y, level="year").reindex(p.index).fillna(0).values
    s = p.values
    for k, g in year_sets(y).items():
        yearly.append(dict(year=y, kind=k, G=gini(s, v), **place(s, v, p.index.isin(g))))

# pooled lens (as in the app): population 2020, departures 2000-2020
p20 = pop.xs(2020, level="Time")
s, v = p20.values, dep.groupby(level=0).sum().reindex(p20.index).fillna(0).values
nwar = pd.Series([c for y in range(2000, 2021) for c in year_sets(y)["war"]]).value_counts()
pooled = {}
for k, g in [("War (≥1,000 deaths) in 5+ of the 21 years", nwar[nwar >= 5].index),
             ("War (≥1,000 deaths) in 10+ of the 21 years", nwar[nwar >= 10].index)]:
    pooled[k] = dict(place(s, v, p20.index.isin(g)), members=sorted(g))
res = dict(G_pooled=gini(s, v), yearly=yearly, pooled=pooled)
json.dump(res, open(out, "w"), indent=1)
df = pd.DataFrame(yearly)
print(df.groupby("kind")[["n", "x", "y", "pos"]].median().round(2))
for k, d in pooled.items():
    print(k, d["n"], round(d["x"], 3), round(d["y"], 3), round(d["pos"], 2))
