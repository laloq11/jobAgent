"""Link jobs you found yourself (data/manual/*.txt or long Notion Notes) to their Notion rows.

Dry-run unless --confirm. Rules: jobs_agent/pipeline/manual.py.

Usage:
  python3 -m jobs_agent.scripts.manual_sync              # show what would happen
  python3 -m jobs_agent.scripts.manual_sync --confirm    # write files, Notion, descriptions
"""
import argparse
from jobs_agent.core.logging import get_logger
from jobs_agent.core.notion_repo import NotionRepo
from jobs_agent.pipeline.manual import MANUAL_DIR, sync

log = get_logger("scripts.manual_sync")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true", help="write files, Notion rows and descriptions")
    args = ap.parse_args()

    repo = NotionRepo()
    res = sync(repo, repo.query_all(), MANUAL_DIR, confirm=args.confirm)
    verb = "" if args.confirm else "would "
    for label, items in (("linked", res.linked), ("created", res.created), ("moved", res.moved),
                         ("refreshed", res.refreshed)):
        for item in items:
            log.info(f"{verb}{label}: {item}")
    for item in res.unmatched:
        log.warning(f"not linked: {item}")
    for item in res.no_company:
        log.warning(f"needs company: {item}")
    log.info(f"done | {verb}link={len(res.linked)} {verb}create={len(res.created)} "
             f"{verb}move={len(res.moved)} {verb}refresh={len(res.refreshed)} unmatched={len(res.unmatched)} "
             f"needs_company={len(res.no_company)}")


if __name__ == "__main__":
    main()
