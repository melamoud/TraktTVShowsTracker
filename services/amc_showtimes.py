"""AMC theaters near a zip, from the AMC developer API.

The free cinema feed stops at 6 miles. This asks AMC for its own theaters
out to the radius saved on Preferences (up to 25 miles) and returns movies
in the same shape as that feed, so the two lists can be shown together.
"""

from __future__ import annotations

import logging
from datetime import datetime

import requests
from flask import current_app

from services.showtimes import (
    _attach_trakt,
    _cache_is_fresh,
    _drop_before,
    _maps_url,
    _merge_movies,
    _read_cache,
    _save_cache,
    _window,
    normalize_payload,
    preferred_radius,
)

logger = logging.getLogger('app')

AMC_API = 'https://api.amctheatres.com'
MAX_THEATRES = 12
MAX_PAGES = 6


def amc_key() -> str:
    return (current_app.config.get('AMC_API_KEY') or '').strip()


def _cache_key(zip_code: str, radius: int) -> str:
    return f'amc:{zip_code}:{int(radius)}'


def _get(path: str, params: dict | None = None) -> dict:
    resp = requests.get(
        AMC_API + path,
        params=params or {},
        headers={
            'X-AMC-Vendor-Key': amc_key(),
            'Accept': 'application/json',
        },
        timeout=45,
    )
    if resp.status_code in (401, 403):
        raise PermissionError(
            'AMC has not authorized this vendor key yet. It is already saved. '
            'Try Refresh after AMC approves it.'
        )
    if resp.status_code == 400 and 'vendor' in (resp.text or '').lower():
        raise PermissionError(
            'AMC showtimes need a vendor key. Create one at developers.amctheatres.com '
            'and set AMC_API_KEY in .env.'
        )
    resp.raise_for_status()
    body = resp.json() if resp.content else {}
    return body if isinstance(body, dict) else {}


def _embedded_list(body: dict, name: str) -> list[dict]:
    embedded = body.get('_embedded') if isinstance(body.get('_embedded'), dict) else {}
    rows = embedded.get(name) or body.get(name) or []
    if not isinstance(rows, list):
        return []
    return [row for row in rows if isinstance(row, dict)]


def _pages(path: str, params: dict, name: str) -> list[dict]:
    rows: list[dict] = []
    query = dict(params)
    query['page-size'] = 100
    for page in range(1, MAX_PAGES + 1):
        query['page-number'] = page
        body = _get(path, query)
        chunk = _embedded_list(body, name)
        if not chunk:
            break
        rows.extend(chunk)
        try:
            count = int(body.get('count') or 0)
        except (TypeError, ValueError):
            count = 0
        if count and len(rows) >= count:
            break
        if len(chunk) < 100:
            break
    return rows


def _text(*values) -> str:
    for value in values:
        text = str(value or '').strip()
        if text:
            return text
    return ''


def theatres_from_locations(locations: list[dict], radius: int) -> list[dict]:
    """Keep AMC theatres inside ``radius`` miles."""
    found = []
    for item in locations:
        theatre = item.get('theatre') if isinstance(item.get('theatre'), dict) else None
        if theatre is None:
            embedded = item.get('_embedded') if isinstance(item.get('_embedded'), dict) else {}
            nested = embedded.get('theatre')
            theatre = nested if isinstance(nested, dict) else item
        if theatre.get('isClosed'):
            continue
        loc = theatre.get('location') if isinstance(theatre.get('location'), dict) else {}
        try:
            lat = float(loc.get('latitude'))
            lng = float(loc.get('longitude'))
        except (TypeError, ValueError):
            lat = lng = None
        try:
            miles = float(item.get('distance'))
        except (TypeError, ValueError):
            miles = None
        if miles is not None and miles > float(radius) + 0.05:
            continue
        theatre_id = theatre.get('id') or theatre.get('theatreId')
        if not theatre_id:
            continue
        name = _text(theatre.get('longName'), theatre.get('name'), 'AMC')
        address = ', '.join(
            part for part in (
                _text(loc.get('addressLine1')),
                _text(loc.get('city')),
                _text(loc.get('stateName'), loc.get('state')),
                _text(loc.get('postalCode')),
            ) if part
        )
        slug = _text(theatre.get('slug'))
        website = _text(
            theatre.get('websiteUrl'),
            f'https://www.amctheatres.com/movie-theatres/{slug}' if slug else '',
        )
        found.append({
            'id': str(theatre_id),
            'name': name,
            'website': website,
            'address': address,
            'lat': lat,
            'lng': lng,
            'miles': miles,
        })
        if len(found) >= MAX_THEATRES:
            break
    return found


