import os
import subprocess

ALLOWED_PREFIXES = ("contracts/", "spec/")
ALLOWED_PATHS = {
    "config/registry.yaml",
    "team/CONTRACT_LOG.md",
    "team/DECISIONS.md",
    "docs/plan/DECISIONS.md",
    "tests/contract/test_contract_files.py",
    ".github/workflows/ci.yml",
}


def is_contract_only(paths: list[str]) -> bool:
    return bool(paths) and all(
        path.startswith(ALLOWED_PREFIXES) or path in ALLOWED_PATHS for path in paths
    )


def main() -> None:
    event_name = os.environ["EVENT_NAME"]
    base_sha = os.environ.get("BASE_SHA", "")
    head_sha = os.environ["GITHUB_SHA"]
    output_path = os.environ["GITHUB_OUTPUT"]

    if not base_sha or not base_sha.strip("0"):
        contracts_only = False
    else:
        diff_range = (
            [f"{base_sha}...{head_sha}"]
            if event_name == "pull_request"
            else [base_sha, head_sha]
        )
        result = subprocess.run(
            ["git", "diff", "--name-only", *diff_range],
            check=True,
            capture_output=True,
            text=True,
        )
        contracts_only = is_contract_only(result.stdout.splitlines())

    with open(output_path, "a", encoding="utf-8") as output:
        output.write(f"contracts_only={str(contracts_only).lower()}\n")


if __name__ == "__main__":
    main()
