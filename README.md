# Partisan Divergence

**Does political polarization raise what US state and local governments pay to borrow,
even after you account for all the money stuff?**

**Status, December 4 2026.** Data collection and background research done. **No
analysis has been run and no model has been fitted**, by design.

What exists: a validated state legislative polarization panel (1993-2022, 2,730
chamber-years), a state government fiscal panel from the Census API (2012-2024),
a partial governor party panel, and a merged analysis panel whose usable window
is **500 state-years: 50 states, 2012-2021, balanced**.

Still no municipal bond data. The outcome variable is a Census fiscal proxy and
a weak one; read [data/processed/CODEBOOK.md](data/processed/CODEBOOK.md) before
using it.

**Start here:**
[CONCERNS.md](CONCERNS.md) for what needs a decision,
[DISCLOSURE.md](DISCLOSURE.md) for what the agent decided and the AI disclosure,
[LITERATURE.md](LITERATURE.md) for what is already published (the core
hypothesis is taken),
[ANALYSIS_PLAN.md](ANALYSIS_PLAN.md) for the plan,
[NOTES.md](NOTES.md) for decisions,
[ROADMAP.md](ROADMAP.md) for the longer arc.

![State legislative polarization 1996-2022](reports/figures/stage0_polarization_trends.png)

National median polarization rose 50% between 1996 and 2022, and 47 of 50 states
are more polarized now than in the late 1990s.

---

## 1. What a municipal bond is, in one paragraph

When a city or state needs money for a school, a bridge, or a sewer plant, it usually
does not have the cash. So it borrows by selling a **bond**: investors hand over money
today, the government pays interest for 10 or 20 or 30 years, then returns the
principal. The interest rate it has to promise is its **borrowing cost**.

Not everyone pays the same rate. In 2016 Illinois was paying noticeably more than
Minnesota for the same length of loan. That gap is the market saying "Illinois is
riskier." The whole project is about what goes into that judgment.

## 2. What a "spread" is, and why we use it instead of the raw yield

Raw interest rates move for reasons that have nothing to do with any particular
government. When the Fed hikes, everybody's rate goes up. So you cannot compare a bond
issued in 2007 to one issued in 2021 by looking at yields.

The fix: subtract off the rate the US Treasury pays for a loan of the same length.
Treasuries are the benchmark safe borrower. What is left over is the **spread**, and it
is the part that is specific to this borrower.

```
10-year Illinois GO bond yield     4.90%
10-year US Treasury yield          4.00%
----------------------------------------
spread                             0.90% = 90 basis points
```

A basis point (bp) is one hundredth of a percentage point. Spreads are quoted in bp
because the differences are small: 7 bp, 30 bp, 90 bp. Small numbers, large dollars.
On a $500 million issue, 10 bp is $500,000 a year.

**The spread is our dependent variable.** Everything else in this project exists to
explain it.

## 3. The actual question

The boring explanations for a wide spread are financial:

- the government already carries a lot of debt
- its tax base is weak
- its pensions are underfunded
- its credit rating is low
- it is a small, rarely traded issuer so investors demand a liquidity premium

The question here is whether **politics adds something on top of all that.**
Specifically: when a state legislature is deeply polarized, with the two parties far
apart ideologically and nobody in the middle, does the market charge that state more,
*holding the financial fundamentals fixed?*

## 4. Why it plausibly would

This is the part worth understanding, because it is the economics, not the statistics.

A **general obligation (GO) bond** is backed by the government's "full faith and credit,"
which in practice means: we promise to raise taxes or cut spending if we have to in
order to pay you. That promise is only as good as the legislature's ability to actually
pass a tax increase or a budget cut.

A gridlocked legislature cannot do either. Illinois went from July 2015 to August 2017
with **no budget at all**, and its credit rating fell to one notch above junk, the worst
of any state in US history. Kansas, Pennsylvania, Minnesota, and New Jersey have all had
impasses or shutdowns.

So the mechanism is not "polarized states are poor." It is "polarized states cannot
execute the fiscal adjustment that makes a GO bond safe." Those are different claims,
and distinguishing them is the whole empirical challenge.

## 5. The one hard problem

**Polarization is not randomly assigned.** You cannot run an experiment where you
polarize Ohio and leave Indiana alone.

And the states that are polarized tend to be different in other ways. Maybe a bad local
economy causes *both* angrier politics *and* a wider spread. If so, a correlation between
polarization and spreads is real but tells you nothing about causation, and the policy
conclusion ("depolarize and you will save money") would be wrong.

This is called **omitted variable bias**, or endogeneity, and it is the reason this
project is econometrics and not a scatterplot.

## 6. The four ideas that deal with it

