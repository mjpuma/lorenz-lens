"""Build the example datasets shipped with the Lorenz lens app.

Each example is a list of units with a "size" (the extent that can be
disrupted, x-axis) and a "value" (what is lost, y-axis), plus optional
named groups that are plotted as real events inside the lens.

Usage:
  python scripts/build_examples.py --agrichter path/to/agrichter.json \
      --pwt pwt-gdp-per-capita.csv --countries country-codes.csv

Sources (all public): AgRichter (mjpuma/agrichter, site/data/agrichter.json);
Penn World Table 11.0 via github.com/datasets/gdp-per-capita-long-run; UN regions and UN regions via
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
        "question": "Grain land around the world. If a shock hits 10% of it, the calories hit are between 1.5% and 25%. Gini 0.38. Dots are past disasters.",
        "unit_label": "yield bins of 0.5° grid cells",
        "size_label": "Harvested area", "size_unit": "km²",
        "value_label": "Grain calories", "value_unit": "kcal",
        "x_phrase": "{x} of the world's grain harvested area is struck",
        "x_axis": "Harvested area struck", "y_axis": "Grain calories lost",
        "source": "AgRichter (Puma et al.), SPAM 2020 V2r2, maize + rice + wheat and other grains; harvested area and caloric production per grid cell, binned by yield.",
        "events_label": "Past disasters (calories inside each footprint)",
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
        "tag": "Hail hits some of ten fields: how much of the harvest is lost?",
        "intro": "Hail flattens three of a farm's ten fields, and you don't yet know which three. The <b class=\"c-lo\">blue curve</b> is the best case: it hit the three poorest fields, and 7 of the 50 tonnes are lost. The <b class=\"c-hi\">orange curve</b> is the worst case: it hit the three richest, and 27 tonnes are lost. Any other three fields land in the grey area between them. With both axes in shares, the Gini is the size of that area.",
        "notes": [
            "Move the slider to set how much of the farm is hit. Each field is 10% of the area. The two numbers are the best and worst case.",
            "Check it by hand: line up the fields by yield, then add from the low end for the blue curve and from the high end for the orange curve.",
            "If all ten fields had the same yield, both curves would be the same straight line, and the Gini would be 0: where the hail fell would not matter.",
        ],
        "x_phrase": "{x} of the area is struck",
        "x_axis": "Area struck", "y_axis": "Harvest lost",
        "question": "Ten fields of 1 ha each, with yields of 2, 2, 3, 3, 4, 4, 5, 6, 8 and 13 t (50 t in all). Hail on three of them costs 14% to 54% of the harvest. Gini 0.32.",
        "source": "Made-up numbers, chosen to be easy to check by hand.",
        "events_label": "Events", "units": [[1.0, float(y)] for y in yields], "events": [],
        "default_share": 0.3, "log_default": False,
    }


def income(pwt_csv, cc_csv, year=2021):
    """World income across countries (between-country inequality, population
    weighted; Milanovic's "concept 2"): real GDP per person at PPP from Penn
    World Table 11.0, times population."""
    import pandas as pd
    cc = pd.read_csv(cc_csv).dropna(subset=["ISO3166-1-Alpha-3"])
    sub = dict(zip(cc["ISO3166-1-Alpha-3"], cc["Sub-region Name"]))
    p = pd.read_csv(pwt_csv)
    p = p[p.year == year].dropna(subset=["rgdpe_per_capita", "population"])
    units = [[float(r.population), float(r.population * r.rgdpe_per_capita)] for r in p.itertuples()]
    names = list(p.country)
    eu = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split())
    code = list(p.country_code)
    groups = {"United States": {"USA"}, "China": {"CHN"}, "India": {"IND"}, "European Union (27)": eu,
              "Sub-Saharan Africa": {c for c in code if sub.get(c) == "Sub-Saharan Africa"}}
    events = [{"name": k, "size": sum(u[0] for u, c in zip(units, code) if c in m),
               "value": sum(u[1] for u, c in zip(units, code) if c in m)} for k, m in groups.items()]
    return {
        "id": "income",
        "title": f"Economics: income across countries ({year})",
        "unit_label": "countries", "unit_names": names,
        "size_label": "Population", "size_unit": "people",
        "value_label": "GDP", "value_unit": "int. $ (PPP)",
        "tag": "Known share of people, unknown countries: how much of the world's income could they have?",
        "intro": "Pick any countries that together are home to, say, half of the world's people. The <b class=\"c-lo\">blue curve</b> is the least income they could have: the poorest countries first. The <b class=\"c-hi\">orange curve</b> is the most: the richest countries first. Every other choice of countries lands in the grey area between them. With both axes in shares, the Gini is the size of that area.",
        "notes": [
            "Move the slider to set the share of the world's people. The two numbers are the income of the poorest and of the richest countries with that many people.",
            "Dots are countries and groups. Near the blue curve means about as poor as a group of that size can be; near the orange curve, about as rich.",
            "Nothing is disrupted here. It is the same calculation as the shock examples: the poorest countries play the part of the best case, the richest of the worst case.",
        ],
        "x_phrase": "you take countries home to {x} of the world's people",
        "x_axis": "People in the countries", "y_axis": "World GDP in those countries",
        "lo_label": "Poorest countries", "hi_label": "Richest countries",
        "lo_word": "poorest countries", "hi_word": "richest countries", "lens_word": "Every possible set of countries",
        "question": f"Countries, ranked by income per person. The poorer countries, home to half of the world's people, produce 18% of world GDP. Gini 0.47; the World Bank gives 0.46 for {year}.",
        "source": f"Penn World Table 11.0 (Feenstra, Inklaar & Timmer 2015, AER 105:3150), real GDP per person at PPP (rgdpe) and population, {year}, {len(units)} countries, via github.com/datasets/gdp-per-capita-long-run. Each country counts by its population and everyone in it gets the country average (between-country inequality, Milanovic's concept 2). Published comparison: World Bank ICP 2021, intercountry Gini of GDP per capita at PPP, population weighted, 0.458 for 2021 (worldbank.org/en/programs/icp/brief/ICP2021_DataViz_4).",
        "events_label": "Countries and groups",
        "units": units, "events": events, "default_share": 0.5, "log_default": False,
    }

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agrichter", required=True)
    ap.add_argument("--pwt", required=True, help="pwt-gdp-per-capita.csv from github.com/datasets/gdp-per-capita-long-run")
    ap.add_argument("--countries", required=True, help="country-codes.csv from github.com/datasets/country-codes")
    a = ap.parse_args()
    ex = [food(a.agrichter), income(a.pwt, a.countries), toy()]
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.json"):
        f.unlink()
    for e in ex:
        json.dump(e, open(OUT / f"{e['id']}.json", "w"), separators=(",", ":"))
        print(e["id"], len(e["units"]), "units", len(e["events"]), "events")
    json.dump([{"id": e["id"], "title": e["title"]} for e in ex], open(OUT / "index.json", "w"), indent=1)
