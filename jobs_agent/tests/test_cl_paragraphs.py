import os

from jobs_agent.scripts import cl_paragraphs as c

LETTER = r"""\documentclass{article}
\begin{document}
\textbf{Jane Doe}\\
Somewhere ~|~ \href{mailto:jane@example.com}{jane@example.com}

Dear Hiring Team,

I ported a finite volume solver from Python to C++ and then to CUDA, reaching up to 10$\times$ speedup on 250\,W cards \& more. % a comment

Kind regards,\\[2mm]
Jane
\end{document}
"""


def _write(root, rel, text, mtime):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    os.utime(p, (mtime, mtime))
    return p


def test_body_paragraph_extracted_verbatim(tmp_path):
    f = _write(tmp_path, "archive/x/cl_x.tex", LETTER, 1_000_000)
    assert c.paragraphs(f, min_words=10) == [
        "I ported a finite volume solver from Python to C++ and then to CUDA, reaching up to "
        "10× speedup on 250 W cards & more."]


def test_dedup_prefers_written_by_me_then_newest(tmp_path):
    mine = LETTER.replace(r"\begin{document}", "\\begin{document}\n% written-by: me")
    _write(tmp_path, "archive/old/cl_old.tex", LETTER, 1_000_000)
    _write(tmp_path, "archive/new/cl_new.tex", LETTER, 2_000_000)
    _write(tmp_path, "00_drafts/a/cl_a.tex", mine, 1_500_000)
    _write(tmp_path, "00_drafts/a/versions/cl_a.20261129-1000.tex", LETTER, 3_000_000)
    _write(tmp_path, "00_drafts/a/build/cl_a.tex", LETTER, 3_000_000)
    recs = c.collect(root=tmp_path, min_words=10)
    assert len(recs) == 1
    assert recs[0]["written_by_me"] is True and recs[0]["file"].endswith("cl_a.tex")


def test_newest_wins_without_marker(tmp_path):
    _write(tmp_path, "archive/old/cl_old.tex", LETTER, 1_000_000)
    _write(tmp_path, "archive/new/cl_new.tex", LETTER, 2_000_000)
    recs = c.collect(root=tmp_path, min_words=10)
    assert recs[0]["file"].endswith("cl_new.tex")
