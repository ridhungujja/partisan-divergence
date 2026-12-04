# Analysis plan

A plan, not results. Nothing in this repository fits a model. The specification
choices and the interpretation are the author's to make, which is the point.

---

## Read this first

**Only 7% of the variance in polarization is within-state over 2012-2021.**

Measured on the 500-state-year analysis window:

| variable | within-state share of total variance |
|---|---|
| `effective_interest_rate` | 0.274 |
| `polarization` | 0.070 |

A two-way fixed-effects design throws away all between-state variation by
construction. What it estimates from is the 7%. State legislative polarization
is a slow-moving structural feature, and ten years is not long enough for much
of it to move.

This is the central problem with running the analysis now, and it is not fixable
by choosing a better estimator. The honest options are:

1. **Extend the fiscal panel back to 1996 first.** 26 years instead of 10. This
   is the highest-value remaining task and the reason to delay estimation.
2. **Run it on ten years, report the minimum detectable effect prominently, and
   expect a null that means very little.** A null on a 7%-within regressor with
   an attenuated outcome variable is close to uninformative, and that is a
   different thing from the informative null in the Modern Redline paper, where
   the design could detect an effect five times the one estimated.
3. **Change the outcome variable** to something that moves annually. This means
   bond yields, which means institutional data access.

Option 1 then 2 is the recommended order.

---

## Step 0, before any regression

**Compute the minimum detectable effect.** At 80% power, on 500 state-years with
50 state and 10 year fixed effects and standard errors clustered by state, what
is the smallest coefficient on polarization this design could detect? Do this
before seeing any estimate, so the answer cannot be rationalized afterward.

If the MDE is far larger than the attenuated equivalent of a published 9 to 15
basis point effect, the analysis is not worth running yet and Step 0 has done
its job.

**Resolve the benchmark.** Get the Li, Tang and Cloyd (2024) PDF and read the
reported magnitude. Without it there is no external figure to check the pipeline
against. See LITERATURE.md.

---

## Step 1, the baseline

```
effective_interest_rate[s,t] = b * polarization[s,t] + a[s] + g[t] + e[s,t]
```

- `a[s]` state fixed effects, `g[t]` year fixed effects.
- Standard errors clustered by state. 50 clusters is on the low side; note it.
- Sample: `in_analysis_window == True`. 500 state-years, balanced.
- Year fixed effects do the benchmarking against the national interest rate
  environment. Do not subtract a Treasury yield; see CODEBOOK.md for why.

Write the two-way absorption and the cluster-robust standard errors out, then
validate both against `statsmodels` and require agreement to six decimal places
before reporting anything. `statsmodels` is already installed. This is the same
discipline as the Modern Redline appendix and it is worth repeating here,
because a hand-written estimator is inspectable and a library call is not.

## Step 2, the specification grid

Report all of them, not the best one. Vary one thing at a time:

| dimension | variants |
|---|---|
| polarization measure | `polarization` (party medians), `distance_all_pairs` (party-free) |
| Nebraska | in, out (nonpartisan legislature, informal party labels) |
| lag structure | contemporaneous, 1-year lag, 2-year lag |
| outcome | `effective_interest_rate`, `interest_per_revenue`, `debt_per_revenue` |
| sample | with and without the Idaho 2024 outlier and the 2022-2024 break rows |
| weighting | unweighted, weighted by `debt_outstanding` |

## Step 3, the controls

Available in the panel without further collection: `revenue_general`,
`taxes_total`, `revenue_intergov`, `expenditure_total`, `cash_and_securities`,
`debt_per_revenue`, `divided_legislature`.

Add them in blocks and report the coefficient path, the way M1 through M8 works
in the Modern Redline paper. A coefficient that survives controls is worth more
than a coefficient reported once.

**Do not** condition on anything determined after borrowing costs are set. The
collider logic from the Modern Redline methods section applies here too.

**`divided_government` cannot be built.** The usable governor series ends in
2011 and the fiscal panel starts in 2012. Use `divided_legislature`, which
covers 1993-2022. The interaction in ROADMAP Stage 3 is blocked until the
governor gap is closed.

## Step 4, what would make this credible

In rough order of value:

1. **Illinois as a case check.** The 2015 to 2017 budget impasse, 793 days
   without a budget, is the clearest real instance of partisan deadlock pricing
   into a state's borrowing cost. If the pipeline cannot see something there,
   the pipeline is measuring the wrong thing. Run this before believing any
   coefficient.
2. **Pre-trends.** Plot the outcome around large within-state changes in
   polarization. If the outcome moves before polarization does, the story is
   backwards.
3. **Oster (2019) bounds** on the unobservables needed to overturn the result.
4. **Placebo:** polarization should not predict an outcome it has no path to.
   Pick one and state it in advance.

## Step 5, writing it up

- Report the MDE next to every null. A null without it says nothing.
- Pre-specify the family of secondary tests and apply Holm-Bonferroni across it.
  Report the primary test uncorrected and say why.
- State the attenuation problem in the abstract, not in a limitations footnote.
  The outcome variable is an average rate on a twenty-year debt stock, and a
  reader who does not know that will over-read any coefficient.
- Commit every derived output so the numbers can be checked without the raw
  data, and write a `REPLICATION.md` giving the filename patterns the scripts
  expect.
- Write the AI disclosure to describe what actually happened. See CONCERNS.md.

---

## What this plan does not include

No instrument. The original sketch proposed a Bartik/shift-share instrument for
polarization and a close-election regression discontinuity. Neither is
realistic on 500 state-years with a slow-moving regressor, and proposing them
would be scope theatre. If a credible design exists here it is the Illinois-style
event study on a longer panel, not an IV.
