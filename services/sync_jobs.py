"""
Background sync jobs: catalog refresh, user state, streaming availability alerts.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta
from typing import Iterable

from flask import Flask
from sqlalchemy.exc import IntegrityError

from models import (
    CachedMedia,
    CatalogFeedSync,
    MediaProviderAvailability,
    ReviewMarker,
    SchedulerConfig,
    User,
    UserListMembership,
    UserMediaState,
    db,
)
from services import trakt_client
from services.streaming_matcher import WATCHLIST_LIST_ID, get_hidden_list_ids
from services.tmdb_client import get_watch_providers, is_configured as tmdb_configured

logger = logging.getLogger('app')


def _parse_trakt_dt(value: str | None) -> datetime | None:
    """Parse a Trakt ISO timestamp."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace('Z', '+00:00')).replace(tzinfo=None)
    except ValueError:
        return None


def _normalize_media_url(url: str | None) -> str | None:
    """Ensure Trakt media CDN paths become absolute https URLs."""
    if not url:
        return None
    url = str(url).strip()
    if url.startswith('http://') or url.startswith('https://'):
        return url
    if url.startswith('//'):
        return 'https:' + url
    return 'https://' + url.lstrip('/')


def _extract_poster_url(entity: dict | None) -> str | None:
    """Pull a poster URL from Trakt images payload shapes."""
    if not entity:
        return None
    images = entity.get('images') or {}
    posters = images.get('poster') or images.get('posters') or images.get('thumb') or []
    if isinstance(posters, list) and posters:
        first = posters[0]
        if isinstance(first, dict):
            return _normalize_media_url(
                first.get('url') or first.get('thumb') or first.get('full')
            )
        if isinstance(first, str):
            return _normalize_media_url(first)
    return _normalize_media_url(entity.get('poster_url'))


def _ensure_local_poster(media: CachedMedia, remote_url: str | None = None) -> None:
    """
    Store poster as a locally cached URL.

    Trakt blocks browser hotlinking of media.trakt.tv — we must download.
    """
    from services.poster_cache import (
        cache_remote_poster,
        is_local_poster_url,
        local_poster_path,
        local_poster_url,
    )

    if is_local_poster_url(media.poster_url) and local_poster_path(media.media_type, media.trakt_id):
        return

    remote = remote_url or media.poster_url
    if is_local_poster_url(remote):
        remote = None
    if remote:
        remote = _normalize_media_url(remote)

    if remote:
        local = cache_remote_poster(media.media_type, media.trakt_id, remote)
        if local:
            media.poster_url = local
            db.session.commit()
            return

    # Already downloaded earlier but DB still has CDN URL.
    if local_poster_path(media.media_type, media.trakt_id):
        media.poster_url = local_poster_url(media.media_type, media.trakt_id)
        db.session.commit()


def ensure_local_poster(media: CachedMedia) -> bool:
    """
    Download a poster into local cache if this title does not have one yet.

    Alerts and the widget always load ``/cache/posters/...``. Detail view used
    to be the only place that fetched artwork, so new alerts showed a blank
    tile until someone opened the title. Returns False on HTTP 429 so callers
    can stop early.
    """
    from services.poster_cache import is_local_poster_url, local_poster_path

    if (
        media is None
        or media.media_type not in ('movie', 'show')
        or not media.trakt_id
    ):
        return True
    try:
        _ensure_local_poster(media)
        if is_local_poster_url(media.poster_url) and local_poster_path(
            media.media_type, media.trakt_id,
        ):
            return True
        if media.tmdb_id:
            from services.tmdb_client import get_poster_for_tmdb_id, is_configured
            if is_configured():
                url = get_poster_for_tmdb_id(media.media_type, media.tmdb_id)
                if url:
                    _ensure_local_poster(media, url)
    except Exception as exc:
        logger.warning(
            'Poster cache failed for %s %s: %s',
            media.media_type, media.trakt_id, exc,
        )
        if getattr(exc, 'status_code', None) == 429 or '429' in str(exc):
            return False
    return True


def enrich_media_details_for_display(
    media: CachedMedia,
    *,
    localize_posters: bool = True,
) -> bool:
    """
    Ensure overview/genres/poster exist (Trakt summary + local poster cache).

    Missing runtime is normal (Trakt often omits it) and must not trigger
    another summary fetch. ``localize_posters=False`` skips image downloads
    so a list page can render the poster URL it already has.

    Returns False when Trakt rate-limits (429) so callers can stop early.
    """
    from services.countries import country_from_raw_json
    from services.poster_cache import is_local_poster_url

    if not media.country:
        cached_country = country_from_raw_json(media.raw_json, media.media_type)
        if cached_country:
            media.country = cached_country
            db.session.commit()
            db.session.refresh(media)

    needs_summary = (
        not media.overview
        or media.genres_json in (None, '', '[]')
        or not media.country
        or not media.poster_url
    )
    if needs_summary:
        try:
            summary = trakt_client.fetch_media_summary(media.media_type, media.trakt_id)
            if summary:
                upsert_cached_media(
                    media.media_type,
                    summary,
                    listed_at=media.trakt_listed_at,
                    feed_source=media.feed_source,
                )
                db.session.commit()
                db.session.refresh(media)
                remote_poster = _extract_poster_url(summary)
                _ensure_local_poster(media, remote_poster)
        except Exception as exc:
            logger.warning('Detail enrich Trakt failed for %s: %s', media.trakt_id, exc)
            if getattr(exc, 'status_code', None) == 429 or '429' in str(exc):
                return False

    if localize_posters and media.poster_url and not is_local_poster_url(media.poster_url):
        _ensure_local_poster(media, media.poster_url)

    if localize_posters and not media.poster_url and media.tmdb_id:
        try:
            from services.tmdb_client import get_poster_for_tmdb_id, is_configured
            if is_configured():
                url = get_poster_for_tmdb_id(media.media_type, media.tmdb_id)
                if url:
                    _ensure_local_poster(media, url)
        except Exception as exc:
            logger.warning('Detail enrich TMDB poster failed for %s: %s', media.trakt_id, exc)
    attach_external_ratings([media], max_fetches=1)
    return True


def enrich_media_list_for_display(
    items: list[CachedMedia],
    max_fetches: int = 25,
    *,
    localize_posters: bool = True,
) -> list[CachedMedia]:
    """
    Fill overview/genres/poster for a visible catalog page.

    Trakt /updates only returns stubs; without this the Latest list has
    titles and dates but no description or artwork.
    """
    from services.poster_cache import is_local_poster_url

    fetches = 0
    for media in items:
        # Remote poster URLs are already displayable. Do not spend a Trakt
        # call, or this request, on a title that only lacks runtime or a
        # local image file.
        needs = (
            not media.overview
            or media.genres_json in (None, '', '[]')
            or not media.country
            or not media.poster_url
        )
        if not needs:
            continue
        if fetches >= max_fetches:
            # Best-effort: migrate CDN URL already on the row into local cache.
            if media.poster_url and not is_local_poster_url(media.poster_url):
                try:
                    _ensure_local_poster(media, media.poster_url)
                except Exception:
                    pass
            continue
        fetches += 1
        ok = enrich_media_details_for_display(media, localize_posters=localize_posters)
        if not ok:
            logger.warning('Stopping list enrich early (Trakt rate limit)')
            break
    attach_external_ratings(items, max_fetches=max_fetches)
    return items


def _score_text(value, places: int) -> str:
    num = round(float(value), places)
    return f'{num:.{places}f}'.rstrip('0').rstrip('.')


def _apply_external_ratings(row: CachedMedia, data: dict | None) -> None:
    """Keep the IMDb score from a ratings payload. Other sources are ignored.

    Trakt's own score in that payload updates the star percent. A title with
    no IMDb score stores an empty object so the page does not ask again.
    """
    data = data if isinstance(data, dict) else {}
    trakt = data.get('trakt') if isinstance(data.get('trakt'), dict) else None
    if trakt and trakt.get('rating') is not None:
        _apply_community_rating(row, trakt)
    compact: dict = {}
    imdb = data.get('imdb') if isinstance(data.get('imdb'), dict) else None
    if imdb and imdb.get('rating') is not None:
        compact['imdb'] = _score_text(imdb['rating'], 1)
    row.ratings_json = json.dumps(compact, separators=(',', ':'))
    row.ratings_fetched_at = datetime.utcnow()


def attach_external_ratings(items: list[CachedMedia], max_fetches: int = 25) -> bool:
    """Fill official scores for the cards on this page. Skipped under tests.

    Returns False when Trakt rate-limits so the caller can stop.
    """
    from flask import current_app

    if current_app.config.get('TESTING'):
        return True
    pending: list[tuple[int, str, int]] = []
    by_id: dict[int, CachedMedia] = {}
    for media in items:
        if media is None or not getattr(media, 'id', None) or media.ratings_fetched_at:
            continue
        if media.id in by_id:
            continue
        by_id[media.id] = media
        pending.append((media.id, media.media_type, int(media.trakt_id)))
        if len(pending) >= max(0, max_fetches):
            break
    if not pending:
        return True
    app = current_app._get_current_object()

    def _load(job: tuple[int, str, int]):
        media_id, media_type, trakt_id = job
        with app.app_context():
            try:
                data = trakt_client.api_request(
                    'GET',
                    f'/{media_type}s/{trakt_id}/ratings',
                    params={'extended': 'all'},
                )
                return media_id, data, None
            except Exception as exc:
                return media_id, None, exc

    from concurrent.futures import ThreadPoolExecutor

    limited = False
    workers = min(5, len(pending))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for media_id, data, exc in pool.map(_load, pending):
            row = by_id.get(media_id)
            if row is None:
                continue
            if exc is not None:
                status = getattr(exc, 'status_code', None)
                if status == 429 or '429' in str(exc):
                    limited = True
                    continue
                if status == 404:
                    _apply_external_ratings(row, {})
                else:
                    logger.warning(
                        'Ratings fetch failed for %s %s: %s',
                        row.media_type, row.trakt_id, exc,
                    )
                continue
            _apply_external_ratings(row, data if isinstance(data, dict) else {})
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.warning('Could not store external ratings')
        return not limited
    return not limited


