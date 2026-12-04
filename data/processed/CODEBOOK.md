# Codebook

Every variable in `data/processed/`, its source, its units and its coverage.
Written December 4, 2026.

Units matter here and are easy to get wrong. **All Census dollar amounts are in
thousands of dollars**, as the API serves them. `debt_outstanding = 23297534`
means $23.3 billion, not $23.3 million. Nothing in this repository rescales
them, so anything built on top must handle the thousands.

---

## `analysis_panel.csv` / `.parquet`

550 rows, 46 columns. One row per state-year. The merge of the three panels
below. Built by `src/01_clean/build_analysis_panel.py`.

**Read `in_analysis_window` before using this file.** 500 of the 550 rows are
flagged true. The other 50 are 2022-2024 state-years, retained but not
comparable (see the definition break below).

| column | meaning |
|---|---|
| `in_analysis_window` | True where the outcome variable and polarization are both present AND the Census debt definition is the pre-2022 one. 500 rows, 50 states, 2012-2021, balanced. |
| `fips_fis` | Artifact of the merge: the FIPS code carried in from the fiscal panel. Identical to `fips`. Kept so the join is auditable, not meant for use. |

All other columns come from the source panels and are documented below.

---

## `state_fiscal_panel.csv` / `.parquet`

650 rows, 33 columns. One row per state-year, 2012-2024, 50 states, balanced.
Built by `src/01_clean/build_fiscal_panel.py` from raw API responses in
`data/raw/census_statefin/`.

**Source.** US Census Bureau, Annual Survey of State Government Finances, via
`https://api.census.gov/data/timeseries/govsstatefin`. `GOVTYPE=002`, state
government only. Requires a free API key; the endpoint returns a "Missing Key"
page without one.

**Not a sample.** State government finance figures are a complete census of all
50 states and carry no sampling error. The local government figures in the
companion survey are a sample and do. Nothing here uses the local figures.

**Aggregate construction.** Each aggregate is the sum of the Census item codes
listed for it in the "State" sheet of
`data/raw/census_govfin/Finance_Aggregate_Lines_2021.xlsx`, which is the Census
Bureau's own mapping. The build script reads that file rather than hardcoding
the code lists, so a Census revision shows up as a changed input rather than as
a silent disagreement between the code and the documentation.

### The outcome variable

| column | meaning |
|---|---|
| `effective_interest_rate` | `interest_general_debt / debt_outstanding`. Mean 0.0378, sd 0.0098 in the analysis window. |

**This is a weak outcome variable and the weakness governs everything.** It is
the average rate a state pays across its *entire stock* of outstanding debt, not
the yield on a new issue. Debt issued fifteen years ago still sets most of the
numerator. A change in what a state pays to borrow today moves this number
slowly and by a small fraction of its true size. Any coefficient estimated on it
is attenuated toward zero by a large and unknown factor, and is **not comparable
in magnitude** to the basis-point estimates in the literature, which come from
new-issue or secondary-market yields.

No Treasury benchmark is subtracted, deliberately. Differencing an average
coupon set over two decades against today's Treasury yield produces a series
driven by the interest rate cycle rather than by credit risk. Year fixed effects
are the right way to absorb the national rate environment.

### The 2022 definition break

| column | meaning |
|---|---|
| `definition_era` | `2012-2021_incl_44T` or `2022-2024_excl_44T`. |
| `crosses_2022_break` | True for year >= 2022. |
| `debt_outstanding_excl_private` | `49U + 64V` only. Available in all years. |

Census **retired item codes 44T, 24T and 34T** after the 2021 survey. 44T was
"long-term debt outstanding, non-guaranteed, public debt for private purpose,"
and it was a median 32.6% of total debt outstanding in 2021. It is not folded
into 49U: Illinois 49U goes from $39.9bn to $41.8bn across the boundary, a
normal year's growth, while 44T's $24.8bn simply stops being published. Verified
three ways: the 2022 technical documentation lists only 29U, 39U, 49U, 64V and
I89 for debt; `22statetypepu.txt` has zero rows for 44T; and the API returns it
for no state after 2021.

