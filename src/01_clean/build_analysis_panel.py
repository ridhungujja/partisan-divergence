#!/usr/bin/env python3
"""Merge the collected panels into one analysis-ready file, and report the cost.

No analysis is performed here. No model is fitted. This script joins the three
collected panels, counts what survives each join, and writes the result plus a
report of exactly which rows were lost and why.

Inputs
------
data/processed/polarization_state_year.csv   1996-2022, built in Stage 0
data/processed/state_fiscal_panel.csv        2012-2024, built in Stage 1
data/processed/governor_party.csv            1996-2011 usable, Stage 0b

The binding constraint is the fiscal panel. The Census API serves
2012 onward only, and item codes 44T/24T/34T are retired after 2021, so the
window in which the outcome variable is both present and measured consistently
is 2012-2021: ten years.

Ten years of 50 states is 500 observations, which is a usable panel but a thin
one for a two-way fixed-effects design that throws away all between-state
variation. Extending the fiscal series back to 1996 is the single most valuable
remaining data task; it is also the most tedious, because the pre-2012 Census
summary tables change format repeatedly. See CONCERNS.md.

Writes
------
data/processed/analysis_panel.csv / .parquet
reports/tables/stage2_merge_report.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "tables"

POL = PROC / "polarization_state_year.csv"
FIS = PROC / "state_fiscal_panel.csv"
GOV = PROC / "governor_party.csv"


def main() -> int:
    for p in (POL, FIS, GOV):
        if not p.exists():
            print(f"missing input: {p}\nrun the earlier build scripts first",
                  file=sys.stderr)
            return 1
    REPORTS.mkdir(parents=True, exist_ok=True)

    log: list[str] = []

    def say(s: str = "") -> None:
        print(s)
        log.append(s)

    pol = pd.read_csv(POL)
    fis = pd.read_csv(FIS)
    gov = pd.read_csv(GOV)

    say("Stage 2. Analysis panel assembly")
    say("=" * 74)
    say("This script merges and reports. It fits nothing.")
    say()

    say("INPUT PANELS")
    for name, d, yc in (("polarization", pol, "year"),
                        ("state fiscal", fis, "year"),
                        ("governor party", gov, "year")):
        nn = d.dropna(subset=[c for c in d.columns if c not in
                              ("st", "state", "state_name", "fips", "year")],
                      how="all")
        say(f"  {name:16s} {len(d):>5d} rows  {int(d[yc].min())}-{int(d[yc].max())}"
            f"  states={d.st.nunique() if 'st' in d else '?'}"
            f"  non-empty rows={len(nn)}")
    say()

    # --- governor coverage inside the fiscal window ----------------------
    gov_in_window = gov[(gov.year >= fis.year.min()) & (gov.year <= fis.year.max())]
    coded = int(gov_in_window.gov_party.notna().sum())
    say("GOVERNOR COVERAGE INSIDE THE FISCAL WINDOW")
    say(f"  fiscal window: {int(fis.year.min())}-{int(fis.year.max())}")
    say(f"  governor state-years coded in that window: {coded}"
        f" of {len(gov_in_window)}")
    if coded == 0:
        say("  ZERO. The usable governor series ends in 2011 and the fiscal")
        say("  series starts in 2012. They do not overlap at all.")
        say("  Consequence: `divided_government` (governor vs legislature)")
        say("  cannot be built for any year in the analysis window.")
        say("  Use `divided_legislature` instead: it comes from the")
        say("  Shor-McCarty chamber control inference and covers 1993-2022.")
    say()

    # --- the merge ladder ------------------------------------------------
    say("MERGE LADDER")
    say(f"{'step':58s} {'rows':>8s}")
    say(f"{'0  polarization state-years':58s} {len(pol):8d}")

    m = pol.merge(fis, on=["st", "year"], how="inner", suffixes=("", "_fis"))
    say(f"{'1  inner join on state fiscal panel':58s} {len(m):8d}")

    m = m.merge(gov[["st", "year", "gov_party", "governor"]],
                on=["st", "year"], how="left")
    say(f"{'2  left join governor party (adds columns, not rows)':58s} {len(m):8d}")

    has_dv = m[m.effective_interest_rate.notna()]
    say(f"{'3  outcome variable present':58s} {len(has_dv):8d}")

    has_x = has_dv[has_dv.polarization.notna()]
    say(f"{'4  polarization present':58s} {len(has_x):8d}")

    comparable = has_x[has_x.definition_era == "2012-2021_incl_44T"]
    say(f"{'5  consistent Census debt definition (2012-2021)':58s} {len(comparable):8d}")
    say()

    say("WHAT EACH STEP COST")
    say(f"  step 1 dropped {len(pol) - len(m):d} polarization state-years that")
    say(f"         fall outside the Census fiscal window "
        f"({int(fis.year.min())}-{int(fis.year.max())}).")
    say(f"  step 5 dropped {len(has_x) - len(comparable):d} state-years from "
        f"2022-2024, where Census")
    say( "         retired the 44T/24T/34T item codes. Those rows are kept in")
    say( "         the written panel and flagged, not deleted.")
    say()

    # --- what the analysis window looks like -----------------------------
    say("ANALYSIS WINDOW (consistent definition)")
    say(f"  state-years: {len(comparable)}")
    say(f"  states:      {comparable.st.nunique()}")
    say(f"  years:       {int(comparable.year.min())}-{int(comparable.year.max())}")
    grid = comparable.st.nunique() * comparable.year.nunique()
    say(f"  balanced:    {len(comparable)} of {grid} "
        f"({'yes' if len(comparable) == grid else 'NO'})")
    say()

    say("KEY VARIABLE SUMMARY, analysis window")
    for c in ("effective_interest_rate", "polarization", "distance_all_pairs",
              "debt_outstanding", "debt_per_revenue"):
        if c not in comparable:
            continue
        s = comparable[c].astype(float)
        say(f"  {c:26s} n={int(s.notna().sum()):4d} mean={s.mean():>14.4f} "
            f"sd={s.std():>13.4f}")
    say()

    # --- within-state variation, the thing a FE design actually uses -----
    say("WITHIN-STATE VARIATION")
    say("A two-way fixed-effects design discards all between-state variation.")
    say("What is left is the share of variance that is within state over time.")
    for c in ("effective_interest_rate", "polarization"):
        s = comparable[["st", c]].dropna()
        if not len(s):
            continue
        overall = s[c].var(ddof=1)
        within = s.groupby("st")[c].transform(lambda x: x - x.mean()).var(ddof=1)
        say(f"  {c:26s} within/total variance = {within / overall:.3f}")
    say()
    say("  A low ratio for polarization means state legislative polarization")
    say("  moves slowly, so a ten-year window gives the design little to work")
    say("  with. This is the main statistical cost of the short fiscal panel,")
    say("  and it is a reason to extend the panel backward before estimating")
    say("  anything.")
    say()

    # --- assertions ------------------------------------------------------
    assert m.groupby(["st", "year"]).size().max() == 1, "merge produced duplicates"
    assert len(m) <= len(pol), "merge created rows"

    m["in_analysis_window"] = (
        m.effective_interest_rate.notna()
        & m.polarization.notna()
        & (m.definition_era == "2012-2021_incl_44T")
    )

    m.sort_values(["st", "year"]).to_csv(PROC / "analysis_panel.csv", index=False)
    m.sort_values(["st", "year"]).to_parquet(PROC / "analysis_panel.parquet",
                                             index=False)
    say("WROTE")
    say(f"  {PROC / 'analysis_panel.csv'}  ({len(m)} rows, "
        f"{int(m.in_analysis_window.sum())} flagged in_analysis_window)")
    say(f"  {PROC / 'analysis_panel.parquet'}")
    (REPORTS / "stage2_merge_report.txt").write_text("\n".join(log) + "\n")
    print(f"  {REPORTS / 'stage2_merge_report.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
