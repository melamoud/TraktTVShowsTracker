"""
Nearby movie showtimes from the free API Cinéma plan.

Trakt and TMDB do not know which theater is playing a film, or at what time.
This module geocodes a user's zip, asks that API for showtimes inside a mile
radius, and keeps a local snapshot for 4 days. The nav-cache job downloads a
new snapshot when those 4 days are up. A later download asks only for days
that are not already saved, and the list still covers 7 days. The free plan
allows 100 requests a week and a radius of 10 km (about 6 miles).
"""

from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timedelta
from urllib.parse import quote

import requests
from flask import current_app

from models import CachedMedia, ShowtimesCache, TheaterListingLink, db

logger = logging.getLogger('app')

API_BASE = 'https://api.api-cinema.com/v1'
CACHE_DAYS = 4
SHOW_DAYS = 7
DEFAULT_RADIUS_MILES = 6
MAX_RADIUS_MILES = 6
# How far the user can ask to look. The free feed still stops at 6 miles.
USER_MAX_RADIUS_MILES = 25
# Free-plan page size, and how many pages one refresh may spend.
PAGE_SIZE = 50
MAX_PAGES = 6


def api_key() -> str:
    return (current_app.config.get('CINEMA_API_KEY') or '').strip()


def clamp_radius(value) -> int:
    """Keep a saved radius inside the free plan's 6 mile limit."""
    try:
        radius = int(value or DEFAULT_RADIUS_MILES)
    except (TypeError, ValueError):
        radius = DEFAULT_RADIUS_MILES
    return max(1, min(radius, MAX_RADIUS_MILES))


def preferred_radius(value) -> int:
    """Miles the user asked for. AMC uses this. The free feed still stops at 6."""
    try:
        radius = int(value or DEFAULT_RADIUS_MILES)
    except (TypeError, ValueError):
        radius = DEFAULT_RADIUS_MILES
    return max(1, min(radius, USER_MAX_RADIUS_MILES))


def miles_to_km(miles: float) -> float:
    """API distance is kilometers. The free plan stops at 10 km."""
    km = float(miles) * 1.60934
    return max(1.0, min(km, 10.0))


def geocode_us_zip(zip_code: str) -> tuple[float, float] | None:
    """Return (lat, lng) for a US zip, or None when the zip is unknown."""
    digits = ''.join(ch for ch in (zip_code or '') if ch.isdigit())
    if len(digits) < 5:
        return None
    digits = digits[:5]
    try:
        resp = requests.get(f'https://api.zippopotam.us/us/{digits}', timeout=15)
    except requests.RequestException as exc:
        logger.warning('Zip geocode failed for %s: %s', digits, exc)
        return None
    if resp.status_code != 200:
        return None
    places = (resp.json() or {}).get('places') or []
    if not places:
        return None
    try:
        return float(places[0]['latitude']), float(places[0]['longitude'])
    except (KeyError, TypeError, ValueError):
        return None


def _cinema_point(cinema: dict) -> tuple[float | None, float | None, str]:
    address = cinema.get('address') or ''
    if isinstance(address, dict):
        address = address.get('display_text') or ''
    display = ', '.join(
        part for part in (
            str(address).strip(),
            str(cinema.get('city') or '').strip(),
            str(cinema.get('region') or '').strip(),
            str(cinema.get('postalCode') or '').strip(),
        ) if part
    )
    try:
        lat = float(cinema.get('lat'))
        lng = float(cinema.get('lng'))
    except (TypeError, ValueError):
        lat = lng = None
    return lat, lng, display


def _miles_between(lat1, lng1, lat2, lng2) -> float | None:
    if None in (lat1, lng1, lat2, lng2):
        return None
    radius = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return radius * (2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)))


def _maps_url(lat, lng, address: str, name: str) -> str:
    if lat is not None and lng is not None:
        query = f'{lat},{lng}'
    else:
        query = ', '.join(part for part in (name, address) if part)
    return 'https://www.google.com/maps/search/?api=1&query=' + quote(query)


