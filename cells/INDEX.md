# Cells as run

Code of each analysis cell, in the order it ran, without its output. Paths are the ones on the machine that ran them.

| File | What it did | Status |
| --- | --- | --- |
| 001.py | Look at the published bear, population and forest table and our BFRO file | succeeded |
| 002.py | Fit the bear, population and forest baseline by state and score each state against it | succeeded |
| 003.py | Check Maine, then write the baseline table as a JSON file that carries its own code | succeeded |
| 004.py | Explore space-time clustering settings on the BFRO reports | succeeded |
| 005.py | Run the space-time cluster analysis with permutation tests and write the cluster table | succeeded |
| 006.py | Rerun clusters with a local burst test and non-chaining hotspots; check Minnesota | succeeded |
| 007.py | Count BFRO reports inside Census tribal area boundaries and write the tribal lands table | succeeded |
| 008.py | First look at moon phase, weekday and date heaping in the BFRO file | succeeded |
| 009.py | Calendar, moon and weather tests on the BFRO file, written to a table that carries its code | succeeded |
| 010.py | Rerun the weather comparison using only reports that have a precipitation reading, with an era check | succeeded |
| 011.py | Check each NAWAC row's coordinates against its named county, repair or fall back to the county centre, and write the NAWAC table | succeeded |
| 012.py | Add a firearm deer season test for Michigan, Wisconsin, Ohio and Minnesota to the calendar table | succeeded |
| 013.py | Test long-term drift, seasonal movement by region, place persistence, and BFRO–NAWAC agreement | succeeded |
| 014.py | Write the movement, persistence and cross-source tests as a table for the dashboard | succeeded |
| 015.py | Use proper county names in the shared-county rows and rewrite the table | succeeded |
| 016.py | Compare report locations with random same-state points on elevation, relief, and distance to water, roads and cities | succeeded |
| 017.py | Rerun with the clear-sighting subset included | succeeded |
| 018.py | Give every habitat row a unique id | succeeded |
| 019.py | Fit a county model of report counts on population, area, water, terrain and distance to cities, then check what survives | succeeded |
| 020.py | List the counties furthest above expectation even though none clears the false-discovery bar | succeeded |
| 021.py | Read forest page 1 and count which states have data and which are blank | succeeded |
| 022.py | Read forest page 2, join both pages, and report coverage by state | succeeded |
| 023.py | Add forest share to the county model for the counties that have it and see what changes | succeeded |
| 024.py | Read the 2017 forest page, fill the blank counties, and rerun the county model with forest | succeeded |
| 025.py | Read the 2018 forest page and see which blank counties it fills | succeeded |
| 026.py | Read the 2016 forest page and see which blank counties it fills | succeeded |
| 027.py | Read the 2015 forest page and see which blank counties it fills | succeeded |
| 028.py | Read 2018 page 2 and see which blank counties it fills | succeeded |
| 029.py | Read 2016 page 2 and see which blank counties it fills | succeeded |
| 030.py | Read 2015 page 2, merge all five years of forest data, and rerun the county model | succeeded |
| 031.py | Test whether report locations sit closer to rivers or to lakes than random same-state points | succeeded |
| 032.py | Look at the saved county table, NAWAC rows and the bear table before running the follow-up tests | succeeded |
| 033.py | Test whether BFRO and NAWAC agree across different eras, and whether state report rates follow black bear density | succeeded |
| 034.py | Unpack the NHGIS county land cover file into scratch space and look at it beside the county table | succeeded |
| 035.py | Fit the county report model with wetlands, open water and forest type from the land cover file | succeeded |
| 036.py | Compute and print the numbers the three paper figures will show | succeeded |
| 037.py | Draw the three paper figures: state map, land cover effects, agreement across eras | succeeded |
| 038.py | Redraw the state map with Maine's label moved off the state | succeeded |
| 039.py | Redraw the three figures in a cleaner style, with paper and LinkedIn versions of each | succeeded |
| 040.py | Fix three label placements and redraw all six figures | succeeded |
| 041.py | Build the top-25 county table and an inventory of every test with a correction across all of them | succeeded |
| 042.py | Print the full test inventory as a compact table for the paper's appendix | succeeded |
| 043.py | Preview: do reports the paper never used follow its strongest patterns? | succeeded |
| 044.py | Rank Minnesota counties by the land cover pattern that goes with reports, for the search guide | succeeded |
| 045.py | Count every case on the NAWAC public list and compare with the copy the paper used | succeeded |
| 046.py | List the year, state and county of the 41 NAWAC cases missing from the paper's copy | succeeded |
| 047.py | Look at the education file's layout and the saved land cover model script | succeeded |
| 048.py | Read the saved county placement code and the NAWAC handling in earlier scripts | succeeded |
| 049.py | Check the stored NAWAC table's fields and how each script takes its paths | failed |
| 050.py | Show how each script loads NAWAC rows and where it writes results | succeeded |
| 051.py | Rebuild the NAWAC table from the full public list and compare it with the repaired copy | succeeded |
| 052.py | Write the full NAWAC table and rerun every script that uses NAWAC reports | succeeded |
| 053.py | List every result that changed after the NAWAC rerun | succeeded |
| 054.py | Test education, rural status and population change against county report counts; refresh the all-tests correction | succeeded |
| 055.py | Redo the correction across all tests with the rerun NAWAC results | failed |
| 056.py | Redo the correction across all tests with the rerun NAWAC results | succeeded |
| 057.py | Find the figure helper cell in the notebook record and the figure data files | succeeded |
| 058.py | Redraw the land cover and era figures with the rerun NAWAC values | succeeded |
| 059.py | Test median age, rural share and census population by decade against county report counts | succeeded |
| 060.py | Check the columns available for the three review tests | succeeded |
| 061.py | Run the three review tests: equal-sample era agreement, duplicate incidents, and 2001 land cover | succeeded |
| 062.py | Repeat the equal-sample era test with duplicate incidents removed, and count duplicates by era | succeeded |
| 063.py | Rerun NAWAC land cover, water and location tests without duplicate reports, and trace three mismatched numbers | failed |
| 064.py | Rebuild the duplicate list, rerun NAWAC land cover, water and location tests without duplicates, and trace three mismatched numbers | succeeded |
| 065.py | List scripts and data available for the second-pass analyses | succeeded |
| 066.py | Inspect BFRO columns and the persistence and agreement code to reuse | succeeded |
| 067.py | Read the bear test, exact-date logic and current test list | succeeded |
| 068.py | List test names and the persistence and exact-date code | succeeded |
| 069.py | Second-pass tests: class split, spatial check, episodes, filing proxy, null intervals, Foxon model, primary tests | succeeded |
| 070.py | Show saved review test rows and the figure helper names | succeeded |
| 071.py | Weekday by class, primary-test correction, save second-pass results, redraw Figure 3 and its social version | succeeded |
| 072.py | Fix legend overlap in the social version of the agreement figure | succeeded |
| 073.py | Software versions, missing forest counties by state, exact values for rounding fixes | succeeded |
| 074.py | Find how counties high in both collections were chosen, and list dedup files | succeeded |
| 075.py | Read the county model script's inputs and residual definition | succeeded |
| 076.py | Rerun the county model with shared reports removed and list counties high in both collections | succeeded |
| 077.py | Run the patched county model on the list without shared reports | succeeded |
| 078.py | Build a rows table of the second-pass tests for the dashboard | succeeded |
| 079.py | Probe the GBIF occurrence service for bear, cougar and county-level counts | succeeded |
| 080.py | Download black bear and cougar records, county names and county observation totals from GBIF | cancelled |
| 081.py | Run black bear and cougar records through the Bigfoot tests, and add observer effort to the Bigfoot model | failed |
| 082.py | Download dated black bear records year by year and run the calendar and seasonal tests | succeeded |
| 083.py | Add two widespread mammals (coyote, white-tailed deer) as range comparisons and save the county results | succeeded |
| 084.py | Rerun the known-animal county models and save all known-animal results as one table | succeeded |
| 085.py | Draw Figure 4: land cover multipliers for Bigfoot reports and four known mammals | succeeded |
| 086.py | Fix the legend overlap and data credit on the social version of the known-animal figure | succeeded |
| 087.py | Read the layer description and all records of Missouri confirmed mountain lion sightings | succeeded |
| 088.py | Download the North Carolina bear harvest tables and check that their text can be read | succeeded |
| 089.py | Compare Missouri confirmed mountain lions and North Carolina bear harvest with Bigfoot reports by county | failed |
| 090.py | Parse the North Carolina bear harvest tables and finish the county comparison | succeeded |
| 091.py | Find the harvest table rows the parser missed | succeeded |
| 092.py | Check the parsed North Carolina harvest against the agency yearly totals and find the Piedmont share | succeeded |
| 093.py | List saved inputs and earlier result rows needed for the review reruns | failed |
| 094.py | Rerun the known-animal comparisons with observer effort and state-clustered errors | succeeded |
| 095.py | Agency intervals and winter share; stopped at the forest model | failed |
| 096.py | Refit the section 4.1 forest model with clustered errors (stopped at a row-count check) | failed |
| 097.py | Refit the section 4.1 forest model with state-clustered errors, correct the twelve primary tests again and save third_pass_tests | succeeded |
| 098.py | Redraw Figures 2 and 4 with state-clustered intervals and the same-county, effort-adjusted models | succeeded |
| 099.py | Fix the legend overlap and data credit on the social version of the known-animal figure | succeeded |
| 100.py | Remove the stray "no effect" label from the social version of the known-animal figure | succeeded |
| 101.py | Rerun the known-animal comparison with effort that excludes the modeled species, a state bootstrap for the differences, and a 2010-on check; saves fourth_pass_tests | succeeded |
| 102.py | Redraw Figure 4 with observer effort that excludes each animal's own records | succeeded |
| 103.py | Version 0.5 quick checks: agreement without empty counties, forest effect in percent terms, preview report years | failed |
| 104.py | Check NAWAC table columns and duplicate id format | succeeded |
| 105.py | Version 0.5 quick checks: agreement without empty counties, forest effect in percent terms, preview report years | succeeded |
| 106.py | Forest effect with a curve: multipliers between 25, 50 and 75 percent forest, clustered by state | succeeded |
| 107.py | Redraw Figure 3 with agreement among counties that have a report in either collection | succeeded |
| 108.py | Fix the legend overlap in the social version of Figure 3 | succeeded |
| 109.py | Look at the inputs for the seven checks: columns, time-of-day text, persistence code | succeeded |
| 110.py | Checks 1, 4, 5, 6, 7: Class A vs B roads, persistence grids, night moon test, county shrinkage, report text types | succeeded |
| 111.py | Checks 2 and 3: spatial filtering of the county land cover model, and out-of-sample prediction by region and by era | succeeded |
| 112.py | Full spatial model: negative binomial county model with an intrinsic CAR neighbor effect, fitted by MCMC | cancelled |
| 113.py | Compositional land cover model, wider duplicate candidates between the two databases, and package versions | succeeded |
| 114.py | Agreement between the two databases after adding the duplicates found by the wider search and manual review | succeeded |
| 115.py | Full spatial model, second run: intrinsic CAR neighbor effect by MCMC with step diagnostics | succeeded |
| 116.py | Spatial model, main priors: scaled intrinsic CAR, zero sum within each state, 4 chains of 2,000 draws after 2,000 warm-up | cancelled |
| 117.py | Spatial model, tighter priors (coefficients Normal(0,1), neighbor scale HalfNormal(0.5)): prior sensitivity run, 4 chains of 1,000 draws | cancelled |
| 118.py | Read BFRO's public report pages for the filing date ("Submitted by ... on ...") and time-of-day field | succeeded |
| 119.py | Version 0.9 checks, part 1: forest inventory audit, forest by population interaction, state spread test, | succeeded |
| 120.py | Version 0.9 checks, part 2: left-out forest counties against satellite cover, agreement between the two collections | failed |
| 121.py | Version 0.9 checks, part 2: left-out forest counties against satellite cover, agreement between the two collections | failed |
| 122.py | Version 0.9 checks, part 2 continued (the first lines ran in the cell before): forest model with the zero-forest counties restored, | succeeded |
| 123.py | USGS GAP black bear known range (2001 conditions): share of each county's area inside the range; and a first look at the land cover raster | failed |
| 124.py | USGS GAP black bear known range (2001 conditions): share of each county's area inside the range; and a first look at the land cover raster | succeeded |
| 125.py | Forest edge by county from the 2021 land cover raster (30 m): script .cache/forest_edge.py, kept with the archive as scripts/forest_edge.py | succeeded |
| 126.py | Forest edge and black bear range as county predictors of BFRO reports (land cover county model, state terms, errors clustered by state) | failed |
| 127.py | Forest edge and black bear range as county predictors of BFRO reports: script .cache/edge_bear_models.py (kept with the archive as scripts/edge_bear_models.py) | succeeded |
| 128.py | Trial run on the pages read so far (script .cache/filing_dates.py); the full run follows when every page is in | succeeded |
| 129.py | Figure 3 redrawn for version 0.9: third row is now the full duplicate review (117 shared reports), intervals for the triangles from one-degree blocks | succeeded |
| 130.py | Sample table: how many BFRO reports each analysis uses, and why | succeeded |
| 131.py | Figure 3, social-media version only: same values as the paper figure drawn for version 0.9, with the plot area raised so the legend clears the axis label | succeeded |
| 132.py | Spatial model, main priors, second design: scaled intrinsic CAR with an exact zero mean within each state, 4 chains run one at a time (1,000 warm-up + 1,000 draws each) | succeeded |
| 133.py | Spatial model, tighter priors (coefficients Normal(0,1), neighbor scale HalfNormal(0.5)): prior sensitivity run of the second design | cancelled |
| 134.py | Retry the 48 BFRO pages whose connection was reset (one request per second, two tries each), then run the date analysis on every page read | succeeded |
| 135.py | Map of the county neighbor effect from the spatial model (main priors, exact zero mean within each state), and what it goes with | succeeded |