Everything in that long technical plan is machinery serving one of these four ideas.
The ideas are simple. The tools that implement them are not, and can wait.

**(a) Compare a state to itself.**
Instead of asking "do polarized states pay more than unpolarized states" (where you are
comparing Illinois to Utah, and they differ in a thousand ways), ask "when *this* state
got more polarized, did *its own* spread widen?" In regression terms that is an
**issuer fixed effect**. It throws away all the permanent differences between places and
uses only within-place change over time.

**(b) Compare bonds in the same market conditions with the same credit rating.**
A bond rated AA issued in Q3 2016 gets compared only to other AA bonds issued in Q3
2016. That is a **rating-by-quarter fixed effect**, and it absorbs both "the market was
panicking that month" and "the rating agencies already knew this issuer was shaky."
Anything left after that is information the rating does not capture.

**(c) The GO versus revenue bond test. This is the best idea in the project.**

Two bonds from the same state in the same quarter:

| | paid from | can politicians block payment? |
|---|---|---|
| **GO bond** | general tax revenue, appropriated by the legislature | **yes** |
| **Revenue bond** | a specific ring-fenced stream, e.g. water bills, toll receipts | **no** |

A water utility's revenue bond is paid out of water bills under a legal covenant.
Gridlock cannot touch it. A GO bond needs politicians to vote.

So: if polarization widens GO spreads but leaves revenue spreads alone, in the same
state and the same quarter, that is very hard to explain with "the local economy is
bad," because a bad economy would hit both. You have isolated **political risk** rather
than **economic risk**.

That is a mechanism test, and it is what separates a real paper from a correlation.

**(d) Use elections that were nearly ties.**
If a state legislative chamber flips party control by 0.3% of the vote, then the state
that flipped and the state that almost flipped are essentially identical, apart from the
coin landing differently. Compare them. That is a **regression discontinuity** design,
and it is the closest thing to an experiment available here.

## 7. What is already known (read this before you get attached to a hypothesis)

This question has been asked, and the headline answer already exists in print.

>
> **Correction, Dec 4 2026.** An earlier version of this file gave the Li, Tang &
> Cloyd effect as 7.81 bp per standard deviation and used it as a validation
> target. That figure's provenance could not be established and it has been
> removed. The published paper is paywalled, ScienceDirect blocks automated
> access, and OpenAlex holds no abstract. A search result reports 14.7 bp from a
> 2018 working paper version, which is also unverified. Do not use any
> basis-point figure from this paper until the PDF has been read. See
> LITERATURE.md.

- **Li, Tang & Cloyd (2024),** *Global Finance Journal* 63:101039. State legislative
  polarization and state bond yields. A one standard deviation rise in polarization
  raises yields, and the effect is **stronger for GO bonds**. That is
  this project's main hypothesis and its mechanism test, both already published.
- **Finance Research Letters (2022).** County level polarization (defined as D and R
  vote shares being close together) and municipal offering yields during COVID. More
  polarized counties paid more, and more so where cases were worse.
- **Dagostino & Nakhmurina (2026),** *Journal of Accounting Research* 64(4):1733-1770.
  Partisan *alignment* rather than polarization: cities whose
  mayor shares the governor's party pay about 9 bp less. Regression discontinuity,
  1,045 cities, 2005 to 2019.

**This is good news, not bad news.** Three things follow:

1. The question is real. Referees in finance journals thought it was worth publishing,
   which means it is not a toy.
2. You would have a **number to hit**, once it is verified. See LITERATURE.md: the
   published magnitude is NOT yet confirmed. If your pipeline produces something near it with a
   comparable design, your pipeline works. If it produces 400 bp or a negative sign, you
   have a bug. Most student projects have no way to tell. You do.
3. **Do not claim novelty you do not have.** Frame this as replication plus extension.
   A repo that says "I rebuilt a published result from scratch with public data, got
   within X of it, and then pushed on Y" is far more credible to anyone reading your
   GitHub than one claiming a discovery.

Credible extensions, since the main effect is taken:

- **Local, not state.** Li et al. is state legislatures and state bonds. School
  districts and cities are where the gridlock actually bites, and county level
  polarization is measurable from election returns.
- **Timing.** Does the spread widen *before* an impasse, as the market anticipates, or
  only once it happens? An event study around budget impasse dates.
- **Liquidity versus credit.** Does polarization widen the credit spread, or does it
  mostly make the bonds harder to trade? Those are different stories and separable.
- **Does it reverse?** Polarization that is high but stable may be priced differently
  from polarization that is rising.

## 8. What this is not

Not investment advice, and not a trading strategy. A single-digit-basis-point effect that is already
published is not an exploitable edge. This is a measurement project.
