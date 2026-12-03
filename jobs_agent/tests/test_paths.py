from pathlib import Path

from jobs_agent.core.paths import DATA_DIR, cv_templates, personal_dir


def test_default_without_config(tmp_path):
    assert personal_dir(tmp_path / "missing.yaml") == DATA_DIR


def test_default_without_key(tmp_path):
    cfg = tmp_path / "paths.yaml"
    cfg.write_text("other: 1\n")
    assert personal_dir(cfg) == DATA_DIR


def test_personal_dir_from_config(tmp_path):
    cfg = tmp_path / "paths.yaml"
    cfg.write_text("personal_dir: jobPersonalInfo/data  # private submodule\n")
    assert personal_dir(cfg) == Path("jobPersonalInfo/data")


def test_cv_templates(tmp_path):
    cfg = tmp_path / "paths.yaml"
    cfg.write_text("cv_template:\n  a: x/cv_a.tex\n  B:\n  C: x/ignored.tex\n")
    assert cv_templates(cfg) == {"A": Path("x/cv_a.tex")}
    assert cv_templates(tmp_path / "missing.yaml") == {}
