"""
Stage 0 deliverable figure: state legislative polarization, 1996-2022.

Panel A: every state as a faint line, Wisconsin and Illinois highlighted,
         national median in bold.
Panel B: late-1990s level vs early-2020s level, one point per state, with a
         45-degree line. Points above the line got more polarized.

Usage:
    python -I src/04_figures/fig_polarization_trends.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
PANEL = REPO / "data" / "processed" / "polarization_state_year.parquet"
OUTDIR = REPO / "reports" / "figures"

# 1993-1995 have only 21-38 of 99 possible chamber-years measured. See NOTES.md.
START_YEAR = 1996

GREY = "#C8C8C8"
INK = "#1A1A1A"
HIGHLIGHT = {"WI": "#D1495B", "IL": "#2E6F95"}


def main() -> int:
    df = pd.read_parquet(PANEL)
    df = df[(df.year >= START_YEAR) & df.polarization.notna()].copy()

    fig, (axA, axB) = plt.subplots(1, 2, figsize=(13, 5.6))

    # ---------------- Panel A ----------------
    for st, g in df.groupby("st"):
        if st in HIGHLIGHT:
            continue
        axA.plot(g.year, g.polarization, color=GREY, lw=0.8, zorder=1)

    med = df.groupby("year").polarization.median()
    axA.plot(med.index, med.values, color=INK, lw=2.6, zorder=3,
             label="national median")

    for st, color in HIGHLIGHT.items():
        g = df[df.st == st].sort_values("year")
        axA.plot(g.year, g.polarization, color=color, lw=2.4, zorder=4, label=st)
        axA.annotate(st, (g.year.iloc[-1], g.polarization.iloc[-1]),
                     xytext=(6, 0), textcoords="offset points",
                     color=color, fontweight="bold", va="center", fontsize=11)

    axA.set_title("A. Distance between party medians, by state",
                  loc="left", fontsize=12, fontweight="bold")
    axA.set_xlabel("year")
    axA.set_ylabel("polarization\n(Shor-McCarty party median distance)")
    axA.set_xlim(START_YEAR, df.year.max() + 1.6)
    axA.legend(frameon=False, loc="upper left", fontsize=9)
    axA.spines[["top", "right"]].set_visible(False)
    axA.grid(axis="y", color="#EEEEEE", lw=0.8)
    axA.set_axisbelow(True)

    # ---------------- Panel B ----------------
    early = df[df.year.between(1996, 1998)].groupby("st").polarization.mean()
    late = df[df.year.between(2020, 2022)].groupby("st").polarization.mean()
    cmp = pd.concat([early.rename("early"), late.rename("late")], axis=1).dropna()

    lo = min(cmp.early.min(), cmp.late.min()) - 0.15
    hi = max(cmp.early.max(), cmp.late.max()) + 0.15
    axB.plot([lo, hi], [lo, hi], color="#999999", lw=1, ls="--", zorder=1)
    axB.annotate("no change", (hi - 0.05, hi - 0.05), color="#999999",
                 fontsize=8, ha="right", va="bottom", rotation=45)

    rose = cmp.late > cmp.early
    axB.scatter(cmp.early[rose], cmp.late[rose], s=26, color=INK,
                zorder=3, label=f"more polarized ({rose.sum()})")
    axB.scatter(cmp.early[~rose], cmp.late[~rose], s=26, facecolor="white",
                edgecolor=INK, lw=1.1, zorder=3,
                label=f"less polarized ({(~rose).sum()})")

    label_these = set(HIGHLIGHT) | {"CA", "RI", "AZ", "CO"}
    for st in label_these & set(cmp.index):
        color = HIGHLIGHT.get(st, INK)
        axB.annotate(st, (cmp.early[st], cmp.late[st]), xytext=(6, -2),
                     textcoords="offset points", fontsize=9,
                     color=color, fontweight="bold" if st in HIGHLIGHT else "normal")
        if st in HIGHLIGHT:
            axB.scatter([cmp.early[st]], [cmp.late[st]], s=46, color=color, zorder=4)

    axB.set_title("B. Late 1990s vs early 2020s", loc="left",
                  fontsize=12, fontweight="bold")
    axB.set_xlabel("mean polarization, 1996-1998")
    axB.set_ylabel("mean polarization, 2020-2022")
    axB.set_xlim(lo, hi)
    axB.set_ylim(lo, hi)
    axB.set_aspect("equal")
    axB.legend(frameon=False, loc="lower right", fontsize=9)
    axB.spines[["top", "right"]].set_visible(False)
    axB.grid(color="#EEEEEE", lw=0.8)
    axB.set_axisbelow(True)

    fig.suptitle("State legislative polarization, 1996-2022",
                 x=0.055, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.055, 0.005,
             "Shor & McCarty (2025), Aggregate State Legislator Ideology Data, "
             "Jan 2025 update (doi:10.7910/DVN/T53FFK). State-year values average "
             "available chambers.\nNebraska is unicameral with informal party labels. "
             "Hawaii's Senate is undefined in 2017-2018 (no Republican members).",
             fontsize=7.5, color="#666666", va="bottom")
    fig.tight_layout(rect=[0, 0.045, 1, 0.945])

    OUTDIR.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUTDIR / f"stage0_polarization_trends.{ext}", dpi=200)

    # ---- numbers quoted in the writeup -----------------------------------
    print(f"states plotted: {df.st.nunique()}  years: {int(df.year.min())}-{int(df.year.max())}")
    print(f"national median polarization {int(med.index[0])}: {med.iloc[0]:.2f}")
    print(f"national median polarization {int(med.index[-1])}: {med.iloc[-1]:.2f}")
    print(f"  change: {med.iloc[-1] - med.iloc[0]:+.2f} ({(med.iloc[-1]/med.iloc[0] - 1):+.1%})")
    print(f"states more polarized: {int(rose.sum())} of {len(cmp)}")
    chg = (cmp.late - cmp.early).sort_values()
    print(f"biggest increases: {[(s, round(v,2)) for s, v in chg.tail(3).items()]}")
    print(f"biggest decreases: {[(s, round(v,2)) for s, v in chg.head(3).items()]}")
    for st in HIGHLIGHT:
        print(f"  {st}: {cmp.early[st]:.2f} -> {cmp.late[st]:.2f} ({cmp.late[st]-cmp.early[st]:+.2f})")
    print(f"\nwrote {(OUTDIR / 'stage0_polarization_trends.png').relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