def _clock(iso_text: str) -> tuple[str, str, str] | None:
    """Return (sort key, day label, time label) in the cinema's own offset."""
    try:
        when = datetime.fromisoformat(str(iso_text))
    except ValueError:
        return None
    day = when.strftime('%a %b ') + str(when.day)
    clock = when.strftime('%I:%M %p').lstrip('0')
    return when.strftime('%Y-%m-%d %H:%M'), day, clock


def normalize_payload(payload: dict, *, center_lat: float, center_lng: float) -> list[dict]:
    """Group showtimes into movies, each with theaters and show days."""
    shows = payload.get('data') or payload.get('showtimes') or []
    grouped: dict[str, dict] = {}
    for show in shows:
        if not isinstance(show, dict):
            continue
        movie = show.get('movie') if isinstance(show.get('movie'), dict) else {}
        cinema = show.get('cinema') if isinstance(show.get('cinema'), dict) else {}
        parsed = _clock(show.get('startsAt') or show.get('start_at') or '')
        if parsed is None:
            continue
        sort_key, day_label, time_label = parsed
        tmdb = movie.get('tmdbId') if movie.get('tmdbId') is not None else movie.get('tmdb_id')
        movie_id = str(tmdb or movie.get('id') or show.get('movieId') or '')
        cinema_id = str(cinema.get('id') or show.get('cinemaId') or '')
        if not movie_id or not cinema_id:
            continue
        lat, lng, address = _cinema_point(cinema)
        try:
            year = int(movie.get('year')) if movie.get('year') is not None else None
        except (TypeError, ValueError):
            year = None
        bucket = grouped.setdefault(movie_id, {
            'isa_id': movie_id,
            'title': movie.get('title') or 'Untitled',
            'year': year,
            'imdb_id': '',
            'tmdb_id': tmdb,
            'trakt_id': None,
            'theaters': {},
        })
        theater = bucket['theaters'].setdefault(cinema_id, {
            'id': cinema_id,
            'name': cinema.get('name') or 'Theater',
            'website': cinema.get('website') or cinema.get('ticketingLink') or '',
            'address': address,
            'maps_url': _maps_url(lat, lng, address, cinema.get('name') or ''),
            'miles': _miles_between(center_lat, center_lng, lat, lng),
            'slots': [],
        })
        theater['slots'].append({
            'sort': sort_key,
            'day': day_label,
            'time': time_label,
            'booking_url': (
                show.get('bookingLink') or show.get('bookingUrl') or show.get('booking_link') or ''
            ),
        })

    out = []
    for movie in grouped.values():
        theaters = []
        for theater in movie['theaters'].values():
            theater['slots'].sort(key=lambda slot: slot['sort'])
            days = []
            for slot in theater['slots']:
                if not days or days[-1]['label'] != slot['day']:
                    days.append({'label': slot['day'], 'times': []})
                days[-1]['times'].append({
                    'date': slot['sort'][:10],
                    'label': slot['time'],
                    'booking_url': slot['booking_url'],
                })
            theater['days'] = days
            theater.pop('slots', None)
            if theater['miles'] is not None:
                theater['miles_label'] = (
                    '< 0.1 mi' if theater['miles'] < 0.1 else f"{theater['miles']:.1f} mi"
                )
            else:
                theater['miles_label'] = ''
            theaters.append(theater)
        theaters.sort(key=lambda row: (row['miles'] is None, row['miles'] or 0, row['name']))
        movie['theaters'] = theaters
        out.append(movie)
    out.sort(key=lambda row: (row['title'] or '').lower())
    return out


def _cache_key(zip_code: str, radius: int) -> str:
    return f'{zip_code}:{int(radius)}'


def _parse_day(value) -> datetime.date | None:
    text = str(value or '')[:10]
    try:
        return datetime.strptime(text, '%Y-%m-%d').date()
    except ValueError:
        return None


def _window(today):
    """Inclusive first and last day of the 7-day list."""
    return today, today + timedelta(days=SHOW_DAYS - 1)


def _missing_range(today, coverage_through):
    """
    Days still to download.

    ``None`` means the saved list already covers the next 7 days.
    A saved list with no coverage date downloads the whole window once.
    """
    need_from, need_through = _window(today)
    if coverage_through is None or coverage_through < today:
        return need_from, need_through
    start = coverage_through + timedelta(days=1)
    if start > need_through:
        return None
    return start, need_through


