import importlib.util
import shutil

from tests.support import ROOT

spec = importlib.util.spec_from_file_location("check_contract_versions", ROOT / "scripts" / "check_contract_versions.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


def test_own_files_agree():
    assert checker.check_own(ROOT) == []
    assert checker.main([]) == 0


def test_skips_when_copy_does_not_exist(tmp_path):
    assert checker.main([str(tmp_path / "nope"), str(ROOT)]) == 0


def test_identical_copy_passes_and_changed_version_fails(tmp_path):
    copy = tmp_path / "fe" / "contracts"
    (copy / "openapi").mkdir(parents=True)
    shutil.copy(ROOT / "contracts" / "VERSION", copy / "VERSION")
    shutil.copy(ROOT / "contracts" / "openapi" / "fieldserve.v1.yaml", copy / "openapi")
    shutil.copy(ROOT / "spec" / "states.yaml", copy / "states.yaml")
    assert checker.main([str(tmp_path / "fe"), str(ROOT)]) == 0
    (copy / "VERSION").write_text("9.9.9", encoding="utf-8")
    assert checker.main([str(tmp_path / "fe"), str(ROOT)]) == 1
