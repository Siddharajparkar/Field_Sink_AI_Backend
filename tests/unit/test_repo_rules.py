"""Repo rules from the plan: foundation owned by M1, no shell scripts, CI lines are single tool calls."""
import re

import yaml

from scripts.detect_contract_scope import is_contract_only
from tests.support import ROOT

M1 = "@SiddharajShirke"


def foundation_paths():
    text = (ROOT / "docs" / "FOUNDATION.md").read_text(encoding="utf-8")
    return re.findall(r"^- `([^`]+)`$", text, flags=re.MULTILINE)


def test_every_foundation_path_is_owned_by_m1_in_codeowners():
    lines = [ln.split() for ln in (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.startswith("#")]
    owners = {parts[0]: parts[1:] for parts in lines}
    for path in foundation_paths():
        assert owners.get("/" + path) == [M1], f"{path} is not owned by M1 in CODEOWNERS"


def test_no_shell_scripts_or_makefile_in_the_repo():
    bad = [p for p in ROOT.rglob("*") if ".venv" not in p.parts and ".git" not in p.parts
           and (p.suffix in {".sh", ".bat", ".ps1"} or p.name.lower() == "makefile")]
    assert not bad, bad


def test_ci_workflow_has_single_line_run_steps():
    workflow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    for job in workflow["jobs"].values():
        for step in job["steps"]:
            run = step.get("run")
            if run is not None:
                assert "\n" not in run.strip() and "&&" not in run and ";" not in run, run


def test_contract_only_scope_rejects_empty_or_application_changes():
    assert is_contract_only(["contracts/openapi/fieldserve.v1.yaml", "spec/states.yaml"])
    assert not is_contract_only([])
    assert not is_contract_only(["contracts/openapi/fieldserve.v1.yaml", "app/main.py"])
