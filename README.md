# California Cellulosic Ethanol: Feedstock Mapping and Facility Siting

Data and code behind *Cellulosic Ethanol Infrastructure in California: Comprehensive Business Analysis* (Trevor McKibben, December 2026).

**Interactive map:** https://YOUR-GITHUB-USERNAME.github.io/YOUR-REPO-NAME/

The study asks three questions:

1. What is a gallon of cellulosic ethanol worth under California's Low Carbon Fuel Standard (LCFS), and for how long? (Study 1, LCFS calculator)
2. Is there enough farm and forest waste in California to make it, and where is it? (Study 2, feedstock mapping)
3. Where should plants go to keep feedstock hauls short and stay close to E85 drivers? (Study 2, p-median siting)

This repository holds the data and code for **Study 2**. Study 1's method, inputs and results are summarized below; its calculator is not part of this repository.

---

## Key results

| Finding | Value |
|---|---|
| Waste feedstock, as modeled | 4,439,502 dry tons a year (78% forest residue, 22% crop residue) |
| Waste feedstock, if forest acreage is corrected (see [Data audit](#data-audit)) | about 1.82 million dry tons a year |
| Ethanol at 79 gal per dry ton (Humbird et al., 2011) | 144 to 351 million gallons a year, about 10 to 25% of California's 2021 ethanol use |
| Plants at NREL's design scale (61 million gal/yr) | about 2.4 to 5.8 |
| Most robust sites | Shasta (picked in every run) and Sacramento |

### Plant sites: capacitated p-median (headline result)

Seven plants, weights 0.7 (feedstock haul) / 0.3 (E85 distance), each plant capped at 2,000 dry tons a day (700,000 a year at 350 operating days).

| # | Site | Supply, BDT/yr (per day) | Counties | E85 stations | Avg haul, km |
|---|---|---|---|---|---|
| 1 | Butte | 681,853 (1,948) | 6 | 8 | 72.6 |
| 2 | Kern | 617,648 (1,764) | 7 | 53 | 87.3 |
| 3 | Lake | 649,834 (1,856) | 6 | 6 | 55.2 |
| 4 | Merced | 734,870 (2,099) | 10 | 56 | 89.7 |
| 5 | Orange | 281,447 (804) | 6 | 440 | 139.5 |
| 6 | Sacramento | 745,536 (2,130) | 17 | 91 | 78.0 |
| 7 | Shasta | 728,311 (2,080) | 6 | 5 | 94.0 |
| | **Network** | **4,439,499** | **58** | **659** | **83.6** |

Ton-weighted mean haul: **83.6 km**. Mean distance from an E85 station to its plant: **71.5 km**.

**About the supply figures.** The model lets a county split its supply between plants, and five counties are split (Fresno, Humboldt, Napa, Nevada, Tuolumne). The table assigns each county wholly to the plant that gets the largest share of it. That is why Merced, Sacramento and Shasta show slightly more than the 700,000-ton cap. The tonnage actually sent to each plant in the model is in the `model_flow_BDT_yr` column of `data/processed/plant_locations_p7.csv`, and none of it exceeds the cap.

### All model runs

| Model | p | Weights | Sites | Avg haul, km | Avg E85, km | Objective |
|---|---|---|---|---|---|---|
| Uncapacitated | 5 | 0.7 / 0.3 | Colusa, Kings, Orange, San Joaquin, Shasta | 94.6 | 72.9 | 88.06 |
| Uncapacitated | 6 | 0.7 / 0.3 | Colusa, Fresno, Los Angeles, San Diego, San Joaquin, Shasta | 87.7 | 64.8 | 80.82 |
| Uncapacitated | 7 | 0.7 / 0.3 | Colusa, Fresno, Los Angeles, San Diego, San Joaquin, San Luis Obispo, Shasta | 80.0 | 63.3 | 75.00 |
| Uncapacitated | 7 | 0.5 / 0.5 | Alameda, Fresno, Los Angeles, Orange, San Diego, Shasta, Sutter | 91.3 | 50.2 | 70.78 |
| Uncapacitated | 7 | 0.9 / 0.1 | Amador, Colusa, Kern, Lassen, Merced, Orange, Shasta | 77.9 | 76.2 | 77.75 |
| **Capacitated** | **7** | **0.7 / 0.3** | **Butte, Kern, Lake, Merced, Orange, Sacramento, Shasta** | **83.6** | **71.5** | **80.51** |

Without a size cap, Colusa (1.22 million BDT/yr) and Shasta (1.16 million) would each draw far more than one NREL-scale plant uses (2,205 dry tons a day, about 770,000 a year), so the capacitated run is used for the business case.

### Study 1: LCFS credit value (summary)

Credits per gallon = (CARB benchmark − fuel CI) × 81.51 MJ/gal × 10⁻⁶, where one credit is one metric ton of CO₂e (CARB, 2025a, §§ 95484, 95486.1).

| 2026, at $75 per credit | Corn ethanol | Cellulosic (corn fiber) |
|---|---|---|
| Carbon intensity, g CO₂e/MJ | 70.19 | 30.98 |
| Credit value per gallon | $0.03 | $0.27 (about 9×) |
| Last year earning credits | 2029 (deficits from 2030) | 2038 (deficits from 2039) |

The 2026 benchmark is 75.16 g CO₂e/MJ, falling to 9.91 by 2045. CI values are 2019 pathway averages (Rosenfeld et al., 2020). Residue-based ethanol has no certified average yet, so CIs of 10, 20 and 30 were tested as scenarios.

---

## Methods

### Feedstock (dry tons a year by county)

- **Forest residue.** CAL FIRE FRAP vegetation (fveg22) clipped to High and Very High Fire Hazard Severity Zones, minus PAD-US GAP Status 1 and 2 protected lands. Yield: 0.50 BDT/acre/yr for conifer, 0.30 for hardwood, 0.125 for shrub (2.5 BDT/acre per treatment on a 20-year rotation).
- **Crop residue.** USDA NASS Cropland Data Layer 2025 (30 m), acres by crop and county × collectible dry tons per acre. Rice straw counts 0.90 BDT/acre (about 1.8 grown, half collected) and corn stover 1.40. The total sums 16 crop classes; see `ag_residue_by_county.csv` and the data audit.
- **County total** = crop residue + forest residue.

### Siting model

- **Supply points and candidate sites:** the 58 county centroids, weighted by dry tons.
- **Demand points:** 659 E85 stations from the DOE Alternative Fuels Data Center (September 2026), equal weight.
- **Distances:** straight-line, in km, in California Albers (EPSG:3310).
- **Objective:** minimize 0.7 × (ton-weighted mean haul) + 0.3 × (mean station-to-plant distance).
- **Constraints:** exactly p plants open; every county's supply and every station assigned to an open plant. The capacitated run adds a 700,000 BDT/yr cap per plant.
- **Solver:** PuLP with HiGHS (falls back to CBC if HiGHS is not installed).

---

## Data audit

An October 2026 audit of the feedstock table found three open issues. They are why supply is reported as a range.

| Issue | Effect | Fix |
|---|---|---|
| 0 acres of winter wheat but 267,000 acres of soybeans, which California barely grows | Crop tonnage likely assigned to the wrong crop | Check CDL class codes (soybeans = 5, winter wheat = 24) and remap |
| Crop total sums 16 crops, not the 3 documented; alfalfa and hay add about 80,000 tons | Crop waste may be overstated by up to about 80,000 tons | Document the 16-crop list, or drop alfalfa and hay |
| 13.1 million forest and shrub acres in the table vs. about 3.2 million documented | Forest tonnage may be about 4× too high (total 4.44M → about 1.82M tons) | Confirm the acreage filter, then rerun the siting model |

The forest yield factors match their documented dry-ton values, and the crop factors look conservative.

---

## Limitations

- Distances are straight lines; real truck routes are longer.
- County centroids are not building sites. Zoning, water, air districts and Williamson Act land are not modeled.
- Every E85 station counts the same, whatever its sales.
- Supply is treated as constant through the year. Rice straw is harvested once a year, so a real plant needs storage.
- There is no cost or cash-flow model yet, and residue CIs are scenarios, not certified values.

---

## Repository contents

```
index.html                                   Interactive Leaflet map (GitHub Pages entry point)
notebooks/
  facility_siting_pmedian.py                 Runs every p-median model and writes all outputs below
data/processed/
  master_feedstock_by_county.csv             County dry tons per year (total_BDT_yr): model input
  ag_residue_by_county.csv                   Crop residue by crop and county
  frap_by_county.csv                         FRAP vegetation acres by county (before filters)
  feedstock_fhsz_by_county.csv               Forest and shrub acres inside High/Very High fire zones
  feedstock_final_by_county.csv              Forest and shrub acres after removing protected lands
  ca_counties.gpkg                           58 counties (Census TIGER), EPSG:3310
  ca_e85_stations.gpkg                       659 E85 stations (DOE AFDC), EPSG:3310
  plant_locations_p7.csv                     Capacitated p = 7 sites (headline result)
  county_plant_assignment.csv                County → plant, capacitated p = 7
  plant_locations_p7_uncapacitated.csv       Uncapacitated p = 7 sites
  county_plant_assignment_uncapacitated.csv  County → plant, uncapacitated p = 7
outputs/reports/
  pmedian_scenario_summary.csv               All six model runs
outputs/maps/
  facility_siting_p7.png                     Capacitated p = 7 sites and catchments
  facility_siting_p7_uncapacitated.png       Uncapacitated p = 7 sites and catchments
  facility_siting_comparison.png             Both side by side
  feedstock_by_county.png                    Dry tons per year by county
  master_feedstock_by_county.png             Combined feedstock map
  defensible_feedstock_by_county.png         Forest feedstock in fire-risk zones
  feedstock_composition_with_pies.png        Forest vs. crop share by county
  ca_e85_stations_baseline.png               E85 stations
```

The raw GIS layers (several GB) are not included. They are all public; see [Data sources](#data-sources).

## Reproduce the siting results

Requires Python 3.10+.

```bash
pip install -r requirements.txt
python notebooks/facility_siting_pmedian.py
```

The script reads `data/processed/`, rewrites the plant tables, scenario summary and siting maps, and takes about a minute with HiGHS.

## Publish the map with GitHub Pages

In the repository, go to **Settings → Pages**, set the source to the `main` branch and the root folder, then replace the map link at the top of this README with the address GitHub shows.

---

## Data sources

| Layer | Source | Used for |
|---|---|---|
| Crop acres by type | USDA NASS Cropland Data Layer 2025 | Crop residue |
| Forest and shrub cover | CAL FIRE FRAP vegetation (fveg22_1) | Forest residue |
| Fire hazard zones | CAL FIRE Fire Hazard Severity Zones, SRA | Limits forest residue to fire-risk areas |
| Protected lands | USGS PAD-US 4.1, GAP Status 1 and 2 | Removed from supply |
| E85 stations | U.S. DOE Alternative Fuels Data Center (Sep 16, 2026) | Fuel demand |
| County boundaries | U.S. Census TIGER/Line (cb_2022_us_county_500k) | Supply points and candidate sites |

## References

- California Air Resources Board. (2025a). *Low Carbon Fuel Standard regulation* (Cal. Code Regs. tit. 17, §§ 95480–95503).
- California Energy Commission. (2023). *Petroleum watch*.
- Gardner, Howitt & Goodman (1990). Rice straw yield reference used in the data audit; full citation in the deck.
- Humbird, D., Davis, R., Tao, L., Kinchin, C., Hsu, D., Aden, A., Schoen, P., Lukas, J., Olthof, B., Worley, M., Sexton, D., & Dudgeon, D. (2011). *Process design and economics for biochemical conversion of lignocellulosic biomass to ethanol* (NREL/TP-5100-47764). National Renewable Energy Laboratory.
- Rosenfeld et al. (2020). U.S. Department of Agriculture analysis of California LCFS ethanol pathways (2019 data); full citation in the deck.

## Tools

Python (geopandas, pandas, numpy, scipy, matplotlib, PuLP, HiGHS), ArcGIS Pro 3.7, Leaflet.js with Esri basemap tiles.

## Author

Trevor McKibben, Cal Poly San Luis Obispo | thmckibben@gmail.com

© 2026 Trevor McKibben. All rights reserved. No part of this repository may be reproduced or distributed without the author's written permission. Generative AI tools helped collect data, write the p-median model code and build the data visualizations. The ideas, arguments, research and conclusions are the author's.
