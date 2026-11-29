"""Offline tests. core/config.py builds Settings() at import time, so dummy
Notion values are set before anything imports it (real env vars win)."""
import os

os.environ.setdefault("NOTION_TOKEN", "test-token")
os.environ.setdefault("NOTION_DB_ID", "test-db")

import pytest


@pytest.fixture
def notion_page():
    """Factory for a Notion row as the API returns it (only the properties the code reads)."""
    def _page(pid: str, company: str, role: str, status: str = "not_started",
              source: str = "rss", created: str = "2026-01-01T00:00:00.000Z") -> dict:
        return {"id": pid, "created_time": created, "properties": {
            "Company": {"type": "rich_text", "rich_text": [{"plain_text": company}]},
            "Role": {"type": "title", "title": [{"plain_text": role}]},
            "Status": {"type": "select", "select": {"name": status}},
            "Source": {"type": "select", "select": {"name": source}},
            "url": {"type": "url", "url": f"https://example.org/{pid}"},
        }}
    return _page
