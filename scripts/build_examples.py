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
        ("coa_iso", "host", "the countries that are home to {x} of the world's population stopped hosting refugees",
         "Refugees: who hosts them", "Refugees hosted", "Refugees affected",
         "Suppose some countries stopped hosting refugees (border closures, mass deportations). If together they are home to x% of the world's population, how many of the world's refugees could be affected? It depends on which countries."),
        ("coo_iso", "origin", "you take countries that are home to {x} of the world's population",
         "Refugees: where they come from", "Refugees originating", "Refugees who come from those countries",
         "Take any set of countries that together are home to x% of the world's population. What share of the world's refugees come from them? The lens shows the range over every possible set."),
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
        if iso == "host":
            pi = [u for u, lab in zip(units, labels) if lab in ("Pakistan", "Iran (Islamic Rep. of)")]
            events.append({"name": "Pakistan + Iran (Afghan returns, 2023–25)", "size": sum(u[0] for u in pi),
                           "value": sum(u[1] for u in pi), "note": "real policy disruption"})
        out.append({
            "id": "refugees_" + iso,
            "title": title + f" today ({year} stock)",
            "unit_label": "countries",
            "unit_names": labels,
            "size_label": "Population", "size_unit": "people",
            "value_label": vlabel, "value_unit": "people",
            "x_phrase": phrase,
            "x_axis": "Population of the countries", "y_axis": yax,
            "lo_label": "Fewest refugees" if iso == "origin" else "Fewest affected",
            "hi_label": "Most refugees" if iso == "origin" else "Most affected",
            "question": note,
            "source": f"UNHCR Refugee Population Statistics Database (R package 'refugees' {year} data: refugees under UNHCR mandate + other people in need of international protection; excludes UNRWA-registered Palestine refugees). Population: World Bank via datasets/population. Countries with population data cover {100*covered:.1f}% of these refugees; the rest have unknown origin or are not matched.",
            "events_label": "Regions and groups (actual share of population and of refugees)",
            "units": units, "events": events,
            "log_default": False,
        })
    return out


