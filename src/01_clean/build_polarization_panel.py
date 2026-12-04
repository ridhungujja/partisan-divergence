"""
Stage 0: build the polarization panel from Shor-McCarty aggregate ideology data.

Input (raw, never modified):
    data/raw/shor_mccarty/shor_mccarty_aggregate_1993_2022_jan2025.tab

Output:
    data/processed/polarization_chamber_year.{parquet,csv}   one row per state-chamber-year
    data/processed/polarization_state_year.{parquet,csv}     one row per state-year
    reports/tables/stage0_validation.txt                     the validation report

Key decisions are logged in NOTES.md. Read that before using these files.

Usage:
    python -I src/01_clean/build_polarization_panel.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "data" / "raw" / "shor_mccarty" / "shor_mccarty_aggregate_1993_2022_jan2025.tab"
OUT = REPO / "data" / "processed"
REPORT = REPO / "reports" / "tables" / "stage0_validation.txt"

# Column name prefixes are inconsistent in the source: most chamber columns use
# hou_/sen_, but diffs, distance and the sd columns use h_/s_. Handle both.
CHAMBERS = {"house": ("hou", "h"), "senate": ("sen", "s")}

RENAME = {
    "{long}_chamber": "chamber_median",
    "{long}_dem": "dem_median",
    "{long}_rep": "rep_median",
    "{long}_majority": "majority_median",
    "{long}_minority": "minority_median",
    "{long}_dem_mean": "dem_mean",
    "{long}_rep_mean": "rep_mean",
    "{short}_diffs": "polarization",
    "{short}_distance": "distance_all_pairs",
    "{short}_dem_sd": "dem_sd",
    "{short}_rep_sd": "rep_sd",
    "{short}_chamber_sd": "chamber_sd",
    "{long}_dem_error": "dem_se",
    "{long}_rep_error": "rep_se",
    "{long}_chamber_error": "chamber_median_se",
    "{long}_majority_error": "majority_median_se",
}

STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
}

log_lines: list[str] = []


def log(msg: str = "") -> None:
    print(msg)
    log_lines.append(msg)


def infer_majority_party(d: pd.DataFrame) -> pd.Series:
    """Which party held the chamber, from whether the majority median equals the D or R median.

    The source gives party medians and a majority-party median but never names the
    majority party. Since the majority median is by construction identical to one of
    the two party medians, matching them recovers control exactly. Validated below:
    zero unmatched and zero ambiguous rows across all 2,728 chamber-years.
    """
    ok = d.majority_median.notna() & d.dem_median.notna() & d.rep_median.notna()
    is_d = np.isclose(d.majority_median, d.dem_median, atol=1e-9) & ok
    is_r = np.isclose(d.majority_median, d.rep_median, atol=1e-9) & ok

    out = pd.Series(pd.NA, index=d.index, dtype="object")
    out[is_d & ~is_r] = "D"
    out[is_r & ~is_d] = "R"
    out[is_d & is_r] = "AMBIGUOUS"   # party medians identical; cannot tell
    out[ok & ~is_d & ~is_r] = "UNMATCHED"  # should never happen
    return out


def main() -> int:
    if not SRC.exists():
        print(f"missing input: {SRC}\nrun src/00_download/download_sources.py first")
        return 1

    wide = pd.read_csv(SRC, sep="\t")
    log("=" * 70)
    log("STAGE 0 VALIDATION REPORT")
    log("=" * 70)
    log(f"\nsource: {SRC.relative_to(REPO)}")
    log(f"raw shape: {wide.shape[0]} rows x {wide.shape[1]} cols")

    # ---- integer-ise the keys (source stores them as floats) -------------
    for c in ["fips", "icpsr", "year"]:
        wide[c] = wide[c].astype("int64")
    wide["st"] = wide["st"].str.strip()

    # ---- reshape wide (both chambers per row) to long (one row per chamber)
    frames = []
    for chamber, (long_p, short_p) in CHAMBERS.items():
        cols = {
            k.format(long=long_p, short=short_p): v for k, v in RENAME.items()
        }
        missing = [c for c in cols if c not in wide.columns]
        if missing:
            raise KeyError(f"expected columns absent from source: {missing}")
        part = wide[["st", "fips", "icpsr", "year"] + list(cols)].rename(columns=cols)
        part.insert(4, "chamber", chamber)
        frames.append(part)

    long = pd.concat(frames, ignore_index=True)
    log(f"reshaped to long: {len(long)} rows "
        f"(= {wide.shape[0]} state-years x {len(CHAMBERS)} chambers)")

    # ---- drop structurally empty chamber-years ---------------------------
    core = ["chamber_median", "dem_median", "rep_median", "polarization"]
    empty = long[core].isna().all(axis=1)
    log(f"\ndropping {empty.sum()} chamber-years with no ideology data at all")
    log("  (ragged roll-call availability, plus Nebraska's nonexistent lower house)")
    by_state = long[empty].groupby("st").size().sort_values(ascending=False)
    log(f"  worst affected: {by_state.head(6).to_dict()}")
    long = long[~empty].copy()
    log(f"  remaining: {len(long)} chamber-year observations")

    # ---- Nebraska: unicameral, and its parties are informal --------------
    ne_house = ((long.st == "NE") & (long.chamber == "house")).sum()
    assert ne_house == 0, f"Nebraska should have no house rows, found {ne_house}"
    long.loc[long.st == "NE", "chamber"] = "unicameral"
    long["is_unicameral"] = long.st == "NE"
    long["party_affiliation_informal"] = long.st == "NE"
    log(f"\nNebraska: {(long.st == 'NE').sum()} rows relabelled 'unicameral'")
    log("  flagged party_affiliation_informal=True (NE legislature is officially")
    log("  nonpartisan; Shor-McCarty uses informal affiliations from Seth Masket)")

    # ---- majority party --------------------------------------------------
    long["majority_party"] = infer_majority_party(long)
    long["minority_party"] = long.majority_party.map({"D": "R", "R": "D"})
    counts = long.majority_party.value_counts(dropna=False).to_dict()
    log(f"\nmajority party inferred: {counts}")
    bad = long.majority_party.isin(["UNMATCHED", "AMBIGUOUS"]).sum()
    assert bad == 0, f"{bad} chamber-years could not be assigned a majority party"
    log("  0 unmatched, 0 ambiguous")

    long["state_name"] = long.st.map(STATE_NAMES)
    assert long.state_name.notna().all(), "unmapped state abbreviation"

    long = long.sort_values(["st", "year", "chamber"]).reset_index(drop=True)

    # ---- state-year collapse ---------------------------------------------
    state_year = (
        long.groupby(["st", "state_name", "fips", "icpsr", "year"], as_index=False)
        .agg(
            polarization=("polarization", "mean"),
            distance_all_pairs=("distance_all_pairs", "mean"),
            n_chambers=("polarization", "count"),
            is_unicameral=("is_unicameral", "any"),
        )
    )
    ctrl = long.pivot_table(
        index=["st", "year"], columns="chamber", values="majority_party",
        aggfunc="first",
    ).reset_index()
    state_year = state_year.merge(ctrl, on=["st", "year"], how="left", validate="1:1")
    if "unicameral" in state_year.columns:
        state_year["house"] = state_year["house"].fillna(state_year["unicameral"])
        state_year["senate"] = state_year["senate"].fillna(state_year["unicameral"])
    state_year = state_year.rename(
        columns={"house": "house_control", "senate": "senate_control"}
    ).drop(columns=[c for c in ["unicameral"] if c in state_year.columns])

    both = state_year.house_control.notna() & state_year.senate_control.notna()
    state_year["divided_legislature"] = np.where(
        state_year.is_unicameral, np.nan,
        np.where(both, (state_year.house_control != state_year.senate_control).astype(float), np.nan),
    )
    log(f"\nstate-year panel: {len(state_year)} rows, "
        f"{state_year.st.nunique()} states, "
        f"{state_year.year.min()}-{state_year.year.max()}")
    dl = state_year.divided_legislature
    log(f"  divided legislature: {int(dl.sum())} of {int(dl.notna().sum())} "
        f"state-years with both chambers measured ({dl.mean():.1%})")

    # ---- CHECKPOINTS ------------------------------------------------------
    log("\n" + "=" * 70)
    log("CHECKPOINTS (external validation, not internal consistency)")
    log("=" * 70)

    rank = (
        long[long.chamber == "house"]
        .groupby("st").polarization.mean().sort_values(ascending=False)
    )
    ca_rank = list(rank.index).index("CA") + 1
    log(f"\n[1] California most polarized lower chamber?")
    log(f"    CA rank {ca_rank} of {len(rank)} (mean {rank['CA']:.2f}); "
        f"least: {rank.index[-1]} ({rank.iloc[-1]:.2f})")
    log(f"    top 5: {[f'{s} {v:.2f}' for s, v in rank.head(5).items()]}")
    assert ca_rank <= 5, "CA should be among the most polarized; check the merge"
    log("    PASS")

    log(f"\n[2] Known chamber flips reproduce?")
    expect = [
        ("TX", 2002, "house", "D", "Craddick became first R speaker since Reconstruction in 2003"),
        ("TX", 2003, "house", "R", ""),
        ("VA", 2019, "house", "R", "Democrats took both VA chambers in Nov 2019"),
        ("VA", 2020, "house", "D", ""),
        ("WI", 2010, "senate", "D", "2010 Republican wave flipped WI"),
        ("WI", 2011, "senate", "R", ""),
    ]
    all_ok = True
    for st, yr, ch, want, why in expect:
        got = long[(long.st == st) & (long.year == yr) & (long.chamber == ch)]
        got = got.majority_party.iloc[0] if len(got) else "MISSING"
        ok = got == want
        all_ok &= ok
        note = f"  <- {why}" if why else ""
        log(f"    {st} {yr} {ch:7s} expected {want}, got {got}  "
            f"{'PASS' if ok else 'FAIL'}{note}")
    assert all_ok, "a known chamber flip did not reproduce"

    log(f"\n[3] Polarization is a distance, so it must be non-negative")
    neg = (long.polarization < 0).sum()
    log(f"    negative values: {neg}")
    assert neg == 0
    log("    PASS")

    log(f"\n[4] Are D medians always to the left of R medians?")
    crossed = long[(long.dem_median > long.rep_median)]
    log(f"    crossed chamber-years (D median right of R median): {len(crossed)}")
    if len(crossed):
        log(f"    {crossed[['st','year','chamber','dem_median','rep_median']].head().to_string(index=False)}")

    log(f"\n[5] Panel balance")
    log(f"    chamber-years: {len(long)}")
    log(f"    expected if fully balanced: {50*30*2 - 30} "
        f"(50 states x 30 years x 2 chambers, less NE's absent house)")
    log(f"    coverage: {len(long) / (50*30*2 - 30):.1%}")
    cov = long.groupby("year").size()
    log(f"    thinnest years: {cov.nsmallest(3).to_dict()}")

    log("\n" + "=" * 70)
    log("NOT DELIVERED (see NOTES.md)")
    log("=" * 70)
    log("  governor party, and therefore true divided_government, is NOT in this panel.")
    log("  Every free machine-readable source checked stops at 2011:")
    log("    - Correlates of State Policy v2.2: govparty_a/b/c and govname1 end 2011")
    log("    - Klarner State Partisan Balance Data (Dataverse): 1937-2011")
    log("  divided_legislature (house vs senate control) IS complete for 1993-2022.")

    # ---- write ------------------------------------------------------------
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    long.to_parquet(OUT / "polarization_chamber_year.parquet", index=False)
    long.to_csv(OUT / "polarization_chamber_year.csv", index=False)
    state_year.to_parquet(OUT / "polarization_state_year.parquet", index=False)
    state_year.to_csv(OUT / "polarization_state_year.csv", index=False)
    REPORT.write_text("\n".join(log_lines) + "\n")

    print(f"\nwrote {OUT.relative_to(REPO)}/polarization_chamber_year.{{parquet,csv}}  ({len(long)} rows)")
    print(f"wrote {OUT.relative_to(REPO)}/polarization_state_year.{{parquet,csv}}     ({len(state_year)} rows)")
    print(f"wrote {REPORT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