def _cache_is_fresh(fetched_at) -> bool:
    if fetched_at is None:
        return False
    return fetched_at >= datetime.utcnow() - timedelta(days=CACHE_DAYS)


def _read_cache(key: str):
    """Return the row, movies, and the first and last day that download covered."""
    row = ShowtimesCache.query.filter_by(cache_key=key).first()
    if row is None:
        return None, [], None, None
    try:
        data = json.loads(row.payload_json or '[]')
    except json.JSONDecodeError:
        return row, [], None, None
    if isinstance(data, dict):
        movies = data.get('movies') if isinstance(data.get('movies'), list) else []
        return (
            row,
            movies,
            _parse_day(data.get('coverage_from')),
            _parse_day(data.get('coverage_through')),
        )
    if isinstance(data, list):
        return row, data, None, None
    return row, [], None, None


def _replace_cached_movies(key: str, movies: list[dict]) -> None:
    """Write matched movies back without starting the 4-day clock over."""
    row = ShowtimesCache.query.filter_by(cache_key=key).first()
    if row is None:
        return
    try:
        data = json.loads(row.payload_json or '{}')
    except json.JSONDecodeError:
        data = {}
    if isinstance(data, dict):
        data['movies'] = movies
        row.payload_json = json.dumps(data)
    elif isinstance(data, list):
        row.payload_json = json.dumps(movies)
    else:
        return
    db.session.commit()


def _save_cache(key: str, movies: list[dict], coverage_from, coverage_through, fetched_at=None) -> None:
    blob = json.dumps({
        'coverage_from': coverage_from.isoformat(),
        'coverage_through': coverage_through.isoformat(),
        'movies': movies,
    })
    when = fetched_at or datetime.utcnow()
    row = ShowtimesCache.query.filter_by(cache_key=key).first()
    if row is None:
        db.session.add(ShowtimesCache(
            cache_key=key, payload_json=blob, fetched_at=when,
        ))
    else:
        row.payload_json = blob
        row.fetched_at = when
    db.session.commit()


def _fetched_at(key: str):
    row = ShowtimesCache.query.filter_by(cache_key=key).first()
    return row.fetched_at if row is not None else None


# Avoids downloading both feeds again on every page view after one of them fails.
_joint_attempts: dict[str, datetime] = {}


def _note_joint_attempt(zip_code: str) -> None:
    _joint_attempts[zip_code] = datetime.utcnow()


def _recent_joint_attempt(zip_code: str) -> bool:
    at = _joint_attempts.get(zip_code)
    return at is not None and datetime.utcnow() - at < timedelta(hours=1)


def _joint_refresh_due(
    force: bool,
    cinema_at,
    amc_at,
    cinema_on: bool,
    amc_on: bool,
    *,
    recent: bool,
) -> bool:
    """True when the free feed and AMC should download on this visit.

    They share one clock. A visit refreshes both when the user asks, when the
    older list is past 4 days, or when the two lists were saved apart.
    """
    if force:
        return True
    stamps = []
    if cinema_on:
        if cinema_at is None:
            return True
        stamps.append(cinema_at)
    if amc_on:
        if amc_at is None:
            return True
        stamps.append(amc_at)
    if not stamps:
        return False
    if not _cache_is_fresh(min(stamps)):
        return True
    if len(stamps) == 2 and abs(stamps[0] - stamps[1]) > timedelta(minutes=2):
        return not recent
    return False


def _format_refresh_at(when: datetime) -> str:
    from services.local_time import to_local
    local = to_local(when)
    clock = local.strftime('%I:%M %p').lstrip('0')
    return f"{local.strftime('%A, %B')} {local.day}, {local.year} at {clock}"


