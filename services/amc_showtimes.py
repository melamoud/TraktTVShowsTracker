"""AMC theaters near a zip, from the AMC developer API.

The free cinema feed stops at 6 miles. This asks AMC for its own theaters
out to the radius saved on Preferences (up to 25 miles) and returns movies
in the same shape as that feed, so the two lists can be shown together.
"""

from __future__ import annotations

import logging
import re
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


def _amc_numeric_id(movie: dict) -> str:
    isa = str(movie.get('isa_id') or '')
    if isa.startswith('amc:') and isa[4:].isdigit():
        return isa[4:]
    return ''


def _fill_missing_meta(movies: list[dict]) -> None:
    """Copy a year and IMDb id from AMC when the showtime row left them blank.

    The first download looks up 40 movies, whichever ids appear first in the
    raw feed. A film on the card list can be saved with no year, and title
    matching skips a film with no year. Paper Tiger is one of those.
    """
    fetched = 0
    for movie in movies:
        if fetched >= 40:
            break
        if movie.get('trakt_id') or movie.get('meta_checked') or movie.get('year'):
            continue
        movie_id = _amc_numeric_id(movie)
        if not movie_id:
            continue
        try:
            body = _get(f'/v2/movies/{movie_id}')
        except Exception as exc:
            logger.warning('AMC movie %s lookup failed: %s', movie_id, exc)
            continue
        fetched += 1
        movie['meta_checked'] = True
        imdb = _imdb(body.get('imdbId'))
        year = _year(body.get('releaseDateUtc'))
        if imdb and not movie.get('imdb_id'):
            movie['imdb_id'] = imdb
        if year:
            movie['year'] = year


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


def clean_theater_title(title: str) -> str:
    """Drop a parenthetical that only repeats words already in the title.

    AMC publishes ``Spider-Man: (Brand New) Brand New Day``. Trakt's title is
    ``Spider-Man: Brand New Day``.
    """
    text = re.sub(r'\s+', ' ', (title or '').strip())
    changed = True
    while changed:
        changed = False
        for match in list(re.finditer(r'\(([^)]*)\)', text)):
            words = [
                word for word in re.findall(r"[A-Za-z0-9']+", match.group(1))
                if len(word) > 1
            ]
            if not words:
                continue
            rest = f'{text[:match.start()]} {text[match.end():]}'
            if all(re.search(rf'\b{re.escape(word)}\b', rest, re.I) for word in words):
                text = re.sub(r'\s+', ' ', f'{text[:match.start()]} {text[match.end():]}').strip(' :-')
                changed = True
                break
    return text


def _norm_title(title: str) -> str:
    return re.sub(r'[^a-z0-9]+', ' ', clean_theater_title(title).lower()).strip()


_EVENT_TAILS = (
    'sensory friendly screening',
    'imax early access',
    'early access',
    'special show',
)
_TITLE_PREFIXES = ("disney's ", "dr. seuss' ", "dr. seuss's ")
# Bump when the matcher learns a new title shape, so a saved miss is tried once more.
MATCH_PASS = 2


def candidate_queries(title: str) -> list[str]:
    """Search strings for one theater title, from the raw name to a shorter one.

    ``Mars Attacks! - 30th Anniversary`` also searches ``Mars Attacks!``.
    ``Disney's Hexed: Sensory Friendly Screening`` also searches ``Hexed``.
    ``Godzilla Minus Zero/Minus Color`` also searches ``Godzilla Minus Zero``.
    """
    found: list[str] = []
    seen: set[str] = set()

    def add(value: str) -> None:
        text = re.sub(r'\s+', ' ', (value or '').strip(' :-'))
        key = text.lower()
        if len(text) < 2 or key in seen:
            return
        seen.add(key)
        found.append(text)

    seeds = [clean_theater_title(title) or (title or '').strip()]
    pending = list(seeds)
    while pending:
        seed = pending.pop(0)
        before = len(found)
        add(seed)
        add(re.sub(r'\s*\([^)]*\)', '', seed))
        add(re.sub(
            r'\s*[-–—:]?\s*\d+(?:st|nd|rd|th)\s+anniversary\b',
            '', seed, flags=re.I,
        ))
        low = seed.lower()
        for tail in _EVENT_TAILS:
            if low.endswith(tail):
                add(seed[:len(seed) - len(tail)])
            mark = ': ' + tail
            pos = low.rfind(mark)
            if pos != -1:
                add(seed[:pos])
        if '/' in seed:
            add(seed.split('/', 1)[0])
        for prefix in _TITLE_PREFIXES:
            if low.startswith(prefix):
                add(seed[len(prefix):])
        if len(found) > before and len(found) < 8:
            pending.extend(found[before:])
    return found


