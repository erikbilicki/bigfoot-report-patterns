# Analysis plan for reports dated 2022 and later

Frozen on December 31, 2026, before any analysis of these reports. Changes after this date go in the log at the end, with a date and a reason, and the original text stays.

## Why this plan exists

Every test in the paper was chosen while the 1970 to 2021 reports were being explored. The twelve tests in section 3.6 were picked after their results were known. A pattern found that way is a candidate. It becomes a finding only if it shows up again in reports that played no part in choosing the tests. This plan fixes the tests, the data rules and the pass marks before those reports are analyzed.

## What has already been seen

- **Sixty reports** dated after the paper's file ends were compared with the paper's patterns in Supplement S2. They came from a later public copy of the BFRO file. They are excluded from the confirmatory run below.
- **A weekly intake** has collected reports found in news coverage and on the BFRO and NAWAC sites since December 2026. Summaries were written for a dashboard. No test has been run on them.
- Nothing else dated 2022 or later has been looked at.

## Data rules

1. **Source.** One dated snapshot of the BFRO public database, taken on the day of the run, restricted to reports with coordinates and an event date of January 1, 2022 or later.
2. **Exclusions.** The sixty reports of Supplement S2. Reports with no state or no coordinates. Nothing else.
3. **Other sources.** NAWAC reports dated 2022 or later are used only for test 9. Reports found through news coverage come from a different process and are analyzed separately as exploratory.
4. **County data.** The same county table, land cover year (2021) and covariates as the paper.
5. **When to run.** Once, when the snapshot holds at least 400 eligible reports. No interim looks at results. If 400 is not reached by December 31, 2028, run on what exists and report it as underpowered.

## Confirmatory tests

All tests are two-sided. A pattern "repeats" when its estimate has the same direction as in the paper and its q-value is below 0.05 after one Benjamini-Hochberg correction across tests 1 to 9. County models are negative binomial with population, land area, relief, city distance, the six land cover shares and state terms, with errors clustered by state, as in `scripts/landcover_model.py`.

| # | Test | Estimate | Direction in the paper |
|---|---|---|---|
| 1 | Deciduous forest share and county reports | Multiplier per standard deviation | Above 1 |
| 2 | Evergreen forest share and county reports | Multiplier per standard deviation | Above 1 |
| 3 | Woody wetlands share and county reports | Multiplier per standard deviation | Above 1 |
| 4 | Open water share and county reports | Multiplier per standard deviation | Above 1 |
| 5 | Population and county reports | Multiplier per standard deviation | Above 1 |
| 6 | Reports against random same-state points, miles to a major road | Odds per standard deviation, as in `scripts/habitat_tests.py` | Below 1 |
| 7 | Day of week, exact-dated reports | Chi-square against an even week; Saturday share reported | Saturday above 14.3% |
| 8 | Month, exact-dated reports | Chi-square against month length; October share reported | October above 8.5% |
| 9 | BFRO and NAWAC county counts in Texas, Oklahoma, Arkansas and Louisiana, shared reports removed | Rank correlation | Above 0 |

## Reported without a pass mark

These were null or unclear in the paper. They are run once and reported with intervals, and no claim is made either way.

- Summer minus winter position within states, in miles north, with a bootstrap interval.
- Moon phase across eight phases, and the full-moon share.
- Share of reports in December to February.
- The comparison with black bear records on the same counties, with observer effort that excludes bear records, reported as the ratio of multipliers with a state bootstrap interval.

## Not rerun, and why

- **Drift within states over decades** and **persistence of map squares across decades** need a long time span. A few years of reports cannot test them.
- **State report rate against black bear numbers** depends on a 2006 state table. It will be rerun only if a newer state table is found, and that would be exploratory.

## What will be reported

Every test above, whether or not it repeats, in one table with the estimate, interval, p and q. The run's code, the snapshot date and the count of eligible reports. Any departure from this plan, stated before the results.

## Change log

- 2026-12-31: Plan written and committed.
