# Lorenz lens

**Known size, unknown location: how much can a disruption cost?**

Try it: **https://mjpuma.github.io/lorenz-lens/**

Take any system made of units that each have a **size** (what a disruption
covers: land, people, substations) and a **value** (what is lost: calories,
refugees hosted, customers). Rank the units by value per unit size.

- The **Lorenz curve** hits the least valuable units first. It is the
  **smallest** possible loss for a disruption that covers a given share of the
  total size.
- The **dual Lorenz curve** hits the most valuable units first. It is the
  **largest** possible loss.
- Every real disruption of that size, wherever it lands, falls in the region
  between them: the **Lorenz lens** (the Lorenz zonoid of Koshevoy & Mosler,
  1996). In shares, its area equals the size-weighted **Gini coefficient**.

So two numbers you often know early, how big an event is and how unequal the
system is, bound the damage before you know where it struck.

## Examples in the app

| Example | Units | Size | Value | Gini |
|---|---|---|---|---|
| Food: world grain harvest (AgRichter) | 0.5° grid cells, binned by yield | harvested area | grain calories | 0.38 |
| Refugee arrivals by host country, 2000–2020 | countries | population | new refugee and asylum arrivals | 0.79 |
| Refugee departures by origin country, 2000–2020 | countries | population | new refugee and asylum departures | 0.88 |
| Refugees hosted today (2025 stock) | countries | population | refugees hosted | 0.80 |

The food example plots 23 historical disruption footprints (production inside
the footprint, not observed loss). The refugee examples plot UNHCR regions and
the EU as real groups. A group's position in the lens runs from 0 (it holds
the least value a group of its size could) to 1 (the most).

You can also upload your own CSV with one row per unit. The file is read in
your browser and never uploaded. An optional event column groups rows into
named events, which are plotted inside the lens.

## What the bounds do and do not say

The bounds allow any combination of units. Real hazards hit neighbouring units
(a drought, a plume, a conflict), so they usually sit well inside the lens.
Knowing the mechanism narrows the range; the lens is the outer limit. In
absolute units the curves are generalized Lorenz curves and the lens area is
the Gini times total size times total value.

## Python

```python
from lorenzlens import gini, bounds, lens_position

size  = [1, 1]      # e.g. km² per unit
value = [1, 9]      # e.g. kcal per unit
gini(size, value)              # 0.4
bounds(size, value, 0.5)       # (0.1, 0.9): least and most share lost
```

```bash
pip install -e ".[test]" && pytest
```

The browser code (`site/lens.js`) implements the same math as
`lorenzlens/__init__.py`.

## Data sources

- **Food:** the AgRichter envelopes (Puma et al., in preparation; code at
  [mjpuma/agrichter](https://github.com/mjpuma/agrichter)), from SPAM 2020 V2r2
  harvested area and production converted to calories.
- **Refugee flows:** UNHCR forcibly displaced flow data (`refugees` R
  package v2025.12.3, table `flows`, as downloaded by RolesMigrationRefugees
  on 14 Nov 2026), new arrivals 2000–2020; population from UN World
  Population Prospects 2022 (medium variant, 2020). Defined as in the
  `unhcr_displacement` dataset of
  [RolesMigrationRefugees](https://github.com/mjpuma/RolesMigrationRefugees):
  refugees + refugee-like + asylum applications + other people in need of
  international protection.
- **Refugee stock:** UNHCR population table (2025): refugees under UNHCR's
  mandate plus other people in need of international protection. Palestine
  refugees under UNRWA's mandate are not included. Population: World Bank, via
  [datasets/population](https://github.com/datasets/population).

Hazard footprints for the origins example: `python scripts/origins_hazards.py <RolesMigrationRefugees dir> site/data/origins_hazards.json`, then pass `--hazards site/data/origins_hazards.json` below. Rebuild the example files with
`python scripts/build_examples.py --agrichter <agrichter.json> --unhcr <refugees/data> --population <population.csv>`.

## References

- Lorenz, M. O. (1905). Methods of measuring the concentration of wealth. *Publications of the American Statistical Association* 9(70), 209–219.
- Gini, C. (1912). *Variabilità e mutabilità*. Bologna.
- Koshevoy, G. & Mosler, K. (1996). The Lorenz zonoid of a multivariate distribution. *Journal of the American Statistical Association* 91, 873–882.

## License

MIT. See [LICENSE](LICENSE).
