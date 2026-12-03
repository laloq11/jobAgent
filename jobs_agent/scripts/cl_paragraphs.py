"""Extract body paragraphs from past cover / motivation letters, word for word.

Used by /learn-applications to build data/info/cl_paragraph_bank.md: the text is
copied by code, so quoted paragraphs are exactly what was written.

Letters: cl_*.tex and similar under data/applications/ (build/ and versions/ skipped).
Body = text between \\begin{document} and \\end{document}, split at blank lines;
paragraphs with fewer than --min-words words (header, salutation, sign-off) are dropped.
Identical paragraphs are kept once (the newest file wins).
Order: letters marked "% written-by: me" first, then newest file first.

Usage:
  python3 -m jobs_agent.scripts.cl_paragraphs                    # JSON lines to stdout
  python3 -m jobs_agent.scripts.cl_paragraphs --min-words 30
"""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from jobs_agent.core.paths import APPLICATIONS_DIR

ROOT = APPLICATIONS_DIR
PATTERNS = ["cl_*.tex", "CL_*.tex", "CoverLetter*.tex", "cover*.tex", "Cover*.tex", "*_CoverLetter_*.tex"]
WRITTEN_BY_ME = "% written-by: me"


def letter_files(root: Path = ROOT) -> list[Path]:
    files = {p for pat in PATTERNS for p in root.rglob(pat)}
    return sorted(p for p in files if "build" not in p.parts and "versions" not in p.parts)


def _plain(tex: str) -> str:
    s = re.sub(r"(?<!\\)%.*", "", tex)                                  # comments
    s = re.sub(r"\$\\times\$", "×", s)
    s = re.sub(r"\\(?:textbf|textit|emph|underline)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\href\{[^{}]*\}\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\\\(\[[^\]]*\])?", " ", s)                            # line breaks
    s = re.sub(r"\\([&%#_$])", r"\1", s)                                # escaped characters
    s = re.sub(r"\\[,;: ]", " ", s)                                     # LaTeX spaces
    s = s.replace("~", " ").replace("--", "–")
    s = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?(\{[^{}]*\})?", "", s)      # remaining commands
    return re.sub(r"\s+", " ", s).strip()


def paragraphs(path: Path, min_words: int = 25) -> list[str]:
    tex = path.read_text(errors="ignore")
    m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", tex, re.S)
    body = m.group(1) if m else tex
    texts = (_plain(block) for block in re.split(r"\n\s*\n", body))
    return [t for t in texts if len(t.split()) >= min_words]


def collect(root: Path = ROOT, min_words: int = 25) -> list[dict]:
    best: dict[str, dict] = {}
    for f in letter_files(root):
        mine = WRITTEN_BY_ME in f.read_text(errors="ignore")
        mtime = f.stat().st_mtime
        for i, text in enumerate(paragraphs(f, min_words), 1):
            rec = {"file": str(f), "date": datetime.fromtimestamp(mtime, timezone.utc).date().isoformat(),
                   "written_by_me": mine, "paragraph": i, "words": len(text.split()), "text": text,
                   "_mtime": mtime}
            old = best.get(text)
            if old is None or (rec["written_by_me"], mtime) > (old["written_by_me"], old["_mtime"]):
                best[text] = rec
    recs = sorted(best.values(), key=lambda r: (not r["written_by_me"], -r["_mtime"], r["file"], r["paragraph"]))
    for r in recs:
        del r["_mtime"]
    return recs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-words", type=int, default=25)
    args = ap.parse_args()
    for rec in collect(min_words=args.min_words):
        print(json.dumps(rec, ensure_ascii=False))


if __name__ == "__main__":
    main()
