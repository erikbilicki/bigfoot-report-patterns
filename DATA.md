# Data sources

None of these files is included. The table says where each comes from and what its
terms are, as understood in December 2026. Check each source's own terms before reuse.

| Source | Used for | How to get it | Terms |
| --- | --- | --- | --- |
| BFRO geocoded reports (Timothy Renner's file, TidyTuesday copy of 2022-09-13) | Main dataset, 4,045 located reports | `fetch_data.py` | Reports belong to BFRO; see bfro.net |
| NAWAC report list | Second collection, 510 cases | `fetch_data.py` saves the public page at reports.woodape.org/data | Belongs to NAWAC; read, do not republish |
| US county table (github.com/datasets/us-counties) | Population, land and water area | `fetch_data.py` | See the repository |
| IPUMS NHGIS: county land cover summaries of the National Land Cover Database; county time series tables AV0, D15, AR9 | Land cover model; census factors | Register at nhgis.org, accept the terms, download | Cite IPUMS NHGIS. No redistribution |
| USDA Forest Service FIA county estimates (map service at apps.fs.usda.gov) | Forest share in the first county model | Query the map service, layers 0 to 4 | US government work |
| USDA Economic Research Service county education file (2025) | Supplement S3 | Download from ers.usda.gov | US government work |
| Natural Earth 1:10m roads, rivers, lakes, populated places; 1:50m states | Distances; Figure 1 | naturalearthdata.com or github.com/nvkelso/natural-earth-vector | Public domain |
| ETOPO 20 arc-minute grid as shipped with Basemap (`doc/examples/etopo20*.gz`) | Elevation and relief | github.com/matplotlib/basemap | See Basemap |
| State table of Foxon (2024) | Bear tests | `fetch_data.py` | See the repository's license |
| County boundaries from us-atlas (TopoJSON) | Placing reports in counties | github.com/topojson/us-atlas | See the repository |
| iNaturalist Research-grade Observations through GBIF, https://doi.org/10.15468/ab3s5x | Known-animal comparison and observer effort | The cells that call api.gbif.org, listed in `cells/INDEX.md` | CC BY-NC 4.0, attribution required |
| Missouri Department of Conservation, Confirmed Mountain Lion Sightings map service, https://gisblue.mdc.mo.gov/arcgis/rest/services/Terrestrial/MO_Mountain_Lion_Sightings/MapServer | Agency comparison (section 4.11) | Query layer 0 of the service for all records | Public agency records; not copied here, fetch from the source |
| North Carolina Wildlife Resources Commission, Coastal and Mountain Bear Harvest 1996-2025 tables, https://www.ncwildlife.gov/media/5270/download and https://www.ncwildlife.gov/media/5271/download | Agency comparison (section 4.11) | Download the two PDF tables and read the county rows | Public agency records; not copied here, fetch from the source |
| A later public copy of the BFRO file (github.com/soderquista/bigfoot-sightings) | Supplement S2 | See the repository | See the repository |
| BFRO report pages (bfro.net/GDB/show_report.asp?id=N) | Event date and filing date of each report (version 0.9) | `scripts/filing_dates.py`, one request per second | Reports belong to BFRO; pages are read, not stored here |
| USGS Annual NLCD Collection 1, 2021 land cover, https://doi.org/10.5066/P94UXNTS | County forest edge (version 0.9) | `fetch_data.py` | US government work, no restrictions |
| USGS Gap Analysis Project, American black bear range map, https://doi.org/10.5066/F7QV3KNF | County bear range (version 0.9) | `fetch_data.py` | CC0 |

GBIF asks that data use be cited. The citation GBIF returned for this dataset was:
iNaturalist contributors, iNaturalist (2026). iNaturalist Research-grade Observations.
iNaturalist.org. Occurrence dataset https://doi.org/10.15468/ab3s5x accessed via GBIF.org
on 2026-12-31.
