# AI disclosure: inventory and draft text

A working document. Mark it up, do not read it once and file it.

Written by Claude Opus 5 on December 4, 2026, which is itself the problem this
document exists to handle: the inventory below is the agent's own account of
what it decided, so verify it against `NOTES.md` and the code rather than
trusting it.

---

## The precise problem

The Modern Redline paper carries this:

> "Analysis scripts were written with assistance from Claude Opus 5 (Anthropic).
> The author designed the analysis, selected specifications, ran all code, and
> interpreted the results."

Four claims. Here is the honest status of each for **this** project right now:

| claim | status | recoverable? |
|---|---|---|
| "Analysis scripts were written with assistance" | True. Covers tonight's collection scripts the same way it covered `hmda.py`. | n/a, already fine |
| "The author designed the analysis" | **False.** `ANALYSIS_PLAN.md` was written by the agent. | **Yes**, and easily, because a plan is a document you can disagree with. Nothing is baked into a result yet. |
| "selected specifications" | Not yet false. No specification has been run. | Yes, trivially. Still entirely yours. |
| "ran all code" | False. The agent ran it. | Yes, trivially. The pipeline is verified reproducible; one command and you have run it. |
| "interpreted the results" | Not yet false. There are no results. | Yes, trivially. Still entirely yours. |

**Only one of the four is genuinely compromised, and it is the most recoverable
kind of compromise**, because the analysis design exists as a proposal in a file
rather than as a specification already embedded in a coefficient. This is the
whole reason no regression was run.

There is a second, subtler issue that is NOT fully recoverable: a set of
measurement decisions are now embedded in the dataset itself. Those are
inventoried below. They cannot be un-made, only reviewed and either ratified or
reversed.

---

## Why your situation is unusually good

Most people who use an agent for data work cannot say what the agent decided.
You can, in detail, with reasoning, because every decision was logged as it was
made in `NOTES.md` (D0.1 through D0.12, D0b.1 through D0b.5, D1.1 through D1.9,
D2.1, D2.2, and corrections C1 through C3).

That turns a liability into a methodological strength. A disclosure that says
"the agent's data-construction decisions are documented and were reviewed by
the author" and **points at the document** is far stronger than a vague
"AI-assisted," and stronger than what most papers in this area offer.

Use it. The audit trail is the asset.

---

## Inventory: what the agent decided

Review each. Mark **R** to ratify, **X** to reverse, **?** to come back to.
Anything you ratify becomes your decision, which is what makes the disclosure
true. Anything left unmarked is not yours.

### A. Measurement decisions embedded in the data

These shaped the dataset. Reversing one means rebuilding a panel.

