# Concerns, for the morning

Written December 4, 2026, at the end of a night of background research and data
collection. Ordered by how much they matter, not by when they came up. Items 1
and 2 are decisions only you can make, and they come before any more work.

---

## 1. The AI disclosure problem, and it is the real one

Your Modern Redline paper carries this disclosure:

> "Analysis scripts were written with assistance from Claude Opus 5 (Anthropic).
> The author designed the analysis, selected specifications, ran all code, and
> interpreted the results."

That is a good disclosure and, as far as I can tell, a true one for that paper.

**It cannot be written for this project if I keep building it the way I did
tonight.** I chose the outcome variable, decided to read the aggregate
definitions from the Census file rather than hardcode them, decided not to
subtract a Treasury benchmark, found and diagnosed the 2022 definition break,
and wrote the analysis plan. Those are design decisions, not scripting.

Three honest paths, and the choice is yours:

1. **Keep me on collection and verification, take the design back.** You read
   ANALYSIS_PLAN.md, change what you disagree with, pick the specifications,
   run them, interpret them. Then the Modern Redline disclosure is true here
   too. This is what your scope change last night pointed at, and it is why I
   stopped before estimating anything.
2. **Write a different, accurate disclosure.** Something like: data collection
   and the literature review were performed by Claude Opus 5; the author
   specified the research question, reviewed all sources, selected
   specifications and interpreted results. Accurate is the only requirement.
   But see item 2 below, because some venues will read this differently than
   others.
3. **Treat tonight's output as a scaffold you rebuild.** Use the panel and the
   citations, rewrite the pipeline yourself. Slowest, cleanest.

I did not pick one for you, and I deliberately did not run a single regression,
because an estimate I chose the specification for is much harder to un-own than
a dataset.

**See [DISCLOSURE.md](DISCLOSURE.md).** It inventories every decision the agent
made, split into what is embedded in the data (16 items, reversible only by
rebuilding) and what is only a proposal (8 items, reversible at zero cost), with
three draft disclosure texts and the four steps that make "the author designed
the analysis" true again. It is a markup document, not a read-once one.

## 2. Competition and venue eligibility

I do not know the AI rules for whatever you are aiming this at, and I am not
going to guess. Your Downloads folder has BPA guidelines and you have a UPenn
High School Research Conference application in flight for the redlining paper,
so this is a live question rather than a hypothetical.

**Check the AI policy of the target venue before you build further on tonight's
work, not after.** Some science fairs and conferences treat AI-generated data
pipelines very differently from AI-assisted code. If there is a disclosure form,
read it now; it is much cheaper to change course at the data stage.

## 3. The hypothesis is already published, twice

See LITERATURE.md in full. Short version: state legislative polarization raising
state bond yields is Li, Tang & Cloyd (2024), *Global Finance Journal*
63:101039. The GO-versus-revenue mechanism test you were treating as the clever
part is in that same paper. Political alignment lowering municipal borrowing
costs is Dagostino & Nakhmurina, now published in the *Journal of Accounting
Research* 64(4):1733-1770.

This is not fatal. It turns the project into replication plus extension, which
is a legitimate and well-understood thing to write, and it gives you an external
benchmark. But **you need to decide what the extension actually is**, and that
decision should come before more data collection, because it determines what to
collect.

## 4. I corrected something I had previously written into this repo

