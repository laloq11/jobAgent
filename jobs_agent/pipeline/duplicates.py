"""The same posting twice in Notion: a row added by hand (or from another source)
and a job-board row with the same normalised role and the same company
(core/dedup.py: posting_key, same_company). The company match is loose, since a
hand-typed "Infineon" or "Infineon Tehcnologies" is the board's
"Infineon Technologies AG".

- ingest: a new posting that matches any Notion row is not inserted
  (`skipped_dup`). seen.db only knows rows the pipeline inserted itself.
- close_stale: when two rows already match, the row furthest along in the
  status flow is kept (ties: the `manual` row, then the older one) and the other
  open rows are set to `closed`, so the same job is not scored or drafted twice.
"""
from jobs_agent.core.dedup import posting_key, same_company, split_key
from jobs_agent.pipeline.notify import _prop_text

OPEN_STATUSES = ["not_started", "needs_review", "approved_draft"]

# How far a row is in the flow. Rows with a status not listed here (closed,
# ignore) are never kept over a live row and never changed.
_RANK = {
    "not_started": 0, "low_fit": 0, "needs_review": 1, "approved_draft": 2,
    "drafting": 3, "write_letter": 3, "needs_final_review": 3, "ready_to_submit": 4,
    "submitted": 5, "follow_up": 5, "interview_scheduled": 5, "rejected": 5,
}


def _prop(page: dict, name: str) -> str:
    return _prop_text(page.get("properties", {}).get(name))


def row_key(page: dict) -> str | None:
    """posting_key of a Notion row; None for watch rows and generic titles."""
    if _prop(page, "Source") == "watch":
        return None
    return posting_key(_prop(page, "Company"), _prop(page, "Role"))


class NotionKeys:
    """Posting keys of the Notion rows, indexed by role."""

    def __init__(self, pages: list[dict]):
        self._by_role: dict[str, list[tuple[str, str]]] = {}
        for page in pages:
            key = row_key(page)
            if key:
                company, role = split_key(key)
                self._by_role.setdefault(role, []).append((company, page["id"]))

    def __len__(self) -> int:
        return sum(len(rows) for rows in self._by_role.values())

    def find(self, key: str | None) -> str | None:
        """Page id of the first row with the same role and a matching company."""
        if not key:
            return None
        company, role = split_key(key)
        for other, page_id in self._by_role.get(role, []):
            if same_company(company, other):
                return page_id
        return None


def keys_in_notion(pages: list[dict]) -> NotionKeys:
    return NotionKeys(pages)


def _keep_order(page: dict) -> tuple:
    return (-_RANK[_prop(page, "Status")], _prop(page, "Source") != "manual",
            page.get("created_time", ""), page["id"])


def find_duplicates(pages: list[dict]) -> dict[str, dict]:
    """Open row page id -> the row kept for the same posting."""
    # role -> groups of (company, page) whose companies match (same_company).
    by_role: dict[str, list[list[tuple[str, dict]]]] = {}
    for page in pages:
        if _prop(page, "Status") not in _RANK:
            continue
        key = row_key(page)
        if not key:
            continue
        company, role = split_key(key)
        groups = by_role.setdefault(role, [])
        for group in groups:
            if any(same_company(company, other) for other, _ in group):
                group.append((company, page))
                break
        else:
            groups.append([(company, page)])
    out: dict[str, dict] = {}
    for group in (g for groups in by_role.values() for g in groups):
        if len(group) < 2:
            continue
        rows = [page for _, page in group]
        keep = min(rows, key=_keep_order)
        for page in rows:
            if page is not keep and _prop(page, "Status") in OPEN_STATUSES:
                out[page["id"]] = keep
    return out


def describe(page: dict) -> str:
    """'Company — Role (status, source, page id)' for logs and todos."""
    return (f"{_prop(page, 'Company')} — {_prop(page, 'Role')} "
            f"({_prop(page, 'Status')}, {_prop(page, 'Source')}, page {page['id']})")