def _refresh_labels(zip_code: str, radius_value) -> dict:
    """Last time both lists were current, and when the next shared refresh is."""
    stamps = []
    cinema_at = _fetched_at(_cache_key(zip_code, clamp_radius(radius_value)))
    if cinema_at is not None and api_key():
        stamps.append(cinema_at)
    if _amc_enabled():
        amc_at = _fetched_at(f'amc:{zip_code}:{preferred_radius(radius_value)}')
        if amc_at is not None:
            stamps.append(amc_at)
    if not stamps and cinema_at is not None:
        stamps.append(cinema_at)
    if not stamps:
        return {'refreshed_label': '', 'next_refresh_label': ''}
    last = min(stamps)
    nxt = last + timedelta(days=CACHE_DAYS)
    return {
        'refreshed_label': _format_refresh_at(last),
        'next_refresh_label': _format_refresh_at(nxt),
    }


def _amc_enabled() -> bool:
    try:
        from services.amc_showtimes import amc_key
        return bool(amc_key())
    except Exception:
        return False


def _drop_before(movies: list[dict], today) -> list[dict]:
    """Hide showtimes from days that have already passed. Undated rows stay."""
    kept = []
    for movie in movies:
        theaters = []
        for theater in movie.get('theaters') or []:
            days = []
            for day in theater.get('days') or []:
                times = []
                for show in day.get('times') or []:
                    day_value = _parse_day(show.get('date'))
                    if day_value is not None and day_value < today:
                        continue
                    times.append(show)
                if times:
                    days.append({'label': day.get('label'), 'times': times})
            if days:
                copy = dict(theater)
                copy['days'] = days
                theaters.append(copy)
        if theaters:
            copy = dict(movie)
            copy['theaters'] = theaters
            kept.append(copy)
    return kept


def _movie_key(movie: dict) -> str:
    if movie.get('trakt_id'):
        try:
            return f"trakt:{int(movie['trakt_id'])}"
        except (TypeError, ValueError):
            pass
    if movie.get('tmdb_id'):
        return f"tmdb:{movie['tmdb_id']}"
    if movie.get('isa_id'):
        return f"id:{movie['isa_id']}"
    return 'title:' + (movie.get('title') or '').lower()


def _merge_movies(existing: list[dict], fresh: list[dict]) -> list[dict]:
    """Add new showtimes. The same theater and clock time is stored once."""
    by_movie: dict[str, dict] = {}
    order: list[str] = []

    def add(movie: dict) -> None:
        key = _movie_key(movie)
        if key not in by_movie:
            by_movie[key] = {
                'isa_id': movie.get('isa_id'),
                'title': movie.get('title') or 'Untitled',
                'year': movie.get('year'),
                'imdb_id': movie.get('imdb_id') or '',
                'tmdb_id': movie.get('tmdb_id'),
                'trakt_id': movie.get('trakt_id'),
                'theaters': {},
            }
            order.append(key)
        bucket = by_movie[key]
        if movie.get('trakt_id') and not bucket.get('trakt_id'):
            bucket['trakt_id'] = movie['trakt_id']
        if movie.get('title'):
            bucket['title'] = movie['title']
        for theater in movie.get('theaters') or []:
            tkey = str(theater.get('id') or (theater.get('name') or '').lower())
            slot = bucket['theaters'].setdefault(tkey, {
                'id': theater.get('id'),
                'name': theater.get('name') or 'Theater',
                'website': theater.get('website') or '',
                'address': theater.get('address') or '',
                'maps_url': theater.get('maps_url') or '',
                'miles': theater.get('miles'),
                'miles_label': theater.get('miles_label') or '',
                'days': [],
                '_seen': set(),
            })
            if theater.get('miles') is not None:
                slot['miles'] = theater['miles']
                slot['miles_label'] = theater.get('miles_label') or slot['miles_label']
            for day in theater.get('days') or []:
                for show in day.get('times') or []:
                    stamp = (show.get('date') or '', show.get('label') or '')
                    if stamp in slot['_seen']:
                        continue
                    slot['_seen'].add(stamp)
                    label = day.get('label')
                    match = next((item for item in slot['days'] if item['label'] == label), None)
                    if match is None:
                        match = {'label': label, 'times': []}
                        slot['days'].append(match)
                    match['times'].append({
                        'date': show.get('date'),
                        'label': show.get('label'),
                        'booking_url': show.get('booking_url') or '',
                    })

    for movie in existing:
        add(movie)
    for movie in fresh:
        add(movie)
    out = []
    for key in order:
        movie = by_movie[key]
        theaters = []
        for theater in movie['theaters'].values():
            theater.pop('_seen', None)
            theater['days'].sort(key=lambda day: (
                _parse_day((day.get('times') or [{}])[0].get('date')) or datetime.min.date()
            ).toordinal())
            theaters.append(theater)
        theaters.sort(key=lambda row: (row['miles'] is None, row['miles'] or 0, row['name']))
        movie['theaters'] = theaters
        out.append(movie)
    return out


