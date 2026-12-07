"""Jobs you found yourself: the posting text lives in a file in data/manual/, not in Notion.

Two ways in, one result: Notion Notes says "located on data/manual/<file>.txt", and the
full text is copied to data/descriptions/<page_id>.txt, where scoring and /cv-tailoring
read it (pipeline/ingest.py: description_path).

1. A .txt file in data/manual/ (free text; the posting link anywhere in it helps):
   matched to a Notion row by link, else by file name <company>_<role>.txt (or the first
   short line as role), with the same company / role comparison as the duplicate check.
   A leading date is allowed and ignored: <date>_<company>_<role>.txt, or <date>_<role>.txt
   (company then from the employer's link, never from a job board's). camelCase roles
   are split (seniorSimulationEngineer → senior Simulation Engineer).
   No match → a new `manual` row (needs a link in the text; Notion rows need a url).
   No company → listed in `no_company`: /jobs reads the posting and renames the file
   <date>_<company>_<role>.txt (Python never guesses a company from the text).
2. A `manual` row whose Notes hold text: the text moves to data/manual/<company>_<role>.txt,
   a short name (file_name: company max 2 words, role max 3 words).

Files already linked are re-copied to data/descriptions/ when you edit them.
Only `manual` rows get their Notes replaced; other rows keep their key=value Notes and
get the marker appended, because close_stale reads those values.
"""
import re
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from jobs_agent.core.dedup import normalise, normalise_company, posting_key
from jobs_agent.core.logging import get_logger
from jobs_agent.core.models import JobPosting
from jobs_agent.pipeline import ingest
from jobs_agent.pipeline.duplicates import NotionKeys
from jobs_agent.pipeline.notify import _prop_text

log = get_logger("pipeline.manual")

MANUAL_DIR = Path("data/manual")
MARKER = "located on "
_MARKER_RE = re.compile(r"located on (\S+\.txt)")
_URL_RE = re.compile(r"https?://[^\s<>\"')\]]+")
_ATS_HOSTS = ("myworkdayjobs.com", "greenhouse.io", "lever.co", "ashbyhq.com",
              "smartrecruiters.com", "personio.de", "personio.com", "recruitee.com", "workable.com")
# Job boards: the host names the board, not the employer.
_BOARD_HOSTS = ("linkedin.com", "indeed.com", "indeed.de", "stepstone.de", "stepstone.com", "glassdoor.com",
                "glassdoor.de", "xing.com", "monster.com", "monster.de", "jobs.ch", "academicpositions.com",
                "euraxess.ec.europa.eu", "adzuna.com", "adzuna.de", "welcometothejungle.com", "otta.com")
_DATE_RE = re.compile(r"(?:19|20)\d{2}-?[01]\d-?[0-3]\d")
_CAMEL_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_HOST_SKIP = {"www", "jobs", "job", "careers", "career", "karriere", "apply", "boards", "job-boards", "en", "de"}


def _p(page: dict, name: str) -> str:
    return _prop_text(page.get("properties", {}).get(name))


def norm_url(url: str) -> str:
    """Host + path, lowercase host, no www, query, fragment or trailing slash."""
    s = urlsplit(url.strip())
    return f"{s.netloc.lower().removeprefix('www.')}{s.path.rstrip('/')}"


def first_url(text: str) -> str | None:
    m = _URL_RE.search(text)
    return m.group(0).rstrip(".,;") if m else None


def _short(words: list[str], max_words: int, max_chars: int) -> str:
    """Hyphen-joined first words, cut at a word boundary to max_chars."""
    out = []
    for w in words[:max_words]:
        if out and len("-".join(out + [w])) > max_chars:
            break
        out.append(w[:max_chars])
    return "-".join(out)


def file_name(company: str, role: str) -> str:
    """Short file name <company>_<role>.txt: company max 2 words / 15 chars (legal forms
    like GmbH dropped), role max 3 words / 25 chars. E.g. acme_thermal-design-engineer.txt"""
    c = _short(normalise_company(company).split(), 2, 15) or "company"
    r = _short(normalise(role).split(), 3, 25) or "job"
    return f"{c}_{r}.txt"


def company_from_url(url: str) -> str:
    """Employer from the link: subdomain for ATS hosts (acme.wd5.myworkdayjobs.com → acme),
    first path part for board hosts (boards.greenhouse.io/acme → acme), "" for job boards
    (linkedin.com, indeed.com, ...), else the domain."""
    s = urlsplit(url)
    host = s.netloc.lower().removeprefix("www.")
    labels = host.split(".")
    if host.endswith(_BOARD_HOSTS):
        return ""
    if host.endswith(_ATS_HOSTS):
        if labels[0] not in _HOST_SKIP:
            return labels[0]
        path = [x for x in s.path.split("/") if x]
        return path[0] if path else labels[0]
    named = [x for x in labels[:-1] if x not in _HOST_SKIP]
    return named[-1] if named else labels[0]


def _words(name_part: str) -> str:
    """File-name part to words: hyphens and camelCase become spaces."""
    return " ".join(_CAMEL_RE.sub(" ", name_part.replace("-", " ")).split())


@dataclass
class ManualFile:
    path: Path
    text: str
    url: str | None
    company: str
    roles: list[str]          # candidates: first short line, then the file-name role
    location: str


