# Replication

Everything reported in this repository can be checked two ways: without
downloading anything, or by re-running the pipeline from the raw sources.

## Verify without downloading anything

Every derived output is committed. The raw data is not, because it is 142 MB of
public, freely re-downloadable files. So after cloning:

```bash
cat reports/tables/stage0_validation.txt           # polarization panel checks
cat reports/tables/stage0b_governor_validation.txt # governor panel, 99.1% agreement
cat reports/tables/stage1_fiscal_validation.txt    # Census checks, the 2022 break
cat reports/tables/stage2_merge_report.txt         # merge ladder, within-variance
```

The panels themselves are committed as CSV:

```bash
head -3 data/processed/analysis_panel.csv
```

Read [data/processed/CODEBOOK.md](data/processed/CODEBOOK.md) before using any
of it. Two things bite immediately: **all Census dollar amounts are in thousands
of dollars**, and **only rows with `in_analysis_window == True` use a consistent
Census debt definition** (500 of 550).

## Re-run from the raw sources

### Requirements

```bash
python3 -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
```

A free Census API key is required. The endpoint returns a "Missing Key" HTML
page without one, not an error.

```bash
cp .env.example .env
# then put your key in .env as CENSUS_API_KEY=...
# get one at https://api.census.gov/data/key_signup.html
```

`FRED_API_KEY` is in the template but **nothing uses it**. It is there because
an earlier plan subtracted a Treasury benchmark from the outcome variable; that
approach was dropped (see NOTES.md D1.5). Leave it blank.

### Run order

Each script writes to disk, so the pipeline rebuilds with no manual steps.

| # | script | reads | writes |
|---|---|---|---|
| 1 | `src/00_download/download_sources.py` | Harvard Dataverse, IPPSR | `data/raw/shor_mccarty/`, `data/raw/correlates_state_policy/` |
| 2 | `src/00_download/download_census_statefin.py` | Census API | `data/raw/census_statefin/statefin_<year>.json` + `MANIFEST.json` |
| 3 | `src/01_clean/build_polarization_panel.py` | Shor-McCarty `.tab` | `data/processed/polarization_{chamber,state}_year.*` |
| 4 | `src/01_clean/build_governor_panel.py` | Correlates + Dataverse governors | `data/processed/governor_party.*` |
| 5 | `src/01_clean/build_fiscal_panel.py` | raw Census JSON + aggregate-lines xlsx | `data/processed/state_fiscal_panel.*` |
| 6 | `src/01_clean/build_analysis_panel.py` | the three panels above | `data/processed/analysis_panel.*` |
| 7 | `src/04_figures/fig_polarization_trends.py` | polarization panel | `reports/figures/*.{png,pdf}` |

```bash
.venv/bin/python src/00_download/download_census_statefin.py
.venv/bin/python src/01_clean/build_governor_panel.py
.venv/bin/python src/01_clean/build_fiscal_panel.py
.venv/bin/python src/01_clean/build_analysis_panel.py
```

Step 2 is cached: it skips any year already on disk, so re-running costs no
API calls.

### Two manual reference files

`build_fiscal_panel.py` needs two files that ship inside the Census 2021
Individual Unit File zip rather than coming from the API:

```
data/raw/census_govfin/Finance_Aggregate_Lines_2021.xlsx   item code -> aggregate mapping
data/raw/census_govfin/21statetypepu.txt                   independent 2021 totals, for validation
```

Get them with:

```bash
curl -L -o /tmp/census2021.zip "https://www2.census.gov/programs-surveys/gov-finances/tables/2021/2021_Individual_Unit_File.zip" && unzip -o -j /tmp/census2021.zip "Finance_Aggregate_Lines_2021.xlsx" "21statetypepu.txt" -d data/raw/census_govfin/
```

Note that **`curl` must follow redirects** (`-L`) for `www2.census.gov`, and
that **HEAD requests are unreliable** against that host: it returns non-200 for
`curl -I` on files that `GET` serves fine. That cost time to find; a ranged
`GET` is the reliable way to probe for a file's existence.

### Use git as the comparison tool

After re-running, `git status` should report **no modified files** under
`data/processed/`. The pipeline is deterministic and was verified
byte-identical across two consecutive full runs. Any change to a committed CSV
means something genuinely diverged and should be investigated rather than
committed.

The validation reports under `reports/tables/` contain no timestamps, so they
too should be unchanged.

## What is deliberately not here

- **Raw data.** 142 MB, public, re-downloadable. `data/raw/` and
  `data/interim/` are gitignored.
- **Parquet copies.** The CSVs are committed; the parquet files are gitignored
  because they duplicate them in a binary form that churns in git.
- **Published papers.** Not stored in any form, for copyright reasons.
  [LITERATURE.md](LITERATURE.md) cites them by DOI.
- **Any analysis.** No model is fitted anywhere in this repository. See
  [ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) and [CONCERNS.md](CONCERNS.md).