def _fetch_pages(lat: float, lng: float, radius_miles: int, start, end) -> dict:
    """Read showtimes from ``start`` through ``end``, inclusive. At most MAX_PAGES requests."""
    key = api_key()
    headers = {'Authorization': f'Bearer {key}'}
    rows: list[dict] = []
    offset = 0
    for _ in range(MAX_PAGES):
        params = {
            'country': 'US',
            'near': f'{lat:.5f},{lng:.5f}',
            'radius_km': f'{miles_to_km(radius_miles):.1f}',
            'from': start.isoformat(),
            'to': end.isoformat(),
            'include': 'movie,cinema',
            'limit': PAGE_SIZE,
            'offset': offset,
        }
        resp = requests.get(
            f'{API_BASE}/showtimes', params=params, headers=headers, timeout=45,
        )
        if resp.status_code in (401, 403):
            raise PermissionError(
                'The showtimes key was rejected. Create a free key at api-cinema.com '
                'and set CINEMA_API_KEY in .env.'
            )
        if resp.status_code == 429:
            raise RuntimeError(
                'The free showtimes allowance for this week is used up. It resets Monday.'
            )
        resp.raise_for_status()
        body = resp.json() if resp.content else {}
        page = body.get('data') if isinstance(body, dict) else None
        if not isinstance(page, list) or not page:
            break
        rows.extend(row for row in page if isinstance(row, dict))
        if len(page) < PAGE_SIZE:
            break
        offset += len(page)
    return {'data': rows}


def _attach_trakt(user, movies: list[dict]) -> None:
    """Match each film to a local Trakt row, searching Trakt only for misses."""
    from services.sync_jobs import upsert_cached_media
    from services.trakt_client import api_request

    for movie in movies:
        imdb = movie.get('imdb_id') or ''
        tmdb = movie.get('tmdb_id')
        row = None
        if imdb:
            row = CachedMedia.query.filter_by(media_type='movie', imdb_id=imdb).first()
            if row is None and imdb.startswith('tt'):
                row = CachedMedia.query.filter_by(
                    media_type='movie', imdb_id=imdb[2:],
                ).first()
        if row is None and tmdb:
            try:
                row = CachedMedia.query.filter_by(
                    media_type='movie', tmdb_id=int(tmdb),
                ).first()
            except (TypeError, ValueError):
                row = None
        if row is None and tmdb and user is not None:
            try:
                hits = api_request(
                    'GET',
                    f'/search/tmdb/{int(tmdb)}',
                    user=user,
                    params={'type': 'movie', 'extended': 'full'},
                ) or []
            except Exception as exc:
                logger.warning('Trakt lookup for tmdb %s failed: %s', tmdb, exc)
                hits = []
            if hits:
                row = upsert_cached_media('movie', hits[0])
        if row is None and imdb and user is not None:
            try:
                hits = api_request(
                    'GET',
                    f'/search/imdb/{imdb}',
                    user=user,
                    params={'type': 'movie', 'extended': 'full'},
                ) or []
            except Exception as exc:
                logger.warning('Trakt lookup for %s failed: %s', imdb, exc)
                hits = []
            if hits:
                row = upsert_cached_media('movie', hits[0])
        if row is not None:
            movie['trakt_id'] = int(row.trakt_id)
    db.session.commit()