def parse_file(path: Path) -> ManualFile:
    text = path.read_text(errors="ignore")
    url = first_url(text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    content = [ln for ln in lines if not _URL_RE.fullmatch(ln)]
    parts = [x for x in path.stem.split("_") if x]
    dated = bool(parts) and _DATE_RE.fullmatch(parts[0]) is not None
    if dated:
        parts = parts[1:]
    # Undated: <company>_<role>. Dated: <date>_<company>_<role> or <date>_<role>.
    has_company = len(parts) > 1
    company = _words(parts[0]) if has_company else (company_from_url(url) if url else "")
    role_parts = parts[1:] if has_company else (parts if dated else [])
    roles = []
    if content and len(content[0]) <= 120:
        roles.append(content[0])
    if role_parts:
        roles.append(_words(" ".join(role_parts)))
    location = content[1] if len(content) > 1 and len(content[1]) <= 60 else ""
    return ManualFile(path, text, url, company, roles, location)


def match_row(mf: ManualFile, pages: list[dict], keys: NotionKeys) -> dict | None:
    if mf.url:
        wanted = norm_url(mf.url)
        for page in pages:
            if _p(page, "url") and norm_url(_p(page, "url")) == wanted:
                return page
    by_id = {page["id"]: page for page in pages}
    for role in mf.roles:
        page_id = keys.find(posting_key(mf.company, role))
        if page_id:
            return by_id.get(page_id)
    return None


@dataclass
class SyncResult:
    linked: list[str] = field(default_factory=list)
    created: list[str] = field(default_factory=list)
    moved: list[str] = field(default_factory=list)
    refreshed: list[str] = field(default_factory=list)
    unmatched: list[str] = field(default_factory=list)
    no_company: list[str] = field(default_factory=list)   # file paths: the AI adds the company


def _label(page: dict) -> str:
    return f"{_p(page, 'Company')} — {_p(page, 'Role')}"


def _unique(directory: Path, name: str, taken: set[str]) -> Path:
    path, n = directory / name, 2
    while path.exists() or str(path) in taken:
        path = directory / f"{Path(name).stem}-{n}.txt"
        n += 1
    return path


def sync(repo, pages: list[dict], manual_dir: Path = MANUAL_DIR, confirm: bool = False) -> SyncResult:
    """One pass over files and Notion rows. Writes nothing unless confirm."""
    res = SyncResult()
    linked = {}                                        # file path (as in Notes) -> page
    for page in pages:
        m = _MARKER_RE.search(_p(page, "Notes"))
        if m:
            linked[m.group(1)] = page

    # Linked files you edited since: copy the new text to data/descriptions/.
    for rel, page in linked.items():
        f = Path(rel)
        if f.exists():
            text = f.read_text(errors="ignore")
            desc = ingest.description_path(page["id"])
            if not desc.exists() or desc.read_text(errors="ignore") != text:
                res.refreshed.append(f"{f.name} → {_label(page)}")
                if confirm:
                    ingest.save_description(page["id"], text)

    # New files → link to a row, or create one.
    handled: set[str] = set()
    keys = NotionKeys(pages)
    for f in sorted(manual_dir.glob("*.txt")) if manual_dir.exists() else []:
        if str(f) in linked:
            continue
        mf = parse_file(f)
        page = match_row(mf, pages, keys)
        if page:
            handled.add(page["id"])
            notes = _p(page, "Notes")
            text = mf.text
            if _p(page, "Source") == "manual":
                if notes.strip() and not _MARKER_RE.search(notes):
                    text = f"{mf.text.rstrip()}\n\n--- Notes from Notion ---\n{notes}\n"
                new_notes = MARKER + str(f)
            else:
                new_notes = f"{notes} | {MARKER}{f}" if notes.strip() else MARKER + str(f)
            res.linked.append(f"{f.name} → {_label(page)}")
            if confirm:
                if text != mf.text:
                    f.write_text(text)
                repo.update_fields(page["id"], notes=new_notes)
                ingest.save_description(page["id"], text)
        elif mf.url and mf.company and mf.roles:
            posting = JobPosting(role=mf.roles[0], company=mf.company, url=mf.url, source="manual",
                                 location=mf.location, notes=MARKER + str(f), description=mf.text)
            res.created.append(f"{f.name} → new row: {mf.company} — {mf.roles[0]}")
            if confirm:
                page_id = repo.insert(posting)
                ingest.save_description(page_id, mf.text)
        elif not mf.company:
            res.no_company.append(str(f))
        else:
            res.unmatched.append(f"{f.name}: no matching Notion row, and no link to create one")

    # Manual rows with text in Notes → move it into a file.
    taken = set(linked)
    for page in pages:
        notes = _p(page, "Notes")
        if (page["id"] in handled or _p(page, "Source") != "manual"
                or not notes.strip() or _MARKER_RE.search(notes)):
            continue
        path = _unique(manual_dir, file_name(_p(page, "Company"), _p(page, "Role")), taken)
        taken.add(str(path))
        url = _p(page, "url")
        text = f"{url}\n{notes}\n" if url and url not in notes else f"{notes}\n"
        res.moved.append(f"{_label(page)} → {path.name}")
        if confirm:
            manual_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            repo.update_fields(page["id"], notes=MARKER + str(path))
            ingest.save_description(page["id"], text)
    return res