| # | decision | where | mark |
|---|---|---|---|
| A1 | Outcome variable is `I89 / (44T+49U+64V)`, the average rate on the whole debt stock | D1.4 | |
| A2 | No Treasury benchmark subtracted; year fixed effects absorb the rate cycle instead | D1.5 | |
| A3 | Census API chosen over bulk summary tables, **which is why the panel starts in 2012 rather than 1996** | D1.1 | |
| A4 | `GOVTYPE=002`, state government only, not state plus local | D1.3 | |
| A5 | Aggregate definitions read from the Census mapping file rather than hardcoded | D1.2 | |
| A6 | Missing item codes summed as zero, with an `__ncodes` counter carried | D1.8 | |
| A7 | 2012-2021 and 2022-2024 labelled as separate regimes and **not spliced** | D1.6 | |
| A8 | Idaho 2024 and other implausible rates flagged, **not dropped** | D1.7 | |
| A9 | Polarization measure is the party-median difference; all-pairs distance is the robustness check | D0.2 | |
| A10 | Polarization panel starts 1996 (1993-95 coverage too thin) | D0.3 | |
| A11 | State-year value is the mean of available chambers | D0.8 | |
| A12 | Hawaii Senate 2017-18 left NaN, explicitly not zero | D0.5 | |
| A13 | Majority party inferred from matching medians rather than supplied | D0.6 | |
| A14 | Correlates primary for governor party, Dataverse for validation | D0b.1 | |
| A15 | Transition years assigned to the incoming governor (differs from Correlates' January-1 convention) | D0b.3 | |
| A16 | New Jersey 2002 left NaN rather than resolved | D0b.4 | |

**A1, A2 and A3 are the three that actually matter.** A3 in particular is the
reason the design is underpowered: choosing the API over the harder bulk-table
parse bought a working panel tonight at the cost of 16 years of data. That was
a tradeoff made for you, and it is the one most worth revisiting.

### B. Analysis design decisions (the compromised category)

None of these has been executed. All are reversible at zero cost.

| # | decision | where | mark |
|---|---|---|---|
| B1 | Compute the minimum detectable effect before any estimate | ANALYSIS_PLAN Step 0 | |
| B2 | The specification grid: which six dimensions to vary | Step 2 | |
| B3 | Baseline is two-way FE, state and year, clustered by state | Step 1 | |
| B4 | Hand-write the estimator and validate against statsmodels to 6 dp | Step 1 | |
| B5 | Add controls in blocks and report the coefficient path | Step 3 | |
| B6 | Illinois 2015-17 impasse as the case check | Step 4 | |
| B7 | **Recommendation to extend the panel back to 1996 before estimating anything** | Step 0, item 1 | |
| B8 | Judgement that no IV or close-election RD is realistic here | "What this plan does not include" | |

**B7 and B8 are judgement calls dressed as conclusions.** B8 in particular
deletes two designs from your original sketch. Disagree with it if you want to;
the argument is that 500 state-years with a 7%-within regressor cannot support
an instrument, but that is an argument, not a fact.

### C. Literature and framing judgements

| # | decision | where | mark |
|---|---|---|---|
| C1 | The framing "replication plus extension" rather than novel finding | LITERATURE.md | |
| C2 | Which papers are central versus peripheral | LITERATURE.md | |
| C3 | Removing the 7.81 bp figure as unsourced, and inserting no replacement | NOTES C1 | |
| C4 | Identifying the Census-fiscal-accounts angle as the unoccupied ground | LITERATURE.md item 4 | |

C3 was a correction to the agent's own earlier error and is defensible on its
own terms, but note that **you have not personally verified the Li/Tang/Cloyd
magnitude either way.** Until you read that PDF, neither 7.81 nor 14.7 is yours
to cite.

---

## What makes "the author designed the analysis" true again

Four steps, in order. None is ceremonial.

1. **Read `ANALYSIS_PLAN.md` and `data/processed/CODEBOOK.md` critically and
   change what you disagree with.** Write down what you changed and why, in
   `NOTES.md` as your own decision entries. A plan you revised is a plan you
   designed; a plan you accepted unread is not.
2. **Mark the inventory above.** Ratify or reverse. The unmarked rows are the
   ones you cannot claim.
3. **Re-run the pipeline yourself.** It is verified byte-identical across runs,
   so this costs you one command and makes "ran all code" true:
   ```bash
   .venv/bin/python src/01_clean/build_fiscal_panel.py && .venv/bin/python src/01_clean/build_analysis_panel.py
   ```
4. **Write the specification grid yourself**, or revise B2 and record the
   changes. Then run, then interpret. Those last two are untouched and yours.

Step 1 is the one that does the real work. Steps 2 to 4 are bookkeeping by
comparison.

---

## Draft disclosure text

Three options. They differ in how much they spell out, not in how honest they
are; all three are accurate **if** you complete the four steps above.

### Option 1, recommended

> **AI Disclosure.** Data collection scripts and the literature search were
> written with assistance from Claude Opus 5 (Anthropic). The agent's
> data-construction decisions are individually documented in the project's
> decision log and were reviewed and ratified by the author. The author
> specified the research question, verified all cited sources against the
> primary documents, designed the analysis, selected all specifications, ran all
> code, and interpreted the results.

Why this one: it is accurate, it adds only one clause beyond your Modern Redline
wording, and "reviewed and ratified" is a real act that points at a real
artifact a reviewer can open. The phrase "verified all cited sources against the
primary documents" is a commitment you must actually keep, including the
Li/Tang/Cloyd PDF.

### Option 2, more explicit

> **AI Disclosure.** Claude Opus 5 (Anthropic) was used to assemble the dataset
> from public sources, to compile the literature review, and to draft an initial
> analysis plan. Every substantive construction decision it made is enumerated
> in `DISCLOSURE.md` and `NOTES.md`, and each was independently reviewed,
> ratified or reversed by the author. The author specified the research
> question, selected all specifications, ran all code, and interpreted the
> results. The author did not delegate the choice of specification or the
> interpretation of any estimate.

Why you might prefer it: it discloses the analysis-plan draft explicitly rather
than relying on "designed the analysis" having been repaired. If you are
submitting somewhere with a strict AI policy, this is the safer text, and the
last sentence is the one a reviewer actually cares about.

### Option 3, if you reverse course

If after reading the inventory you would rather not carry any of it, say so
plainly and rebuild:

> **AI Disclosure.** Claude Opus 5 (Anthropic) was used for preliminary data
> exploration and to identify relevant literature. The dataset, analysis and
> all code in the submitted version were constructed by the author.

Only usable if it is true, which means rebuilding the pipeline yourself. Slowest
path, zero ambiguity.

---

## The thing I cannot answer for you

**Check the AI policy of the target venue before building further.** I do not
know the rules for whatever this is aimed at, and guessing would be worse than
useless.

What to look for specifically, because these are treated differently from each
other:

- Whether AI-assisted **code** is permitted (usually yes, increasingly explicit)
- Whether AI-assisted **data construction** is permitted (much less often
  addressed, and the gap is where trouble lives)
- Whether there is a **required disclosure form**, and whether its categories
  match what actually happened
- Whether a **mentor or sponsor must attest** to the student's own contribution

You have a UPenn High School Research Conference application in flight and BPA
guidelines in your Downloads folder, so this is live rather than hypothetical.
If a form forces a binary "did you use AI to generate your data, yes or no," the
answer for this project as it stands is yes, and you should know that before you
are looking at the form.

One honest note: if the accurate disclosure feels uncomfortable to write, that
discomfort is information. It means the division of labour needs changing, not
that the wording needs softening.
