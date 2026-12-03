"""build_pdf pass/fail logic, from log text only (no pdflatex in tests)."""
from jobs_agent.scripts.build_pdf import evaluate

CLEAN = "Output written on build/cv.pdf (2 pages, 1234 bytes).\n"
UNDERFULL = "Underfull \\hbox (badness 10000) in paragraph at lines 10--10\n"
OVERFULL = "Overfull \\hbox (3.2pt too wide) in paragraph at lines 20--21\n"


def test_clean_two_pages_ok():
    assert evaluate(0, True, 2, CLEAN, 2)["ok"]


def test_underfull_is_warning_only():
    r = evaluate(0, True, 2, CLEAN + UNDERFULL, 2)
    assert r["ok"]
    assert len(r["underfull"]) == 1


def test_overfull_fails():
    r = evaluate(0, True, 2, CLEAN + OVERFULL, 2)
    assert not r["ok"]
    assert len(r["overfull"]) == 1


def test_wrong_page_count_fails():
    assert not evaluate(0, True, 3, CLEAN, 2)["ok"]
    assert evaluate(0, True, 1, CLEAN, 1)["ok"]


def test_pages_zero_skips_page_check():
    assert evaluate(0, True, 3, CLEAN, 0)["ok"]
    assert not evaluate(0, True, 3, CLEAN + OVERFULL, 0)["ok"]


def test_compile_error_fails():
    r = evaluate(1, False, 0, "! Undefined control sequence.\n", 2)
    assert not r["ok"] and not r["compiled"] and r["pages"] == 0
    assert r["errors"] == ["! Undefined control sequence."]