The README and ROADMAP stated that Li, Tang & Cloyd found **7.81 bp per standard
deviation**, and used that number as a pipeline validation target ("a number to
hit"). I could not establish where that figure came from. It is not in any
source I could open tonight.

I removed it from both files and added a correction note to the README. A search
result reports 14.7 bp from a 2018 working paper version, which is **also
unverified**, so I did not substitute one unsourced number for another.

Why this matters more than a typo: a wrong validation target is worse than none.
It would have confirmed a broken pipeline or rejected a correct one. **Get the
PDF through a library proxy and read the abstract.** It is the single cheapest
high-value task on this list.

## 5. The design is badly underpowered on the data that exists

Measured, not guessed, on the 500-state-year window:

| variable | within-state share of variance |
|---|---|
| `effective_interest_rate` | 0.274 |
| `polarization` | **0.070** |

A two-way fixed-effects design uses only within-state variation. For
polarization that is 7%. Ten years is not long enough for a slow-moving
structural variable to move.

Running the regression now would most likely produce a null that means very
little, which is a different animal from the informative null in your redlining
paper, where the design could detect an effect five times the one estimated.
**Extend the fiscal panel backward before estimating.** See item 6.

## 6. The fiscal panel is ten years long, and extending it is tedious

The Census API (`timeseries/govsstatefin`) serves **2012 onward only**. I probed
every year; 2011 and earlier return empty. Combined with the 2022 definition
break, the window where the outcome variable is both present and consistently
measured is **2012-2021**.

Pre-2012 data exists but only as per-year summary tables whose format changes
repeatedly:

```
https://www2.census.gov/programs-surveys/gov-finances/tables/<year>/
https://www2.census.gov/programs-surveys/gov-finances/tables/<year>/summary-tables/
```

1996-1999 are per-state CSVs (`9614il.csv`). 2000-2011 are `.xls` then `.xlsx`
summary tables (`05slsstab1a.xls`, `12slsstab1a.xlsx`), split across 1a and 1b
files, with each state occupying a five-column block where column 3 is the state
government. Line numbers appear to match the aggregate-lines file, but that
needs checking per year rather than assuming.

I did not build this parser tonight. A format-guessing parser that silently
mis-reads one column produces a panel that looks fine and is wrong, and that is
the exact failure mode this project is supposed to guard against. It needs doing
carefully, with the 2012 overlap year used to check the two sources against each
other.

**This is the highest-value remaining data task.** It would take the panel from
10 years to 26 and make the whole design viable.

## 7. Census retired three debt item codes after 2021

Item codes **44T, 24T, 34T** stop being published in 2022. 44T was a median
**32.6%** of total state debt outstanding. It is not folded into 49U.

The median effective interest rate looks continuous across the break, which is
a trap. State by state it is not: Idaho's debt falls 72.9% while its interest
falls 38.0%, Missouri loses 63% of debt and 70% of interest, Wyoming's both rise
despite 90% of its 2021 debt being 44T. Idaho 2024 therefore shows a 23.7%
effective interest rate, which is not real.

Handled: `definition_era` labels the regime, 2022-2024 rows are retained and
flagged rather than deleted, and nothing is spliced. The Idaho outlier is
flagged and **not dropped**, because dropping observations is your call.

Verified three ways: the 2022 technical documentation, `22statetypepu.txt`
(zero rows for 44T), and the API returning it for no state after 2021.

## 8. Two Census pipelines disagree about interest for five states

I validated the API against `21statetypepu.txt`, which comes from a different
Census pipeline, on 8,928 state/item-code cells for 2021.

Good news: **every debt-stock code matches 100%** (44T, 49U, 64V, 24T, 29U, 34T,
39U). So the denominator of the outcome variable is confirmed independently.

Open item: `I89`, interest on general debt, matches in **45 of 50 states**. New
Mexico differs by 20% ($522m vs $435m), Maine by 1.3%, New Jersey by 0.005%.

The 2021 directory contains a file named `21slsstab1 Revised.xlsx`, so 2021 was
revised at some point and the two sources may sit on opposite sides of that
revision. Worth resolving if New Mexico ends up mattering. Disagreement
elsewhere concentrates in expenditure and insurance-trust codes, which this
project does not use.

## 9. `divided_government` cannot be built at all

The usable governor series ends in **2011**. The fiscal panel starts in **2012**.
They do not overlap by a single year.

The Harvard Dataverse governors file claims 1775-2020 but was not maintained
past the mid-2010s: Jay Inslee and Gretchen Whitmer have zero rows, and coverage
falls from 50 states in 2009 to 1 in 2020. Within 2012-2024 only 295 of 550
state-years are coded, and they are not missing at random. Correlates of State
Policy is the better source and stops at 2011.

Use `divided_legislature` instead. It comes from the Shor-McCarty chamber
control inference, covers 1993-2022, and needs no governor data. The
`polarization x divided_government` interaction in ROADMAP Stage 3 stays
blocked.

To fix it: roughly 500 cells for 2012-2021. Candidate sources are Wikipedia's
"Political party strength in U.S. states" per-state tables, KFF's governor
tables, and NCSL's annual State Partisan Composition reports. I would not
hand-type these from memory and neither should an agent.

## 10. The real blocker has not moved

Everything above is about a proxy. The outcome variable is the average interest
rate on a state's entire twenty-year debt stock, which responds to today's
borrowing cost slowly and weakly. Coefficients estimated on it are attenuated
toward zero by a large unknown factor and are **not comparable in magnitude** to
the published basis-point estimates.

The variable that makes this project publishable is new-issue municipal bond
yields, which means MSRB data through WRDS, which means a faculty sponsor. That
email is still the single highest-leverage thing on the whole list and it costs
you one message.

---

## Smaller things

- **Nebraska.** Unicameral, officially nonpartisan, party labels in the source
  are informal. Decide whether it is in or out of the main specification.
- **New Jersey 2002.** Four governors held the office that year. Left NaN, not
  guessed.
- **Governor transition-year convention.** The two sources agree on 773 of 780
  state-years (99.1%). All seven disagreements are transition years and reflect
  a convention difference: Correlates codes the January 1 incumbent, my panel
  codes the governor whose term starts that year. It matters most for Alaska,
  Hawaii and Kentucky, which inaugurate in December. Pick a convention and say
  which.
- **FRED key is unused.** You created it, nothing needs it. I dropped the
  Treasury-subtraction idea. Not wasted, just idle.
- **A macOS dialog opened** during one of my early tool calls and I left it
  alone. Nothing of mine failed, so it was probably unrelated, but it may still
  be sitting there.
- **`data/interim/census_unzip/`** holds about 80 MB of extracted Census files.
  Gitignored. Delete it freely; the scripts re-extract from `data/raw/`.
