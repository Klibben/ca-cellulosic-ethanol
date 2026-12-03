# California Cellulosic Ethanol - Feedstock Mapping and Facility Siting

Interactive map: https://yourusername.github.io/ca-cellulosic-ethanol/

## Overview
4.44 million BDT/year of defensible cellulosic feedstock mapped across California
in fire-hazard zones, excluding PAD-US protected areas. P-median ILP used to site
7 optimal regional ethanol plants minimizing feedstock haul and E85 demand distance.

## Results - 7 Optimal Plant Sites
1. Colusa        - 1,224,614 BDT/yr (3,499 BDT/day) - 13 counties
2. Shasta        - 1,161,517 BDT/yr (3,319 BDT/day) - 9 counties
3. San Joaquin   -   620,780 BDT/yr (1,774 BDT/day) - 17 counties
4. Fresno        -   571,328 BDT/yr (1,632 BDT/day) - 8 counties
5. San Luis Obispo-  347,092 BDT/yr   (992 BDT/day) - 3 counties
6. Los Angeles   -   320,255 BDT/yr   (915 BDT/day) - 5 counties
7. San Diego     -   193,916 BDT/yr   (554 BDT/day) - 3 counties

Mean feedstock haul: 80.0 km | Mean E85 distance: 63.3 km

## Methods
Forestry: CAL FIRE FRAP fveg22 x FHSZ High+Very High, minus PAD-US GAP 1&2
Ag: USDA CDL 2025 30m raster, rice/corn/wheat at 50% collection efficiency
Siting: P-median ILP (PuLP/HiGHS), a=0.7 feedstock haul + b=0.3 E85 distance

## Data Sources
USDA CDL 2025 | CAL FIRE FRAP fveg22 | CAL FIRE FHSZ SRA
PAD-US 4.1 (USGS) | DOE AFDC E85 Stations | Census TIGER Counties

## Tools
Python: geopandas, rasterio, pandas, numpy, matplotlib, pulp, scipy
GIS: ArcGIS Pro 3.7.0 | Optimization: PuLP + HiGHS | Map: Leaflet.js + Esri

## Author
Trevor McKibben | thmckibben@gmail.com