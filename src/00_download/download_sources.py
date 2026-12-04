"""
Stage 0 downloads. Writes to data/raw/ and records a manifest with SHA256 hashes
so the raw layer is reproducible and tamper-evident.

Raw files are never edited after this runs. See NOTES.md.

Usage:
    python -I src/00_download/download_sources.py
"""

import hashlib
import json
import ssl
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import certifi

REPO = Path(__file__).resolve().parents[2]
RAW = REPO / "data" / "raw"

SOURCES = [
    {
        "key": "shor_mccarty_aggregate",
        "url": "https://dataverse.harvard.edu/api/access/datafile/10853749",
        "dest": RAW / "shor_mccarty" / "shor_mccarty_aggregate_1993_2022_jan2025.tab",
        "citation": (
            "Shor, Boris; McCarty, Nolan (2025). Aggregate State Legislator "
            "Shor-McCarty Ideology Data, January 2025 update. Harvard Dataverse, "
            "doi:10.7910/DVN/T53FFK. File: 'shor mccarty 1993-2022 state aggregate "
            "data January 2025 release.tab'"
        ),
        "notes": "Chamber-level medians and party medians, 1993-2022.",
    },
    {
        "key": "shor_mccarty_codebook",
        "url": "https://dataverse.harvard.edu/api/access/datafile/10853750",
        "dest": RAW / "shor_mccarty" / "shor_mccarty_aggregate_codebook_jan2025.pdf",
        "citation": "Codebook accompanying doi:10.7910/DVN/T53FFK",
        "notes": "Read this before trusting any column name.",
    },
    {
        "key": "correlates_state_policy",
        "url": "https://ippsr.msu.edu/sites/default/files/correlatesofstatepolicyprojectv2_2.csv",
        "dest": RAW / "correlates_state_policy" / "correlatesofstatepolicyprojectv2_2.csv",
        "citation": (
            "Jordan, Marty P. and Matt Grossmann (2020). The Correlates of State "
            "Policy Project v.2.2. East Lansing, MI: Institute for Public Policy "
            "and Social Research (IPPSR), Michigan State University."
        ),
        "notes": "Used for chamber party control and governor party.",
        # ippsr.msu.edu serves ONLY its leaf certificate and omits the Sectigo
        # intermediate that signed it. macOS curl papers over this by fetching the
        # missing cert itself; OpenSSL (and therefore Python) will not, so a plain
        # urlopen fails with CERTIFICATE_VERIFY_FAILED even though the cert is valid.
        # We supply the intermediate ourselves and keep verification fully ON.
        # This URL comes from the leaf's Authority Information Access extension:
        #   openssl s_client -connect ippsr.msu.edu:443 -servername ippsr.msu.edu \
        #     | openssl x509 -noout -text | grep -A2 "Authority Information Access"
        # If Sectigo rotates the intermediate, re-run that command for the new URL.
        "ca_issuer_url": "http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt",
    },
]


def ssl_context_for(src: dict) -> ssl.SSLContext:
    """Verifying SSL context, with a missing intermediate added if the source needs one.

    Fetching an intermediate over plain HTTP is safe: certificates are
    self-authenticating. The intermediate must still be signed by a root in the
    certifi bundle, and must still have signed the server's leaf, or the handshake
    fails. Nothing here weakens verification.
    """
    issuer_url = src.get("ca_issuer_url")
    if not issuer_url:
        return ssl.create_default_context(cafile=certifi.where())

    ca_dir = RAW / "_ca"
    ca_dir.mkdir(parents=True, exist_ok=True)
    bundle = ca_dir / f"{src['key']}_bundle.pem"

    if not bundle.exists():
        der = ca_dir / f"{src['key']}_intermediate.der"
        print(f"  [ca  ] fetching missing intermediate: {issuer_url}")
        req = urllib.request.Request(
            issuer_url, headers={"User-Agent": "academic-research-script/1.0"}
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            der.write_bytes(resp.read())

        # Sectigo serves DER; convert to PEM so it can be concatenated.
        pem = subprocess.run(
            ["openssl", "x509", "-inform", "DER", "-in", str(der)],
            capture_output=True,
            check=True,
            text=True,
        ).stdout
        bundle.write_text(Path(certifi.where()).read_text() + pem)
        print(f"  [ca  ] bundle written: {bundle.relative_to(REPO)}")

    return ssl.create_default_context(cafile=str(bundle))


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(src: dict, force: bool = False) -> dict:
    dest = src["dest"]
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists() and not force:
        print(f"  [skip] {dest.name} already present ({dest.stat().st_size:,} bytes)")
    else:
        print(f"  [get ] {src['url']}")
        req = urllib.request.Request(
            src["url"], headers={"User-Agent": "academic-research-script/1.0"}
        )
        tmp = dest.with_suffix(dest.suffix + ".part")
        ctx = ssl_context_for(src)
        with urllib.request.urlopen(req, timeout=180, context=ctx) as resp, tmp.open(
            "wb"
        ) as out:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                out.write(chunk)
        tmp.replace(dest)
        print(f"  [ok  ] {dest.name} ({dest.stat().st_size:,} bytes)")

    return {
        "key": src["key"],
        "url": src["url"],
        "path": str(dest.relative_to(REPO)),
        "bytes": dest.stat().st_size,
        "sha256": sha256(dest),
        "citation": src["citation"],
        "notes": src["notes"],
    }


def main() -> int:
    force = "--force" in sys.argv
    print(f"Downloading {len(SOURCES)} sources to {RAW.relative_to(REPO)}/")

    records = [fetch(s, force=force) for s in SOURCES]

    manifest_path = RAW / "MANIFEST.json"
    manifest = {
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sources": records,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\nManifest written: {manifest_path.relative_to(REPO)}")
    for r in records:
        print(f"  {r['key']:28s} {r['sha256'][:16]}...  {r['bytes']:>12,} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