def refugee_flows(unhcr_dir, pop_csv, y0=2000, y1=2020, flows_csv=None, wpp_csv=None):
    """Arrivals over y0..y1 from UNHCR's flow table, with the definition of the
    `unhcr_displacement` dataset in mjpuma/RolesMigrationRefugees (config.yml):
    refugees + refugee_like + asylum_seekers + oip, rows with a country code on
    both sides. Size = population in y1."""
    import rdata, pandas as pd
    warnings.filterwarnings("ignore")
    ctry = rdata.read_rda(str(Path(unhcr_dir) / "countries.rda"))["countries"]
    if flows_csv:   # RolesMigrationRefugees data/raw/unhcr_flows_latest.csv
        f = pd.read_csv(flows_csv)
        flows_src = "UNHCR forcibly displaced flow data (R package 'refugees' v2025.12.3, table 'flows', downloaded 14 Nov 2026 by data_prep/get_unhcr_flows.R in RolesMigrationRefugees)"
    else:
        f = rdata.read_rda(str(Path(unhcr_dir) / "flows.rda"))["flows"]
        flows_src = "UNHCR forcibly displaced flow data (R package 'refugees', table 'flows')"
    if wpp_csv:     # UN World Population Prospects 2022, thousands, 1 July
        w = pd.read_csv(wpp_csv, usecols=["ISO3_code", "LocTypeID", "Variant", "Time", "TPopulation1July"], low_memory=False)
        w = w[(w.LocTypeID == 4) & (w.Time == y1) & (w.Variant == "Medium")].dropna(subset=["ISO3_code"])
        pop = w.set_index("ISO3_code")["TPopulation1July"] * 1000.0
        pop_src = f"UN World Population Prospects 2022 (medium variant, 1 July {y1})"
    else:
        pop = pd.read_csv(pop_csv)
        pop = pop[pop.Year == y1].set_index("Country Code")["Value"]
        pop_src = f"World Bank population {y1} via datasets/population"
    f = f[(f.year >= y0) & (f.year <= y1)].copy()
    f = f[f.coo_iso.isin(ctry.iso_code) & f.coa_iso.isin(ctry.iso_code)]
    f["n"] = sum(f[c].fillna(0) for c in ["refugees", "refugee_like", "asylum_seekers", "oip"])
    region = dict(zip(ctry.iso_code, ctry.unhcr_region))
    name = dict(zip(ctry.iso_code, ctry.name))
    eu = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split())
    out = []
    for side, iso, title, vlabel, yax, phrase, q, lo_l, hi_l in [
        ("coa_iso", "host", "Refugee arrivals: where they went", "Arrivals received", "Arrivals in those countries",
         "the countries that are home to {x} of the world's population had closed their borders to refugees",
         f"Suppose some countries had closed their borders to refugees and asylum seekers over {y0}–{y1}. If together they are home to x% of the world's population, how many of the arrivals would have been turned away? It depends on which countries.",
         "Fewest turned away", "Most turned away"),
        ("coo_iso", "origin", "Refugee departures: where they came from", "Departures", "Departures from those countries",
         "you take countries that are home to {x} of the world's population",
         f"Take any set of countries that together are home to x% of the world's population. What share of all refugee and asylum departures over {y0}–{y1} came from them? The lens shows the range over every possible set.",
         "Fewest departures", "Most departures"),
    ]:
        g = f.groupby(side)["n"].sum()
        units, labels, isos, groups, eu_s = [], [], [], {}, [0.0, 0.0]
        for code, n in g.items():
            if not (code in pop.index and pop[code] > 0):
                continue
            u = [float(pop[code]), float(n)]
            units.append(u); labels.append(name.get(code, code)); isos.append(code)
            if region.get(code):
                groups.setdefault(region[code], [0.0, 0.0])
                groups[region[code]][0] += u[0]; groups[region[code]][1] += u[1]
            if code in eu:
                eu_s[0] += u[0]; eu_s[1] += u[1]
        covered = sum(u[1] for u in units) / g.sum()
        events = [{"name": k, "size": v[0], "value": v[1], "note": "UNHCR region"} for k, v in sorted(groups.items())]
        events.append({"name": "European Union (27)", "size": eu_s[0], "value": eu_s[1], "note": "group"})
        out.append({
            "id": f"refugee_flows_{iso}",
            "title": f"{title}, {y0}–{y1} (UNHCR flows)",
            "unit_label": "countries", "unit_names": labels, "unit_iso": isos,
            "size_label": "Population", "size_unit": "people",
            "value_label": vlabel, "value_unit": "people",
            "x_phrase": phrase, "question": q,
            "x_axis": "Population of the countries", "y_axis": yax,
            "lo_label": lo_l, "hi_label": hi_l,
            "source": f"{flows_src}, new arrivals {y0}–{y1}: refugees + refugee-like + asylum applications + other people in need of international protection, as in the 'unhcr_displacement' dataset of RolesMigrationRefugees (Zurek-Ost, Hood, Puma, Muneepeerakul, Traff & Johnson, in preparation). Population: {pop_src}. Countries with population data cover {100*covered:.1f}% of arrivals.",
            "events_label": "Regions and groups (actual share of population and of arrivals)",
            "units": units, "events": events, "log_default": False,
        })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agrichter", required=True)
    ap.add_argument("--unhcr", required=True)
    ap.add_argument("--population", required=True)
    ap.add_argument("--flows-csv", help="RolesMigrationRefugees data/raw/unhcr_flows_latest.csv")
    ap.add_argument("--hazards", help="output of scripts/origins_hazards.py; adds war footprints to the origins example")
    ap.add_argument("--wpp", help="RolesMigrationRefugees data/raw/WPP2022_Demographic_Indicators_Medium.csv")
    a = ap.parse_args()
    ex = [food(a.agrichter)] + refugee_flows(a.unhcr, a.population, flows_csv=a.flows_csv, wpp_csv=a.wpp) + refugees(a.unhcr, a.population)[:1]
    if a.hazards:
        hz = json.load(open(a.hazards))["pooled"]
        for e in ex:
            if e["id"] == "refugee_flows_origin":
                S = sum(u[0] for u in e["units"]); V = sum(u[1] for u in e["units"])
                e["events"] += [{"name": k, "size": h["x"] * S, "value": h["y"] * V, "note": "UCDP-GED"} for k, h in hz.items()]
                e["events_label"] = "Regions, groups and war-affected countries (UCDP-GED)"
    OUT.mkdir(parents=True, exist_ok=True)
    for e in ex:
        json.dump(e, open(OUT / f"{e['id']}.json", "w"), separators=(",", ":"))
        print(e["id"], len(e["units"]), "units", len(e["events"]), "events")
    json.dump([{"id": e["id"], "title": e["title"]} for e in ex], open(OUT / "index.json", "w"), indent=1)
