# Lorenz lens

**Known size, unknown location: how much can a disruption cost?**

Try it: **https://mjpuma.github.io/lorenz-lens/**

Take any system made of units that each have a **size** (what a disruption
covers: land, people, substations) and a **value** (what is lost: calories,
income, customers). Rank the units by value per unit size.

- The **Lorenz curve** hits the least valuable units first. It is the
  **smallest** possible loss for a disruption that covers a given share of the
  total size.
- The **dual Lorenz curve** hits the most valuable units first. It is the
  **largest** possible loss.
- Every real disruption of that size, wherever it lands, falls in the region
  between them: the **Lorenz lens** (the Lorenz zonoid of Koshevoy & Mosler,
  1996). In shares, its area equals the size-weighted **Gini coefficient**.

The same bounds work when nothing is disrupted. In the income example, any group
of countries with a given share of the world's people has at least the income of
the poorest such group and at most that of the richest.

So two numbers you often know early, how big an event is and how unequal the
system is, bound the damage before you know where it struck.

## AgRichter: a magnitude with bounds

An earthquake's magnitude does not say how much damage to expect. An
[AgRichter](https://github.com/mjpuma/AgRichterScale) magnitude comes with
bounds: the least and the most food at risk, wherever the disruption hits. At
magnitude 6 (1 million km²), that is 2% to 32% of the world's grain calories.

## Examples in the app

| Example | Units | Size | Value | Gini | A number to check |
|---|---|---|---|---|---|
| Food: world grain harvest (AgRichter) | 0.5° grid cells, binned by yield | harvested area | grain calories | 0.38 | a shock to 10% of grain land holds 1.5% to 25% of calories |
| Economics: income across countries (2021) | countries | population | GDP at PPP (Penn World Table 11.0) | 0.47 (World Bank ICP: 0.458) | the poorer countries, home to half the world's people, produce 18% of GDP |
| Simple example: ten fields | ten 1-ha fields, yields 2, 2, 3, 3, 4, 4, 5, 6, 8, 13 t | area | harvest | 0.32 | hail on 3 fields destroys 7 t (14%) to 27 t (54%) |

The food example plots 23 historical disruption footprints (the calories grown
inside each footprint, not observed loss). The income example plots the United
States, China, India, the EU and Sub-Saharan Africa. A point's position in the
lens runs from 0 (on the Lorenz curve) to 1 (on the dual curve).

You can also upload your own CSV with one row per unit. The file is read in
your browser and never uploaded. An optional group column adds rows up
into named groups (past events, regions), which are plotted inside the lens.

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
- **Income:** Penn World Table 11.0 (Feenstra, Inklaar & Timmer 2015),
  real GDP per person at PPP (`rgdpe`) and population, 2021, 185 countries,
  via [datasets/gdp-per-capita-long-run](https://github.com/datasets/gdp-per-capita-long-run);
  regions from [datasets/country-codes](https://github.com/datasets/country-codes).
  This is between-country inequality weighted by population (Milanovic's
  "concept 2"). Check: the World Bank's ICP 2021 gives an intercountry Gini of
  0.458 for 2021; ours is 0.469.

Rebuild the example files with
`python scripts/build_examples.py --agrichter <agrichter.json> --pwt <pwt-gdp-per-capita.csv> --countries <country-codes.csv>`.

## References

- Lorenz, M. O. (1905). Methods of measuring the concentration of wealth. *Publications of the American Statistical Association* 9(70), 209–219.
- Gini, C. (1912). *Variabilità e mutabilità*. Bologna.
- Koshevoy, G. & Mosler, K. (1996). The Lorenz zonoid of a multivariate distribution. *Journal of the American Statistical Association* 91, 873–882.

## License

MIT. See [LICENSE](LICENSE).
