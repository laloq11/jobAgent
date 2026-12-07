"""pipeline/manual.py against a fake Notion repo and temp folders (no network)."""
import pytest

from jobs_agent.pipeline import ingest, manual

POSTING = """https://acme.wd5.myworkdayjobs.com/en-US/Careers/job/Ottawa/Thermal-Design-Engineer_R1?source=LinkedIn
Thermal Design Engineer
Ontario, CANADA

As a Thermal Design Engineer you will define thermal architectures and run CFD simulations.
"""


def _txt(v):
    return {"type": "rich_text", "rich_text": [{"plain_text": v}] if v else []}


def page(pid, company, role, source="adzuna", url="", notes=""):
    return {"id": pid, "properties": {
        "Company": _txt(company), "Role": {"type": "title", "title": [{"plain_text": role}]},
        "Source": {"type": "select", "select": {"name": source}},
        "url": {"type": "url", "url": url or None}, "Notes": _txt(notes)}}


class FakeRepo:
    def __init__(self):
        self.updates, self.inserts = [], []

    def update_fields(self, page_id, **fields):
        self.updates.append((page_id, fields))

    def insert(self, posting):
        self.inserts.append(posting)
        return "new-page"


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "DESCRIPTIONS_DIR", tmp_path / "descriptions")
    d = tmp_path / "manual"
    d.mkdir()
    return d


def test_parse_free_text_file(dirs):
    f = dirs / "acme_thermal-design-engineer.txt"
    f.write_text(POSTING)
    mf = manual.parse_file(f)
    assert mf.url.startswith("https://acme.wd5.myworkdayjobs.com/")
    assert mf.company == "acme"
    assert mf.roles == ["Thermal Design Engineer", "thermal design engineer"]
    assert mf.location == "Ontario, CANADA"
    g = dirs / "nounderscore.txt"
    g.write_text(POSTING)
    assert manual.parse_file(g).company == "acme"          # from the link


def test_links_board_row_by_url_and_keeps_its_notes(dirs):
    f = dirs / "whatever.txt"
    f.write_text(POSTING)
    rows = [page("p1", "ACME Corp", "Other title", url="https://acme.wd5.myworkdayjobs.com/en-US/Careers/job/Ottawa/Thermal-Design-Engineer_R1",
                 notes="created=2026-11-01 | id=7")]
    repo = FakeRepo()
    res = manual.sync(repo, rows, dirs, confirm=True)
    assert res.linked and not res.created
    assert repo.updates == [("p1", {"notes": f"created=2026-11-01 | id=7 | located on {f}"})]
    assert ingest.description_path("p1").read_text() == POSTING


def test_links_manual_row_by_file_name_and_moves_its_notes_into_the_file(dirs):
    f = dirs / "acme-gmbh_thermal-design-engineer.txt"
    f.write_text(POSTING.replace("https://", "see https://", 1).replace("acme.wd5", "other.wd5"))
    rows = [page("m1", "ACME", "Thermal Design Engineer (m/f/d)", source="manual", notes="recruiter: call Monday")]
    repo = FakeRepo()
    res = manual.sync(repo, rows, dirs, confirm=True)
    assert res.linked and not res.moved
    assert repo.updates == [("m1", {"notes": f"located on {f}"})]
    assert "--- Notes from Notion ---\nrecruiter: call Monday" in f.read_text()


def test_creates_manual_row_when_nothing_matches(dirs):
    f = dirs / "acme_thermal-design-engineer.txt"
    f.write_text(POSTING)
    repo = FakeRepo()
    res = manual.sync(repo, [page("x", "Other Co", "Accountant")], dirs, confirm=True)
    (p,) = repo.inserts
    assert (p.company, p.role, p.source, p.location) == ("acme", "Thermal Design Engineer", "manual", "Ontario, CANADA")
    assert p.notes == f"located on {f}"
    assert ingest.description_path("new-page").read_text() == POSTING
    assert res.created


def test_reports_file_without_link_or_match(dirs):
    (dirs / "acme_some-job.txt").write_text("Some job\nno link here\n")
    repo = FakeRepo()
    res = manual.sync(repo, [], dirs, confirm=True)
    assert res.unmatched and not res.no_company and not repo.inserts and not repo.updates