def apply_showtimes_prefs(prefs, zip_raw, radius_raw) -> str | None:
    """Store this user's zip and radius. Returns an error message, or None."""
    zip_code = ''.join(ch for ch in (zip_raw or '') if ch.isdigit())[:5]
    try:
        radius = int(radius_raw or DEFAULT_RADIUS_MILES)
    except (TypeError, ValueError):
        return 'Theater radius must be from 1 to 25 miles.'
    if radius < 1 or radius > USER_MAX_RADIUS_MILES:
        return 'Theater radius must be from 1 to 25 miles.'
    if zip_code and len(zip_code) != 5:
        return 'Theater zip must be 5 digits.'
    if not zip_code:
        prefs.showtimes_zip = ''
        prefs.showtimes_radius_miles = radius
        prefs.showtimes_lat = None
        prefs.showtimes_lng = None
        return None
    changed = (
        zip_code != (prefs.showtimes_zip or '')
        or radius != int(prefs.showtimes_radius_miles or DEFAULT_RADIUS_MILES)
        or prefs.showtimes_lat is None
    )
    if changed:
        point = geocode_us_zip(zip_code)
        if point is None:
            return f'Could not find coordinates for zip {zip_code}.'
        prefs.showtimes_lat, prefs.showtimes_lng = point
    prefs.showtimes_zip = zip_code
    prefs.showtimes_radius_miles = radius
    return None


def _load_cinema_theaters(user, prefs, *, force: bool = False, stamp: datetime | None = None) -> dict:
    """
    Return ``{notice, zip, radius, movies}`` for this user's zip.

    ``notice`` is set when that user still needs a zip, or the server has no API key.
    """
    zip_code = (getattr(prefs, 'showtimes_zip', None) or '').strip()
    try:
        radius = clamp_radius(getattr(prefs, 'showtimes_radius_miles', None))
    except (TypeError, ValueError):
        radius = DEFAULT_RADIUS_MILES
    result = {'notice': '', 'zip': zip_code, 'radius': radius, 'movies': []}
    if not zip_code:
        result['notice'] = 'Set your US zip under Preferences before this page can list theaters.'
        return result
    if not api_key():
        result['notice'] = (
            'Showtimes need a free key. Create a free account at api-cinema.com, '
            'put the key in .env as CINEMA_API_KEY, and restart.'
        )
        return result
    lat = getattr(prefs, 'showtimes_lat', None)
    lng = getattr(prefs, 'showtimes_lng', None)
    if lat is None or lng is None:
        point = geocode_us_zip(zip_code)
        if point is None:
            result['notice'] = f'Could not find coordinates for zip {zip_code}.'
            return result
        lat, lng = point
        prefs.showtimes_lat = lat
        prefs.showtimes_lng = lng
        db.session.commit()

    key = _cache_key(zip_code, radius)
    today = datetime.utcnow().date()
    need_from, need_through = _window(today)
    row, movies, _cov_from, cov_through = _read_cache(key)
    testing = bool(current_app.config.get('TESTING'))
    if testing:
        result['movies'] = _drop_before(movies, today)
        return result
    fresh = row is not None and _cache_is_fresh(row.fetched_at)
    if not force and fresh:
        from services.amc_showtimes import _backfill_trakt
        if _backfill_trakt(user, movies):
            _replace_cached_movies(key, movies)
        result['movies'] = _drop_before(movies, today)
        return result
    fetch = _missing_range(today, cov_through)
    if fetch is None:
        if row is not None and (stamp is not None or not fresh):
            row.fetched_at = stamp or datetime.utcnow()
            db.session.commit()
        result['movies'] = _drop_before(movies, today)
        return result
    try:
        payload = _fetch_pages(float(lat), float(lng), radius, fetch[0], fetch[1])
        fresh_movies = normalize_payload(payload, center_lat=float(lat), center_lng=float(lng))
        _attach_trakt(user, fresh_movies)
        if cov_through is None or cov_through < today:
            merged = _drop_before(fresh_movies, today)
        else:
            merged = _drop_before(_merge_movies(movies, fresh_movies), today)
        _save_cache(key, merged, need_from, need_through, fetched_at=stamp)
        try:
            from services.catalog_badges import invalidate_catalog_badges
            if user is not None and getattr(user, 'id', None) is not None:
                invalidate_catalog_badges(int(user.id))
        except Exception:
            logger.warning('Could not refresh the In theaters badge', exc_info=True)
        result['movies'] = merged
    except PermissionError as exc:
        result['notice'] = str(exc)
        result['movies'] = _drop_before(movies, today)
    except Exception as exc:
        logger.warning('Showtimes fetch failed: %s', exc)
        if movies:
            result['notice'] = 'Theater times could not be refreshed. Showing the last saved list.'
            result['movies'] = _drop_before(movies, today)
        else:
            result['notice'] = 'Theater times could not be loaded. Try Refresh later.'
    return result


