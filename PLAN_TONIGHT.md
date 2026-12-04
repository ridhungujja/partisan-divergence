# Plan for the night of December 4, 2026

Written before starting, so the morning conversation has something to check the work
against. Phases run in order. Each one writes to disk and is committed separately, so if
a later phase is wrong the earlier ones are still usable.

Standing constraint set at the start: no paid financial data is available. Everything
below runs on free public sources. The real municipal bond data (MSRB trade records,
reachable through WRDS with a faculty sponsor) is not available tonight and is not
faked. Phase B builds the best free substitute and labels it honestly as a substitute.

---

## Phase A. Close the two known gaps in the existing panel

**A1. Governor party, 1996 to 2022.**
NOTES.md D0.7 records that the Correlates of State Policy party-control columns stop at
2011, so `divided_government` is currently unbuildable and the
`polarization x divided_government` interaction in ROADMAP Stage 3 cannot be estimated.
Fix: build governor party from gubernatorial election returns, carry the winner forward
through the term, then audit mid-term successions separately, since a succession can
change the party holding the office without an election. Target: every state-year from
1996 to 2022 with a governor party and a flag saying whether it came from an election or
a succession.

**A2. Legislature plus governor, combined.**
With A1 done, `divided_government` becomes: does any one party hold the governorship and
both chambers. Build it, and build the three-way split (unified D, unified R, divided) so
the specification can use either.

## Phase B. A dependent variable that exists for free

**B1. Census state government finances.**
Annual Survey of State Government Finances. Pull interest paid on general debt, total
debt outstanding, and long-term debt issued during the year, by state and year.

**B2. The dependent variable, and why it is weak.**
Primary: effective interest rate = interest paid on general debt / debt outstanding.
This is the average rate on the whole stock of outstanding debt, not the yield on a new
issue. Debt issued twenty years ago still sets most of the numerator. A change in what a
state pays to borrow today moves this variable slowly and by a fraction of its true size.
That is heavy attenuation toward zero, and it is the limitation that governs every
estimate in Phase C.

No Treasury subtraction. Taking today's Treasury yield off an average coupon set over
two decades produces a variable driven by the interest rate cycle, not by credit risk.
Year fixed effects do the benchmarking job instead, absorbing the national rate
environment, so the estimate comes from within-state deviations.

Secondary, closer to marginal: change in interest paid divided by debt issued in that
year. Noisier, but it responds to new borrowing rather than to the stock.

**B3. Credit ratings, only if a verifiable source exists.**
A state general-obligation rating panel would be a better outcome variable than either
of the above, because rating analysts react to political gridlock explicitly. It is only
worth having if a machine-readable public source can be found and cited. If one cannot
be found tonight, this is left undone and written up as undone. A ratings table typed
from memory is exactly the kind of internally consistent, externally wrong dataset the
project is supposed to guard against.

## Phase C. NOT TONIGHT

Scope was changed by the user partway through the night: no data analysis tonight.
Background research, data collection, and a brief plan of action for the analysis
instead. No regression is run, no coefficient is reported, and no estimation script is
written. `ANALYSIS_PLAN.md` holds the plan that Phase C would have executed.

This is the right call and not only a scheduling one. The specification choices and the
interpretation of results are the parts of an empirical paper that have to be the
author's own. Handing them to an agent overnight would make the AI disclosure in the
Modern Redline paper, the one that reads "the author designed the analysis, selected
specifications, ran all code, and interpreted the results", impossible to write honestly
for this project. Collecting data and reading the literature does not have that problem.
See CONCERNS.md.

## Phase D. Deliverables, revised

- `LITERATURE.md`: what is already published on this question, with citations checked
  against the actual sources rather than recalled.
- A documented, checksummed data collection: the polarization panel (already built),
  a state fiscal panel from Census, and a governor party panel to whatever extent a real
  source supports.
- `data/processed/CODEBOOK.md`: every variable, its source, its units, its coverage.
- `ANALYSIS_PLAN.md`: the brief plan of action for the analysis, to be decided on and
  run by the author.
- `CONCERNS.md`: everything needing a human decision.
- One branch, one pull request, nothing merged.

---

## What will not be true by morning

No estimates. No figures of results. This is a researched, documented, reproducible data
foundation plus a plan, which is what was asked for.

The outcome variable remains the project's real problem, and no amount of collection
tonight fixes it. Census fiscal data measures the average interest rate on a state's
whole outstanding debt stock, which responds to today's borrowing cost slowly and
weakly. The variable that would make this project publishable is new-issue municipal
bond yields, and that needs institutional data access that does not exist yet.
