# Spatial, environmental and temporal patterns in unverified Bigfoot sighting reports across the contiguous United States, 1970 to 2021

Code, result tables and figures for the paper by Erik Bilicki. The paper tests 3,911
geocoded BFRO reports and 482 NAWAC reports against population, land, forest, terrain,
calendar, moon and weather, and compares them with records of four known mammals.

The study describes the reports. It does not test whether an animal exists.

## What is here

| Folder | Holds |
| --- | --- |
| `paper/` | The main paper and the supplement as PDF |
| `figures/` | Figures 1 to 4, and square versions for social posts |
| `results/` | Every result table as JSON (model output only), and `all_tests_with_correction.csv` |
| `scripts/` | The analysis scripts as they were run |
| `cells/` | The code of each later analysis cell, in the order it ran, with an index |
| `docs/` | A one-page site for GitHub Pages |
| `fetch_data.py` | Downloads every input that needs no account: reports, county table and outlines, map layers, terrain grid, forest estimates, agency records |
| `requirements.txt`, `requirements.lock.txt` | The packages the analysis imports, and the full pinned environment it last ran in |
| `SHA256SUMS` | Checksums of the result tables, figures, PDFs, scripts and cells in this version |
| `DATA.md` | Every source, its license, and how to get it |
| `ANALYSIS_PLAN_post2021.md` | The tests and pass marks fixed in advance for reports dated 2022 and later |

## What is not here, and why

No source data is in this repository.

- **IPUMS NHGIS land cover and census tables** may not be redistributed. Register at
  nhgis.org and download them (see `DATA.md`).
- **iNaturalist records** are licensed CC BY-NC 4.0 and are fetched from GBIF.
- **BFRO and NAWAC reports** belong to those organizations. `fetch_data.py` reads the
  public copies.

## Running it

```
pip install -r requirements.txt
python fetch_data.py data/
```

The scripts are the ones that produced the paper's numbers. They use the file paths of
the machine they ran on (`/home/claude/...`), so each path at the top of a script has to
be pointed at your copy of the data before it will run. They have not yet been rewritten
as a one-command pipeline. `fetch_data.py` runs as is and was tested on December 31, 2026;
the step from its downloads to the tables the scripts read (county covariates, report
features) is in the cells and not yet in a script. Random draws use fixed seeds written in each script.

Most scripts take a cache folder and an output path:

```
python scripts/landcover_model.py <cache folder> results/landcover_model.json
```

## Result tables

Each JSON file has `rows` (one test per row: group, label, value, expected, n, p and a
plain-language note) and `meta` (inputs, and in most files the text of the script that
made it). `all_tests_with_correction.csv` lists the 110 tabled tests with one
Benjamini-Hochberg correction across all of them.

Later checks are in `third_pass_tests` to `seventh_pass_tests`, one file per review round.
Those files hold rows only, and the cell that made each is named in `cells/INDEX.md`.

To check that your copy matches this version: `sha256sum -c SHA256SUMS` (on Windows,
`Get-FileHash` on a file and compare by eye).

## Use of AI

Claude (Anthropic) wrote and ran the analysis code, drafted the text and drew the
figures under the author's direction. A draft was reviewed by six AI reviewer roles run
in Claude and by ChatGPT (OpenAI). The author chose the questions, directed the work and
is responsible for the content.

## Citing

See `CITATION.cff`. Please also cite the data sources listed in `DATA.md`, in particular
IPUMS NHGIS, which asks that publications using its data be reported to it.

## License

Code (`scripts/`, `cells/`, `fetch_data.py`) is released under the MIT License; see `LICENSE`.

The paper, supplement, figures, result tables and site text (`paper/`, `figures/`, `results/`, `docs/`) are released under Creative Commons Attribution 4.0 International (CC BY 4.0); see `LICENSE-CC-BY.md`.

Neither license covers the third-party data this work draws on. Each source keeps its own terms, listed in `DATA.md`.