def _apply_community_rating(row: CachedMedia, entity: dict) -> None:
    """Copy Trakt's community score when the payload includes it.

    A later stub that omits ``rating`` must not wipe a score we already stored.
    """
    if not isinstance(entity, dict) or entity.get('rating') is None:
        return
    try:
        row.trakt_rating = round(float(entity['rating']), 3)
    except (TypeError, ValueError):
        return
    if entity.get('votes') is None:
        return
    try:
        row.trakt_votes = int(entity['votes'])
    except (TypeError, ValueError):
        pass


def upsert_cached_media(
    media_type: str,
    item: dict,
    listed_at: datetime | None = None,
    feed_source: str | None = None,
    release_date: date | None = None,
) -> CachedMedia | None:
    """Insert or update a CachedMedia row from a Trakt calendar/summary payload."""
    entity = item.get(media_type) or item
    ids = entity.get('ids') or {}
    trakt_id = ids.get('trakt')
    if not trakt_id:
        return None

    row = CachedMedia.query.filter_by(media_type=media_type, trakt_id=trakt_id).first()
    if not row:
        row = CachedMedia(media_type=media_type, trakt_id=trakt_id, title=entity.get('title') or 'Untitled')
        db.session.add(row)

    row.slug = ids.get('slug') or row.slug
    row.title = entity.get('title') or row.title
    row.year = entity.get('year') or row.year
    row.overview = entity.get('overview') or row.overview
    row.runtime = entity.get('runtime') or row.runtime
    row.network = entity.get('network') or row.network
    from services.countries import country_from_payload
    country = country_from_payload(item, media_type)
    if country:
        row.country = country
    if entity.get('genres') is not None:
        row.genres_json = json.dumps(entity.get('genres') or [])
    row.imdb_id = ids.get('imdb') or row.imdb_id
    _apply_community_rating(row, entity)
    row.tmdb_id = ids.get('tmdb') or row.tmdb_id
    row.tvdb_id = ids.get('tvdb') or row.tvdb_id
    row.trailer_url = entity.get('trailer') or row.trailer_url
    row.homepage = entity.get('homepage') or row.homepage

    poster = _extract_poster_url(entity) or _extract_poster_url(item)
    if poster:
        # Keep CDN URL temporarily; enrich step downloads into local cache.
        # Do not overwrite an already-local cached poster with a CDN link.
        from services.poster_cache import is_local_poster_url
        if not is_local_poster_url(row.poster_url):
            row.poster_url = poster

    released = release_date
    if not released:
        if media_type == 'show':
            # Calendar entries carry the EPISODE's first_aired at item level —
            # stamping that on the show row would make released_at chase the
            # latest episode and fire a bogus "Released" alert per episode.
            raw_released = entity.get('released') or entity.get('first_aired')
        else:
            raw_released = (
                item.get('released')
                or entity.get('released')
                or item.get('first_aired')
                or entity.get('first_aired')
            )
        if raw_released:
            try:
                released = date.fromisoformat(str(raw_released)[:10])
            except ValueError:
                released = None
    if released:
        if media_type == 'show':
            # A show premiere never moves later — only accept earlier dates.
            # This also self-heals rows already polluted with episode dates.
            if row.released_at is None or released < row.released_at:
                row.released_at = released
        else:
            row.released_at = released

    incoming_catalog = feed_source == 'trakt_db_updates'
    existing_catalog = row.feed_source == 'trakt_db_updates'
    is_catalog = incoming_catalog or existing_catalog
    is_updates_payload = bool(item.get('updated_at'))

    candidate_listed = listed_at
    # Theatrical / premiere dates are NOT Latest sort keys. Using them pins
    # unreleased 2026 titles at the top and hides real Trakt DB updates.
    if not candidate_listed and not is_catalog and released:
        candidate_listed = datetime.combine(released, datetime.min.time())
    if not candidate_listed:
        candidate_listed = _parse_trakt_dt(item.get('updated_at')) or _parse_trakt_dt(
            entity.get('updated_at')
        )
    now_cap = datetime.utcnow() + timedelta(hours=12)
    if incoming_catalog:
        if listed_at is not None and listed_at <= now_cap:
            row.trakt_listed_at = listed_at
        elif listed_at is not None and listed_at > now_cap:
            parsed = _parse_trakt_dt(item.get('updated_at')) or _parse_trakt_dt(
                entity.get('updated_at')
            )
            if parsed and parsed <= now_cap:
                row.trakt_listed_at = parsed
        elif candidate_listed and candidate_listed <= now_cap and (
            not row.trakt_listed_at or candidate_listed > row.trakt_listed_at
        ):
            row.trakt_listed_at = candidate_listed
    elif existing_catalog:
        # Watchlist / list / summary upserts must not rewrite Latest's sort key.
        pass
    elif candidate_listed and (
        not row.trakt_listed_at or candidate_listed > row.trakt_listed_at
    ):
        row.trakt_listed_at = candidate_listed

    if not row.trakt_listed_at:
        row.trakt_listed_at = datetime.utcnow()

    if feed_source:
        row.feed_source = feed_source

    # Keep /updates JSON (has updated_at) so later repairs and syncs can use it.
    if is_updates_payload or not existing_catalog:
        row.raw_json = json.dumps(item)[:20000]
    row.updated_at = datetime.utcnow()
    return row


# Trakt /updates rejects dates older than ~30 days; stay inside with margin.
UPDATES_WINDOW_DAYS = 28
# Same page size as fetch_updates_pages. Probe used to use limit=1, which made
# page_count ≈ item count and Newest refresh asked for a page that does not exist.
UPDATES_FETCH_LIMIT = 100
# ~100× inflated page_count from the old limit=1 probe (e.g. 137k "pages").
MAX_UPDATES_PAGES = 5000
# One newest page only — older pages load when the user pages back.
INITIAL_BOOTSTRAP_PAGES = 1
NEWEST_REFRESH_MIN_INTERVAL = timedelta(minutes=15)


def _updates_start_date(days_back: int = UPDATES_WINDOW_DAYS) -> str:
    """ISO date for Trakt /updates window (clamped to a safe ~28-day max)."""
    days_back = max(1, min(int(days_back), UPDATES_WINDOW_DAYS))
    return (date.today() - timedelta(days=days_back)).isoformat()