def apply_listing_links(movies: list[dict]) -> None:
    """Copy a saved Trakt id onto the listing the user assigned it to."""
    isa_ids = [str(movie.get('isa_id') or '') for movie in movies if movie.get('isa_id')]
    if not isa_ids:
        return
    links = {
        row.isa_id: int(row.trakt_id)
        for row in TheaterListingLink.query.filter(TheaterListingLink.isa_id.in_(isa_ids)).all()
    }
    if not links:
        return
    media = {
        int(row.trakt_id): row
        for row in CachedMedia.query.filter(
            CachedMedia.media_type == 'movie',
            CachedMedia.trakt_id.in_(set(links.values())),
        ).all()
    }
    for movie in movies:
        trakt_id = links.get(str(movie.get('isa_id') or ''))
        if not trakt_id:
            continue
        movie['trakt_id'] = trakt_id
        row = media.get(trakt_id)
        if row is not None:
            movie['title'] = row.title or movie.get('title')
            movie['year'] = row.year or movie.get('year')


def listing_dismiss_key(isa_id: str = '', title: str = '', year=None) -> str:
    """Stable id for an In theaters row that has no Trakt movie."""
    isa = (isa_id or '').strip()
    if isa and len(isa) <= 80 and not any(ch.isspace() for ch in isa):
        return isa
    label = ' '.join((title or 'Untitled').split()).casefold()
    year_bit = ''
    try:
        if year not in (None, ''):
            year_bit = str(int(year))
    except (TypeError, ValueError):
        year_bit = ''
    return f'title:{label}|{year_bit}'[:160]


def dismissed_listing_keys(user_id: int) -> set[str]:
    """Listing keys this user removed from In theaters."""
    from models import UserDismissedTheaterListing

    rows = (
        UserDismissedTheaterListing.query
        .filter_by(user_id=user_id)
        .with_entities(UserDismissedTheaterListing.listing_key)
        .all()
    )
    return {row[0] for row in rows}


def dismiss_theater_listing(user_id: int, listing_key: str) -> str | None:
    """Remember a no-Trakt listing so the next refresh does not show it."""
    from models import UserDismissedTheaterListing

    key = (listing_key or '').strip()
    if not key or len(key) > 160:
        return 'That listing cannot be dismissed.'
    exists = UserDismissedTheaterListing.query.filter_by(
        user_id=user_id, listing_key=key,
    ).first()
    if exists is None:
        db.session.add(UserDismissedTheaterListing(
            user_id=user_id, listing_key=key,
        ))
    return None


def assign_listing(isa_id: str, trakt_id: int, user) -> str | None:
    """Remember that this theater listing is that Trakt movie."""
    isa_id = (isa_id or '').strip()
    if not isa_id or len(isa_id) > 80 or any(ch.isspace() for ch in isa_id):
        return 'That listing cannot be linked.'
    try:
        trakt_id = int(trakt_id)
    except (TypeError, ValueError):
        return 'Pick a movie from the search results.'
    media = CachedMedia.query.filter_by(media_type='movie', trakt_id=trakt_id).first()
    if media is None:
        return 'Open that movie from Search once, then use it for the listing.'
    row = TheaterListingLink.query.filter_by(isa_id=isa_id).first()
    if row is None:
        db.session.add(TheaterListingLink(
            isa_id=isa_id, trakt_id=trakt_id, user_id=int(user.id),
        ))
    else:
        row.trakt_id = trakt_id
        row.user_id = int(user.id)
    for cached in ShowtimesCache.query.all():
        try:
            data = json.loads(cached.payload_json or '{}')
        except json.JSONDecodeError:
            continue
        movies = data.get('movies') if isinstance(data, dict) else data
        if not isinstance(movies, list):
            continue
        changed = False
        for movie in movies:
            if str(movie.get('isa_id') or '') != isa_id:
                continue
            movie['trakt_id'] = trakt_id
            movie['title'] = media.title or movie.get('title')
            movie['year'] = media.year or movie.get('year')
            changed = True
        if changed:
            _replace_cached_movies(cached.cache_key, movies)
    db.session.commit()
    try:
        from services.catalog_badges import invalidate_catalog_badges
        invalidate_catalog_badges(int(user.id))
    except Exception:
        logger.warning('Could not refresh the In theaters badge', exc_info=True)
    return None


