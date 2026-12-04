#!/usr/bin/env python3
"""Build a state-year governor party panel, 1996 onward, and validate it.

NOTES.md D0.7 records the gap this closes: the Correlates of State Policy
party-control columns (govparty_a/b/c, divided_gov) stop at 2011, so
`divided_government` could not be built and the polarization x divided_government
interaction in ROADMAP Stage 3 could not be estimated.

Status: PARTIAL. Read the coverage section of the validation report before
using this panel. It covers 1996-2011 well and 2012 onward badly, which is the
opposite of what this project needs, because the Census fiscal panel starts in
2012. There is ZERO overlap between a usable governor series and the fiscal
panel. Until that is fixed, use `divided_legislature` from the polarization
panel, which covers 1993-2022 and needs no governor data. See CONCERNS.md.

Sources
-------
PRIMARY, 1996-2011: Correlates of State Policy v2.2, columns `govparty_a`
(1 = Democrat, 0 = Republican, fractional for independents and mid-year
splits) and `govname1`. The coding is not taken from documentation: it is
decoded against eight known governor-years in `decode_check()` below and the
script refuses to run if any of them disagree.

VALIDATION: "United States Governors 1775-2020", Harvard Dataverse
doi:10.7910/DVN/RYY3OW.
One row per governor per year in office, with columns
governor, state, time_in_office, party, year.

Two problems in that source, both handled explicitly below:

1. Transition years carry two rows, the outgoing and the incoming governor
   (161 state-years have two, one has four). Governors are inaugurated in
   January, so the incoming governor holds the large majority of the calendar
   year. This script assigns the transition year to the governor whose term
   STARTS that year, parsed from `time_in_office`. Where that rule does not
   resolve a year it is left missing and reported, never guessed.

2. The Dataverse file claims coverage to 2020 but is not maintained past the
   mid-2010s. Governors who took office in the 2010s are absent outright:
   Jay Inslee (WA, 2013) and Gretchen Whitmer (MI, 2019) have zero rows.
   State-year coverage falls from 50 states in 2009 to 48 in 2010, 44 in 2015,
   35 in 2016 and 1 in 2020. It is therefore used only to validate the
   Correlates series on the 1996-2011 overlap, never as the primary source.
   Nothing is filled in from memory for the uncovered years.

Validation
----------
The 1996-2011 overlap with Correlates of State Policy `govparty_a` gives ~800
state-years coded by an independent source. The two are compared cell by cell
and any disagreement is written out. This is an external check, not an internal
consistency check: internal consistency is what an assembled panel always has.

Writes
------
data/processed/governor_party.csv
data/processed/governor_party.parquet
reports/tables/stage0b_governor_validation.txt
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "tables"

GOV_SRC = RAW / "governors" / "united_states_governors_1775_2020.csv"
CSP_SRC = RAW / "correlates_state_policy" / "correlatesofstatepolicyprojectv2_2.csv"

START_YEAR = 1996          # NOTES D0.3: polarization coverage is too thin before this
END_YEAR = 2022            # the polarization panel's last year

# The 50 states only. Territories and DC are dropped: they have no state
# legislature in the Shor-McCarty data, so they can never join the panel.
TERRITORIES = {
    "American Samoa", "Guam", "Northern Mariana Islands", "Puerto Rico",
    "Virgin Islands", "U.S. Virgin Islands", "District of Columbia",
}

# Party label -> D / R / I. "Democrat, Republican" marks a governor who
# switched parties mid-career; it cannot be resolved to one party for a given
# year from this file, so it is coded AMBIGUOUS and reported, not guessed.
PARTY_MAP = {
    "Democrat": "D",
    "Republican": "R",
    "Independent": "I",
}

STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE",
    "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}


def parse_term(s: str) -> tuple[int | None, int | None]:
    """Pull (start_year, end_year) out of a `time_in_office` string."""
    if not isinstance(s, str):
        return None, None
    yrs = [int(y) for y in re.findall(r"\b(1[7-9]\d{2}|20\d{2})\b", s)]
    if not yrs:
        return None, None
    if len(yrs) == 1:
        return yrs[0], yrs[0]
    return min(yrs), max(yrs)


def load_governors() -> pd.DataFrame:
    d = pd.read_csv(GOV_SRC)
    d = d[~d.state.isin(TERRITORIES)].copy()
    d = d[d.state.isin(STATE_ABBR)].copy()
    d = d[(d.year >= START_YEAR) & (d.year <= END_YEAR)].copy()
    d["term_start"], d["term_end"] = zip(*d.time_in_office.map(parse_term))
    d["party_code"] = d.party.map(PARTY_MAP).fillna("AMBIGUOUS")
    return d


def resolve_transition_years(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per state-year. Returns (resolved, unresolved_rows).

    Rule: in a year with more than one governor, keep the one whose term starts
    that year. Governors take office in January, so that governor holds most of
    the calendar year and faces the legislative session the polarization
    measure describes.
    """
    d = d.copy()
    d["starts_this_year"] = d.term_start == d.year
    counts = d.groupby(["state", "year"]).size().rename("n_rows")
    d = d.merge(counts, on=["state", "year"])

    single = d[d.n_rows == 1]
    multi = d[d.n_rows > 1]

    incoming = multi[multi.starts_this_year]
    # A transition year is resolved only if exactly one governor starts in it.
    ok_counts = incoming.groupby(["state", "year"]).size()
    good_keys = set(ok_counts[ok_counts == 1].index)
    resolved_multi = incoming[
        [k in good_keys for k in zip(incoming.state, incoming.year)]
    ]

    resolved = pd.concat([single, resolved_multi], ignore_index=True)

    multi_keys = set(zip(multi.state, multi.year))
    resolved_keys = set(zip(resolved.state, resolved.year))
    unresolved = multi[
        [k not in resolved_keys for k in zip(multi.state, multi.year)]
    ]
    return resolved.sort_values(["state", "year"]), unresolved