def _imdb(value) -> str:
    text = str(value or '').strip()
    if text.startswith('tt'):
        return text
    if text.isdigit():
        return 'tt' + text
    return ''


def _year(value) -> int | None:
    text = str(value or '')[:4]
    if text.isdigit():
        try:
            return int(text)
        except ValueError:
            return None
    return None


def movies_from_showtimes(
    theatres: list[dict],
    showtimes: list[dict],
    movie_meta: dict,
    *,
    center_lat: float,
    center_lng: float,
    start,
    end,
) -> list[dict]:
    """Group AMC showtimes into the same movie cards as the cinema feed."""
    by_id = {row['id']: row for row in theatres}
    formats: dict[str, str] = {}
    rows = []
    for show in showtimes:
        if show.get('isCanceled'):
            continue
        local = str(show.get('showDateTimeLocal') or '')
        day = local[:10]
        if len(day) < 10 or day < start.isoformat() or day > end.isoformat():
            continue
        theatre = by_id.get(str(show.get('theatreId') or ''))
        if theatre is None:
            continue
        movie_id = show.get('movieId')
        meta = movie_meta.get(str(movie_id)) or {}
        booking = _text(show.get('purchaseUrl'), show.get('mobilePurchaseUrl'))
        premium = _text(show.get('premiumFormat'))
        if booking and premium:
            formats[booking] = premium
        rows.append({
            'startsAt': local,
            'bookingLink': booking,
            'movie': {
                'id': f'amc:{movie_id}',
                'title': _text(show.get('movieName'), 'Untitled'),
                'year': meta.get('year'),
                'imdb': meta.get('imdb') or '',
            },
            'cinema': {
                'id': f"amc:{theatre['id']}",
                'name': theatre['name'],
                'website': theatre['website'],
                'address': theatre['address'],
                'lat': theatre['lat'],
                'lng': theatre['lng'],
            },
        })
    movies = normalize_payload(
        {'data': rows}, center_lat=center_lat, center_lng=center_lng,
    )
    for movie in movies:
        for source in rows:
            if source['movie']['id'] == movie.get('isa_id') and source['movie'].get('imdb'):
                movie['imdb_id'] = source['movie']['imdb']
                if source['movie'].get('year') and not movie.get('year'):
                    movie['year'] = source['movie']['year']
                break
        for theater in movie.get('theaters') or []:
            if theater.get('miles') is None:
                match = next(
                    (item for item in theatres if f"amc:{item['id']}" == str(theater.get('id'))),
                    None,
                )
                if match and match.get('miles') is not None:
                    theater['miles'] = match['miles']
                    theater['miles_label'] = (
                        '< 0.1 mi' if match['miles'] < 0.1 else f"{match['miles']:.1f} mi"
                    )
            if not theater.get('maps_url'):
                theater['maps_url'] = _maps_url(
                    None, None, theater.get('address') or '', theater.get('name') or '',
                )
            for day in theater.get('days') or []:
                for show in day.get('times') or []:
                    extra = formats.get(show.get('booking_url') or '')
                    if extra and extra not in (show.get('label') or ''):
                        show['label'] = f"{show.get('label') or ''} {extra}".strip()
    return movies


def _movie_meta(movie_ids: list[str]) -> dict:
    meta = {}
    for movie_id in movie_ids[:40]:
        try:
            body = _get(f'/v2/movies/{movie_id}')
        except Exception as exc:
            logger.warning('AMC movie %s lookup failed: %s', movie_id, exc)
            continue
        meta[str(movie_id)] = {
            'imdb': _imdb(body.get('imdbId')),
            'year': _year(body.get('releaseDateUtc')),
        }
    return meta


