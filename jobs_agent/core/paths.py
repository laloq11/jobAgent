"""Where the personal files live: info/, applications/ and seen.db.

Default: data/ (git-ignored). To keep them in their own repo (e.g. a private
submodule), set `personal_dir` in data/profile/paths.yaml:
    personal_dir: jobPersonalInfo/data
Everything else (profile/, manual/, descriptions/, ...) stays in data/.
The CV template per track can be set there too (paths from the repo root);
an unset track uses the `CV template` row of §0 in me_ai_master.md:
    cv_template:
      A: jobPersonalInfo/data/info/my_cv_industry.tex
      B: jobPersonalInfo/data/info/my_cv_phd.tex
Run `python3 -m jobs_agent.core.paths` to print the resolved folders.
"""
from pathlib import Path

import yaml

DATA_DIR = Path("data")
PATHS_CONFIG = DATA_DIR / "profile" / "paths.yaml"


def _config(config: Path) -> dict:
    return (yaml.safe_load(config.read_text()) or {}) if config.exists() else {}


def personal_dir(config: Path = PATHS_CONFIG) -> Path:
    return Path(_config(config).get("personal_dir") or DATA_DIR)


def cv_templates(config: Path = PATHS_CONFIG) -> dict[str, Path]:
    """Track ("A" / "B") -> CV template set in paths.yaml; unset tracks are left out."""
    raw = _config(config).get("cv_template") or {}
    return {str(k).upper(): Path(v) for k, v in raw.items() if v and str(k).upper() in ("A", "B")}


PERSONAL_DIR = personal_dir()
INFO_DIR = PERSONAL_DIR / "info"
APPLICATIONS_DIR = PERSONAL_DIR / "applications"
DRAFTS_DIR = APPLICATIONS_DIR / "00_drafts"
SEEN_DB = PERSONAL_DIR / "seen.db"
CV_TEMPLATES = cv_templates()


if __name__ == "__main__":
    for name, path in [("personal", PERSONAL_DIR), ("info", INFO_DIR),
                       ("applications", APPLICATIONS_DIR), ("drafts", DRAFTS_DIR), ("seen_db", SEEN_DB)]:
        print(f"{name:13} {path}")
    for track in ("A", "B"):
        print(f"cv_template_{track} {CV_TEMPLATES.get(track, '(§0 of me_ai_master.md)')}")
