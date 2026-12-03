"""Where the personal files live: info/, applications/ and seen.db.

Default: data/ (git-ignored). To keep them in their own repo (e.g. a private
submodule), set `personal_dir` in data/profile/paths.yaml:
    personal_dir: jobPersonalInfo/data
Everything else (profile/, manual/, descriptions/, ...) stays in data/.
Run `python3 -m jobs_agent.core.paths` to print the resolved folders.
"""
from pathlib import Path

import yaml

DATA_DIR = Path("data")
PATHS_CONFIG = DATA_DIR / "profile" / "paths.yaml"


def personal_dir(config: Path = PATHS_CONFIG) -> Path:
    if config.exists():
        value = (yaml.safe_load(config.read_text()) or {}).get("personal_dir")
        if value:
            return Path(value)
    return DATA_DIR


PERSONAL_DIR = personal_dir()
INFO_DIR = PERSONAL_DIR / "info"
APPLICATIONS_DIR = PERSONAL_DIR / "applications"
DRAFTS_DIR = APPLICATIONS_DIR / "00_drafts"
SEEN_DB = PERSONAL_DIR / "seen.db"


if __name__ == "__main__":
    for name, path in [("personal", PERSONAL_DIR), ("info", INFO_DIR),
                       ("applications", APPLICATIONS_DIR), ("drafts", DRAFTS_DIR), ("seen_db", SEEN_DB)]:
        print(f"{name:13} {path}")