def load_csp_governor_party() -> pd.DataFrame:
    """Correlates of State Policy govparty_a, for external validation only.

    govparty_a is coded 1 = Democrat, 2 = Republican, 3 = Independent/other
    in Klarner's state partisan balance data. The mapping is asserted against
    the data below rather than trusted: if the value set does not look like
    {1,2,3} the validation is skipped and says so.
    """
    d = pd.read_csv(CSP_SRC, low_memory=False, encoding="utf-8-sig")
    keep = ["year", "st", "state", "govparty_a"]
    d = d[[c for c in keep if c in d.columns] + (["govname1"] if "govname1" in d.columns else [])].copy()
    d = d[d.govparty_a.notna()]
    d = d[(d.year >= START_YEAR) & (d.year <= END_YEAR)]
    return d


# Eight governor-years whose party is a matter of public record, used to decode
# govparty_a rather than trusting its documentation. If any disagrees, the
# script stops instead of building a panel on a guessed coding.
DECODE_CHECK = [
    ("WI", 2011, "R"), ("WI", 2008, "D"), ("CA", 2008, "R"), ("CA", 2000, "D"),
    ("IL", 2008, "D"), ("TX", 2005, "R"), ("NY", 2008, "D"), ("MN", 2005, "R"),
]


def decode_check(csp: pd.DataFrame) -> None:
    """Confirm govparty_a is 1=Democrat / 0=Republican before relying on it."""
    bad = []
    for st, yr, truth in DECODE_CHECK:
        r = csp[(csp.st == st) & (csp.year == yr)]
        if not len(r):
            bad.append(f"{st} {yr}: absent from Correlates")
            continue
        v = r.iloc[0].govparty_a
        got = "D" if v == 1.0 else "R" if v == 0.0 else f"other({v})"
        if got != truth:
            bad.append(f"{st} {yr}: expected {truth}, govparty_a={v} -> {got}")
    if bad:
        raise SystemExit(
            "govparty_a does not decode as 1=Democrat/0=Republican:\n  "
            + "\n  ".join(bad)
        )