The median effective interest rate looks continuous across the break (3.66% in
2021, 3.30% in 2022), which invites the conclusion that the ratio is safe even
though its parts are not. **It is not.** State by state the 2021 to 2022 changes
are inconsistent: Idaho's debt falls 72.9% while its interest falls only 38.0%,
Missouri loses 63% of debt and 70% of interest, and Wyoming's both rise despite
90% of its 2021 debt sitting in 44T. The correlation between a state's 44T share
and its change in interest paid is only -0.28. The apparent continuity is an
artifact of taking a median over 50 states that moved in different directions.

Consequence: Idaho 2024 shows an effective interest rate of 23.7%, which is not
real. It is flagged in the validation report and **not dropped**, because
dropping observations is a modeling decision for the author.

### Levels

All in thousands of dollars. Item codes read from the Census State sheet.

| column | Census aggregate |
|---|---|
| `revenue_total` | Revenue |
| `revenue_general` | General revenue |
| `revenue_intergov` | Intergovernmental revenue |
| `taxes_total` | Taxes |
| `expenditure_total` | Expenditure |
| `interest_general_debt` | Interest on general debt (item code I89 alone) |
| `debt_outstanding` | Debt outstanding (44T + 49U + 64V) |
| `debt_outstanding_lt` | Long-term debt outstanding (44T + 49U) |
| `debt_outstanding_st` | Short-term debt outstanding (64V) |
| `debt_issued_lt` | Long-term debt issued (24T + 29U) |
| `debt_retired_lt` | Long-term debt retired (34T + 39U) |
| `cash_and_securities` | Cash and security holdings |

`debt_outstanding`, `debt_outstanding_lt`, `debt_issued_lt`, `debt_retired_lt`
and `interest_general_debt` are all affected by the 2022 break. Their **levels
are not comparable across it.**

### Ratios and diagnostics

| column | meaning |
|---|---|
| `debt_per_revenue` | `debt_outstanding / revenue_general` |
| `interest_per_revenue` | `interest_general_debt / revenue_general` |
| `<name>__ncodes` | How many item codes were actually found when summing that aggregate. A missing code is treated as zero, because Census omits a code when a state reports nothing for it. This column exists so that assumption stays visible rather than buried. Watch it across the 2022 boundary. |

### External validation

Checked against `21statetypepu.txt`, the state-by-level-of-estimate file shipped
inside the 2021 Individual Unit File zip. That file comes from a different
Census pipeline than the API, so disagreement means one of the two is wrong,
which internal consistency could never reveal.

8,928 state/item-code cells compared for 2021. 79.0% match exactly. The
disagreement is **not** spread evenly:

- Every debt-stock code matches 100%: 44T, 49U, 64V, 24T, 29U, 34T, 39U.
- `I89`, interest on general debt, matches in 45 of 50 states. New Mexico
  differs by 20% ($522m vs $435m), Maine by 1.3%, New Jersey by 0.005%.
- Disagreement concentrates in expenditure codes (E prefix, 31% match),
  insurance trust (Z, 31%) and X codes (46%). **This project uses none of them.**
- Tax codes (T) and numeric debt codes match 100%.

So the outcome variable's denominator is confirmed by two independent Census
pipelines, and its numerator is confirmed for 45 of 50 states in the one year
that could be checked. The five exceptions are an open item.

---

## `polarization_state_year.csv` / `.parquet`

1,387 rows, 12 columns. One row per state-year, 1993-2022. Built in Stage 0.

**Source.** Shor-McCarty aggregate state legislator ideology data, January 2025
vintage, Harvard Dataverse doi:10.7910/DVN/T53FFK.

