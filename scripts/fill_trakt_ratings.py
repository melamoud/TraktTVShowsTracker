"""
One-off: copy Trakt's community rating and vote count onto cached_media.

Most titles already have this inside raw_json (extended=full). This script
copies it onto columns the cards read. Titles with no score in that payload
stay blank unless you pass --fetch-missing, which asks Trakt once per title.

Usage (from project root, once per environment):
    python scripts/fill_trakt_ratings.py
    python scripts/fill_trakt_ratings.py --fetch-missing
"""

from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import app
from models import CachedMedia, db
from services.sync_jobs import _apply_community_rating


def _entity(raw: str | None, media_type: str) -> dict | None:
    if not raw:
        return None
    try:
        payload = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    entity = payload.get(media_type) or payload
    return entity if isinstance(entity, dict) else None


def fill_from_raw() -> tuple[int, int]:
    """Copy scores already stored in raw_json. Returns (updated, no_score)."""
    updated = 0
    no_score = 0
    ids = [row[0] for row in db.session.query(CachedMedia.id).all()]
    for start in range(0, len(ids), 500):
        chunk = ids[start:start + 500]
        rows = CachedMedia.query.filter(CachedMedia.id.in_(chunk)).all()
        for row in rows:
            entity = _entity(row.raw_json, row.media_type)
            if not entity or entity.get('rating') is None:
                no_score += 1
                continue
            before = (row.trakt_rating, row.trakt_votes)
            _apply_community_rating(row, entity)
            if (row.trakt_rating, row.trakt_votes) != before:
                updated += 1
        db.session.commit()
    return updated, no_score


def fetch_missing() -> tuple[int, int]:
    """Ask Trakt for titles that still have no community score."""
    from services import trakt_client

    missing = CachedMedia.query.filter(CachedMedia.trakt_rating.is_(None)).all()
    filled = 0
    failed = 0
    for index, row in enumerate(missing, start=1):
        try:
            summary = trakt_client.fetch_media_summary(row.media_type, row.trakt_id)
        except Exception as exc:
            failed += 1
            print(f'fetch failed {row.media_type} {row.trakt_id}: {exc}')
            if getattr(exc, 'status_code', None) == 429:
                print('stopping on Trakt rate limit')
                break
            continue
        entity = summary.get(row.media_type) if isinstance(summary, dict) else None
        entity = entity or summary
        if isinstance(entity, dict) and entity.get('rating') is not None:
            _apply_community_rating(row, entity)
            filled += 1
        if index % 25 == 0:
            db.session.commit()
            print(f'fetched {index}/{len(missing)} filled {filled} failed {failed}')
        time.sleep(0.2)
    db.session.commit()
    return filled, failed


def main() -> int:
    fetch = '--fetch-missing' in sys.argv
    with app.app_context():
        updated, no_score = fill_from_raw()
        still = CachedMedia.query.filter(CachedMedia.trakt_rating.is_(None)).count()
        print(f'copied {updated} scores from stored payloads; {still} still have none ({no_score} payloads had no rating)')
        if fetch and still:
            filled, failed = fetch_missing()
            still = CachedMedia.query.filter(CachedMedia.trakt_rating.is_(None)).count()
            print(f'fetched {filled}; failed {failed}; {still} still have none')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
