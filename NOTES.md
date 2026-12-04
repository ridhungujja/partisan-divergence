# Decisions log

Every non-obvious choice, and why. Append, do not rewrite. If a number looks wrong
later, this file is how you find out whether it was a bug or a decision.

---

## Stage 0: polarization panel (built)

**Run it:**

```
./.venv/bin/python -I src/00_download/download_sources.py
./.venv/bin/python -I src/01_clean/build_polarization_panel.py
./.venv/bin/python -I src/04_figures/fig_polarization_trends.py
```

**Outputs:** `data/processed/polarization_chamber_year.{parquet,csv}` (2,730 rows),
`data/processed/polarization_state_year.{parquet,csv}` (1,387 rows),
`reports/tables/stage0_validation.txt`, `reports/figures/stage0_polarization_trends.png`.

### D0.1 Data vintage: January 2025 update, not May 2018

ROADMAP.md originally cited `doi:10.7910/DVN/6QWX7Q` (May 2018). The current release is
**`doi:10.7910/DVN/T53FFK`, January 2025, covering 1993-2022**. Using it instead.
Roadmap corrected.

Consequence worth carrying forward: **the polarization panel ends in 2022.** MSRB bond
data starts around 2005, so the usable overlap for the bond work is roughly 2005-2022,
about 18 years. Any later bond years will have no polarization measure.

### D0.2 Polarization measure: `*_diffs` (distance between party medians)

The codebook calls this "our preferred measure of polarization," and it is the same
definition Li et al. (2024) use, which keeps us comparable to the published benchmark
we are trying to hit.

Also carried through, unused for now: `*_distance`, the average distance between any two
members. It is **party-free**, so it does not mechanically depend on party labels. Good
robustness check later, and the only measure that is meaningful for Nebraska.

### D0.3 Panel starts in 1996, not 1993

Coverage of the 99 possible chamber-years per year:

| year | chamber-years measured |
|---|---|
| 1993 | 21 |
| 1994 | 22 |
| 1995 | 38 |
| 1996 | 90 |
| 1997 onward | 96-99 |

