import pytest

from app.core import prompts


class Config:
    def __init__(self, files):
        self.files = files

    def get(self, key):
        return self.files


def test_config_can_point_a_prompt_at_another_file(monkeypatch, tmp_path):
    (tmp_path / "a.md").write_text("first", encoding="utf-8")
    (tmp_path / "a.v2.md").write_text("second", encoding="utf-8")
    monkeypatch.setattr(prompts, "DIR", tmp_path.resolve())
    monkeypatch.setattr(prompts, "get_config_service", lambda: Config(None))
    assert prompts.load("a.md") == "first"
    monkeypatch.setattr(prompts, "get_config_service", lambda: Config({"a.md": "a.v2.md"}))
    assert prompts.load("a.md") == "second"
    monkeypatch.setattr(prompts, "get_config_service", lambda: Config({"a.md": "../outside.md"}))
    with pytest.raises(ValueError):
        prompts.load("a.md")
