"""
check_claude_seals.py — Canoa
Warns (never blocks) when a file certified in `claude-certificate.txt`
has changed since Claude's review, i.e. its current CRC32 no longer
matches the one recorded at review time.

Usage:
    python carranca/tools/check_claude_seals.py
    python carranca/tools/check_claude_seals.py --coverage   # also lists the source files with no seal

Wired as a local pre-commit hook (.git/hooks/pre-commit); always exits 0.

Prior art (2026-12-15, Miguel + Claude): the idea of an audit tied to an exact version is not new:
    - cargo-vet (Mozilla): which versions of each dependency were audited, and by whom;
    - cargo-crev: signed "proofs" that someone reviewed a package, kept outside the code;
    - CODEOWNERS, `Reviewed-by:` trailers: who must review, or who did, per commit.
What this ledger adds, not seen together elsewhere (as far as we know):
    - a seal per file of the project itself (not of its dependencies), by CRC32;
    - the reviewer's model id, so it is known which AI reviewed what;
    - a stale-seal warning before each commit, when a reviewed file changes;
    - the coverage (--coverage): what was never reviewed.
Worth an experience report ("keeping track of what an AI reviewed in my code"), not a paper: a paper would
need a comparison and measurements (eg bugs found per reviewed file).

Equipe da Canoa -- 2026 + Anthropic Claude
mgd 2026-07-15
"""

import sys
import zlib
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CERTIFICATE = REPO_ROOT / ".tech-control" / "claude-certificate.txt"
SEALED_TYPES = (".py", ".j2", ".js")  # the types a review seals (CLAUDE.md, Review ledger)


def _crc32(path: Path) -> str:
    return format(zlib.crc32(path.read_bytes()) & 0xFFFFFFFF, "08x")


def main() -> int:
    if not CERTIFICATE.is_file():
        return 0

    stale: list[str] = []
    sealed: set[str] = set()
    for line_no, line in enumerate(CERTIFICATE.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        parts = [part.strip() for part in line.split("|")]
        if len(parts) not in (3, 4):  # path|date|crc32[|model_id]
            stale.append(f"line {line_no}: unexpected format [{line}]")
            continue

        rel_path, review_date, recorded_crc32 = parts[:3]
        sealed.add(rel_path)
        file_path = REPO_ROOT / rel_path
        if not file_path.is_file():
            stale.append(f"{rel_path}: certified {review_date}, file no longer exists")
        elif _crc32(file_path) != recorded_crc32:
            stale.append(f"{rel_path}: certified {review_date}, changed since then")

    if stale:
        print("[check_claude_seals] stale Claude review seal(s) found:")
        for msg in stale:
            print(f"  - {msg}")
        print("  (warning only, commit proceeds - update or remove the seal/certificate entry when convenient)")

    if "--coverage" in sys.argv[1:]:
        _print_coverage(sealed)

    return 0


def _print_coverage(sealed: set[str]) -> None:
    """The source files git tracks (SEALED_TYPES) that have no seal: never reviewed (or fixed) by Claude."""
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    sources = [f for f in tracked if f.endswith(SEALED_TYPES)]
    unsealed = [f for f in sources if f not in sealed]
    covered = len(sources) - len(unsealed)
    print(f"Claude review coverage: {covered} of {len(sources)} files sealed ({covered / max(len(sources), 1):.0%})")
    print(f"Not sealed ({len(unsealed)}):")
    for f in unsealed:
        print(f"  {f}")


if __name__ == "__main__":
    sys.exit(main())

# eof