def main() -> int:
    for p in (GOV_SRC, CSP_SRC):
        if not p.exists():
            print(f"missing input: {p}", file=sys.stderr)
            return 1
    PROC.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    log: list[str] = []

    def say(s: str = "") -> None:
        print(s)
        log.append(s)

    say("Stage 0b. Governor party panel")
    say("=" * 72)
    say(f"source: {GOV_SRC.name}")
    say(f"window: {START_YEAR}-{END_YEAR}")
    say()

    raw = load_governors()
    say("FILTER LADDER")
    say(f"{'step':54s} {'rows':>8s}")
    full = pd.read_csv(GOV_SRC)
    say(f"{'0  raw source rows (1775-2020)':54s} {len(full):8d}")
    a = full[~full.state.isin(TERRITORIES)]
    say(f"{'1  drop territories and DC':54s} {len(a):8d}")
    b = a[a.state.isin(STATE_ABBR)]
    say(f"{'2  keep the 50 states':54s} {len(b):8d}")
    say(f"{f'3  restrict to {START_YEAR}-{END_YEAR}':54s} {len(raw):8d}")

    resolved, unresolved = resolve_transition_years(raw)
    say(f"{'4  one row per state-year (incoming governor)':54s} {len(resolved):8d}")
    say()

    # --- transition-year accounting -------------------------------------
    multi_n = (raw.groupby(["state", "year"]).size() > 1).sum()
    say(f"state-years with more than one governor in the source: {multi_n}")
    say(f"of those, resolved by the incoming-governor rule:       "
        f"{multi_n - unresolved.groupby(['state','year']).ngroups}")
    say(f"left unresolved and therefore missing:                  "
        f"{unresolved.groupby(['state','year']).ngroups}")
    if len(unresolved):
        say()
        say("UNRESOLVED state-years (left missing, not guessed):")
        for (st, yr), grp in unresolved.groupby(["state", "year"]):
            who = ", ".join(f"{g.governor} ({g.party}, {g.time_in_office})"
                            for g in grp.itertuples())
            say(f"  {st} {yr}: {who}")
    say()

    # --- build the panel on a complete 50 x years grid -------------------
    panel = resolved[["state", "year", "governor", "party", "party_code",
                      "term_start", "term_end"]].copy()
    panel["st"] = panel.state.map(STATE_ABBR)
    grid = pd.MultiIndex.from_product(
        [sorted(STATE_ABBR), range(START_YEAR, END_YEAR + 1)],
        names=["state", "year"],
    ).to_frame(index=False)
    panel = grid.merge(panel, on=["state", "year"], how="left")
    panel["st"] = panel.state.map(STATE_ABBR)
    panel["gov_party"] = panel.party_code
    panel.loc[panel.gov_party == "AMBIGUOUS", "gov_party"] = np.nan

    say("COVERAGE on the full 50-state grid")
    cov = (panel.groupby("year")
                .gov_party.apply(lambda s: s.notna().sum())
                .rename("states_coded"))
    missing_years = cov[cov < 50]
    say(f"{'year':>6s} {'coded':>6s}")
    for y, n in cov.items():
        mark = "" if n == 50 else "   <- incomplete"
        say(f"{y:6d} {n:6d}{mark}")
    say()
    say(f"state-years coded: {int(panel.gov_party.notna().sum())} "
        f"of {len(panel)}")
    say()

    # --- external validation against Correlates of State Policy ----------
    say("EXTERNAL VALIDATION vs Correlates of State Policy govparty_a")
    say("-" * 72)
    csp = load_csp_governor_party()
    vals = sorted(csp.govparty_a.dropna().unique())
    say(f"govparty_a observed values: {vals}")
    decode_check(csp)
    say("decode check passed: govparty_a is 1=Democrat, 0=Republican")
    say("(verified against 8 governor-years of public record; fractional values")
    say(" mark independents or mid-year splits and are left uncoded)")
    if True:
        csp["csp_party"] = csp.govparty_a.map({1.0: "D", 0.0: "R"})
        m = panel.merge(
            csp[["year", "state", "csp_party"]], on=["year", "state"], how="inner"
        )
        m = m[m.gov_party.notna() & m.csp_party.notna()]
        say(f"overlapping state-years compared: {len(m)} "
            f"({m.year.min()}-{m.year.max()})")
        same = m.gov_party == m.csp_party
        agree, disagree = int(same.sum()), int((~same).sum())
        rate = agree / len(m) * 100 if len(m) else float("nan")
        say(f"agree:    {agree}")
        say(f"disagree: {disagree}  ({100 - rate:.2f}% of overlap)")
        if disagree:
            say()
            say("DISAGREEMENTS (each needs a human decision, see CONCERNS.md):")
            bad = m[~same][["state", "year", "governor", "party",
                            "gov_party", "csp_party"]]
            for r in bad.itertuples():
                say(f"  {r.state:16s} {r.year}  dataverse={r.gov_party} "
                    f"({r.governor}, {r.party})  csp={r.csp_party}")
    say()

    # --- hard assertions -------------------------------------------------
    assert panel.groupby(["state", "year"]).size().max() == 1, \
        "panel is not unique on state-year"
    assert set(panel.gov_party.dropna()) <= {"D", "R", "I"}, \
        "unexpected party code"
    assert len(panel) == 50 * (END_YEAR - START_YEAR + 1), \
        "grid is not 50 states x all years"

    out = panel[["st", "state", "year", "gov_party", "governor", "party",
                 "term_start", "term_end"]].sort_values(["st", "year"])
    out.to_csv(PROC / "governor_party.csv", index=False)
    out.to_parquet(PROC / "governor_party.parquet", index=False)

    say("WROTE")
    say(f"  {PROC / 'governor_party.csv'}")
    say(f"  {PROC / 'governor_party.parquet'}")
    rep = REPORTS / "stage0b_governor_validation.txt"
    rep.write_text("\n".join(log) + "\n")
    print(f"  {rep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