def _repertory_title(title: str) -> bool:
    """An anniversary or special screening of an older film."""
    text = (title or '').lower()
    return 'anniversary' in text or 'sensory friendly' in text or 'special show' in text


def _choose_film(query: str, year: int, items: list[tuple[str, int | None, object]], *, allow_older: bool):
    """One film for this query. An exact same-year title wins."""
    wanted = _norm_title(query)
    same_exact = []
    same_sub = []
    older_exact = []
    for title, item_year, payload in items:
        exact = _norm_title(title) == wanted
        if exact and item_year == year:
            same_exact.append(payload)
        elif item_year == year and _same_film(query, title):
            same_sub.append(payload)
        elif exact and allow_older:
            older_exact.append(payload)
    if len(same_exact) == 1:
        return same_exact[0]
    if same_exact or len(same_sub) > 1:
        return None
    if len(same_sub) == 1:
        return same_sub[0]
    if len(older_exact) == 1:
        return older_exact[0]
    return None


def _same_film(query: str, candidate: str) -> bool:
    """True when the titles are the same film.

    AMC's ``Ramayana`` is Trakt's ``Ramayana: Rise of a Legend``. A hyphen
    inside a word stays put, so ``Spider-Man`` is not cut in half, and
    ``Ramayana`` does not match ``Ramayanam`` or ``Gremlins 2``.
    """
    wanted = _norm_title(query)
    if not wanted:
        return False
    if _norm_title(candidate) == wanted:
        return True
    text = re.sub(r'\s+', ' ', (candidate or '').strip())
    head = re.split(r'\s*(?::|\s[-–—])\s*', text, maxsplit=1)[0]
    return head != text and _norm_title(head) == wanted


def _unique_exact(query: str, items: list[tuple[str, object]]):
    """The one film whose title is this query. Two films with that name stay open."""
    wanted = _norm_title(query)
    exact = [payload for title, payload in items if wanted and _norm_title(title) == wanted]
    if len(exact) == 1:
        return exact[0]
    return None


