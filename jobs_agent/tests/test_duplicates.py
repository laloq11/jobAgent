"""pipeline/duplicates.py: which of two rows for the same posting is kept / closed."""
from jobs_agent.pipeline.duplicates import find_duplicates, keys_in_notion


def test_board_row_closed_when_manual_row_is_further(notion_page):
    manual = notion_page("m", "acme", "Simulation Engineer", "submitted", "manual",
                         created="2026-01-02T00:00:00.000Z")
    board = notion_page("b", "ACME GmbH", "Simulation Engineer (m/w/d)", "approved_draft", "arbeitnow",
                        created="2026-01-01T00:00:00.000Z")
    other = notion_page("o", "ACME GmbH", "Software Engineer", "approved_draft", "arbeitnow")
    dups = find_duplicates([manual, board, other])
    assert set(dups) == {"b"} and dups["b"]["id"] == "m"


def test_open_manual_row_closed_when_board_row_has_a_draft(notion_page):
    manual = notion_page("m", "acme", "Simulation Engineer", "not_started", "manual")
    board = notion_page("b", "ACME", "Simulation Engineer", "needs_final_review", "adzuna")
    assert {k: v["id"] for k, v in find_duplicates([manual, board]).items()} == {"m": "b"}


def test_ties_keep_manual_then_older(notion_page):
    manual = notion_page("m", "acme", "Simulation Engineer", "not_started", "manual",
                         created="2026-01-05T00:00:00.000Z")
    old = notion_page("old", "ACME", "Simulation Engineer", "not_started", "rss",
                      created="2026-01-01T00:00:00.000Z")
    new = notion_page("new", "ACME", "Simulation Engineer", "not_started", "rss",
                      created="2026-01-03T00:00:00.000Z")
    assert set(find_duplicates([manual, old, new])) == {"old", "new"}
    assert set(find_duplicates([old, new])) == {"new"}


def test_rows_further_along_never_closed(notion_page):
    a = notion_page("a", "ACME", "Simulation Engineer", "submitted", "manual")
    b = notion_page("b", "ACME", "Simulation Engineer", "needs_final_review", "arbeitnow")
    c = notion_page("c", "ACME", "Simulation Engineer", "low_fit", "rss")
    assert find_duplicates([a, b, c]) == {}


def test_closed_ignore_watch_and_generic_rows_left_alone(notion_page):
    expired = notion_page("x", "ACME", "Simulation Engineer", "closed", "rss")
    repost = notion_page("y", "ACME", "Simulation Engineer", "not_started", "rss")
    w1 = notion_page("w1", "G", "[watch] G: page changed", "needs_review", "watch")
    w2 = notion_page("w2", "G", "[watch] G: page changed", "not_started", "watch")
    g1 = notion_page("g1", "TU X", "PhD Position (m/f/d)", "submitted", "manual")
    g2 = notion_page("g2", "TU X", "PhD Position (m/f/d)", "not_started", "rss")
    assert find_duplicates([expired, repost, w1, w2, g1, g2]) == {}


def test_keys_in_notion(notion_page):
    rows = [notion_page("a", "ACME GmbH", "Simulation Engineer"),
            notion_page("b", "acme", "Simulation Engineer (m/f/d)"),
            notion_page("w", "G", "[watch] G: page changed", source="watch")]
    keys = keys_in_notion(rows)
    assert len(keys) == 2
    assert keys.find("acme|simulation engineer") == "a"
    assert keys.find("acme|software engineer") is None
    assert keys.find("g|watch g page changed") is None
    assert keys.find(None) is None


def test_hand_typed_company_short_or_misspelt(notion_page):
    # A job-board row matches the hand-typed row although the company differs.
    manual = notion_page("m", "Contoso Tehcnologies", "Staff Engineer Thermal Simulation",
                         "submitted", "manual")
    short = notion_page("s", "Contoso", "Thermal Engineer", "submitted", "manual")
    board = notion_page("b", "Contoso Technologies AG", "Staff Engineer Thermal Simulation (f/m/div)",
                        "approved_draft", "bundesagentur")
    board2 = notion_page("b2", "Contoso Technologies AG", "Thermal Engineer (m/w/d)",
                         "not_started", "arbeitnow")
    other_role = notion_page("o", "Contoso Technologies AG",
                             "Senior Staff Engineer Thermal Simulation (f/m/div)",
                             "needs_review", "bundesagentur")
    dups = find_duplicates([manual, short, board, board2, other_role])
    assert {k: v["id"] for k, v in dups.items()} == {"b": "m", "b2": "s"}
    keys = keys_in_notion([manual, short])
    assert keys.find("contoso technologies|staff engineer thermal simulation") == "m"
    assert keys.find("contoso technologies|thermal engineer") == "s"


def test_different_companies_same_role_not_merged(notion_page):
    a = notion_page("a", "Siemens Energy", "Thermal Engineer", "submitted", "manual")
    b = notion_page("b", "Siemens Healthineers", "Thermal Engineer", "not_started", "rss")
    c = notion_page("c", "ACNE", "Thermal Engineer", "not_started", "rss")
    d = notion_page("d", "ACME", "Thermal Engineer", "not_started", "rss")
    assert find_duplicates([a, b, c, d]) == {}