| column | meaning |
|---|---|
| `st`, `state_name`, `fips`, `icpsr` | State identifiers |
| `year` | Calendar year |
| `polarization` | Distance between Democratic and Republican party medians, averaged over available chambers. The measure used by Li, Tang and Cloyd (2024). Mean 1.676, sd 0.487 in the analysis window. |
| `distance_all_pairs` | Mean absolute distance across all legislator pairs, regardless of party. Carried as a party-free robustness check. Mean 0.926, sd 0.305. |
| `n_chambers` | Chambers with a defined value that year, 1 or 2. State-year values are the mean of available chambers. |
| `is_unicameral` | Nebraska. Its legislature is officially nonpartisan and party labels in the source are informal. Consider dropping it from the main specification. |
| `house_control`, `senate_control` | Majority party, D or R, inferred by matching the majority median to the party medians. Zero unmatched cases. |
| `divided_legislature` | True where the two chambers have different majority parties. |

**Coverage warning.** 1993 has 21 of 99 chamber-years, 1994 has 22, 1995 has 38.
The usable panel starts in **1996**. Hawaii's Senate in 2017-2018 had zero
Republicans, so polarization is undefined and left as NaN, explicitly not zero.

**`divided_legislature` is the only divided-government measure that covers the
analysis window.** See the governor panel below for why.

---

## `polarization_chamber_year.csv` / `.parquet`

2,730 rows, 26 columns. One row per chamber-year. The source-level panel that
`polarization_state_year` aggregates. 2,730 is the exact count stated
independently in the Shor-McCarty codebook, which is how the reshape was
confirmed correct rather than merely self-consistent. Carries standard errors
(`dem_se`, `rep_se`, `chamber_median_se`) that the state-year collapse discards.

---

## `governor_party.csv` / `.parquet`

1,350 rows, 8 columns. 1996-2022 grid, 1,095 state-years coded.

**PARTIAL AND NOT USABLE FOR THE CURRENT ANALYSIS WINDOW.**

| column | meaning |
|---|---|
| `gov_party` | D, R or I. NaN where unresolved. |
| `governor`, `party` | Name and raw party string from the source |
| `term_start`, `term_end` | Parsed from the source's `time_in_office` field |

**Sources.** Primary for 1996-2011: Correlates of State Policy v2.2,
`govparty_a`, decoded as 1 = Democrat, 0 = Republican and verified against eight
governor-years of public record before use. Validation: "United States Governors
1775-2020," Harvard Dataverse doi:10.7910/DVN/RYY3OW.

**Why it is not usable.** The Dataverse source claims coverage to 2020 but was
not maintained past the mid-2010s. Jay Inslee (Washington, 2013) and Gretchen
Whitmer (Michigan, 2019) have zero rows. State-year coverage falls from 50
states in 2009 to 44 in 2015, 35 in 2016 and 1 in 2020. Within the Census
fiscal window of 2012-2024 only 295 of 550 state-years are coded, and the
missing ones are not missing at random: they are the states whose governors took
office most recently. Correlates, the better source, stops at 2011, which is one
year before the fiscal panel begins. **The two do not overlap.**

**Validation result.** On the 1996-2011 overlap, 773 of 780 state-years agree
(99.1%). All seven disagreements are transition years, and they reflect a
convention difference rather than an error in either source: Correlates codes
the January 1 incumbent, this panel codes the governor whose term begins that
year. The difference bites hardest in Alaska, Hawaii and Kentucky, which
inaugurate in December, so an incoming governor holds almost none of the
calendar year. The seven cases are listed in
`reports/tables/stage0b_governor_validation.txt`.

New Jersey 2002 is left unresolved entirely: four governors held the office that
year (DiFrancesco, Bennett, Codey, McGreevey) and no single-governor rule
resolves it. It is NaN, not guessed.

---

## Raw data

`data/raw/` is gitignored. Everything in it is public and re-downloadable by
running the scripts in `src/00_download/`. SHA256 checksums for every file are
in `data/raw/census_statefin/MANIFEST.json` and `data/raw/MANIFEST.json`.

Published papers are **not** stored in this repository, in raw or any other
form, for copyright reasons. `LITERATURE.md` cites them by DOI.