def _title_match(user, movies: list[dict]) -> None:
    """Match films that still have no Trakt id.

    Search the cleaned title in that film's year. An exact title wins. A
    single subtitle also counts, so Ramayana can be Ramayana: Rise of a
    Legend. An anniversary or sensory screening can use the one older film
    with that title. A plain title keeps its year, so Gremlins in 2026 does
    not become the 1984 film. A listing with no year and no ids matches only
    when one Trakt movie has that exact title, as with Married to the Mob.
    """
    from models import CachedMedia, db
    from services.sync_jobs import upsert_cached_media
    from services.trakt_client import api_request

    if user is None:
        return
    checked = 0
    for movie in movies:
        if movie.get('trakt_id'):
            continue
        if movie.get('title_checked') and movie.get('match_pass') == MATCH_PASS:
            continue
        title = (movie.get('title') or '').strip()
        try:
            year = int(movie.get('year'))
        except (TypeError, ValueError):
            year = None
        if not title:
            continue
        if year is None:
            if movie.get('imdb_id') or movie.get('tmdb_id'):
                continue
            query = clean_theater_title(title) or title
            local = CachedMedia.query.filter(
                CachedMedia.media_type == 'movie',
                db.func.lower(CachedMedia.title) == query.lower(),
            ).all()
            exact_local = [
                row for row in local if _norm_title(row.title or '') == _norm_title(query)
            ]
            chosen = exact_local[0] if len(exact_local) == 1 else None
            if len(exact_local) > 1:
                movie['title_checked'] = True
                movie['match_pass'] = MATCH_PASS
                continue
            if chosen is None:
                if checked >= 40:
                    continue
                checked += 1
                try:
                    hits = api_request(
                        'GET', '/search/movie/exact', user=user,
                        params={'query': query, 'extended': 'full', 'limit': 10},
                    ) or []
                except Exception as exc:
                    logger.warning('Trakt title lookup for %s failed: %s', title, exc)
                    continue
                packed = []
                for hit in hits:
                    entity = hit.get('movie') if isinstance(hit, dict) else None
                    if isinstance(entity, dict):
                        packed.append((entity.get('title') or '', hit))
                chosen_hit = _unique_exact(query, packed)
                if chosen_hit is not None:
                    chosen = upsert_cached_media('movie', chosen_hit)
            movie['title_checked'] = True
            movie['match_pass'] = MATCH_PASS
            if chosen is not None:
                movie['trakt_id'] = int(chosen.trakt_id)
                movie['title'] = chosen.title or movie.get('title')
                movie['year'] = chosen.year or movie.get('year')
            continue
        queries = candidate_queries(title)
        if not queries:
            continue
        allow_older = _repertory_title(title)
        chosen = None
        for query in queries:
            local_filter = [
                CachedMedia.media_type == 'movie',
                db.func.lower(CachedMedia.title) == query.lower(),
            ]
            if '%' not in query and '_' not in query:
                local_filter[-1] = db.or_(
                    local_filter[-1],
                    CachedMedia.title.ilike(query + ':%'),
                )
            local = CachedMedia.query.filter(*local_filter).all()
            chosen = _choose_film(
                query, year,
                [(row.title or '', row.year, row) for row in local],
                allow_older=allow_older,
            )
            if chosen is not None:
                break
        if chosen is None:
            if checked >= 40:
                continue
            chosen_hit = None
            search_error = False
            seen_queries = set()
            for query in (queries[-1], queries[0]):
                if query in seen_queries or checked >= 40:
                    break
                seen_queries.add(query)
                checked += 1
                try:
                    hits = api_request(
                        'GET', '/search/movie/exact', user=user,
                        params={
                            'query': query,
                            'extended': 'full',
                            'limit': 10,
                            'years': str(year),
                        },
                    ) or []
                except Exception as exc:
                    logger.warning('Trakt title lookup for %s failed: %s', title, exc)
                    search_error = True
                    hits = []
                packed = []
                for hit in hits:
                    entity = hit.get('movie') if isinstance(hit, dict) else None
                    if not isinstance(entity, dict):
                        continue
                    packed.append((entity.get('title') or '', entity.get('year'), hit))
                chosen_hit = _choose_film(query, year, packed, allow_older=allow_older)
                if chosen_hit is not None or queries[-1] == queries[0]:
                    break
            if chosen_hit is not None:
                entity = chosen_hit.get('movie') if isinstance(chosen_hit, dict) else None
                chosen = upsert_cached_media('movie', chosen_hit)
                if chosen is not None and entity is not None and not chosen.title:
                    chosen.title = entity.get('title')
            if chosen is None and search_error:
                continue
        movie['title_checked'] = True
        movie['match_pass'] = MATCH_PASS
        if chosen is not None:
            movie['trakt_id'] = int(chosen.trakt_id)
            movie['title'] = chosen.title or movie.get('title')
            movie['year'] = chosen.year or year


def _movie_stamp(movie: dict):
    return (
        movie.get('trakt_id'), movie.get('title_checked'), movie.get('title'),
        movie.get('year'), movie.get('imdb_id'), movie.get('meta_checked'),
        movie.get('match_pass'),
    )


def _backfill_trakt(user, movies: list[dict]) -> bool:
    """Fill Trakt ids on a saved list. Returns True when the list changed."""
    before = [_movie_stamp(movie) for movie in movies]
    _fill_missing_meta(movies)
    gained = [
        movie for movie in movies
        if not movie.get('trakt_id') and movie.get('imdb_id')
    ]
    if gained:
        _attach_trakt(user, gained)
    _title_match(user, movies)
    after = [_movie_stamp(movie) for movie in movies]
    return before != after


def _store_cached_movies(key: str, movies: list[dict]) -> None:
    """Write matched movies back without starting the 4-day clock over."""
    import json

    from models import ShowtimesCache, db

    row = ShowtimesCache.query.filter_by(cache_key=key).first()
    if row is None:
        return
    try:
        data = json.loads(row.payload_json or '{}')
    except json.JSONDecodeError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    data['movies'] = movies
    row.payload_json = json.dumps(data)
    db.session.commit()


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
    _fill_missing_meta(movies)
    _attach_trakt(user, movies)
    _title_match(user, movies)
    return movies


def merge_amc(result: dict, user, prefs, *, force: bool = False, stamp: datetime | None = None) -> dict:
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
        if _backfill_trakt(user, movies):
            _store_cached_movies(key, movies)
        result['movies'] = _merge_movies(result.get('movies') or [], _drop_before(movies, today))
        return result
    start, end = _window(today)
    try:
        fresh_movies = fetch_amc_movies(float(lat), float(lng), radius, start, end, user)
        kept = _drop_before(fresh_movies, today)
        _save_cache(key, kept, start, end, fetched_at=stamp)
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
