"""Check that contract versions agree.

Usage:
    python scripts/check_contract_versions.py                     check this repo's own files
    python scripts/check_contract_versions.py COPY_DIR SOURCE_DIR compare a read-only copy with its source

COPY_DIR and SOURCE_DIR are repo roots (for example ../fieldserve-frontend and this repo).
If COPY_DIR does not exist yet, the check is skipped. Exit code 1 means a mismatch.
Python only, no shell (rule D-006).
"""
import json
import re
import sys
from pathlib import Path

import yaml

# logical name -> places the file can live (backend layout first, then copies in other repos)
LOCATIONS = {
    "VERSION": ["contracts/VERSION"],
    "C1 openapi": ["contracts/openapi/fieldserve.v1.yaml"],
    "C2 kb chunks": ["contracts/kb_chunks.md"],
    "C3 sms-mcp": ["contracts/mcp/sms-mcp.json"],
    "C3 knowledge-mcp": ["contracts/mcp/knowledge-mcp.json"],
    "C3 calculator-mcp": ["contracts/mcp/calculator-mcp.json"],
    "C4 states": ["spec/states.yaml", "contracts/states.yaml"],
    "C5 registry": ["config/registry.yaml", "contracts/registry.yaml"],
    "C9 jobs": ["contracts/jobs.yaml"],
}


def read_version(path: Path) -> str:
    if path.name == "VERSION":
        return path.read_text(encoding="utf-8").strip()
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".md":  # a line "**Version:** 2.0.0"
        return re.search(r"\*\*Version:\*\*\s*(\S+)", text).group(1)
    if path.suffix == ".json":
        return str(json.loads(text)["version"])
    data = yaml.safe_load(text)
    if "info" in data:  # OpenAPI
        return str(data["info"]["x-contract-version"])
    return str(data["version"])


def collect(root: Path) -> dict[str, str]:
    found = {}
    for name, candidates in LOCATIONS.items():
        for rel in candidates:
            if (root / rel).is_file():
                found[name] = read_version(root / rel)
                break
    return found


def check_own(root: Path) -> list[str]:
    versions = collect(root)
    expected = versions.get("VERSION")
    if expected is None:
        return ["contracts/VERSION is missing"]
    return [f"{name}: {v} but contracts/VERSION is {expected}" for name, v in versions.items() if v != expected]


def check_copy(copy_root: Path, source_root: Path) -> list[str]:
    copy, source = collect(copy_root), collect(source_root)
    problems = []
    for name, version in copy.items():
        if name not in source:
            problems.append(f"{name}: not found in source")
        elif source[name] != version:
            problems.append(f"{name}: copy has {version}, source has {source[name]}")
    return problems


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    if len(argv) == 2:
        copy_root, source_root = Path(argv[0]), Path(argv[1])
        if not copy_root.exists():
            print(f"SKIP: no copy at {copy_root} yet")
            return 0
        problems = check_copy(copy_root, source_root)
    elif not argv:
        problems = check_own(root)
        print("SKIP copy check: no read-only copy to compare in this repo")
    else:
        print(__doc__)
        return 2
    for problem in problems:
        print("MISMATCH:", problem)
    if not problems:
        print("OK: contract versions agree")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