def _title_match(user, movies: list[dict]) -> None:
    """Match AMC films that came back without an IMDb id."""
    from services.sync_jobs import upsert_cached_media
    from services.trakt_client import api_request

    if user is None:
        return
    left = 0
    for movie in movies:
        if movie.get('trakt_id') or movie.get('imdb_id') or movie.get('tmdb_id'):
            continue
        title = (movie.get('title') or '').strip()
        year = movie.get('year')
        if not title or not year or left >= 20:
            continue
        left += 1
        try:
            hits = api_request(
                'GET', '/search/movie', user=user,
                params={'query': title, 'extended': 'full'},
            ) or []
        except Exception as exc:
            logger.warning('Trakt title lookup for %s failed: %s', title, exc)
            continue
        for hit in hits:
            entity = hit.get('movie') if isinstance(hit, dict) else None
            if not isinstance(entity, dict):
                continue
            if entity.get('year') != year:
                continue
            row = upsert_cached_media('movie', hit)
            if row is not None:
                movie['trakt_id'] = int(row.trakt_id)
            break


def fetch_amc_movies(lat: float, lng: float, radius: int, start, end, user) -> list[dict]:
    locations = _pages('/v2/locations', {
        'latitude': f'{lat:.5f}',
        'longitude': f'{lng:.5f}',
        'radius': int(radius),
    }, 'locations')
    theatres = theatres_from_locations(locations, radius)
    showtimes = []
    for theatre in theatres:
        showtimes.extend(_pages(
            f"/v2/theatres/{theatre['id']}/showtimes", {}, 'showtimes',
        ))
    movie_ids = []
    seen = set()
    for show in showtimes:
        movie_id = str(show.get('movieId') or '')
        if movie_id and movie_id not in seen:
            seen.add(movie_id)
            movie_ids.append(movie_id)
    movies = movies_from_showtimes(
        theatres, showtimes, _movie_meta(movie_ids),
        center_lat=lat, center_lng=lng, start=start, end=end,
    )
    _attach_trakt(user, movies)
    _title_match(user, movies)
    return movies


def merge_amc(result: dict, user, prefs, *, force: bool = False) -> dict:
    """Add the saved or freshly downloaded AMC list onto a cinema result."""
    zip_code = (result.get('zip') or '').strip()
    if not zip_code:
        return result
    radius = preferred_radius(getattr(prefs, 'showtimes_radius_miles', None))
    if not amc_key():
        if not result.get('notice'):
            result['notice'] = (
                'AMC theaters need a vendor key. Create one at developers.amctheatres.com, '
                'put it in .env as AMC_API_KEY, and restart.'
            )
        return result
    lat = getattr(prefs, 'showtimes_lat', None)
    lng = getattr(prefs, 'showtimes_lng', None)
    if lat is None or lng is None:
        return result
    key = _cache_key(zip_code, radius)
    today = datetime.utcnow().date()
    row, movies, _, _ = _read_cache(key)
    fresh = row is not None and _cache_is_fresh(row.fetched_at)
    if not force and fresh:
        result['movies'] = _merge_movies(result.get('movies') or [], _drop_before(movies, today))
        return result
    start, end = _window(today)
    try:
        fresh_movies = fetch_amc_movies(float(lat), float(lng), radius, start, end, user)
        kept = _drop_before(fresh_movies, today)
        _save_cache(key, kept, start, end)
        result['movies'] = _merge_movies(result.get('movies') or [], kept)
        try:
            from services.catalog_badges import invalidate_catalog_badges
            if user is not None and getattr(user, 'id', None) is not None:
                invalidate_catalog_badges(int(user.id))
        except Exception:
            logger.warning('Could not refresh the In theaters badge', exc_info=True)
    except PermissionError as exc:
        if not result.get('notice'):
            result['notice'] = str(exc)
        result['movies'] = _merge_movies(result.get('movies') or [], _drop_before(movies, today))
    except Exception as exc:
        logger.warning('AMC showtimes fetch failed: %s', exc)
        if movies:
            if not result.get('notice'):
                result['notice'] = 'AMC times could not be refreshed. Showing the last saved AMC list.'
            result['movies'] = _merge_movies(
                result.get('movies') or [], _drop_before(movies, today),
            )
        elif not result.get('notice'):
            result['notice'] = 'AMC theaters could not be loaded. Try Refresh later.'
    return result
