"""Build the example datasets shipped with the Lorenz lens app.

Each example is a list of units with a "size" (the extent that can be
disrupted, x-axis) and a "value" (what is lost, y-axis), plus optional
named groups that are plotted as real events inside the lens.

Usage:
  python scripts/build_examples.py --agrichter path/to/agrichter.json \
      --gdp gdp.csv --population population.csv --countries country-codes.csv

Sources (all public): AgRichter (mjpuma/agrichter, site/data/agrichter.json);
World Bank GDP (current US$) and population via github.com/datasets/gdp and
github.com/datasets/population; ISO country list and UN regions via
github.com/datasets/country-codes.
"""
import argparse, json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "site" / "data"


def food(path):
    d = json.load(open(path))
    c = d["crops"]["allgrain"]
    # The AgRichter lower envelope is the Lorenz curve in absolute units:
    # cumulative harvested area (10**M km2, lowest yield first) vs kcal.
    # Successive differences are bins of grid cells with similar yield.
    pts = [(0.0, 0.0)] + [(10 ** m, k) for m, k in zip(c["lower"]["M"], c["lower"]["kcal"])]
    units = []
    for (a0, k0), (a1, k1) in zip(pts, pts[1:]):
        da, dk = a1 - a0, k1 - k0
        if da > 0 and dk >= 0:
            units.append([round(da, 3), dk])
    events = [
        {"name": e["name"], "size": e["area_km2"], "value": e["kcal"], "note": e.get("driver", "")}
        for e in c["events"] if e.get("area_km2") and e.get("kcal")
    ]
    return {
        "id": "food",
        "title": "Food: world grain harvest (AgRichter)",
        "question": "If a drought or other shock strikes 10% of the world's grain land, the grain calories inside the footprint are between 1.5% (the least productive land) and 25% (the most productive). Gini = 0.38. Points are historical disruptions: the calories grown inside each footprint, not the observed loss.",
        "unit_label": "yield bins of 0.5° grid cells",
        "size_label": "Harvested area", "size_unit": "km²",
        "value_label": "Grain calories", "value_unit": "kcal",
        "x_phrase": "{x} of the world's grain harvested area is struck",
        "x_axis": "Harvested area struck", "y_axis": "Grain calories lost",
        "source": "AgRichter (Puma et al.), SPAM 2020 V2r2, maize + rice + wheat and other grains; harvested area and caloric production per grid cell, binned by yield.",
        "events_label": "Historical disruption footprints (production inside the footprint, not observed loss)",
        "units": units, "events": events,
        "log_default": True,
    }



def toy():
    """Ten equal fields with these yields (the talk deck example)."""
    yields = [2, 2, 3, 3, 4, 4, 5, 6, 8, 13]
    return {
        "id": "toy",
        "title": "Simple example: ten fields",
        "unit_label": "fields",
        "unit_names": [f"Field {i + 1} (yield {y})" for i, y in enumerate(yields)],
        "size_label": "Area", "size_unit": "ha",
        "value_label": "Harvest", "value_unit": "t",
        "x_phrase": "{x} of the area is struck",
        "x_axis": "Area struck", "y_axis": "Harvest lost",
        "question": "Ten fields of 1 ha each, with yields of 2, 2, 3, 3, 4, 4, 5, 6, 8 and 13 t/ha (50 t in all). A hailstorm hits 3 of them. If it hits the three poorest fields, 7 t are lost (14%); if it hits the three best, 27 t (54%). Every other choice of three fields falls in between. Gini = 0.32.",
        "source": "Made-up numbers, chosen to be easy to check by hand.",
        "events_label": "Events", "units": [[1.0, float(y)] for y in yields], "events": [],
        "default_share": 0.3, "log_default": False,
    }


def income(gdp_csv, pop_csv, cc_csv, year=2024):
    """World income across countries: GDP (current US$) against population."""
    import pandas as pd
    cc = pd.read_csv(cc_csv).dropna(subset=["ISO3166-1-Alpha-3"])
    iso = set(cc["ISO3166-1-Alpha-3"])
    sub = dict(zip(cc["ISO3166-1-Alpha-3"], cc["Sub-region Name"]))
    g = pd.read_csv(gdp_csv); p = pd.read_csv(pop_csv)
    G = g[(g.Year == year) & g["Country Code"].isin(iso)].set_index("Country Code")
    P = p[(p.Year == year) & p["Country Code"].isin(iso)].set_index("Country Code")
    j = G.index.intersection(P.index)
    units = [[float(P.Value[c]), float(G.Value[c])] for c in j]
    names = [str(G["Country Name"][c]) for c in j]
    wp = float(p[(p.Year == year) & (p["Country Code"] == "WLD")].Value.iloc[0])
    eu = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split())
    groups = {"United States": ["USA"], "China": ["CHN"], "India": ["IND"], "European Union (27)": sorted(eu & set(j)),
              "Sub-Saharan Africa": [c for c in j if sub.get(c) == "Sub-Saharan Africa"]}
    events = [{"name": k, "size": float(P.Value[m].sum()), "value": float(G.Value[m].sum())} for k, m in groups.items()]
    return {
        "id": "income",
        "title": f"Economics: world income across countries ({year})",
        "unit_label": "countries", "unit_names": names,
        "size_label": "Population", "size_unit": "people",
        "value_label": "GDP", "value_unit": "US$",
        "x_phrase": "you take countries that are home to {x} of the world's people",
        "x_axis": "Population of the countries", "y_axis": "World GDP in those countries",
        "lo_label": "Least GDP", "hi_label": "Most GDP",
        "question": "The classic Lorenz curve. Rank countries from poorest to richest per person. The poorest countries, home to half of the world's people, produce about 9% of world GDP; the richest, home to 10%, produce half. Gini = 0.63. Everyone in a country is given its average income, so this is inequality between countries only.",
        "source": f"World Bank, World Development Indicators: GDP (current US$, NY.GDP.MKTP.CD) and population (SP.POP.TOTL), {year}, via github.com/datasets/gdp and github.com/datasets/population. {len(j)} countries, {100 * sum(u[0] for u in units) / wp:.0f}% of the world's people.",
        "events_label": "Countries and groups (actual share of people and of GDP)",
        "units": units, "events": events, "default_share": 0.5, "log_default": False,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agrichter", required=True)
    ap.add_argument("--gdp", required=True)
    ap.add_argument("--population", required=True)
    ap.add_argument("--countries", required=True)
    a = ap.parse_args()
    ex = [food(a.agrichter), income(a.gdp, a.population, a.countries), toy()]
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        f.unlink()
    for e in ex:
        json.dump(e, open(OUT / f"{e['id']}.json", "w"), separators=(",", ":"))
        print(e["id"], len(e["units"]), "units", len(e["events"]), "events")
    json.dump([{"id": e["id"], "title": e["title"]} for e in ex], open(OUT / "index.json", "w"), indent=1)