def test_dated_file_names(dirs):
    f = dirs / "20261207_acme_thermal-design-engineer.txt"
    f.write_text(POSTING)
    mf = manual.parse_file(f)
    assert (mf.company, mf.roles[1]) == ("acme", "thermal design engineer")
    g = dirs / "2026-12-07_thermalDesignEngineer.txt"
    g.write_text(POSTING)
    mf = manual.parse_file(g)
    assert (mf.company, mf.roles[1]) == ("acme", "thermal Design Engineer")   # company from the link
    rows = [page("p1", "ACME", "Thermal Design Engineer", source="manual")]
    h = dirs / "20261207_acme_thermalDesignEngineer.txt"
    h.write_text("Some title\nno link\n")
    assert manual.match_row(manual.parse_file(h), rows, manual.NotionKeys(rows))["id"] == "p1"


def test_file_without_company_is_left_for_the_ai(dirs):
    (dirs / "20261207_seniorSimulationEngineer.txt").write_text("Senior Simulation Engineer\nno link\n")
    (dirs / "20261208_cfdEngineer.txt").write_text("CFD Engineer\nhttps://www.linkedin.com/jobs/view/123\n")
    repo = FakeRepo()
    res = manual.sync(repo, [], dirs, confirm=True)
    assert sorted(res.no_company) == sorted(str(p) for p in dirs.iterdir())
    assert not res.unmatched and not repo.inserts and not repo.updates


def test_company_from_url_skips_job_boards():
    assert manual.company_from_url("https://www.linkedin.com/jobs/view/123") == ""
    assert manual.company_from_url("https://de.indeed.com/viewjob?jk=1") == ""
    assert manual.company_from_url("https://jobs.carrier.com/en/job/x/1") == "carrier"


def test_moves_long_notes_of_manual_row_into_file(dirs):
    rows = [page("m2", "Beta GmbH", "CFD Engineer", source="manual", url="https://beta.example/jobs/9",
                 notes="We are looking for a CFD engineer ..."),
            page("b1", "Gamma", "Engineer", source="adzuna", notes="created=2026-11-01 | id=1")]
    repo = FakeRepo()
    res = manual.sync(repo, rows, dirs, confirm=True)
    target = dirs / "beta_cfd-engineer.txt"
    assert res.moved == [f"Beta GmbH — CFD Engineer → {target.name}"]
    assert target.read_text() == "https://beta.example/jobs/9\nWe are looking for a CFD engineer ...\n"
    assert repo.updates == [("m2", {"notes": f"located on {target}"})]      # board row untouched


def test_refreshes_description_of_edited_linked_file(dirs):
    f = dirs / "acme_x.txt"
    f.write_text("new text")
    ingest.save_description("m3", "old text")
    rows = [page("m3", "ACME", "X", source="manual", notes=f"located on {f}")]
    res = manual.sync(FakeRepo(), rows, dirs, confirm=True)
    assert res.refreshed and ingest.description_path("m3").read_text() == "new text"


def test_dry_run_writes_nothing(dirs):
    f = dirs / "acme_thermal-design-engineer.txt"
    f.write_text(POSTING)
    rows = [page("m4", "Delta", "Role", source="manual", notes="pasted text")]
    repo = FakeRepo()
    res = manual.sync(repo, rows, dirs, confirm=False)
    assert res.created and res.moved
    assert not repo.updates and not repo.inserts
    assert sorted(p.name for p in dirs.iterdir()) == [f.name]
    assert not ingest.DESCRIPTIONS_DIR.exists()


def test_file_name_is_short():
    assert manual.file_name("ACME Thermal Solutions International GmbH",
                            "Senior Principal Thermal Design Engineer for Data Center Cooling (m/f/d)") \
        == "acme-thermal_senior-principal-thermal.txt"
    assert manual.file_name("Beta GmbH", "CFD Engineer") == "beta_cfd-engineer.txt"
    assert manual.file_name("", "") == "company_job.txt"
    for company, role in [("X" * 40, "Y" * 60), ("a b c d", "e f g h i")]:
        assert len(manual.file_name(company, role)) <= 15 + 1 + 25 + 4
