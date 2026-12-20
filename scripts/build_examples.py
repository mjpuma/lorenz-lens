"""Build the example datasets shipped with the Lorenz lens app.

Each example is a list of units with a "size" (the extent that can be
disrupted, x-axis) and a "value" (what is lost, y-axis), plus optional
named groups that are plotted as real events inside the lens.

Usage:
  python scripts/build_examples.py --agrichter path/to/agrichter.json \
      --unhcr path/to/refugees/data --population path/to/population.csv
"""
import argparse, json, warnings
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


def refugees(unhcr_dir, pop_csv, year=2025):
    import rdata, pandas as pd
    warnings.filterwarnings("ignore")
    p = rdata.read_rda(str(Path(unhcr_dir) / "population.rda"))["population"]
    ctry = rdata.read_rda(str(Path(unhcr_dir) / "countries.rda"))["countries"]
    pop = pd.read_csv(pop_csv)
    pop = pop[pop.Year == year].set_index("Country Code")["Value"]
    p = p[p.year == year].copy()
    # Refugees under UNHCR's mandate plus other people in need of
    # international protection (UNHCR's headline "refugee" figure, which
    # excludes Palestine refugees under UNRWA's mandate).
    p["n"] = p.refugees.fillna(0) + p.oip.fillna(0)
    region = dict(zip(ctry.iso_code, ctry.unhcr_region))
    name = dict(zip(ctry.iso_code, ctry.name))
    out = []
    for side, iso, phrase, title, vlabel, yax, note in [
        ("coa_iso", "host", "countries holding {x} of the world's people stop hosting",
         "Refugees: who hosts them", "Refugees hosted", "Refugees affected",
         "If countries holding x% of the world's people stopped hosting (border closures, forced returns), how many refugees would be affected?"),
        ("coo_iso", "origin", "crisis strikes countries holding {x} of the world's people",
         "Refugees: where they come from", "Refugees originating", "Refugees from the countries hit",
         "If crisis struck countries holding x% of the world's people, how many refugees could it produce, judged by today's pattern?"),
    ]:
        g = p.groupby(side)["n"].sum()
        eu = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split())
        units, labels, groups, eu_s = [], [], {}, [0.0, 0.0]
        for code, n in g.items():
            if not (code in pop.index and pop[code] > 0):
                continue  # unknown origin, stateless, territories without population data
            u = [float(pop[code]), float(n)]
            units.append(u); labels.append(name.get(code, code))
            for key in ([region[code]] if region.get(code) else []):
                groups.setdefault(key, [0.0, 0.0])
                groups[key][0] += u[0]; groups[key][1] += u[1]
            if code in eu:
                eu_s[0] += u[0]; eu_s[1] += u[1]
        covered = sum(u[1] for u in units) / g.sum()
        events = [{"name": k, "size": v[0], "value": v[1], "note": "UNHCR region"} for k, v in sorted(groups.items())]
        events.append({"name": "European Union (27)", "size": eu_s[0], "value": eu_s[1], "note": "group"})
        out.append({
            "id": "refugees_" + iso,
            "title": title + f" ({year})",
            "unit_label": "countries",
            "unit_names": labels,
            "size_label": "Population", "size_unit": "people",
            "value_label": vlabel, "value_unit": "people",
            "x_phrase": phrase,
            "x_axis": "Population of the countries hit", "y_axis": yax,
            "question": note,
            "source": f"UNHCR Refugee Population Statistics Database (R package 'refugees' {year} data: refugees under UNHCR mandate + other people in need of international protection; excludes UNRWA-registered Palestine refugees). Population: World Bank via datasets/population. Countries with population data cover {100*covered:.1f}% of these refugees; the rest have unknown origin or are not matched.",
            "events_label": "Regions and groups (actual share of population and of refugees)",
            "units": units, "events": events,
            "log_default": False,
        })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agrichter", required=True)
    ap.add_argument("--unhcr", required=True)
    ap.add_argument("--population", required=True)
    a = ap.parse_args()
    ex = [food(a.agrichter)] + refugees(a.unhcr, a.population)
    OUT.mkdir(parents=True, exist_ok=True)
    for e in ex:
        json.dump(e, open(OUT / f"{e['id']}.json", "w"), separators=(",", ":"))
        print(e["id"], len(e["units"]), "units", len(e["events"]), "events")
    json.dump([{"id": e["id"], "title": e["title"]} for e in ex], open(OUT / "index.json", "w"), indent=1)