1993-1995 is too thin to use. The source is honest about this ("ragged availability of
state legislative roll call data"). The cleaned files **keep** those years so nothing is
silently destroyed; the figure and any analysis should filter to `year >= 1996`.

### D0.4 Nebraska: unicameral, and its parties are informal

Nebraska's legislature is one chamber whose members are called Senators, and
Shor-McCarty codes it in the **senate** columns. All 30 Nebraska "house" rows are empty.

Handled by relabelling `chamber = 'unicameral'` and setting `is_unicameral = True`.
An analysis that requires both chambers will drop Nebraska; that is correct, not a bug.

Second issue: the Nebraska legislature is **officially nonpartisan**. The codebook
credits Seth Masket with supplying *informal* partisan affiliations. So Nebraska's
polarization number is not the same object as every other state's. Flagged in the data
as `party_affiliation_informal = True`. **Consider dropping Nebraska from the main
specification and reporting it separately.** Note that Nebraska shows the second largest
increase in polarization in the sample (+1.41), which makes this more than cosmetic.

### D0.5 Hawaii Senate 2017-2018: polarization is undefined, left missing

These two chamber-years have a Democratic median but **no Republican median**, because
the Hawaii Senate had zero Republican members after the 2016 election. The distance
between party medians does not exist when one party has no members.

Left as missing. **Do not fill with zero.** Zero would read as "perfectly unpolarized,"
which is the opposite of what a one-party chamber means. These are the only two such
rows in the panel.

### D0.6 Majority party inferred, not supplied

The source gives party medians and a majority-party median, but never names which party
held the chamber. Since `*_majority` is by construction identical to either `*_dem` or
`*_rep`, matching them recovers control exactly.

Validated: **0 unmatched and 0 ambiguous** across all 2,730 chamber-years, and it
reproduces known history (Texas House flipping R in 2003, Virginia flipping D in 2020,
Wisconsin flipping R in 2011, California's brief Republican Assembly in 1995-1996).
Result: 1,460 R chamber-years, 1,268 D, 2 undefined (the Hawaii rows above).

### D0.7 Governor party is NOT in the panel, so neither is divided government

This is a gap, not an oversight. `divided_government` needs the governor's party, and
every free machine-readable source checked stops at 2011:

- Correlates of State Policy v2.2: `govparty_a/b/c` and even `govname1` end at 2011,
  although the file itself runs to 2019
- Klarner, State Partisan Balance Data (Harvard Dataverse): 1937-2011

What **is** complete for 1993-2022 is `divided_legislature` (house control differs from
senate control), derived in D0.6. 207 of 1,341 state-years, 15.4%.

Candidates for closing the gap, in rough order of effort:
1. MIT Election Data and Science Lab gubernatorial returns, carry the winner's party
   forward between elections. Misses mid-term successions where the party changes.
2. NCSL annual State Partisan Composition tables (HTML, per year).
3. Hand-code it. About 350 gubernatorial terms over 1993-2022. Tedious but auditable,
   and it is the kind of thing worth doing once properly.

**Until this is closed, the `polarization x divided_government` interaction in
ROADMAP Stage 3 cannot be estimated.**

### D0.8 State-year collapse is the mean of available chambers

Where only one chamber is measured, the state-year value is that chamber. `n_chambers`
records which case each row is, so this can be revisited. Chamber-level analysis should
prefer `polarization_chamber_year`, which is the primary artifact.

### D0.9 Raw data is immutable and hashed

`src/00_download/download_sources.py` writes `data/raw/MANIFEST.json` with a SHA256 for
every file. Raw files are never edited. `data/` is gitignored; re-download instead of
committing.

### D0.10 IPPSR serves an incomplete certificate chain

`ippsr.msu.edu` sends only its leaf certificate and omits the Sectigo intermediate.
`curl` on macOS hides this by fetching the missing certificate itself; Python's OpenSSL
does not, so a plain `urlopen` fails with `CERTIFICATE_VERIFY_FAILED` even though the
certificate is perfectly valid.

Fixed by fetching the intermediate named in the leaf's Authority Information Access
extension and appending it to the certifi bundle. **Verification stays fully on.** If
this breaks later, Sectigo rotated the intermediate; the script's comment has the
one-line openssl command to get the new URL.

### D0.11 Checkpoint results

External validation, deliberately not internal consistency:

- **2,730 chamber-year observations, which exactly matches the count stated in the
  codebook.** Independent confirmation that the reshape and the drops are right.
- California is the most polarized lower chamber (mean 2.77 of 49 states with a lower
  chamber); Rhode Island the least (0.28). Matches priors.
- Six known chamber flips reproduce exactly.
- No negative polarization, and no chamber-year where the Democratic median sits to the
  right of the Republican median.

### D0.12 Substantive findings from Stage 0

- National median polarization rose from **1.21 in 1996 to 1.82 in 2022, up 50%**.
- **47 of 50 states** are more polarized in 2020-2022 than in 1996-1998. The three
  exceptions are Hawaii (-0.16), Michigan (-0.15) and Connecticut (flat).
- Largest increases: Colorado (+1.54), Nebraska (+1.41, but see D0.4), Arizona (+1.19).
- Wisconsin 1.67 to 2.05 (+0.38), Illinois 1.13 to 1.36 (+0.22). Wisconsin is well above
  the national median throughout; Illinois sits below it.

Worth noting for the bond work: Illinois, the state with the most notorious budget
collapse in the sample, is **less** polarized than the median state by this measure.
Polarization and gridlock are not the same thing, which is exactly why the
`divided_government` interaction in D0.7 matters.

---

# Night of December 4, 2026: research and collection

Scope was changed partway through by the user: background research and data
collection, no analysis. No model was fitted. Decisions below follow the same
numbering habit as Stage 0.

## Stage 0b, governor party

**D0b.1 Correlates is primary, Dataverse is validation, not the reverse.**
I started with "United States Governors 1775-2020" (doi:10.7910/DVN/RYY3OW)
as the primary source and was wrong to. The file claims coverage to 2020 but
was not maintained past the mid-2010s: Jay Inslee (WA, 2013) and Gretchen
Whitmer (MI, 2019) have zero rows, and state-year coverage falls from 50 states
in 2009 to 44 in 2015, 35 in 2016 and 1 in 2020. Correlates of State Policy
`govparty_a` is complete through 2011 and is now primary for 1996-2011.

**D0b.2 `govparty_a` is decoded, not assumed.** It is not a 1/2/3 party code.
Observed values are {0.0, 0.5, 0.538, 1.0}: 1 = Democrat, 0 = Republican,
fractional for independents and mid-year splits. My first attempt assumed
{1,2,3} from the documentation habit of similar files and the script correctly
refused to validate rather than build on a guessed mapping. The decoding is now
asserted against eight governor-years of public record in `decode_check()` and
the script exits if any disagree.

**D0b.3 Transition years follow the incoming governor, and the two sources
disagree about this.** 773 of 780 overlapping state-years agree (99.1%). All
seven disagreements are transition years. Correlates codes the January 1
incumbent; this panel codes the governor whose term begins that year. The
difference bites in Alaska, Hawaii and Kentucky, which inaugurate in December,
so an incoming governor holds almost none of the calendar year. Neither
convention is wrong. A convention has to be picked and stated.

**D0b.4 New Jersey 2002 is left NaN.** Four governors held the office
(DiFrancesco, Bennett, Codey, McGreevey). No single-governor rule resolves it.

**D0b.5 The panel does not overlap the fiscal window at all.** Usable governor
data ends 2011, fiscal data starts 2012. `divided_government` is unbuildable.
`divided_legislature` from the Shor-McCarty chamber inference covers 1993-2022
and is the substitute. This closes D0.7 with a negative answer rather than a fix.

## Stage 1, state fiscal panel

**D1.1 Census API, not the bulk summary tables.** `timeseries/govsstatefin`
serves 2012-2024 with one schema, 13 requests total. The bulk tables cover
1992-2024 but change format repeatedly (per-state CSVs in the 1990s, .xls then
.xlsx summary tables split across 1a/1b files later). The API was chosen for
tonight because a consistent schema cannot silently mis-read a column.
Consequence: the panel starts in 2012. Extending it back is the top remaining
data task, see CONCERNS.md item 6.

**D1.2 Aggregate definitions are read from the Census file, not hardcoded.**
`Finance_Aggregate_Lines_2021.xlsx`, sheet "State", is the Bureau's own mapping
from aggregate lines to item codes. The build script reads it, so a Census
revision appears as a changed input rather than as a silent disagreement
between the code and the documentation. The script exits if a named aggregate
does not match exactly one row.

**D1.3 `GOVTYPE=002`, state government only.** State figures are a complete
census of all 50 states with no sampling error. The companion local government
figures are a sample. Nothing here uses the local figures. This matches the
unit of the polarization measure, which is the state legislature.

**D1.4 The outcome variable is `I89 / (44T+49U+64V)` and it is weak.** Average
interest rate on the entire outstanding debt stock, not a new-issue yield. Debt
issued fifteen years ago sets most of the numerator. Attenuation toward zero is
large and unknown, and estimates on it are NOT comparable in magnitude to the
published basis-point literature. Stated in the abstract, not a footnote.

**D1.5 No Treasury benchmark is subtracted.** Differencing an average coupon set
over two decades against today's Treasury yield produces a series driven by the
interest rate cycle rather than credit risk. Year fixed effects absorb the
national rate environment instead. This also makes the FRED API key unnecessary.

**D1.6 Census retired item codes 44T, 24T, 34T after 2021.** 44T was a median
32.6% of total debt outstanding and is NOT folded into 49U (Illinois 49U goes
39.9bn to 41.8bn, a normal year, while 44T's 24.8bn vanishes). Verified three
ways: 2022 technical documentation, `22statetypepu.txt` having zero 44T rows,
and the API returning it for no state after 2021.

The median effective rate looks continuous across the break (3.66% to 3.30%)
and that is a trap. State by state the changes are inconsistent: Idaho debt
-72.9% against interest -38.0%, Missouri -63% against -70%, Wyoming both
positive despite 90% of its 2021 debt being 44T. Correlation between 44T share
and interest change is only -0.28. The continuity is an artifact of a median
over 50 states moving in different directions. Regimes are labelled in
`definition_era` and are NOT spliced.

**D1.7 Idaho 2024 is flagged, not dropped.** Its effective rate reads 23.7%,
a consequence of D1.6. Dropping observations is a modeling decision for the
author, so the script reports it and leaves it in.

**D1.8 Missing item codes are summed as zero, with the count carried.** Census
omits a code when a state reports nothing for it. Every aggregate therefore
carries a `<name>__ncodes` column recording how many codes were actually found,
so the assumption stays visible instead of buried. This is also what made D1.6
findable.

**D1.9 External validation found a real split.** API against
`21statetypepu.txt`, a different Census pipeline, 8,928 cells for 2021: 79.0%
exact. Not evenly spread. Every debt-stock code matches 100%, so the outcome
denominator is independently confirmed. `I89` matches 45 of 50 states; New
Mexico differs by 20%, Maine 1.3%, New Jersey 0.005%. Disagreement concentrates
in expenditure (31% match), insurance trust (31%) and X codes (46%), none of
which this project uses. The 2021 directory contains `21slsstab1 Revised.xlsx`,
so the two sources may straddle a revision.

## Stage 2, merge

**D2.1 The usable window is 500 state-years: 50 states, 2012-2021, balanced.**
Flagged as `in_analysis_window`. The 50 rows from 2022-2024 are retained and
labelled, not deleted.

**D2.2 Within-state variance is the finding that matters.** Over 2012-2021,
only **7.0%** of the variance in `polarization` is within-state. The comparable
figure for `effective_interest_rate` is 27.4%.
A two-way fixed-effects design uses only that. Ten years is not long enough for
a slow-moving structural variable to move, so the design is badly underpowered
before anything is estimated. This is the main argument for extending the panel
backward first, and it is why the analysis plan leads with the minimum
detectable effect rather than with a specification.

## Corrections to earlier work in this repository

**C1. The 7.81 bp benchmark was unsourced and has been removed.** README.md and
ROADMAP.md stated that Li, Tang & Cloyd (2024) found 7.81 bp per standard
deviation, and used it as a pipeline validation target in five places. The
provenance could not be established from any source openable tonight. Removed
from both files, with a correction note added to README.md. A search result
reports 14.7 bp from a 2018 working paper version, also unverified, so no
substitute number was inserted. A wrong validation target is worse than none:
it would confirm a broken pipeline or reject a correct one.

**C2. Dagostino & Nakhmurina is published, not a working paper.** *Journal of
Accounting Research* 64(4):1733-1770 (2026), DOI 10.1111/1475-679x.70041.
Earlier SSRN version 10.2139/ssrn.4480061.

**C3. The core hypothesis is already published.** Li, Tang & Cloyd (2024),
*Global Finance Journal* 63:101039, verified via Crossref, covers state
legislative polarization and state bond yields including the GO-versus-revenue
mechanism test. The project is a replication plus extension, and what the
extension is has not been decided. See LITERATURE.md and CONCERNS.md item 3.
