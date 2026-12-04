#!/usr/bin/env python3
"""Download state government finance data from the Census API, 2012-2024.

Source
------
Census Bureau, Annual Survey of State Government Finances, via the
`timeseries/govsstatefin` API endpoint.

  https://api.census.gov/data/timeseries/govsstatefin

Needs a free API key in `.env` as CENSUS_API_KEY. The endpoint returns HTTP 302
to a "Missing Key" page without one; there is no keyless mode.

Coverage, established by probing the endpoint rather than from documentation:
2012 through 2024 inclusive. 2011 and earlier return an empty body. Earlier
years exist only as per-year summary tables whose file format and column layout
change repeatedly across the 1990s and 2000s:

  https://www2.census.gov/programs-surveys/gov-finances/tables/<year>/
  https://www2.census.gov/programs-surveys/gov-finances/tables/<year>/summary-tables/

Extending the panel back to 1996 means parsing those by hand, year by year. That
is left undone tonight and recorded in CONCERNS.md, because a format-guessing
parser that silently mis-reads a column produces a panel that looks fine and is
wrong.

What is pulled
--------------
Every item code for every state, one request per year. That is 358 item codes x
50 states x 13 years. Pulling everything rather than a chosen subset costs no
extra requests and means a later change of outcome variable needs no re-download.

GOVTYPE is 002, state government only, which is what the endpoint returns for
this dataset. State government finance figures are a census of all 50 states and
carry no sampling error; the local government figures in the companion survey
are a sample and do. Nothing here uses the local figures.

Writes
------
data/raw/census_statefin/statefin_<year>.json   raw API responses, unmodified
data/raw/census_statefin/MANIFEST.json          SHA256 of each file
"""
from __future__ import annotations

import hashlib
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import certifi

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "census_statefin"
ENV = ROOT / ".env"

BASE = "https://api.census.gov/data/timeseries/govsstatefin"
YEARS = range(2012, 2025)

# GOVTYPE, AGG_DESC, CATEGORY and ITEM_CODE are flagged "required default
# displayed" in the endpoint's variables.json. Omitting them from `get` makes
# the request fail with an empty body rather than an error, which is the sort of
# silent failure worth naming in a comment.
GET_VARS = ["AMOUNT", "AMOUNT_CV", "ITEM_CODE", "AGG_DESC", "CATEGORY",
            "GOVTYPE", "GEO_ID"]

USER_AGENT = "academic-research-script/1.0"


def load_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_year(year: int, key: str, ctx: ssl.SSLContext) -> bytes:
    params = {
        "get": ",".join(GET_VARS),
        "for": "state:*",
        "time": str(year),
        "key": key,
    }
    url = f"{BASE}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=180, context=ctx) as resp:
        return resp.read()


def main() -> int:
    env = load_env(ENV)
    key = env.get("CENSUS_API_KEY") or os.environ.get("CENSUS_API_KEY", "")
    if not key:
        print(
            "No CENSUS_API_KEY.\n"
            "  Get one free at https://api.census.gov/data/key_signup.html\n"
            f"  then put it in {ENV} as CENSUS_API_KEY=...",
            file=sys.stderr,
        )
        return 2

    RAW.mkdir(parents=True, exist_ok=True)
    ctx = ssl.create_default_context(cafile=certifi.where())

    manifest: dict[str, dict] = {}
    empty: list[int] = []

    for year in YEARS:
        dest = RAW / f"statefin_{year}.json"
        if dest.exists() and dest.stat().st_size > 1000:
            print(f"{year}  cached  {dest.stat().st_size:>9,} bytes")
        else:
            try:
                body = fetch_year(year, key, ctx)
            except urllib.error.HTTPError as e:
                print(f"{year}  HTTP {e.code}  {e.reason}", file=sys.stderr)
                return 1
            if not body.strip():
                # An empty body means the year is outside coverage. Recorded,
                # not retried, and not written as an empty file.
                print(f"{year}  EMPTY (outside coverage)")
                empty.append(year)
                continue
            dest.write_bytes(body)
            print(f"{year}  fetched {len(body):>9,} bytes")
            time.sleep(0.4)

        rows = json.loads(dest.read_text())
        manifest[dest.name] = {
            "sha256": sha256(dest),
            "bytes": dest.stat().st_size,
            "rows": len(rows) - 1,
            "year": year,
        }

    if empty:
        print(f"\nyears with no data: {empty}")

    meta = {
        "source": BASE,
        "survey": "Census Bureau, Annual Survey of State Government Finances",
        "govtype": "002 (state government)",
        "get_vars": GET_VARS,
        "years_requested": list(YEARS),
        "years_with_data": sorted(m["year"] for m in manifest.values()),
        "note": (
            "State government finance figures are a complete census of the 50 "
            "states, not a sample, so they carry no sampling error. "
            "2011 and earlier are not available from this endpoint."
        ),
        "files": manifest,
    }
    (RAW / "MANIFEST.json").write_text(json.dumps(meta, indent=2) + "\n")

    total = sum(m["rows"] for m in manifest.values())
    print(f"\n{len(manifest)} files, {total:,} rows total")
    print(f"manifest: {RAW / 'MANIFEST.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