def _updates_page_count(meta: dict) -> int:
    """Page count for limit=100 fetches, even if the probe used another limit."""
    item_count = int(meta.get('item_count') or 0)
    fetch_limit = UPDATES_FETCH_LIMIT
    if item_count > 0:
        pages = max(1, (item_count + fetch_limit - 1) // fetch_limit)
    else:
        pages = max(1, int(meta.get('page_count') or 1))
        probe_limit = int(meta.get('limit') or fetch_limit)
        if probe_limit != fetch_limit:
            pages = max(1, (pages * probe_limit + fetch_limit - 1) // fetch_limit)
    return min(pages, MAX_UPDATES_PAGES)


def _item_trakt_id(item: dict, media_type: str) -> int | None:
    """Extract trakt id from an /updates list entry."""
    entity = item.get(media_type) or item
    tid = (entity.get('ids') or {}).get('trakt')
    return int(tid) if tid else None


def _upsert_update_items(media_type: str, items: list) -> int:
    """Upsert /updates payload rows into CachedMedia; return count touched."""
    count = 0
    for item in items or []:
        listed_at = _parse_trakt_dt(item.get('updated_at'))
        row = upsert_cached_media(
            media_type,
            item,
            listed_at=listed_at,
            feed_source='trakt_db_updates',
        )
        if row:
            # For catalog updates, the API's updated_at is the authoritative sort
            # time. Never let a previously cached release date or older listed_at
            # keep the row at the top of Latest with a future/stale date.
            if listed_at:
                row.trakt_listed_at = listed_at
            count += 1
    return count


def _get_feed_sync(media_type: str) -> CatalogFeedSync | None:
    """Return catalog feed sync cursor for media type."""
    return db.session.get(CatalogFeedSync, media_type)


def _save_feed_sync(
    media_type: str,
    start_date: str,
    page_count: int,
    oldest_fetched_page: int | None,
    newest_fetched_page: int | None,
    *,
    bootstrapped: bool = False,
) -> CatalogFeedSync:
    """Create or update the lazy-sync cursor."""
    row = _get_feed_sync(media_type)
    if not row:
        row = CatalogFeedSync(media_type=media_type, start_date=start_date)
        db.session.add(row)
    row.start_date = start_date
    page_count = max(1, int(page_count or 1))
    if newest_fetched_page is not None:
        newest_fetched_page = max(1, min(int(newest_fetched_page), page_count))
    if oldest_fetched_page is not None:
        oldest_fetched_page = max(1, min(int(oldest_fetched_page), page_count))
    row.page_count = page_count
    row.oldest_fetched_page = oldest_fetched_page
    row.newest_fetched_page = newest_fetched_page
    row.updated_at = datetime.utcnow()
    if bootstrapped:
        row.bootstrapped_at = datetime.utcnow()
    return row


def feed_count(media_type: str) -> int:
    """Cached Latest-feed title count."""
    return CachedMedia.query.filter_by(
        media_type=media_type, feed_source='trakt_db_updates'
    ).count()


def catalog_has_more_older(media_type: str) -> bool:
    """True if older Trakt /updates pages remain unfetched in the current window."""
    row = _get_feed_sync(media_type)
    if not row or row.oldest_fetched_page is None:
        return False
    return int(row.oldest_fetched_page) > 1


def _should_refresh_newest(media_type: str) -> bool:
    """Throttle newest-page refreshes so Latest clicks do not hammer Trakt."""
    from services.trakt_cache import get_trakt_read_cache_ttl
    row = _get_feed_sync(media_type)
    if not row or not row.updated_at:
        return True
    return (datetime.utcnow() - row.updated_at) >= get_trakt_read_cache_ttl()


def reconcile_feed_cursor(media_type: str, days_back: int = UPDATES_WINDOW_DAYS) -> CatalogFeedSync | None:
    """
    Fix cursors that incorrectly claim the full window was fetched.

    A bad migration set oldest_fetched_page=1 / page_count=1 while local cache
    only held today's newest updates — blocking lazy older loads forever.
    """
    start = _updates_start_date(days_back)
    cursor = _get_feed_sync(media_type)
    # Fast path: cursor already looks like an in-progress / valid lazy window.
    # Skip if page_count is the old limit=1 probe leftover (~item count).
    if (
        cursor
        and cursor.bootstrapped_at
        and cursor.start_date == start
        and 10 < int(cursor.page_count or 0) <= MAX_UPDATES_PAGES
        and int(cursor.oldest_fetched_page or 0) > 1
        and int(cursor.newest_fetched_page or 0) <= int(cursor.page_count or 0)
    ):
        return cursor

    try:
        meta = trakt_client.probe_updates_pagination(media_type, start)
    except Exception as exc:
        logger.warning('Feed cursor probe failed for %s: %s', media_type, exc)
        return cursor

    real_pages = _updates_page_count(meta)
    if not cursor:
        row = _save_feed_sync(
            media_type,
            start,
            real_pages,
            oldest_fetched_page=real_pages,
            newest_fetched_page=real_pages,
            bootstrapped=True,
        )
        db.session.commit()
        return row

    broken = (
        cursor.start_date != start
        or int(cursor.page_count or 0) > MAX_UPDATES_PAGES
        or int(cursor.newest_fetched_page or 0) > int(cursor.page_count or 0)
        or int(cursor.page_count or 0) < max(2, min(real_pages, 50))
        or (
            int(cursor.oldest_fetched_page or 0) <= 1
            and real_pages > 1
        )
    )
    if not broken and int(cursor.page_count or 0) >= real_pages:
        return cursor

    newest = real_pages
    if cursor.newest_fetched_page and cursor.start_date == start:
        newest = max(int(cursor.newest_fetched_page), real_pages)
    if cursor.oldest_fetched_page and cursor.start_date == start and int(cursor.oldest_fetched_page) > 1:
        oldest = min(int(cursor.oldest_fetched_page), real_pages)
    else:
        # Re-open lazy older walk from the newest edge (do not pretend page 1 is done).
        oldest = real_pages

    logger.info(
        'Reconciling %s feed cursor: page_count %s->%s oldest %s->%s',
        media_type, cursor.page_count, real_pages, cursor.oldest_fetched_page, oldest,
    )
    row = _save_feed_sync(
        media_type,
        start,
        real_pages,
        oldest_fetched_page=oldest,
        newest_fetched_page=newest,
        bootstrapped=True,
    )
    db.session.commit()
    return row


def sync_catalog(
    media_type: str = 'movie',
    days_back: int = UPDATES_WINDOW_DAYS,
    days_forward: int = 0,  # unused; kept for call-site compatibility
    pages: int | None = INITIAL_BOOTSTRAP_PAGES,
    *,
    full_window: bool = False,
    enrich: bool = False,
) -> int:
    """
    Sync Latest feed from Trakt DB updates (/movies|/shows/updates).

    Default: newest INITIAL_BOOTSTRAP_PAGES only (1 page). Older pages load lazily.
    ``enrich`` is off by default — visible-page enrich handles display; bulk enrich
    was the main cause of 30s+ Refresh times.

    Uses a *light* pagination probe (limit=100, no extended), then fetches only the
    newest page(s) with extended=full — never the oldest page.
    """
    import time
    del days_forward  # API compatibility
    t0 = time.perf_counter()
    start = _updates_start_date(days_back)
    meta = trakt_client.probe_updates_pagination(media_type, start)
    page_count = _updates_page_count(meta)
    t_probe = time.perf_counter()

    if full_window and pages is None:
        pages = max(INITIAL_BOOTSTRAP_PAGES, min(page_count, 10))

    if pages is None:
        pages = INITIAL_BOOTSTRAP_PAGES

    pages = max(1, int(pages))
    from_page = max(1, page_count - pages + 1)
    # Never pass page1_cache from the light probe (limit=1 / incomplete).
    items = trakt_client.fetch_updates_pages(
        media_type,
        start,
        from_page,
        page_count,
        page1_cache=None,
        extended='full',
    )
    t_fetch = time.perf_counter()
    count = _upsert_update_items(media_type, items)
    existing = _get_feed_sync(media_type)
    oldest = from_page
    newest = page_count
    if existing and existing.start_date == start:
        old_oldest = int(existing.oldest_fetched_page or 0)
        old_newest = int(existing.newest_fetched_page or 0)
        # Ignore leftover limit=1 page numbers (they are item indexes, not pages).
        if 1 < old_oldest <= page_count:
            oldest = min(old_oldest, from_page)
        if old_newest <= page_count:
            newest = max(old_newest, page_count)
    _save_feed_sync(
        media_type,
        start,
        page_count,
        oldest,
        newest,
        bootstrapped=True,
    )

    db.session.commit()
    logger.info(
        'Catalog sync %s: upserted %s pages %s-%s/%s '
        '(probe=%.2fs fetch=%d page(s) %.2fs total=%.2fs)',
        media_type, count, oldest, newest, page_count,
        t_probe - t0, pages, t_fetch - t_probe, time.perf_counter() - t0,
    )
    if enrich:
        try:
            enriched = enrich_media_details(media_type, limit=min(20, max(count, 5)))
            if enriched:
                logger.info('Catalog enrich %s: filled details for %s titles', media_type, enriched)
        except Exception as exc:
            logger.warning('Catalog enrich after sync failed: %s', exc)
    return count


def refresh_catalog_newest(
    media_type: str,
    days_back: int = UPDATES_WINDOW_DAYS,
    pages: int = 1,
) -> int:
    """Re-pull the newest Trakt /updates page(s); keep older cached rows. No bulk enrich."""
    return sync_catalog(media_type, days_back=days_back, pages=pages, enrich=False)


def bootstrap_catalog_initial(
    media_type: str,
    days_back: int = UPDATES_WINDOW_DAYS,
) -> int:
    """
    First-load sync: newest page only. Older pages load lazily when paging.
    """
    return sync_catalog(
        media_type,
        days_back=days_back,
        pages=INITIAL_BOOTSTRAP_PAGES,
        enrich=False,
    )


def ensure_catalog_through_marker(
    media_type: str,
    user: User,
    days_back: int = UPDATES_WINDOW_DAYS,
) -> int:
    """
    Keep Latest cache ready without walking to the review marker.

    Review markers only dim rows already in cache. Older Trakt pages load when
    the user pages back (ensure_catalog_for_offset) — never eagerly here.
    """
    del user  # kept for call-site compatibility
    count = feed_count(media_type)
    if count == 0:
        return bootstrap_catalog_initial(media_type, days_back=days_back)

    existing = _get_feed_sync(media_type)
    bogus_page_count = bool(
        existing and int(existing.page_count or 0) > MAX_UPDATES_PAGES
    )
    cursor = reconcile_feed_cursor(media_type, days_back=days_back)
    if not cursor or not cursor.bootstrapped_at:
        return bootstrap_catalog_initial(media_type, days_back=days_back)

    start = _updates_start_date(days_back)
    if bogus_page_count or cursor.start_date != start:
        return refresh_catalog_newest(media_type, days_back=days_back, pages=1)

    if _should_refresh_newest(media_type):
        from services.trakt_cache import cache_http_span, log_cache_event
        span = cache_http_span()
        added = refresh_catalog_newest(media_type, days_back=days_back, pages=1)
        log_cache_event('latest', 'fetch', item=media_type, reason='ttl', calls=span())
        return added
    from services.trakt_cache import log_cache_event
    log_cache_event('latest', 'hit', item=media_type, calls=0)
    return 0


def ensure_catalog_for_offset(
    media_type: str,
    days_back: int = UPDATES_WINDOW_DAYS,
) -> bool:
    """
    Fetch one older Trakt /updates page into cache for lazy pagination.

    Returns True if a page was fetched (caller should re-query). False if
    nothing older remains in the current window.
    """
    start = _updates_start_date(days_back)
    cursor = _get_feed_sync(media_type)
    if not cursor or cursor.oldest_fetched_page is None:
        return False
    if cursor.start_date != start:
        # Window date rolled; do not walk old cursor pages against a new start_date.
        return False

    oldest = int(cursor.oldest_fetched_page)
    if oldest <= 1:
        return False

    page = oldest - 1
    items = trakt_client.fetch_updates_pages(media_type, start, page, page)
    _upsert_update_items(media_type, items)
    _save_feed_sync(
        media_type,
        start,
        int(cursor.page_count or 1),
        page,
        int(cursor.newest_fetched_page or cursor.page_count or 1),
    )
    db.session.commit()
    logger.info('Lazy catalog older page %s for %s (%s items)', page, media_type, len(items))
    return True


def enrich_media_details(media_type: str, limit: int = 40) -> int:
    """Fetch full Trakt summaries for recently cached stubs missing overview."""
    rows = (
        CachedMedia.query
        .filter_by(media_type=media_type, feed_source='trakt_db_updates')
        .order_by(CachedMedia.trakt_listed_at.desc())
        .limit(limit)
        .all()
    )
    updated = 0
    for row in rows:
        if (
            row.overview
            and row.genres_json not in (None, '', '[]')
            and row.poster_url
        ):
            continue
        try:
            before = (row.overview, row.genres_json, row.poster_url)
            enrich_media_details_for_display(row)
            after = (row.overview, row.genres_json, row.poster_url)
            if after != before:
                updated += 1
        except Exception as exc:
            logger.warning('Enrich failed for %s %s: %s', media_type, row.trakt_id, exc)
    db.session.commit()
    return updated


def sync_user_media_state(user: User, media_types: tuple[str, ...] | None = None) -> bool:
    """
    Refresh local watchlist/watched/ratings/favorites cache from Trakt for one user.

    Returns True only when every requested media type's watchlist+watched pull
    succeeded and personal-list membership sync completed. Callers must not
    advance the activities fingerprint when this returns False.
    """
    types = media_types or ('movie', 'show')
    all_ok = True
    for media_type in types:
        try:
            watchlist = trakt_client.get_watchlist(user, media_type)
            # No extended=progress here — bulk show progress is too slow for Refresh.
            watched = trakt_client.get_watched(user, media_type)
        except Exception as exc:
            logger.warning('State sync failed for user %s %s: %s', user.id, media_type, exc)
            all_ok = False
            continue

        ratings: list = []
        ratings_ok = False
        try:
            ratings = trakt_client.get_ratings(user, media_type)
            ratings_ok = True
        except Exception as exc:
            logger.warning('Ratings sync failed for user %s %s: %s', user.id, media_type, exc)

        favorites: list = []
        favorites_ok = False
        try:
            favorites = trakt_client.get_favorites(user, media_type)
            favorites_ok = True
        except Exception as exc:
            logger.warning('Favorites sync failed for user %s %s: %s', user.id, media_type, exc)

        wl_ids: set[int] = set()
        for entry in watchlist:
            entity = entry.get(media_type) or {}
            tid = (entity.get('ids') or {}).get('trakt')
            if tid:
                wl_ids.add(int(tid))
                _upsert_state(user.id, media_type, int(tid), on_watchlist=True)
                # Watchlist payloads include title/year/ids — cache for My Movies/Shows UI.
                upsert_cached_media(media_type, entry)

        watched_ids: set[int] = set()
        for entry in watched:
            entity = entry.get(media_type) or {}
            tid = (entity.get('ids') or {}).get('trakt')
            if not tid:
                continue
            tid = int(tid)
            watched_ids.add(tid)
            plays = entry.get('plays') or 0
            last_watched = _parse_trakt_dt(entry.get('last_watched_at'))
            # Do not invent show progress_percent here. Bulk /sync/watched has
            # plays only (no aired/completed) unless extended=progress, which is
            # too slow for Refresh. Real % is written from the Progress page.
            _upsert_state(
                user.id,
                media_type,
                tid,
                on_watchlist=tid in wl_ids,
                watched=plays > 0,
                plays=plays,
                last_watched_at=last_watched,
            )
            upsert_cached_media(media_type, entry)

        rated_ids: set[int] = set()
        for entry in ratings:
            entity = entry.get(media_type) or {}
            tid = (entity.get('ids') or {}).get('trakt')
            if not tid:
                continue
            tid = int(tid)
            score = entry.get('rating')
            try:
                score = int(score) if score is not None else None
            except (TypeError, ValueError):
                score = None
            if score is None or score < 1 or score > 10:
                continue
            rated_ids.add(tid)
            _upsert_state(user.id, media_type, tid, rating=score)
            upsert_cached_media(media_type, entry)

        favorited_ids: set[int] = set()
        for entry in favorites:
            entity = entry.get(media_type) or {}
            tid = (entity.get('ids') or {}).get('trakt')
            if not tid:
                continue
            tid = int(tid)
            favorited_ids.add(tid)
            _upsert_state(user.id, media_type, tid, favorited=True)
            upsert_cached_media(media_type, entry)

        # Drop local flags for titles no longer on Trakt lists (full sync only).
        for row in UserMediaState.query.filter_by(
            user_id=user.id, media_type=media_type
        ).all():
            if row.trakt_id not in wl_ids:
                row.on_watchlist = False
            if row.trakt_id not in watched_ids:
                row.watched = False
            if ratings_ok and row.trakt_id not in rated_ids:
                row.rating = None
            if favorites_ok and row.trakt_id not in favorited_ids:
                row.favorited = False
            # Old sync invented progress=100 from play count. Without a real
            # Progress-page / page-enrich detail stamp, that % is untrusted and
            # hides unfinished shows from "Unwatched episodes" forever.
            if (
                media_type == 'show'
                and row.progress_detail_at is None
                and row.progress_percent is not None
            ):
                row.progress_percent = None

    lists_ok = True
    try:
        lists_ok = sync_user_list_memberships(user, media_types=types)
    except Exception as exc:
        logger.warning('List membership sync failed for user %s: %s', user.id, exc)
        all_ok = False
        lists_ok = False

    user.last_sync_at = datetime.utcnow()
    db.session.commit()

    # Seed last-aired for newly discovered shows only (bounded). Everything
    # else is maintained by the periodic media job — no per-show sweeps here.
    if 'show' in types and lists_ok:
        try:
            from services.shows_cache import seed_new_shows_inline
            seed_new_shows_inline(user)
        except Exception as exc:
            logger.warning('Latest-aired seed after sync failed: %s', exc)

    return all_ok


def sync_user_list_memberships(
    user: User,
    media_types: tuple[str, ...] | None = None,
) -> bool:
    """
    Refresh local cache of personal-list membership for lists shown in Preferences.

    Hidden lists are skipped (and their cached rows cleared). Wishlist is handled
    separately via ``UserMediaState.on_watchlist``.

    Returns False when Trakt rate-limits (429) so callers skip further API work.
    Last-aired dates are *not* fetched here — ``seed_new_shows_inline`` and the
    periodic cache job own per-show seasons calls.
    """
    types = media_types or ('movie', 'show')
    hidden = set(get_hidden_list_ids(user))
    try:
        personal = trakt_client.get_personal_lists(user)
    except Exception as exc:
        logger.warning('Could not load personal lists for user %s: %s', user.id, exc)
        return not trakt_client.is_rate_limited(exc)

    shown = [lst for lst in personal if lst['id'] not in hidden]
    shown_ids = {lst['id'] for lst in shown}

    from services.trakt_cache import replace_cached_personal_lists
    replace_cached_personal_lists(user.id, personal)

    # Drop cache for lists no longer shown / deleted on Trakt.
    stale = UserListMembership.query.filter(
        UserListMembership.user_id == user.id,
        UserListMembership.list_id.notin_(shown_ids or ['__none__']),
    ).all()
    for row in stale:
        db.session.delete(row)

    for lst in shown:
        lid = lst['id']
        for media_type in types:
            try:
                items = trakt_client.get_list_items(user, lid, media_type)
            except Exception as exc:
                logger.warning(
                    'List items sync failed user=%s list=%s %s: %s',
                    user.id, lid, media_type, exc,
                )
                if trakt_client.is_rate_limited(exc):
                    logger.warning(
                        'Stopping list membership sync early (Trakt rate limit)'
                    )
                    return False
                continue
            current_ids: set[int] = set()
            for entry in items:
                entity = entry.get(media_type) or {}
                tid = (entity.get('ids') or {}).get('trakt')
                if not tid:
                    continue
                tid = int(tid)
                current_ids.add(tid)
                _upsert_list_membership(user.id, lid, media_type, tid)
                _upsert_state(user.id, media_type, tid)
                upsert_cached_media(media_type, entry)

            existing = UserListMembership.query.filter_by(
                user_id=user.id, list_id=lid, media_type=media_type
            ).all()
            for row in existing:
                if row.trakt_id not in current_ids:
                    db.session.delete(row)
    return True


def _upsert_list_membership(
    user_id: int,
    list_id: str,
    media_type: str,
    trakt_id: int,
) -> None:
    """Ensure a personal-list membership row exists."""
    row = UserListMembership.query.filter_by(
        user_id=user_id,
        list_id=str(list_id),
        media_type=media_type,
        trakt_id=int(trakt_id),
    ).first()
    if not row:
        db.session.add(UserListMembership(
            user_id=user_id,
            list_id=str(list_id),
            media_type=media_type,
            trakt_id=int(trakt_id),
        ))
    else:
        row.updated_at = datetime.utcnow()


def set_list_membership(
    user_id: int,
    list_id: str,
    media_type: str,
    trakt_id: int,
    *,
    on_list: bool,
) -> None:
    """Add or remove one cached personal-list membership row."""
    lid = str(list_id).strip()
    if not lid:
        return
    row = UserListMembership.query.filter_by(
        user_id=user_id,
        list_id=lid,
        media_type=media_type,
        trakt_id=int(trakt_id),
    ).first()
    if on_list and not row:
        db.session.add(UserListMembership(
            user_id=user_id,
            list_id=lid,
            media_type=media_type,
            trakt_id=int(trakt_id),
        ))
        _upsert_state(user_id, media_type, int(trakt_id))
    elif not on_list and row:
        db.session.delete(row)


def ensure_media_cached(media_type: str, trakt_ids: list[int]) -> None:
    """Fetch Trakt summaries for any missing CachedMedia rows (titles for My lists)."""
    if not trakt_ids:
        return
    existing = {
        m.trakt_id
        for m in CachedMedia.query.filter(
            CachedMedia.media_type == media_type,
            CachedMedia.trakt_id.in_(trakt_ids),
        ).all()
    }
    missing = [tid for tid in trakt_ids if tid not in existing]
    for tid in missing:
        try:
            summary = trakt_client.fetch_media_summary(media_type, tid)
            if summary:
                upsert_cached_media(media_type, summary)
        except Exception as exc:
            logger.warning('ensure_media_cached failed for %s %s: %s', media_type, tid, exc)
            if trakt_client.is_rate_limited(exc):
                logger.warning('Stopping media cache backfill early (Trakt rate limit)')
                break
    if missing:
        db.session.commit()


_MISSING = object()


def _upsert_state(
    user_id: int,
    media_type: str,
    trakt_id: int,
    on_watchlist: bool | None = None,
    watched: bool | None = None,
    plays: int = 0,
    last_watched_at: datetime | None = None,
    progress_percent: float | None = None,
    rating=_MISSING,
    favorited=_MISSING,
) -> None:
    """Upsert a UserMediaState row. Optional fields are set only when explicitly passed."""
    row = UserMediaState.query.filter_by(
        user_id=user_id, media_type=media_type, trakt_id=trakt_id
    ).first()
    if not row:
        row = UserMediaState(user_id=user_id, media_type=media_type, trakt_id=trakt_id)
        db.session.add(row)
    if on_watchlist is not None:
        row.on_watchlist = on_watchlist
    if watched is not None:
        row.watched = watched
    if plays:
        row.plays = plays
    if last_watched_at:
        row.last_watched_at = last_watched_at
    if progress_percent is not None:
        row.progress_percent = progress_percent
    if rating is not _MISSING:
        row.rating = rating
    if favorited is not _MISSING:
        row.favorited = bool(favorited)
    row.updated_at = datetime.utcnow()


_LATEST_EP_LABEL_RE = re.compile(
    r'S(\d{1,2})\s*(?:·\s*)?E(\d{1,2})(?:\s*·\s*(.+))?$',
    re.IGNORECASE,
)


def _watch_predates_latest_air(row: UserMediaState) -> bool:
    """True when the show's last watch is before the latest aired episode."""
    if not row.last_watched_at or not row.last_episode_aired_at:
        return False
    from services.local_time import local_date
    watched_day = local_date(row.last_watched_at)
    aired_day = local_date(row.last_episode_aired_at)
    if watched_day is None or aired_day is None:
        return False
    return watched_day < aired_day


def _parse_latest_episode_label(label: str | None) -> tuple[int, int, str | None] | None:
    text = (label or '').strip()
    if not text:
        return None
    match = _LATEST_EP_LABEL_RE.search(text)
    if not match:
        return None
    title = (match.group(3) or '').strip() or None
    return int(match.group(1)), int(match.group(2)), title


def payload_watched_keys(row: UserMediaState | None) -> set[tuple[int, int]]:
    """(season, episode) pairs already stored on the show, if the list is still there."""
    if row is None or not row.progress_payload_json:
        return set()
    try:
        data = json.loads(row.progress_payload_json)
    except (TypeError, json.JSONDecodeError):
        return set()
    if not isinstance(data, dict):
        return set()
    keys: set[tuple[int, int]] = set()
    for pair in data.get('watched_keys') or []:
        if not isinstance(pair, (list, tuple)) or len(pair) < 2:
            continue
        try:
            keys.add((int(pair[0]), int(pair[1])))
        except (TypeError, ValueError):
            continue
    return keys


def _bump_last_watched_past_air_day(row: UserMediaState, when: datetime | None = None) -> None:
    """Move the show clock forward so a watched latest episode is not reopened.

    The show-level Trakt timestamp can stay on the previous evening while the
    episode itself is already checked off. Comparisons use the local date, so
    a floor of 16:00 UTC on the calendar air day is still that day in Eastern
    time. A later episode watch time replaces that floor. The stored clock
    never moves backward.
    """
    air = row.last_episode_aired_at
    floor = None
    if air is not None:
        floor = datetime(air.year, air.month, air.day, 16, 0, 0)
    chosen = when
    if chosen is not None and chosen.tzinfo is not None:
        chosen = chosen.replace(tzinfo=None)
    if floor is not None and (chosen is None or chosen < floor):
        chosen = floor
    if chosen is None:
        return
    if row.last_watched_at is None or chosen > row.last_watched_at:
        row.last_watched_at = chosen


def _episode_pair(episode: dict | None) -> tuple[int, int] | None:
    if not episode:
        return None
    try:
        return int(episode.get('season')), int(episode.get('number'))
    except (TypeError, ValueError):
        return None


def _episode_watch_time(
    progress: dict | None,
    history: list | None,
    season: int,
    episode: int,
) -> datetime | None:
    """Latest watch time Trakt recorded for one episode, if any."""
    latest: datetime | None = None
    for season_row in (progress or {}).get('seasons') or []:
        try:
            if int(season_row.get('number')) != int(season):
                continue
        except (TypeError, ValueError):
            continue
        for ep in season_row.get('episodes') or []:
            try:
                if int(ep.get('number')) != int(episode):
                    continue
            except (TypeError, ValueError):
                continue
            stamp = _parse_trakt_dt(ep.get('last_watched_at'))
            if stamp is not None and (latest is None or stamp > latest):
                latest = stamp
    for item in history or []:
        pair = _episode_pair(item.get('episode') or {})
        if pair != (int(season), int(episode)):
            continue
        stamp = _parse_trakt_dt(item.get('watched_at'))
        if stamp is not None and (latest is None or stamp > latest):
            latest = stamp
    return latest


def apply_show_episode_progress(
    user_id: int,
    trakt_id: int,
    *,
    aired: int | None,
    completed: int | None,
    next_episode: dict | None = None,
    clear_payload: bool = True,
    episode_list: bool = False,
    watched_keys: set[tuple[int, int]] | None = None,
    latest_watched_at: datetime | None = None,
) -> UserMediaState:
    """
    Cache show episode summary on UserMediaState for My Shows cards.

    ``aired`` / ``completed`` are regular-season counts when available.
    ``next_episode`` is a Trakt episode object or {season, number, title}.
    When ``clear_payload`` is True (default), the full progress payload JSON is
    invalidated because the episode summary changed without rewriting that list.
    Pass False when the caller just saved the payload (e.g. save_progress_payload).
    """
    row = UserMediaState.query.filter_by(
        user_id=user_id, media_type='show', trakt_id=int(trakt_id),
    ).first()
    if not row:
        row = UserMediaState(
            user_id=user_id, media_type='show', trakt_id=int(trakt_id),
        )
        db.session.add(row)

    # Capture the existing summary so we only invalidate the full progress payload
    # when something actually changed. This avoids redundant Trakt fetches when
    # the background sync runs with no new data.
    old_summary = (
        row.episodes_aired,
        row.episodes_completed,
        row.progress_percent,
        row.next_episode_season,
        row.next_episode_number,
        row.next_episode_title,
        row.watched,
    )

    last = row.last_episode_aired_at
    last_still_upcoming = False
    if last is not None:
        from services.local_time import has_aired_at
        last_still_upcoming = not has_aired_at(last)

    if aired is not None:
        count = int(aired)
        if last_still_upcoming and not episode_list:
            # Trakt's UTC aired count can include tonight's episode before 9pm ET.
            stored = row.episodes_aired
            if stored is not None and int(stored) < count:
                count = int(stored)
            else:
                count = max(0, count - 1)
        row.episodes_aired = count
    if completed is not None:
        row.episodes_completed = int(completed)
    stored_aired = row.episodes_aired
    kept_watched_episode = False
    if stored_aired is not None and completed is not None and int(stored_aired) > 0:
        done = int(completed)
        # Trakt's completed total often still says caught up after a new episode.
        # The show-level last watch is the check: if it is before that air date,
        # the new episode is unwatched — unless that episode is already in the
        # watch list. The show clock can sit on the previous evening after the
        # episode itself was checked off.
        parsed = _parse_latest_episode_label(row.last_episode_label)
        latest_key = (parsed[0], parsed[1]) if parsed else None
        latest_is_watched = latest_key is not None and latest_key in (watched_keys or set())
        if latest_is_watched:
            kept_watched_episode = True
            _bump_last_watched_past_air_day(row, latest_watched_at)
            if _episode_pair(next_episode) == latest_key:
                next_episode = None
        elif (
            done >= int(stored_aired)
            and not episode_list
            and _watch_predates_latest_air(row)
        ):
            done = int(stored_aired) - 1
            row.episodes_completed = done
            if parsed:
                next_episode = {
                    'season': parsed[0],
                    'number': parsed[1],
                    'title': parsed[2],
                }
        row.progress_percent = round(100.0 * done / int(stored_aired), 1)
        if done > 0:
            row.watched = True

    if last_still_upcoming:
        # Keep the locally-upcoming episode as Next; Trakt already skipped it.
        pass
    elif next_episode:
        new_s = next_episode.get('season')
        new_e = next_episode.get('number')
        from services.trakt_client import sanitize_episode_ids
        ids = sanitize_episode_ids(next_episode.get('ids') or {})
        if ids:
            row.next_episode_ids_json = json.dumps(ids)
        elif (
            row.next_episode_season != new_s
            or row.next_episode_number != new_e
        ):
            # Next episode changed but caller had no ids — clear stale ones.
            row.next_episode_ids_json = None
        row.next_episode_season = new_s
        row.next_episode_number = new_e
        title = next_episode.get('title')
        row.next_episode_title = (str(title)[:400] if title else None)
    else:
        row.next_episode_season = None
        row.next_episode_number = None
        row.next_episode_title = None
        row.next_episode_ids_json = None

    row.progress_detail_at = datetime.utcnow()
    new_summary = (
        row.episodes_aired,
        row.episodes_completed,
        row.progress_percent,
        row.next_episode_season,
        row.next_episode_number,
        row.next_episode_title,
        row.watched,
    )
    # The episode summary changed without rewriting the full progress payload,
    # so mark the payload stale. Callers that just saved a fresh payload pass
    # clear_payload=False to keep it. next_episode_ids_json is kept separately
    # so the home-screen widget can still mark the next episode.
    # Keep the episode list when this pass only confirmed the latest episode
    # is already watched. Clearing it left the next run with the show clock
    # alone, which put that episode back.
    if clear_payload and old_summary != new_summary and not kept_watched_episode:
        row.progress_payload_json = None
    row.updated_at = datetime.utcnow()
    return row


def refresh_show_progress_for_ids(
    user: User,
    trakt_ids: list[int],
    *,
    force: bool = False,
    max_age_hours: float | None = None,
    max_workers: int = 6,
) -> int:
    """
    Fetch Trakt progress for the given show ids (typically one My Shows page).

    Skips rows with fresh progress payload unless ``force``. Age uses the
    admin Trakt read-cache TTL when ``max_age_hours`` is omitted.
    """
    ids = [int(t) for t in trakt_ids if t]
    if not ids:
        return 0

    if max_age_hours is None:
        from services.trakt_cache import get_trakt_read_cache_hours
        max_age_hours = get_trakt_read_cache_hours()
    cutoff = datetime.utcnow() - timedelta(hours=max(0.25, float(max_age_hours)))
    rows = {
        r.trakt_id: r
        for r in UserMediaState.query.filter(
            UserMediaState.user_id == user.id,
            UserMediaState.media_type == 'show',
            UserMediaState.trakt_id.in_(ids),
        ).all()
    }
    need: list[int] = []
    for tid in ids:
        row = rows.get(tid)
        if (
            force
            or row is None
            or not row.progress_payload_json
            or not row.progress_detail_at
            or row.progress_detail_at < cutoff
        ):
            need.append(tid)
    if not need:
        return 0

    from concurrent.futures import ThreadPoolExecutor, as_completed
    from flask import current_app
    from services.trakt_cache import log_cache_event

    app = current_app._get_current_object()
    user_id = user.id

    def _one(tid: int):
        with app.app_context():
            from models import User as UserModel
            u = UserModel.query.get(user_id)
            if not u:
                return tid, None
            try:
                return tid, trakt_client.get_show_progress(u, tid)
            except Exception as exc:
                logger.warning('Show progress fetch failed for %s: %s', tid, exc)
                return tid, None

    updated = 0
    workers = max(1, min(int(max_workers), len(need)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_one, tid) for tid in need]
        for fut in as_completed(futures):
            tid, progress = fut.result()
            if not progress:
                continue
            aired = progress.get('aired')
            completed = progress.get('completed')
            if aired is None and completed is None:
                continue
            row = rows.get(tid)
            from services.trakt_client import episode_watched_keys_from_trakt
            keys = episode_watched_keys_from_trakt(
                history=None, watched_entry=None, progress=progress,
            )
            parsed = _parse_latest_episode_label(
                row.last_episode_label if row else None,
            )
            history = None
            totals_caught_up = int(completed or 0) >= int(aired or 0) > 0
            if (
                row is not None
                and parsed is not None
                and (parsed[0], parsed[1]) not in keys
                and totals_caught_up
                and _watch_predates_latest_air(row)
            ):
                try:
                    owner = db.session.get(User, user_id)
                    if owner is not None:
                        history = trakt_client.get_show_watch_history(owner, tid)
                        keys |= episode_watched_keys_from_trakt(
                            history=history, watched_entry=None, progress=None,
                        )
                except Exception as exc:
                    logger.warning(
                        'Show history fetch failed for %s: %s', tid, exc,
                    )
            watch_at = None
            if parsed is not None and (parsed[0], parsed[1]) in keys:
                watch_at = _episode_watch_time(progress, history, parsed[0], parsed[1])
            apply_show_episode_progress(
                user_id,
                tid,
                aired=int(aired or 0),
                completed=int(completed or 0),
                next_episode=progress.get('next_episode'),
                watched_keys=keys,
                latest_watched_at=watch_at,
            )
            updated += 1
    if updated:
        db.session.commit()
    log_cache_event(
        'progress', 'fetch', user=user, item=f'{updated}/{len(need)}',
        reason='job', calls=len(need),
    )
    return updated


def _parse_first_aired(value: str | None) -> datetime | None:
    """Parse an episode first_aired. Explicit 00:00Z is 8pm Eastern in summer."""
    from services.local_time import parse_trakt_datetime

    if not value:
        return None
    return parse_trakt_datetime(value, midnight_is_instant=True)


def _latest_aired_from_seasons(seasons: list) -> tuple[datetime | None, str | None, int]:
    """Return (latest aired datetime, label, regular-season aired count)."""
    from services.local_time import air_local, has_aired_at
    latest: datetime | None = None
    label: str | None = None
    aired_count = 0
    for season in seasons or []:
        s_no = season.get('number')
        if s_no is None:
            continue
        s_no = int(s_no)
        for ep in season.get('episodes') or []:
            air = _parse_first_aired(ep.get('first_aired'))
            if not air or not has_aired_at(air):
                continue
            if s_no > 0:
                aired_count += 1
            # Aware 00:00Z and naive UTC stamps cannot be compared directly.
            # Order them in the app timezone, same as local_date / has_aired_at.
            if latest is None or air_local(air) > air_local(latest):
                latest = air
                e_no = ep.get('number')
                title = ep.get('title')
                parts = [f'S{s_no:02d}']
                if e_no is not None:
                    parts.append(f'E{e_no:02d}')
                if title:
                    parts.append(str(title))
                label = ' · '.join(parts)
    return latest, label, aired_count


def collection_trakt_ids(user_id: int, media_type: str) -> set[int]:
    """Titles on Wishlist or any cached personal list for this user."""
    ids: set[int] = set()
    for tid, in UserMediaState.query.filter_by(
        user_id=user_id, media_type=media_type, on_watchlist=True
    ).with_entities(UserMediaState.trakt_id).all():
        ids.add(int(tid))
    for tid, in UserListMembership.query.filter_by(
        user_id=user_id, media_type=media_type
    ).with_entities(UserListMembership.trakt_id).all():
        ids.add(int(tid))
    return ids


def alert_collection_trakt_ids(
    user_id: int,
    media_type: str,
    enabled_list_ids: Iterable[str],
) -> set[int]:
    """Titles on alert-enabled lists only (Wishlist and/or selected personal lists)."""
    enabled = {str(x).strip() for x in enabled_list_ids if str(x).strip()}
    ids: set[int] = set()
    if WATCHLIST_LIST_ID in enabled:
        for tid, in UserMediaState.query.filter_by(
            user_id=user_id, media_type=media_type, on_watchlist=True
        ).with_entities(UserMediaState.trakt_id).all():
            ids.add(int(tid))
    personal = sorted(lid for lid in enabled if lid != WATCHLIST_LIST_ID)
    if personal:
        for tid, in UserListMembership.query.filter(
            UserListMembership.user_id == user_id,
            UserListMembership.media_type == media_type,
            UserListMembership.list_id.in_(personal),
        ).with_entities(UserListMembership.trakt_id).all():
            ids.add(int(tid))
    return ids


def _update_latest_aired_for_show(user_id: int, trakt_id: int) -> bool:
    """Fetch and store latest aired episode for a single show. Returns True if updated.

    Stamps ``last_aired_checked_at`` even when nothing aired (prevents re-seed
    loops). Re-raises HTTP 429 so callers can stop a batch when throttled.
    """
    try:
        seasons = trakt_client.get_show_seasons(trakt_id)
        latest, label, aired_count = _latest_aired_from_seasons(seasons)
    except Exception as exc:
        if getattr(exc, 'status_code', None) == 429:
            raise
        logger.warning('Latest aired fetch failed for show %s: %s', trakt_id, exc)
        return False
    row = UserMediaState.query.filter_by(
        user_id=user_id, media_type='show', trakt_id=trakt_id,
    ).first()
    if not row:
        row = UserMediaState(user_id=user_id, media_type='show', trakt_id=trakt_id)
        db.session.add(row)

    # Capture existing summary to avoid invalidating the full progress payload
    # when the latest-aired probe finds nothing new.
    old_summary = (
        row.last_episode_aired_at,
        row.last_episode_label,
        row.episodes_aired,
        row.progress_percent,
    )

    if latest is not None:
        row.last_episode_aired_at = latest
        row.last_episode_label = label
    ep_rows = sum(len(s.get('episodes') or []) for s in (seasons or []))
    # Only fill a missing aired total. Replacing a saved total with every
    # episode in the seasons list dropped finished shows below 100%.
    if ep_rows and row.episodes_aired is None:
        row.episodes_aired = aired_count
        if row.episodes_completed is not None:
            if aired_count > 0:
                done = min(int(row.episodes_completed), aired_count)
                row.progress_percent = round(100.0 * done / aired_count, 1)
            else:
                row.progress_percent = 0.0

    new_summary = (
        row.last_episode_aired_at,
        row.last_episode_label,
        row.episodes_aired,
        row.progress_percent,
    )
    if old_summary != new_summary:
        # Latest-aired metadata changed; the progress payload (full episode list)
        # is now stale for both web and app clients.
        row.progress_payload_json = None
        # While we have seasons in hand, refresh next-episode ids so the widget
        # mark button keeps working after the payload clear.
        want_s, want_e = row.next_episode_season, row.next_episode_number
        if want_s is not None and want_e is not None and seasons:
            from services.trakt_client import sanitize_episode_ids
            found = None
            for season_row in seasons:
                try:
                    if int(season_row.get('number')) != int(want_s):
                        continue
                except (TypeError, ValueError):
                    continue
                for ep in season_row.get('episodes') or []:
                    try:
                        if int(ep.get('number')) != int(want_e):
                            continue
                    except (TypeError, ValueError):
                        continue
                    found = sanitize_episode_ids(ep.get('ids') or {})
                    break
                if found is not None:
                    break
            row.next_episode_ids_json = json.dumps(found) if found else None

    row.last_aired_checked_at = datetime.utcnow()
    return True


def providers_are_fresh(media: CachedMedia) -> bool:
    """True when this title has no TMDB id, or providers were checked within the TTL."""
    from services.trakt_cache import cache_is_fresh

    if not getattr(media, 'tmdb_id', None):
        return True
    return cache_is_fresh(getattr(media, 'provider_checked_at', None))


def _warm_providers(items: list[CachedMedia], limit: int = 40) -> None:
    """Fill streaming lists that are missing or older than the read-cache TTL."""
    done = 0
    for media in items:
        if done >= limit:
            break
        if providers_are_fresh(media):
            continue
        sync_providers_for_media(media)
        done += 1


def sync_providers_for_media(media: CachedMedia) -> list[str]:
    """Refresh TMDB providers for one media row; return provider names found."""
    if not tmdb_configured() or not media.tmdb_id:
        return []
    try:
        providers = get_watch_providers(media.media_type, media.tmdb_id)
    except Exception as exc:
        logger.warning('Provider sync failed for %s: %s', media.trakt_id, exc)
        return []

    MediaProviderAvailability.query.filter_by(cached_media_id=media.id).delete()
    names = []
    for p in providers:
        name = (p.get('provider_name') or '').strip()
        if not name:
            continue
        db.session.add(MediaProviderAvailability(
            cached_media_id=media.id,
            provider_name=name,
            tmdb_provider_id=p.get('tmdb_provider_id'),
            offer_type=p.get('offer_type') or 'flatrate',
            region=p.get('region') or 'US',
            checked_at=datetime.utcnow(),
        ))
        names.append(name)
    media.provider_checked_at = datetime.utcnow()
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
    return names


def check_release_watches(app: Flask) -> int:
    """Backward-compatible entry point — runs auto media alerts."""
    from services.alerts import run_media_alerts
    from services.trakt_client import trakt_call_source

    with trakt_call_source('scheduler media_alerts'):
        return run_media_alerts(app)


def _saved_bool(block: dict, key: str, default: bool) -> bool:
    val = block.get(key, default)
    return val if isinstance(val, bool) else default


def recommendation_genres_to_warm(user, media_type: str) -> list[str | None]:
    """
    Genre feeds to keep warm: All, the saved tab, and any tab already cached.

    Never-opened genre tabs stay cold so a background pass does not fan out
    across every preference genre.
    """
    from models import UserRecommendationCache
    from services.view_prefs import get_view

    slugs = {'all'}
    saved = get_view(user, f'rec_{media_type}s').get('category') or 'all'
    saved = str(saved).strip().lower() or 'all'
    slugs.add(saved)
    rows = (
        UserRecommendationCache.query
        .filter_by(user_id=user.id, media_type=media_type)
        .with_entities(UserRecommendationCache.genre_slug)
        .all()
    )
    for (slug,) in rows:
        slugs.add((slug or 'all').strip().lower() or 'all')
    ordered = ['all'] + sorted(slug for slug in slugs if slug != 'all')
    return [None if slug == 'all' else slug for slug in ordered]


def refresh_user_recommendation_feeds(user) -> int:
    """
    Refresh recommendation feeds older than the read-cache TTL.

    Returns how many Trakt recommendation calls ran. Fresh feeds are left
    alone. The All feed is also written into CachedMedia so nav badges match
    the list you see after opening the page.
    """
    from services import trakt_client
    from services.catalog_badges import invalidate_catalog_badges
    from services.trakt_cache import (
        cache_http_span,
        load_recommendations_cache,
        log_cache_event,
        recs_genre_key,
        save_recommendations_cache,
    )
    from services.view_prefs import get_view

    fetches = 0
    warmed: list[CachedMedia] = []
    for media_type in ('movie', 'show'):
        prefs = get_view(user, f'rec_{media_type}s')
        hide_watched = _saved_bool(prefs, 'hide_watched', True)
        hide_wishlist = _saved_bool(prefs, 'hide_wishlist', True)
        for genre in recommendation_genres_to_warm(user, media_type):
            item = f'{media_type}:{recs_genre_key(genre)}'
            if load_recommendations_cache(user.id, media_type, genre) is not None:
                log_cache_event('recs', 'hit', user=user, item=item, calls=0)
                continue
            span = cache_http_span()
            try:
                payload = trakt_client.get_recommendations(
                    user,
                    media_type,
                    limit=100,
                    genres=genre,
                    ignore_watched=hide_watched,
                    ignore_collected=True,
                    ignore_watchlisted=hide_wishlist,
                )
            except Exception as exc:
                logger.warning(
                    'Recommendation warm failed for user %s %s: %s',
                    user.id, item, exc,
                )
                continue
            save_recommendations_cache(user.id, media_type, genre, payload or [])
            fetches += 1
            log_cache_event(
                'recs', 'fetch', user=user, item=item, reason='scheduler', calls=span(),
            )
            if genre is None:
                for entry in payload or []:
                    row = upsert_cached_media(media_type, entry)
                    if row is not None:
                        warmed.append(row)
            try:
                db.session.commit()
            except Exception:
                db.session.rollback()
                logger.warning('Could not store recommendation warm for user %s %s', user.id, item)
    if warmed:
        try:
            enrich_media_list_for_display(warmed, max_fetches=20)
            _warm_providers(warmed, limit=40)
        except Exception as exc:
            logger.warning('Recommendation warm enrich failed for user %s: %s', user.id, exc)
            db.session.rollback()
    invalidate_catalog_badges(user.id)
    return fetches


def refresh_navigation_caches(app: Flask) -> None:
    """
    Keep nav screens on SQLite so opening one does not wait on Trakt.

    Runs on the admin Trakt read-cache interval (default 2 hours). A page
    still contacts Trakt when its own cache is older than that same interval
    (the job missed, or this is the first visit).
    """
    from services.trakt_client import trakt_call_source

    with app.app_context():
        with trakt_call_source('scheduler screen_cache'):
            try:
                _refresh_navigation_caches()
            except Exception:
                logger.exception('Screen cache refresh failed')
                db.session.rollback()


def _refresh_navigation_caches() -> None:
    from datetime import date, timedelta

    from models import User
    from services.calendar_view import ensure_user_calendar_fresh
    from services.catalog_badges import invalidate_catalog_badges
    from services.dismissed_titles import ensure_not_interested_fresh
    from services.trakt_cache import cache_http_span, cache_is_fresh, log_cache_event
    from services.user_media_sync import ensure_user_media_fresh

    for media_type in ('movie', 'show'):
        try:
            span = cache_http_span()
            if feed_count(media_type) == 0:
                bootstrap_catalog_initial(media_type)
                log_cache_event(
                    'latest', 'fetch', item=media_type, reason='scheduler', calls=span(),
                )
            elif _should_refresh_newest(media_type):
                refresh_catalog_newest(media_type, pages=1)
                log_cache_event(
                    'latest', 'fetch', item=media_type, reason='scheduler', calls=span(),
                )
            else:
                log_cache_event('latest', 'hit', item=media_type, calls=0)
        except Exception as exc:
            logger.warning('Latest warm failed for %s: %s', media_type, exc)
            db.session.rollback()

    today = date.today()
    users = User.query.filter_by(is_active_account=True).all()
    for user in users:
        if not getattr(user, 'access_token_enc', None):
            continue
        try:
            if not cache_is_fresh(getattr(user, 'last_sync_at', None)):
                ensure_user_media_fresh(user, probe=True)
            ensure_not_interested_fresh(user)
            refresh_user_recommendation_feeds(user)
            # Same window the alerts job uses, plus movies, so My calendar
            # grids are already local when you switch to them.
            ensure_user_calendar_fresh(
                user, today - timedelta(days=33), 66,
                media_types=('movie', 'show'),
            )
        except Exception as exc:
            logger.warning('Screen cache warm failed for user %s: %s', user.id, exc)
            db.session.rollback()
    try:
        from services.showtimes import refresh_due_theaters
        refresh_due_theaters()
    except Exception:
        logger.exception('In theaters refresh failed')
        db.session.rollback()
    invalidate_catalog_badges()


def run_catalog_sync_job(app: Flask) -> None:
    """Scheduled job: refresh newest catalog activity and enrich details."""
    from services.trakt_client import trakt_call_source

    with app.app_context():
        with trakt_call_source('scheduler catalog_sync'):
            try:
                from services.trakt_cache import cache_http_span, log_cache_event
                for media_type in ('movie', 'show'):
                    span = cache_http_span()
                    if feed_count(media_type) == 0:
                        sync_catalog(media_type)
                    else:
                        refresh_catalog_newest(media_type, pages=2)
                    log_cache_event(
                        'latest', 'fetch', item=media_type, reason='scheduler',
                        calls=span(),
                    )
                enrich_media_details('movie')
                enrich_media_details('show')
                from services.user_media_sync import sync_all_users_media_membership
                sync_all_users_media_membership()
            except Exception as exc:
                logger.exception('Catalog sync job failed: %s', exc)


SCHEDULER_MODES = ('interval', 'cron')

DEFAULT_SCHEDULER_CONFIG = {
    'catalog_sync_enabled': True,
    'catalog_sync_mode': 'interval',
    'catalog_sync_interval_minutes': 60,
    'catalog_sync_cron_time': '08:00',
    'media_alerts_enabled': True,
    'media_alerts_mode': 'interval',
    # Clock-aligned every 4h in America/New_York (0,4,8,12,16,20) — Trakt+TMDB
    # work makes hourly runs heavier than a pure DB query.
    'media_alerts_interval_hours': 4.0,
    'media_alerts_cron_time': '08:00',
    'media_alerts_timezone': 'America/New_York',
    'alerts_startup_delay_seconds': 0,
    'trakt_read_cache_hours': 2.0,
}


# Minimum allowed intervals to prevent accidental self-DDoS.
MIN_CATALOG_SYNC_MINUTES = 5
MIN_ALERTS_INTERVAL_HOURS = 1.0
MIN_TRAKT_READ_CACHE_HOURS = 0.25


def _env_scheduler_defaults(app: Flask) -> dict:
    """Return env-based defaults for the first scheduler_config row."""
    return {
        'catalog_sync_interval_minutes': int(
            app.config.get('CATALOG_SYNC_INTERVAL_MINUTES', 60)
        ),
        'media_alerts_interval_hours': float(
            app.config.get(
                'ALERTS_INTERVAL_HOURS',
                app.config.get('PROVIDER_SYNC_INTERVAL_HOURS', 4),
            )
        ),
        'media_alerts_timezone': (
            app.config.get('ALERTS_TIMEZONE') or 'America/New_York'
        ),
        'alerts_startup_delay_seconds': int(
            app.config.get('ALERTS_STARTUP_DELAY_SECONDS', 0)
        ),
        'trakt_read_cache_hours': float(
            app.config.get('TRAKT_READ_CACHE_HOURS', 2)
        ),
    }


def get_or_create_scheduler_config(app: Flask | None = None) -> SchedulerConfig:
    """Load the single scheduler config row, creating it from env defaults if absent."""
    row = SchedulerConfig.query.first()
    if row:
        # Fill columns added after the row was first created.
        if not getattr(row, 'media_alerts_timezone', None):
            row.media_alerts_timezone = 'America/New_York'
            db.session.commit()
        if getattr(row, 'trakt_read_cache_hours', None) is None:
            row.trakt_read_cache_hours = 2.0
            db.session.commit()
        return row
    values = DEFAULT_SCHEDULER_CONFIG.copy()
    if app:
        values.update(_env_scheduler_defaults(app))
    row = SchedulerConfig(**values)
    db.session.add(row)
    db.session.commit()
    return row


def _parse_cron_time(value: str) -> tuple[int, int]:
    """Parse 'HH:MM' into (hour, minute)."""
    value = (value or '08:00').strip()
    parts = value.split(':')
    if len(parts) != 2:
        raise ValueError(f'Invalid cron time: {value}')
    return int(parts[0]), int(parts[1])


def _alerts_timezone(config: SchedulerConfig):
    """Resolve IANA timezone for alert clock scheduling."""
    from zoneinfo import ZoneInfo

    name = (getattr(config, 'media_alerts_timezone', None) or 'America/New_York').strip()
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo('America/New_York')


def apply_scheduler_config(app: Flask, scheduler=None) -> None:
    """Reschedule all background jobs from the current DB config."""
    if scheduler is None:
        scheduler = app.extensions.get('shows_scheduler')
    if scheduler is None:
        app.logger.warning('apply_scheduler_config: no scheduler running')
        return

    config = get_or_create_scheduler_config(app)

    try:
        scheduler.remove_job('screen_cache')
    except Exception:
        pass
    from services.trakt_cache import (
        MAX_TRAKT_READ_CACHE_HOURS,
        MIN_TRAKT_READ_CACHE_HOURS,
    )
    cache_hours = float(getattr(config, 'trakt_read_cache_hours', None) or 2.0)
    cache_hours = max(MIN_TRAKT_READ_CACHE_HOURS, min(MAX_TRAKT_READ_CACHE_HOURS, cache_hours))
    scheduler.add_job(
        refresh_navigation_caches,
        'interval',
        hours=cache_hours,
        args=[app],
        id='screen_cache',
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )

    try:
        scheduler.remove_job('catalog_sync')
    except Exception:
        pass
    if config.catalog_sync_enabled:
        if config.catalog_sync_mode == 'interval':
            scheduler.add_job(
                run_catalog_sync_job,
                'interval',
                minutes=max(MIN_CATALOG_SYNC_MINUTES, int(config.catalog_sync_interval_minutes)),
                args=[app],
                id='catalog_sync',
                replace_existing=True,
            )
        elif config.catalog_sync_mode == 'cron':
            hour, minute = _parse_cron_time(config.catalog_sync_cron_time)
            scheduler.add_job(
                run_catalog_sync_job,
                'cron',
                hour=hour,
                minute=minute,
                args=[app],
                id='catalog_sync',
                replace_existing=True,
            )

    try:
        scheduler.remove_job('media_alerts')
    except Exception:
        pass
    # Keep old job id replaced if a previous process registered it.
    try:
        scheduler.remove_job('release_watches')
    except Exception:
        pass
    if config.media_alerts_enabled:
        tz = _alerts_timezone(config)
        if config.media_alerts_mode == 'interval':
            # Clock-aligned: every N hours at :00 in the configured timezone
            # (N=4 → 0,4,8,12,16,20). Not a free-running interval from boot.
            hours = max(1, int(round(float(config.media_alerts_interval_hours))))
            hour_expr = '*' if hours == 1 else f'*/{hours}'
            scheduler.add_job(
                check_release_watches,
                'cron',
                hour=hour_expr,
                minute=0,
                timezone=tz,
                args=[app],
                id='media_alerts',
                replace_existing=True,
            )
        elif config.media_alerts_mode == 'cron':
            hour, minute = _parse_cron_time(config.media_alerts_cron_time)
            scheduler.add_job(
                check_release_watches,
                'cron',
                hour=hour,
                minute=minute,
                timezone=tz,
                args=[app],
                id='media_alerts',
                replace_existing=True,
            )

    app.logger.info(
        'Scheduler config applied: catalog %s, alerts %s, screen cache every %sh',
        'enabled' if config.catalog_sync_enabled else 'disabled',
        'enabled' if config.media_alerts_enabled else 'disabled',
        cache_hours,
    )


def get_scheduler_status(app: Flask) -> dict:
    """Return scheduler config + runtime status for the admin UI."""
    scheduler = app.extensions.get('shows_scheduler')
    config = get_or_create_scheduler_config(app)
    status = {
        'config': config,
        'running': scheduler is not None and getattr(scheduler, 'running', False),
    }
    if scheduler:
        for job_id in ('catalog_sync', 'media_alerts', 'screen_cache'):
            job = scheduler.get_job(job_id)
            status[job_id] = {
                'next_run_time': getattr(job, 'next_run_time', None) if job else None,
                'exists': job is not None,
            }
    return status


def start_scheduler(app: Flask):
    """Start APScheduler background jobs; return scheduler instance."""
    from apscheduler.schedulers.background import BackgroundScheduler

    scheduler = BackgroundScheduler(daemon=True)
    app.extensions['shows_scheduler'] = scheduler
    scheduler.start()
    config = get_or_create_scheduler_config(app)
    apply_scheduler_config(app, scheduler)
    next_alerts = None
    try:
        job = scheduler.get_job('media_alerts')
        next_alerts = getattr(job, 'next_run_time', None) if job else None
    except Exception:
        pass
    # First warm shortly after boot so a restart does not leave screens stale
    # until a full cache interval has passed.
    try:
        from datetime import timedelta, timezone
        screen_job = scheduler.get_job('screen_cache')
        if screen_job is not None:
            screen_job.modify(
                next_run_time=datetime.now(timezone.utc) + timedelta(seconds=45),
            )
    except Exception:
        app.logger.warning('Could not schedule the first screen-cache warm', exc_info=True)
    app.logger.info(
        'Scheduler started (catalog every %sm, alerts every %sh @ :00 %s, '
        'screen cache every %sh, next alerts %s)',
        config.catalog_sync_interval_minutes,
        config.media_alerts_interval_hours,
        getattr(config, 'media_alerts_timezone', 'America/New_York'),
        getattr(config, 'trakt_read_cache_hours', 2),
        next_alerts,
    )
    return scheduler
