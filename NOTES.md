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
