"""Compile a .tex file with pdflatex twice and check the result.

Output goes to <tex dir>/build/.
Fails on: compile errors, a page count other than --pages, Overfull boxes.
Underfull boxes are reported as warnings and do not fail the build (wrapped skill rows
and ragged columns produce them in otherwise correct layouts).
On a wrong page count, "page_starts" lists the first line of each page, so you can see
which page overflowed (e.g. page 2 starting with a page-1 section means page 1 is too long).
The info folder (core/paths.py) is added to TEXINPUTS so files there (e.g. a photo) resolve without copying.

Usage:
  python3 -m jobs_agent.scripts.build_pdf data/applications/00_drafts/<dir>/cv_x.tex --pages 2
--pages 0 skips the page-count check (editor builds, .devcontainer/devcontainer.json).
Prints one JSON line; exit code 0 only if all checks pass.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from jobs_agent.core import paths

INFO_DIR = paths.INFO_DIR.resolve()


def _pdflatex(tex: Path, env: dict) -> int:
    cmd = ["pdflatex", "-interaction=nonstopmode", "-halt-on-error",
           "-output-directory=build", tex.name]
    return subprocess.run(cmd, cwd=tex.parent, env=env,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def _page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
    return int(m.group(1)) if m else -1


def _page_starts(pdf: Path, pages: int) -> list[str]:
    """First non-empty text line of each page (pdftotext)."""
    starts = []
    for p in range(1, pages + 1):
        out = subprocess.run(["pdftotext", "-f", str(p), "-l", str(p), "-layout", str(pdf), "-"],
                             capture_output=True, text=True).stdout
        line = next((ln.strip() for ln in out.splitlines() if ln.strip()), "")
        starts.append(re.sub(r"\s{2,}", "  ", line))
    return starts


def evaluate(rc: int, pdf_exists: bool, pages: int, log: str, required: int) -> dict:
    """Pass/fail from the pdflatex exit code, page count and log text."""
    result = {
        "compiled": rc == 0 and pdf_exists,
        "pages": pages if pdf_exists else 0,
        "overfull": re.findall(r"^Overfull .*$", log, re.MULTILINE),
        "underfull": re.findall(r"^Underfull .*$", log, re.MULTILINE),
        "errors": re.findall(r"^! .*$", log, re.MULTILINE),
    }
    pages_ok = required == 0 or result["pages"] == required
    result["ok"] = result["compiled"] and pages_ok and not result["overfull"]
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tex", type=Path)
    ap.add_argument("--pages", type=int, default=2, help="required page count (CV 2, letter 1, 0 = no check)")
    args = ap.parse_args()

    tex = args.tex.resolve()
    env = {**os.environ, "TEXINPUTS": f"{INFO_DIR}:"}
    build = tex.parent / "build"
    build.mkdir(exist_ok=True)

    rc = _pdflatex(tex, env) or _pdflatex(tex, env)
    log_file = build / f"{tex.stem}.log"
    log = log_file.read_text(errors="ignore") if log_file.exists() else ""
    pdf = build / f"{tex.stem}.pdf"

    pages = _page_count(pdf) if pdf.exists() else 0
    result = {"pdf": str(pdf), **evaluate(rc, pdf.exists(), pages, log, args.pages)}
    if result["compiled"] and pages > 0 and args.pages and pages != args.pages:
        result["page_starts"] = _page_starts(pdf, pages)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
