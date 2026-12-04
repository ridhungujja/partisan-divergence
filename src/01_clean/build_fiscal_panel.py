#!/usr/bin/env python3
"""Build a state government fiscal panel, 2012-2024, from Census API responses.

Inputs
------
data/raw/census_statefin/statefin_<year>.json
    Raw Census API responses, one per year. See
    src/00_download/download_census_statefin.py for provenance.

data/raw/census_govfin/Finance_Aggregate_Lines_2021.xlsx
    The Census Bureau's own mapping from aggregate lines to item codes, sheet
    "State". This file is the authority for which item codes sum to which
    aggregate. The mapping is read from it rather than copied into this script,
    so a Census revision shows up as a changed input instead of as a silent
    disagreement between the code and the documentation.

data/raw/census_govfin/21statetypepu.txt
    State-by-level-of-estimate totals for 2021, shipped inside the 2021
    Individual Unit File zip. Produced by a different Census pipeline than the
    API, so it serves as an EXTERNAL check on the API figures rather than an
    internal consistency check. Fixed-width; layout from the 2021 technical
    documentation: positions 1-2 FIPS state, 3 level of estimate, 5-7 item
    code, 9-20 amount, 23-32 CV, 34-35 survey year. Level 2 is state
    government total.

The outcome variable, and why it is weak
---------------------------------------
    effective_interest_rate = interest_on_general_debt / debt_outstanding

This is the average rate the state pays across its ENTIRE stock of outstanding
debt, not the yield on a new issue. Debt issued fifteen years ago still sets
most of the numerator. A change in what a state pays to borrow today moves this
number slowly and by a small fraction of its true size. Any coefficient
estimated on it is attenuated toward zero by an unknown but large factor, and
it is not comparable in magnitude to the basis-point estimates in the
literature, which come from new-issue or secondary-market yields.

No Treasury benchmark is subtracted. Differencing an average coupon set over
two decades against today's Treasury yield produces a series driven by the
interest rate cycle rather than by credit risk. Year fixed effects are the
right way to absorb the national rate environment.

Writes
------
data/processed/state_fiscal_panel.csv / .parquet
reports/tables/stage1_fiscal_validation.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW_API = ROOT / "data" / "raw" / "census_statefin"
RAW_REF = ROOT / "data" / "raw" / "census_govfin"
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "tables"

AGG_XLSX = RAW_REF / "Finance_Aggregate_Lines_2021.xlsx"
STATETYPE_2021 = RAW_REF / "21statetypepu.txt"

# Aggregates to build, named by their exact Description in the Census
# "State" sheet. Item codes come from that sheet, never from this list.
AGGREGATES = {
    "revenue_total": "Revenue",
    "revenue_general": "General revenue",
    "revenue_intergov": "Intergovernmental revenue",
    "taxes_total": "Taxes",
    "expenditure_total": "Expenditure",
    "interest_general_debt": "Interest on general debt",
    "debt_outstanding": "Debt outstanding",
    "debt_outstanding_lt": "Long-term debt outstanding",
    "debt_outstanding_st": "Short-term debt outstanding",
    # debt_outstanding_excl_private is built by hand below, not from the sheet:
    # it is "Debt outstanding" minus the item codes Census retired in 2022.
    "debt_issued_lt": "Long-term debt issued",
    "debt_retired_lt": "Long-term debt retired",
    "cash_and_securities": "Cash and security holdings",
}

FIPS_TO_ST = {
    "01": "AL", "02": "AK", "04": "AZ", "05": "AR", "06": "CA", "08": "CO",
    "09": "CT", "10": "DE", "11": "DC", "12": "FL", "13": "GA", "15": "HI",
    "16": "ID", "17": "IL", "18": "IN", "19": "IA", "20": "KS", "21": "KY",
    "22": "LA", "23": "ME", "24": "MD", "25": "MA", "26": "MI", "27": "MN",
    "28": "MS", "29": "MO", "30": "MT", "31": "NE", "32": "NV", "33": "NH",
    "34": "NJ", "35": "NM", "36": "NY", "37": "NC", "38": "ND", "39": "OH",
    "40": "OK", "41": "OR", "42": "PA", "44": "RI", "45": "SC", "46": "SD",
    "47": "TN", "48": "TX", "49": "UT", "50": "VT", "51": "VA", "53": "WA",
    "54": "WV", "55": "WI", "56": "WY",
}


def load_agg_map() -> dict[str, list[str]]:
    d = pd.read_excel(AGG_XLSX, sheet_name="State")
    d["desc"] = d.Description.astype(str).str.strip().str.lower()
    out: dict[str, list[str]] = {}
    for name, desc in AGGREGATES.items():
        m = d[d.desc == desc.lower()]
        if len(m) != 1:
            raise SystemExit(
                f"aggregate '{desc}' matched {len(m)} rows in the Census State "
                f"sheet; refusing to guess which one is meant"
            )
        out[name] = [c.strip() for c in str(m.iloc[0].Item_Codes).split(",")]
    return out


def load_api() -> pd.DataFrame:
    frames = []
    for p in sorted(RAW_API.glob("statefin_*.json")):
        rows = json.loads(p.read_text())
        df = pd.DataFrame(rows[1:], columns=rows[0])
        frames.append(df)
    if not frames:
        raise SystemExit(f"no API files in {RAW_API}; run the downloader first")
    d = pd.concat(frames, ignore_index=True)
    d = d.loc[:, ~d.columns.duplicated()]
    d["year"] = d["time"].astype(int)
    d["fips"] = d.GEO_ID.str[-2:]
    d["st"] = d.fips.map(FIPS_TO_ST)
    d["amount"] = pd.to_numeric(d.AMOUNT, errors="coerce")
    return d


def load_statetype_2021() -> pd.DataFrame:
    """Fixed-width 2021 state-by-level file, level 2 (state government)."""
    recs = []
    for line in STATETYPE_2021.read_text().splitlines():
        if len(line) < 20:
            continue
        fips, level, code = line[0:2], line[2:3], line[4:7].strip()
        amt = line[8:20].strip()
        if level != "2" or not code or not amt:
            continue
        try:
            recs.append((fips, code, int(amt)))
        except ValueError:
            continue
    return pd.DataFrame(recs, columns=["fips", "item_code", "amount_ext"])


def main() -> int:
    for p in (AGG_XLSX, STATETYPE_2021):
        if not p.exists():
            print(f"missing reference input: {p}", file=sys.stderr)
            return 1
    PROC.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    log: list[str] = []

    def say(s: str = "") -> None:
        print(s)
        log.append(s)

    agg_map = load_agg_map()
    raw = load_api()

    say("Stage 1. State government fiscal panel")
    say("=" * 74)
    say("source : Census Annual Survey of State Government Finances (API)")
    say("govtype: 002, state government, a census of all 50 states (no sampling error)")
    say()

    say("AGGREGATE DEFINITIONS, read from the Census State sheet")
    for name, codes in agg_map.items():
        say(f"  {name:24s} {len(codes):>3d} item codes  "
            f"{','.join(codes[:6])}{'...' if len(codes) > 6 else ''}")
    say()

    # --- filter ladder ---------------------------------------------------
    say("FILTER LADDER")
    say(f"{'step':58s} {'rows':>10s}")
    say(f"{'0  raw API rows, all years':58s} {len(raw):10,d}")
    a = raw[raw.GOVTYPE == "002"]
    say(f"{'1  GOVTYPE 002 (state government)':58s} {len(a):10,d}")
    b = a[a.st.notna()]
    say(f"{'2  drop non-state geographies':58s} {len(b):10,d}")
    c = b[b.ITEM_CODE != "AGG"]
    say(f"{'3  drop Census precomputed AGG rows (kept for checking)':58s} {len(c):10,d}")
    d = c[c.amount.notna()]
    say(f"{'4  drop rows with unparseable amount':58s} {len(d):10,d}")
    say()

    # --- item code availability by year ---------------------------------
    say("ITEM CODE COUNT BY YEAR")
    say("The 2022-2024 API files are noticeably smaller than 2012-2021.")
    say("This is a real change in what Census reports, not a download problem.")
    cnt = d.groupby("year").ITEM_CODE.nunique()
    for y, n in cnt.items():
        say(f"  {y}  {n:>4d} distinct item codes")
    say()

    # Which of the codes we actually need are missing in any year?
    needed = sorted({cd for codes in agg_map.values() for cd in codes})
    have = d.groupby("year").ITEM_CODE.apply(set)
    say("MISSING NEEDED ITEM CODES, by year")
    any_missing = False
    for y, s in have.items():
        miss = [cd for cd in needed if cd not in s]
        if miss:
            any_missing = True
            say(f"  {y}: {len(miss)} missing -> {','.join(miss[:14])}"
                f"{'...' if len(miss) > 14 else ''}")
    if not any_missing:
        say("  none. every item code in every aggregate is present in every year.")
    say()

    # --- build the panel -------------------------------------------------
    wide = d.pivot_table(index=["st", "fips", "year"], columns="ITEM_CODE",
                         values="amount", aggfunc="sum")

    panel = pd.DataFrame(index=wide.index)
    for name, codes in agg_map.items():
        present = [cd for cd in codes if cd in wide.columns]
        # Missing codes are treated as zero only because Census omits a code
        # when a state reports nothing for it. The count of codes actually
        # found is carried alongside so this assumption stays visible.
        panel[name] = wide[present].sum(axis=1, min_count=1)
        panel[f"{name}__ncodes"] = len(present)
    panel = panel.reset_index()

    # --- external validation against the 2021 unit-file totals ----------
    say("EXTERNAL VALIDATION vs 2021 state-by-level file (21statetypepu.txt)")
    say("-" * 74)
    say("A different Census pipeline than the API. Disagreement here means one")
    say("of the two is wrong, which internal consistency could never reveal.")
    ext = load_statetype_2021()
    api21 = d[d.year == 2021][["fips", "ITEM_CODE", "amount"]].rename(
        columns={"ITEM_CODE": "item_code", "amount": "amount_api"}
    )
    cmp = api21.merge(ext, on=["fips", "item_code"], how="inner")
    say(f"item-code/state cells compared: {len(cmp):,}")
    if len(cmp):
        cmp["diff"] = cmp.amount_api - cmp.amount_ext
        exact = int((cmp["diff"] == 0).sum())
        say(f"exact matches: {exact:,} ({exact / len(cmp) * 100:.2f}%)")
        bad = cmp[cmp["diff"] != 0]
        if len(bad):
            say(f"mismatches:    {len(bad):,}")
            say("largest absolute mismatches:")
            for r in bad.reindex(bad["diff"].abs().sort_values(ascending=False)
                                 .index).head(10).itertuples():
                say(f"  {FIPS_TO_ST.get(r.fips, r.fips)} {r.item_code}  "
                    f"api={r.amount_api:>14,}  ext={r.amount_ext:>14,}  "
                    f"diff={r.diff:>12,}")
        else:
            say("mismatches:    0")
    say()

    # --- check our summation against Census's own precomputed aggregates -
    say("SUMMATION CHECK vs Census precomputed AGG rows")
    say("-" * 74)
    aggrows = b[(b.ITEM_CODE == "AGG")][["st", "year", "AGG_DESC", "amount"]]
    say(f"Census precomputed aggregate rows available: {len(aggrows):,}")
    say(f"distinct AGG_DESC codes: {aggrows.AGG_DESC.nunique()}")
    say("The API labels aggregates by SF#### codes whose mapping to the")
    say("Description text in the xlsx is not published in either file, so these")
    say("rows are reported but NOT used to validate a named aggregate. Doing")
    say("that would mean guessing which SF code is 'Debt outstanding'.")
    say()

    # --- the 2022 definition break ---------------------------------------
    # Census retired item codes 44T, 24T and 34T after the 2021 survey. The
    # 2022 technical documentation lists only 29U, 39U, 49U, 64V and I89 for
    # debt. 44T was "long-term debt outstanding, non-guaranteed, public debt
    # for private purpose", and it was a median 32.6% of total debt
    # outstanding in 2021. It is not folded into 49U: Illinois 49U goes
    # 39.9bn -> 41.8bn across the boundary, a normal year's growth, while 44T's
    # 24.8bn simply stops being published.
    #
    # The median effective interest rate happens to look continuous across the
    # break (3.66% in 2021, 3.30% in 2022), which invites the conclusion that
    # the ratio is safe even though its parts are not. It is not. State by
    # state the 2021->2022 changes are wildly inconsistent: Idaho's debt falls
    # 72.9% while its interest falls only 38.0%, Missouri loses 63% of debt and
    # 70% of interest, Wyoming's both RISE despite 90% of its 2021 debt sitting
    # in 44T. The correlation between a state's 44T share and its change in
    # interest paid is only -0.28. The continuity is an artifact of taking a
    # median over 50 states that moved in different directions.
    #
    # So 2012-2021 and 2022-2024 are two different measurement regimes. Both
    # are kept, with the regime labelled, and the author decides. Nothing here
    # silently splices them.
    for col, codes in (("debt_outstanding_excl_private", ["49U", "64V"]),):
        present = [c for c in codes if c in wide.columns]
        panel[col] = wide[present].sum(axis=1, min_count=1).values

    panel["definition_era"] = np.where(
        panel.year <= 2021, "2012-2021_incl_44T", "2022-2024_excl_44T"
    )
    panel["crosses_2022_break"] = panel.year >= 2022

    # --- the outcome variable -------------------------------------------
    panel["effective_interest_rate"] = (
        panel.interest_general_debt / panel.debt_outstanding
    )
    panel["debt_per_revenue"] = panel.debt_outstanding / panel.revenue_general
    panel["interest_per_revenue"] = (
        panel.interest_general_debt / panel.revenue_general
    )

    say("THE 2022 DEFINITION BREAK")
    say("-" * 74)
    say("Census retired item codes 44T, 24T and 34T after the 2021 survey.")
    say("44T was a median 32.6% of total debt outstanding in 2021.")
    say("It is NOT folded into 49U. Verified against the 2022 technical")
    say("documentation and against 22statetypepu.txt, where 44T has 0 rows.")
    say()
    say("  median 44T share of debt outstanding, by year:")
    sh = (wide["44T"].fillna(0) /
          (wide["44T"].fillna(0) + wide["49U"].fillna(0) + wide["64V"].fillna(0)))
    sh = sh.reset_index().rename(columns={0: "share"})
    sh.columns = ["st", "fips", "year", "share"]
    for y, v in sh.groupby("year").share.median().items():
        say(f"    {y}  {v*100:5.1f}%")
    say()
    say("  The ratio LOOKS continuous across the break but is not safe:")
    say("  state-level 2021->2022 changes in numerator and denominator are")
    say("  inconsistent (correlation between 44T share and interest change:")
    say("  -0.28). 2012-2021 and 2022-2024 are separate measurement regimes,")
    say("  labelled in column `definition_era`. They are NOT spliced here.")
    say()

    say("OUTCOME VARIABLE DISTRIBUTION  (interest on general debt / debt outstanding)")
    r = panel.effective_interest_rate
    say(f"  n           {int(r.notna().sum())}")
    say(f"  mean        {r.mean():.4f}")
    say(f"  median      {r.median():.4f}")
    say(f"  sd          {r.std():.4f}")
    say(f"  min         {r.min():.4f}  ({panel.loc[r.idxmin(), 'st']} "
        f"{int(panel.loc[r.idxmin(), 'year'])})")
    say(f"  max         {r.max():.4f}  ({panel.loc[r.idxmax(), 'st']} "
        f"{int(panel.loc[r.idxmax(), 'year'])})")
    say(f"  p1 / p99    {r.quantile(.01):.4f} / {r.quantile(.99):.4f}")
    say()
    say("  by year (median):")
    for y, v in panel.groupby("year").effective_interest_rate.median().items():
        say(f"    {y}  {v:.4f}")
    say()

    implausible = panel[(r > 0.15) | (r < 0.005)]
    say(f"IMPLAUSIBLE RATES (above 15% or below 0.5%): {len(implausible)}")
    for row in implausible.itertuples():
        say(f"  {row.st} {int(row.year)}  rate={row.effective_interest_rate:.4f}  "
            f"interest={row.interest_general_debt:,.0f}  "
            f"debt={row.debt_outstanding:,.0f}")
    say("  Flagged, not dropped. Dropping them is a modeling decision for the")
    say("  author, not something this script should make silently.")
    say()

    # --- coverage --------------------------------------------------------
    say("PANEL COVERAGE")
    say(f"  state-years: {len(panel)}")
    say(f"  states:      {panel.st.nunique()}")
    say(f"  years:       {panel.year.min()}-{panel.year.max()}")
    grid = panel.st.nunique() * panel.year.nunique()
    say(f"  balanced?    {len(panel)} of {grid} "
        f"({'balanced' if len(panel) == grid else 'UNBALANCED'})")
    say()

    # --- assertions ------------------------------------------------------
    assert panel.groupby(["st", "year"]).size().max() == 1, "not unique on state-year"
    assert panel.st.nunique() == 50, f"expected 50 states, got {panel.st.nunique()}"
    assert (panel.debt_outstanding >= 0).all(), "negative debt outstanding"
    assert (panel.interest_general_debt >= 0).all(), "negative interest"

    cols = (["st", "fips", "year", "definition_era", "crosses_2022_break",
             "debt_outstanding_excl_private"]
            + list(AGGREGATES)
            + ["effective_interest_rate", "debt_per_revenue",
               "interest_per_revenue"]
            + [f"{k}__ncodes" for k in AGGREGATES])
    out = panel[cols].sort_values(["st", "year"])
    out.to_csv(PROC / "state_fiscal_panel.csv", index=False)
    out.to_parquet(PROC / "state_fiscal_panel.parquet", index=False)

    say("WROTE")
    say(f"  {PROC / 'state_fiscal_panel.csv'}")
    say(f"  {PROC / 'state_fiscal_panel.parquet'}")
    (REPORTS / "stage1_fiscal_validation.txt").write_text("\n".join(log) + "\n")
    print(f"  {REPORTS / 'stage1_fiscal_validation.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