def cached_theater_movies(zip_code: str, radius_value) -> list[dict]:
    """Cinema snapshot plus the AMC snapshot for this zip."""
    _, cinema, _, _ = _read_cache(_cache_key(zip_code, clamp_radius(radius_value)))
    _, amc, _, _ = _read_cache(f'amc:{zip_code}:{preferred_radius(radius_value)}')
    if amc and cinema:
        movies = _merge_movies(cinema, amc)
    else:
        movies = amc or cinema
    apply_listing_links(movies)
    return movies


def refresh_due_theaters() -> int:
    """Download showtimes for accounts whose saved list is already 4 days old.

    The nav-cache job calls this. Opening the page still downloads if that
    job has not run. Days already saved are not requested again.
    """
    if current_app.config.get('TESTING'):
        return 0
    from models import User

    refreshed = 0
    users = User.query.filter_by(theaters_enabled=True, is_active_account=True).all()
    for user in users:
        prefs = user.preferences
        zip_code = (getattr(prefs, 'showtimes_zip', None) or '').strip()
        if not zip_code:
            continue
        radius_value = getattr(prefs, 'showtimes_radius_miles', None)
        due = _joint_refresh_due(
            False,
            _fetched_at(_cache_key(zip_code, clamp_radius(radius_value))),
            _fetched_at(f'amc:{zip_code}:{preferred_radius(radius_value)}'),
            bool(api_key()),
            _amc_enabled(),
            recent=_recent_joint_attempt(zip_code),
        )
        if not due:
            continue
        logger.info(
            'In theaters refresh user=%s zip=%s reason=scheduler',
            getattr(user, 'username', None) or user.id,
            zip_code,
        )
        try:
            load_in_theaters(user, prefs)
            refreshed += 1
        except Exception:
            logger.exception('In theaters refresh failed for %s', zip_code)
            db.session.rollback()
    return refreshed


def load_in_theaters(user, prefs, *, force: bool = False) -> dict:
    """Cinema showtimes, with AMC theaters added out to the saved radius.

    The free feed and AMC share one refresh. When either list is due, both
    update and keep the same timestamp.
    """
    testing = bool(current_app.config.get('TESTING'))
    zip_code = (getattr(prefs, 'showtimes_zip', None) or '').strip()
    radius_value = getattr(prefs, 'showtimes_radius_miles', None)
    due = False
    stamp = None
    if zip_code and not testing and (api_key() or _amc_enabled()):
        due = _joint_refresh_due(
            force,
            _fetched_at(_cache_key(zip_code, clamp_radius(radius_value))),
            _fetched_at(f'amc:{zip_code}:{preferred_radius(radius_value)}'),
            bool(api_key()),
            _amc_enabled(),
            recent=_recent_joint_attempt(zip_code),
        )
        if due:
            stamp = datetime.utcnow()
            _note_joint_attempt(zip_code)
    result = _load_cinema_theaters(user, prefs, force=bool(force or due), stamp=stamp)
    result['radius'] = preferred_radius(radius_value)
    if not testing:
        from services.amc_showtimes import merge_amc
        result = merge_amc(result, user, prefs, force=bool(force or due), stamp=stamp)
    apply_listing_links(result.get('movies') or [])
    if zip_code:
        result.update(_refresh_labels(zip_code, radius_value))
    else:
        result['refreshed_label'] = ''
        result['next_refresh_label'] = ''
    return result
