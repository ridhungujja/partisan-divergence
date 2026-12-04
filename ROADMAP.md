# Roadmap


> **Progress note, December 4 2026.** Stage 0 done. Stage 0b (governor party)
> attempted and closed with a negative result: no source covers 2012-2021, so
> `divided_government` is unbuildable and the Stage 3 interaction stays blocked.
> Stage 1 done but only for 2012-2024, via the Census API rather than the crude
> proxy originally sketched here. Stage 2 onward NOT started: no model has been
> fitted. See CONCERNS.md, LITERATURE.md and ANALYSIS_PLAN.md, which supersede
> parts of this file. In particular the literature check found the core
> hypothesis already published, so the framing here is out of date.

Read [README.md](README.md) first for what the project is and why.

**Honest scale:** Stages 0 through 2 are a few focused weekends. The full thing through
Stage 6 is a semester. The pasted plan that started this (Nelson-Siegel-Svensson curve
fitting, Callaway-Sant'Anna, Bartik instruments, Oster bounds) describes roughly a
first-year PhD paper. Everything in it is real and some of it lands in Stage 5, but
building in that order would mean three weeks of yield-curve interpolation before you
have ever looked at a regression.

So the order here is **working end to end, then good.** At every stage the repo runs
start to finish and produces a number. Each stage replaces one weak piece.

---

## Day 1: send one email

The bond data is the bottleneck for this entire project, and it has lead time measured
in weeks. Start it before you write any code.

The main academic source for US municipal bond transactions is **MSRB trade data via
WRDS** (Wharton Research Data Services). MSRB provides it to academic researchers at no
cost, coverage starts around 2005. At UW-Madison, WRDS runs through the Wisconsin School
of Business, registration needs a wisc.edu address, and accounts take roughly 48 hours
once approved. The catch: registration is aimed at **faculty and graduate students**, and
undergraduate access generally goes through a faculty member requesting it.

**Action:** ask a faculty sponsor (an advisor, or a Wisconsin School of Business faculty
member) whether they have WRDS access or can sponsor an account, mentioning MSRB
municipal trade data specifically. Also ask the Business Library which
WRDS libraries UW actually subscribes to, since the subscription is per-library and not
every school buys every dataset.

Two things to verify when access lands, because the public pages disagree:

- whether the WRDS copy is **still updated** or frozen (one library guide says it stops
  at 2005, others describe 2005-onward coverage; those cannot both be right)
- whether it carries a **primary market flag** (list offering price / takedown). MSRB
  data is secondary market trades. New-issue offering spreads, which is what most of
  this literature actually uses, are identified by those flags or come from a separate
  new-issue database entirely.

Do not block on the answer. Stages 0 and 1 need none of it.

---

## Stage 0: the polarization panel  [DONE]

Built and validated. See [NOTES.md](NOTES.md) section D0 for every decision made,
and `reports/tables/stage0_validation.txt` for the checkpoint output.

**Goal:** a clean state-year table of how polarized each legislature was. No bonds yet.

This half of the data is free, well documented, and used in published work, so it is the
right place to learn the workflow.

| Variable | Source | Notes |
|---|---|---|
| Legislator ideology scores | Shor-McCarty, Harvard Dataverse, DOI `10.7910/DVN/T53FFK` (Jan 2025, **1993-2022**) | roll-call based, made comparable across states using candidate surveys. Use the *aggregate* file. |
| County presidential returns | MIT Election Data and Science Lab, Harvard Dataverse | 2000 onward, county level |
| Chamber party control | **derived** from the aggregate file itself, see NOTES D0.6 | complete 1993-2022, no extra source needed |
| Governor party | **unresolved**, see NOTES D0.7 | every free source checked stops at 2011 |

**Build:**

1. Pull the Shor-McCarty **aggregate** file (not the individual-legislator one) to start.
2. Construct polarization as the **ideological distance between the median Democrat and
   the median Republican** in each chamber, each session. This is the Li et al.
   definition, so matching it keeps you comparable to the published benchmark.
3. Decide and write down how you handle: Nebraska (nonpartisan unicameral), chambers
   versus a state-level average, and sessions that do not line up with calendar years.
   These are small choices that change results, which is exactly why they go in a
   decisions log rather than in your head.
4. `divided_government` = legislature and governor not controlled by the same party.

**Deliverable:** `reports/figures/stage0_polarization_trends.png`. Panel A is the
state trend lines with Wisconsin and Illinois highlighted; Panel B compares the late
1990s to the early 2020s.

**Checkpoint result:** passed. California is rank 1 of 49, Rhode Island last. The row
count also landed on exactly 2,730, the figure the codebook states independently, and
six known chamber flips reproduce. See `reports/tables/stage0_validation.txt`.

**Carry forward into Stage 3:** polarization ends in **2022**, so the bond overlap is
about 2005-2022; the `divided_government` interaction is **blocked** until the governor
party gap in NOTES D0.7 is closed.

---

## Stage 1: a full pipeline with a deliberately crude dependent variable

**Goal:** every piece connected, a regression that runs, a coefficient on the screen.
The number will not be trustworthy. That is fine and expected.

Real bond data may be weeks away. So build a **placeholder dependent variable from free
Census data**:

```
implied_interest_cost = interest paid on general debt / total debt outstanding
```

Both come from the Census **Annual Survey of State and Local Government Finances**,
which is also where your fiscal controls live (debt-to-revenue, total expenditure).

Why this is weak, stated plainly so it does not get forgotten:

- it is the average rate on the **whole existing stock** of debt, mostly issued years
  ago, not the price of new borrowing today
- it moves slowly, which mutes exactly the year-to-year variation you care about
- it cannot distinguish GO from revenue debt, so Stage 4 is impossible with it

Why build it anyway: it is free, it is a genuine panel, and it forces you to write every
piece of plumbing (download, clean, FIPS codes, merge, panel balance, fixed effects,
clustered standard errors, regression table) while the stakes are low.

**Census API warning:** the endpoint is in transition. Public Sector Statistics is
moving to survey-specific APIs and the old `GOVSTIMESERIES` endpoint is being retired,
so check current docs rather than copying an old example. An API key is required.
The variable name for interest on general debt is not obvious from the API listing and
needs confirming against the survey technical documentation.

**First regression:**

```
interest_cost(s,t) ~ polarization(s,t) + fiscal controls + state FE + year FE
```

clustered by state.

**Deliverable:** one regression table, three columns (no controls, controls, controls
plus fixed effects), and a paragraph in `NOTES.md` on what the coefficient would mean if
you believed it, and the three reasons you do not.

---

## Stage 2: real bond data

Swap the dependent variable. The architecture does not change, which is the payoff for
building Stage 1 the way you did.

**If WRDS came through:**

- pull MSRB trades, restrict to the primary market window or the offering-price flag
- compute spread over the maturity-matched Treasury. **Start with linear interpolation
  between the two nearest Treasury tenors from FRED.** This is what
  Nelson-Siegel-Svensson is for, and NSS is better, but interpolation gets you a working
  spread in an afternoon and the difference will not change your sign. Upgrade in Stage 5
  and show that nothing moved.
- keep the bond characteristics you need as controls: maturity, issue size, coupon,
  callability, tax status, GO versus revenue, rating

**If WRDS did not come through**, there is still a real project:

- **EMMA** (emma.msrb.org) is free and public, with trade and disclosure data per bond.
  No bulk download, so hand-build a stratified sample of 200 to 400 bonds. Small, but a
  hand-checked sample of 300 beats a scraped sample of 50,000 you cannot vouch for, and
  it is enough to detect a 20 bp effect if one is there.
- **Bloomberg** is in the Business Library on three machines, on-campus only. Good for
  spot-checking yields, impractical for panel construction.
- Consider narrowing to one state's school districts, where issuance is frequent and
  jurisdictions are numerous, and treat it as a within-state design.

**Checkpoint:** plot your spreads over time. March 2020 must show a violent spike. The
municipal market seized that month. If your series is smooth through March 2020, your
spread calculation is broken.

---

## Stage 3: the baseline specification

```
spread(i,s,t) ~ polarization(s,t)
              + polarization(s,t) x divided_government(s,t)
              + bond controls
              + issuer FE
              + rating x year-quarter FE
```

two-way clustered by issuer and year-quarter.

The interaction term is the real hypothesis: polarization should matter **more** when
government is divided, because that is when it actually blocks things. Polarization in a
one-party legislature is ideology without gridlock.

**Switch to R here.** Python with `pandas` is fine for everything up to this point, and
`pyfixest` exists, but `fixest::feols` in R absorbs high-dimensional fixed effects faster
than anything else available, handles multi-way clustering in one argument, and `etable`
writes publication LaTeX tables directly. Rating-by-quarter fixed effects on bond-level
data is thousands of dummies, and this is where the speed difference stops being
academic. Pull and clean in Python, model in R, pass Parquet between them.

**Checkpoint:** does your coefficient land anywhere near the published estimate per standard
deviation**? Not exactly; your sample, period, and controls differ. But same sign, same
rough magnitude. If you get 300 bp, you have a units bug (percent versus basis points is
the usual culprit). If you get a negative sign, stop and investigate rather than
rationalizing it.

---

## Stage 4: the mechanism test

The best part of the project. Within state and quarter, compare GO bonds to revenue
bonds.

```
spread ~ polarization x GO_dummy + state x year-quarter FE + bond controls
```

The prediction: polarization widens GO spreads and does little to revenue spreads,
because revenue bonds are paid from ring-fenced streams that gridlock cannot reach.

Be careful about the comparison. Water and sewer and toll revenue bonds are genuinely
ring-fenced. **Appropriation-backed debt, moral obligation bonds, and lease revenue
bonds are not**, since they depend on an annual legislative appropriation, which is
exactly the thing gridlock stops. Lumping those in with water bonds will attenuate your
result toward zero and you will conclude wrongly that there is no mechanism. Build the
bond-type classification by hand and document it.

---

## Stage 5: identification

Only now do the heavy tools earn their place, and only the ones your data supports.

- **Event study around budget impasses.** Hand-collect the dates (Illinois 2015-17,
  Pennsylvania 2015-16, Minnesota 2011, New Jersey 2017, Kansas). Plot spreads in event
  time. The pre-trend is the whole point: flat before, jumping after, is evidence;
  already climbing before, is confounding.
- **Close-election RD.** Chambers that flipped within a few points. Requires enough
  close flips in your period to have power, so count them before building it.
- **Oster (2019) bounds.** Reports how much unobserved confounding it would take to
  explain away your effect. Cheap to add via `robomit` or `psacalc`, one line, and
  honest.
- **Upgrade the spread construction** to Nelson-Siegel-Svensson and confirm nothing moves.

Pick one or two. A clean event study with a flat pre-trend beats four half-built
identification strategies.

---

## Stage 6: write it up

A `reports/` directory with the regression tables, the figures, a decisions log, and a
short honest document that says: here is the published benchmark, here is what I got,
here is where I differ and why I think that is. State the replication framing explicitly.

---

## Repo structure

```
partisan-divergence/
  README.md              what and why
  ROADMAP.md             this
  NOTES.md              running log of choices made and why
  data/
    raw/                 downloaded, never edited, never committed
    interim/
    processed/
  src/
    00_download/
    01_clean/
    02_merge/
    03_models/           R from Stage 3 on
    04_figures/
  reports/
    tables/
    figures/
  tests/
  .gitignore             data/raw, large files, credentials
```

Two rules that matter more than the structure:

**Never edit a raw file.** Download it, leave it alone, transform into `interim/`. When a
number looks wrong six weeks from now, the raw file is the only thing that tells you
whether the bug is yours.

**Keep a decisions log.** Every time you choose how to handle something ambiguous
(Nebraska, a session that spans two years, an unmatched FIPS code, a bond you could not
classify), one line in `NOTES.md`. This is the single highest-return habit in empirical
work and the one everybody skips.

---

## What to actually learn, in order

Enough, no more:

1. **Panel data and fixed effects.** What a fixed effect absorbs, and why "within" is a
   different question from "between." If you understand only one thing, this.
2. **Clustered standard errors.** Why bonds from the same issuer are not independent
   observations, and what happens to your t-stats when you pretend they are.
3. **Interaction terms.** How to read a coefficient on `A x B` without getting the
   conditional interpretation backwards. Easy to get wrong, and it is your main result.
4. **Event studies and pre-trends.** Why the flat part before treatment is the evidence.
5. Later, and only when a stage needs it: RD, Oster bounds, staggered DiD estimators.

Angrist and Pischke's *Mastering 'Metrics* covers 1 through 4 at the right level. Paul
Goldsmith-Pinkham's lecture notes are the standard free reference for the rest.

---

## Using Claude Code on this, usefully

What it is genuinely good at here: writing download and cleaning scripts, catching merge
bugs, building the FIPS and CUSIP crosswalks, formatting regression tables, and
explaining what a specification is doing.

The failure mode to design around: **AI-assembled data is almost always internally
consistent.** A pipeline with a silent unit error, a bad merge that dropped 40% of rows,
or a left join that duplicated observations will run clean, produce a tidy table, and
give you a plausible-looking coefficient. Nothing will error.

So the checkpoints in each stage above are not optional. Validate against something
**outside** the pipeline:

- a known external number (the published Li/Tang/Cloyd estimate once verified, the
  March 2020 spike, California being polarized)
- a count you computed by hand (how many bonds, how many state-years, how many dropped)
- a handful of individual bonds looked up manually on EMMA and compared to your table

Also: after every merge, print row counts before and after, and the number of unmatched
keys on both sides. Make it a habit, not a debugging step.
