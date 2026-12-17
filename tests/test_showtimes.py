"""Nearby theater listings: grouping, and the page using a saved snapshot."""

import json
from datetime import date, datetime, timedelta
from unittest.mock import patch

from models import CachedMedia, ShowtimesCache, User, UserPreference, db
from services.amc_showtimes import (
    _backfill_trakt, _same_film, _title_match, candidate_queries,
    clean_theater_title, movies_from_showtimes, theatres_from_locations,
)
from services.showtimes import (
    _drop_before, _merge_movies, _missing_range, clamp_radius, miles_to_km,
    normalize_payload, preferred_radius,
)
from tests.conftest import login_client


def _payload():
    return {
        'data': [{
            'startsAt': '2099-06-15T19:30:00',
            'bookingLink': 'https://cinema.example/tickets/1',
            'movie': {'id': '9', 'title': 'Matched Film', 'year': 2026, 'tmdbId': 9},
            'cinema': {
                'id': '3',
                'name': 'Main Street Cinema',
                'website': 'https://cinema.example',
                'address': '1 Main St',
                'lat': 40.75,
                'lng': -73.99,
            },
        }],
    }


def test_six_miles_stays_inside_the_free_cap():
    assert miles_to_km(6) < 10
    assert miles_to_km(40) == 10
    assert clamp_radius(15) == 6
    assert preferred_radius(15) == 15
    assert preferred_radius(40) == 25


def test_amc_listing_keeps_a_theater_inside_the_saved_radius():
    theatres = theatres_from_locations([{
        'distance': 9.0,
        '_embedded': {'theatre': {
            'id': 440,
            'name': 'AMC Framingham 16',
            'slug': 'amc-framingham-16',
            'websiteUrl': 'https://www.amctheatres.com/movie-theatres/amc-framingham-16',
            'location': {
                'addressLine1': '22 Flutie Pass',
                'city': 'Framingham',
                'state': 'MA',
                'postalCode': '01701',
                'latitude': 42.30,
                'longitude': -71.39,
            },
        }},
    }, {
        'distance': 30,
        'theatre': {'id': 999, 'name': 'AMC Too Far', 'location': {'latitude': 1, 'longitude': 1}},
    }], 15)
    assert [row['name'] for row in theatres] == ['AMC Framingham 16']
    movies = movies_from_showtimes(
        theatres,
        [{
            'theatreId': 440,
            'movieId': 59505,
            'movieName': 'Spider-Man: Brand New Day',
            'showDateTimeLocal': '2026-12-06T19:00:00',
            'purchaseUrl': 'https://www.amctheatres.com/showtimes/59505',
            'premiumFormat': 'IMAX',
        }, {
            'theatreId': 440,
            'movieId': 1,
            'movieName': 'Old',
            'showDateTimeLocal': '2026-12-01T19:00:00',
            'purchaseUrl': 'https://www.amctheatres.com/old',
        }],
        {'59505': {'imdb': 'tt123', 'year': 2026}},
        center_lat=42.35,
        center_lng=-71.23,
        start=date(2026, 12, 6),
        end=date(2026, 12, 12),
    )
    assert len(movies) == 1
    assert movies[0]['title'] == 'Spider-Man: Brand New Day'
    assert movies[0]['imdb_id'] == 'tt123'
    assert movies[0]['year'] == 2026
    theater = movies[0]['theaters'][0]
    assert theater['name'] == 'AMC Framingham 16'
    assert theater['miles'] > 5
    assert theater['days'][0]['times'][0]['label'] == '7:00 PM IMAX'


def test_redundant_parenthetical_is_removed_before_the_trakt_search():
    assert clean_theater_title('Spider-Man: (Brand New) Brand New Day') == (
        'Spider-Man: Brand New Day'
    )
    assert clean_theater_title('The Cat in the Hat') == 'The Cat in the Hat'


def test_title_match_picks_the_year_and_ignores_a_blank_imdb(app, user):
    from unittest.mock import patch

    from models import User

    hits = [
        {'movie': {'title': 'The Cat in the Hat', 'year': 2003, 'ids': {'trakt': 1}}},
        {'movie': {'title': 'The Cat in the Hat', 'year': 2026, 'ids': {'trakt': 899502}}},
    ]
    spider = [{
        'movie': {
            'title': 'Spider-Man: Brand New Day',
            'year': 2026,
            'ids': {'trakt': 905132},
        },
    }]
    movies = [
        {'title': 'The Cat in the Hat', 'year': 2026, 'imdb_id': ''},
        {'title': 'Spider-Man: (Brand New) Brand New Day', 'year': 2026, 'imdb_id': ''},
    ]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', side_effect=[hits, spider]):
            _title_match(account, movies)
    assert movies[0]['trakt_id'] == 899502
    assert movies[0]['title'] == 'The Cat in the Hat'
    assert movies[1]['trakt_id'] == 905132
    assert movies[1]['title'] == 'Spider-Man: Brand New Day'


def test_paper_tiger_gets_its_year_from_amc_then_the_saved_trakt_row(app, user):
    from unittest.mock import patch

    movies = [{
        'isa_id': 'amc:84308',
        'title': 'Paper Tiger',
        'year': None,
        'imdb_id': '',
        'trakt_id': None,
    }]
    body = {'name': 'Paper Tiger', 'imdbId': None, 'releaseDateUtc': '2026-11-13T06:00:00Z'}
    with app.app_context():
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=1128752, title='Paper Tiger', year=2026,
            imdb_id='tt34385689',
        ))
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=74935, title='Paper Tiger', year=1975,
        ))
        db.session.commit()
        account = db.session.get(User, user)
        with patch('services.amc_showtimes._get', return_value=body) as amc_get, \
                patch('services.trakt_client.api_request') as trakt_search:
            changed = _backfill_trakt(account, movies)
    assert changed is True
    amc_get.assert_called_once()
    trakt_search.assert_not_called()
    assert movies[0]['year'] == 2026
    assert movies[0]['trakt_id'] == 1128752
    assert movies[0]['title'] == 'Paper Tiger'


def test_candidate_queries_shorten_event_titles():
    assert candidate_queries('Wild Horse Nine') == ['Wild Horse Nine']
    assert 'Mars Attacks!' in candidate_queries('Mars Attacks! - 30th Anniversary')
    assert 'Hexed' in candidate_queries("Disney's Hexed: Sensory Friendly Screening")
    assert 'Godzilla Minus Zero' in candidate_queries('Godzilla Minus Zero/Minus Color')
    assert 'Love Actually' in candidate_queries('Love Actually (HFS26)')
    assert 'Violent Night 2' in candidate_queries('Violent Night 2: Sensory Friendly Screening')


def test_wild_horse_nine_matches_the_2026_film(app, user):
    from unittest.mock import patch

    hits = [{'movie': {'title': 'Wild Horse Nine', 'year': 2026, 'ids': {'trakt': 715370}}}]
    movies = [{'title': 'Wild Horse Nine', 'year': 2026, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits):
            _title_match(account, movies)
    assert movies[0]['trakt_id'] == 715370
    assert movies[0]['title'] == 'Wild Horse Nine'


def test_anniversary_screening_uses_the_original_film(app, user):
    from unittest.mock import patch

    hits = [{'movie': {'title': 'Mars Attacks!', 'year': 1996, 'ids': {'trakt': 45}}}]
    movies = [{
        'title': 'Mars Attacks! - 30th Anniversary',
        'year': 2026, 'imdb_id': '', 'trakt_id': None,
    }]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits) as trakt_search:
            _title_match(account, movies)
    trakt_search.assert_called()
    assert movies[0]['trakt_id'] == 45
    assert movies[0]['title'] == 'Mars Attacks!'


def test_plain_title_does_not_take_an_older_film(app, user):
    from unittest.mock import patch

    hits = [{'movie': {'title': 'Gremlins', 'year': 1984, 'ids': {'trakt': 769}}}]
    movies = [{'title': 'Gremlins', 'year': 2026, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits):
            _title_match(account, movies)
    assert movies[0].get('trakt_id') is None


def test_short_theater_title_matches_one_subtitle():
    assert _same_film('Ramayana', 'Ramayana: Rise of a Legend')
    assert _same_film('Spider-Man: Brand New Day', 'Spider-Man: Brand New Day')
    assert not _same_film('Ramayana', 'Ramayanam')
    assert not _same_film('Gremlins', 'Gremlins 2')
    assert not _same_film('Spider-Man', 'Spider')


def test_ramayana_uses_the_saved_subtitle(app, user):
    from unittest.mock import patch

    movies = [{'title': 'Ramayana', 'year': 2026, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=491363, title='Ramayana: Rise of a Legend',
            year=2026, imdb_id='tt27988879',
        ))
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=1014649, title='Ramayana', year=1976,
        ))
        db.session.commit()
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request') as trakt_search:
            _title_match(account, movies)
    trakt_search.assert_not_called()
    assert movies[0]['trakt_id'] == 491363
    assert movies[0]['title'] == 'Ramayana: Rise of a Legend'


def test_ramayana_search_keeps_the_one_2026_subtitle(app, user):
    from unittest.mock import patch

    hits = [
        {'movie': {'title': 'Ramayana', 'year': 1976, 'ids': {'trakt': 1014649}}},
        {'movie': {'title': 'Ramayana: Rise of a Legend', 'year': 2026, 'ids': {'trakt': 491363}}},
        {'movie': {'title': 'Ramayanam', 'year': 2026, 'ids': {'trakt': 9}}},
    ]
    movies = [{'title': 'Ramayana', 'year': 2026, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits):
            _title_match(account, movies)
    assert movies[0]['trakt_id'] == 491363
    assert movies[0]['title'] == 'Ramayana: Rise of a Legend'


def test_two_subtitles_in_the_same_year_stay_unmatched(app, user):
    from unittest.mock import patch

    hits = [
        {'movie': {'title': 'Ramayana: Rise of a Legend', 'year': 2026, 'ids': {'trakt': 491363}}},
        {'movie': {'title': 'Ramayana: The Epic', 'year': 2026, 'ids': {'trakt': 38948}}},
    ]
    movies = [{'title': 'Ramayana', 'year': 2026, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits):
            _title_match(account, movies)
    assert movies[0].get('trakt_id') is None


def test_same_film_from_amc_and_the_cinema_feed_is_one_card():
    cinema = {
        'title': 'Spider-Man: Brand New Day',
        'trakt_id': 77,
        'tmdb_id': 9,
        'theaters': [{'id': 'west', 'name': 'West Newton Cinema', 'miles': 0.1, 'days': []}],
    }
    amc = {
        'title': 'Spider-Man: Brand New Day',
        'trakt_id': 77,
        'isa_id': 'amc:59505',
        'theaters': [{'id': 'amc:440', 'name': 'AMC Framingham 16', 'miles': 9.0, 'days': []}],
    }
    merged = _merge_movies([cinema], [amc])
    assert len(merged) == 1
    assert {row['name'] for row in merged[0]['theaters']} == {
        'West Newton Cinema', 'AMC Framingham 16',
    }


def test_refresh_downloads_only_days_not_already_saved():
    today = date(2026, 12, 10)
    assert _missing_range(today, date(2026, 12, 12)) == (date(2026, 12, 13), date(2026, 12, 16))
    assert _missing_range(today, date(2026, 12, 16)) is None
    assert _missing_range(today, None) == (date(2026, 12, 10), date(2026, 12, 16))


def test_merge_keeps_one_copy_of_a_showtime_and_drops_past_days():
    existing = [{
        'title': 'Matched Film',
        'tmdb_id': 9,
        'theaters': [{
            'id': '3',
            'name': 'Main Street Cinema',
            'miles': 1.2,
            'days': [{
                'label': 'Sat Dec 6',
                'times': [{'date': '2026-12-06', 'label': '7:30 PM', 'booking_url': ''}],
            }, {
                'label': 'Sun Dec 7',
                'times': [{'date': '2026-12-07', 'label': '4:00 PM', 'booking_url': ''}],
            }],
        }],
    }]
    fresh = [{
        'title': 'Matched Film',
        'tmdb_id': 9,
        'theaters': [{
            'id': '3',
            'name': 'Main Street Cinema',
            'miles': 1.2,
            'days': [{
                'label': 'Sun Dec 7',
                'times': [{'date': '2026-12-07', 'label': '4:00 PM', 'booking_url': ''}],
            }, {
                'label': 'Mon Dec 8',
                'times': [{'date': '2026-12-08', 'label': '5:00 PM', 'booking_url': ''}],
            }],
        }],
    }]
    merged = _drop_before(_merge_movies(existing, fresh), date(2026, 12, 7))
    times = [
        show['label']
        for day in merged[0]['theaters'][0]['days']
        for show in day['times']
    ]
    assert times == ['4:00 PM', '5:00 PM']


def test_normalize_groups_a_showtime_under_its_theater():
    movies = normalize_payload(_payload(), center_lat=40.76, center_lng=-73.98)
    assert len(movies) == 1
    movie = movies[0]
    assert movie['title'] == 'Matched Film'
    assert movie['year'] == 2026
    assert movie['tmdb_id'] == 9
    theater = movie['theaters'][0]
    assert theater['name'] == 'Main Street Cinema'
    assert theater['website'] == 'https://cinema.example'
    assert 'google.com/maps' in theater['maps_url']
    assert theater['days'][0]['times'][0]['label'] == '7:30 PM'
    assert theater['days'][0]['times'][0]['booking_url'].endswith('/tickets/1')


def test_theaters_stay_hidden_until_an_admin_allows_them(app, client, user):
    login_client(client, app, user)
    prefs_html = client.get('/preferences').get_data(as_text=True)
    assert 'name="showtimes_zip"' not in prefs_html
    assert 'href="/theaters"' not in prefs_html
    assert client.get('/theaters').status_code == 404


def test_theaters_page_uses_saved_snapshot_and_trakt_card(app, client, user):
    with app.app_context():
        account = db.session.get(User, user)
        account.theaters_enabled = True
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.genres_json = json.dumps(['Drama'])
        prefs.showtimes_zip = '10001'
        prefs.showtimes_radius_miles = 6
        prefs.showtimes_lat = 40.75
        prefs.showtimes_lng = -73.99
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=4242, title='Matched Film',
            year=2026, imdb_id='tt0000009', genres_json=json.dumps(['Drama']),
        ))
        movies = normalize_payload(_payload(), center_lat=40.75, center_lng=-73.99)
        movies[0]['trakt_id'] = 4242
        db.session.add(ShowtimesCache(
            cache_key='10001:6',
            payload_json=json.dumps(movies),
            fetched_at=datetime.utcnow(),
        ))
        db.session.commit()
        app.config['CINEMA_API_KEY'] = 'test-key'

    login_client(client, app, user)
    prefs_html = client.get('/preferences').get_data(as_text=True)
    assert 'name="showtimes_zip"' in prefs_html
    assert 'value="10001"' in prefs_html
    html = client.get('/theaters').get_data(as_text=True)
    assert 'Matched Film' in html
    assert 'Preference match' in html
    assert 'Main Street Cinema' in html
    assert 'Maps' in html
    assert '7:30 PM' in html
    assert 'data-action="log"' in html
    assert 'data-action="lists-edit"' in html
    assert 'data-action="found-on"' in html
    assert 'data-action="theater-skip"' in html
    assert 'title="Matches / new"' in html
    assert '>1/1</span>' in html
    assert 'Last refresh' in html
    assert 'Next refresh' in html


def test_title_without_a_year_matches_the_one_saved_film(app, user):
    from unittest.mock import patch

    movies = [{
        'title': 'Married To The Mob',
        'year': None,
        'imdb_id': '',
        'tmdb_id': None,
        'trakt_id': None,
    }]
    with app.app_context():
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=1638, title='Married to the Mob', year=1988,
        ))
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=40005, title='I Married a Mobster', year=2011,
        ))
        db.session.commit()
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request') as trakt_search:
            _title_match(account, movies)
    trakt_search.assert_not_called()
    assert movies[0]['trakt_id'] == 1638
    assert movies[0]['title'] == 'Married to the Mob'
    assert movies[0]['year'] == 1988


def test_title_without_a_year_stays_open_when_two_films_share_it(app, user):
    from unittest.mock import patch

    movies = [{'title': 'The Maltese Falcon', 'year': None, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=799, title='The Maltese Falcon', year=1941,
        ))
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=17571, title='The Maltese Falcon', year=1931,
        ))
        db.session.commit()
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request') as trakt_search:
            _title_match(account, movies)
    trakt_search.assert_not_called()
    assert movies[0].get('trakt_id') is None


def test_title_without_a_year_uses_the_one_trakt_hit(app, user):
    from unittest.mock import patch

    hits = [
        {'movie': {'title': 'Married to the Mob', 'year': 1988, 'ids': {'trakt': 1638}}},
        {'movie': {'title': 'I Married a Mobster', 'year': 2011, 'ids': {'trakt': 40005}}},
    ]
    movies = [{'title': 'Married To The Mob', 'year': None, 'imdb_id': '', 'trakt_id': None}]
    with app.app_context():
        account = db.session.get(User, user)
        with patch('services.trakt_client.api_request', return_value=hits):
            _title_match(account, movies)
    assert movies[0]['trakt_id'] == 1638
    assert movies[0]['year'] == 1988


def test_both_feeds_refresh_together_when_their_saved_times_differ(app, user):
    from services.showtimes import _joint_attempts, load_in_theaters

    _joint_attempts.clear()
    now = datetime.utcnow()
    today = now.date()
    covered = json.dumps({
        'coverage_from': today.isoformat(),
        'coverage_through': (today + timedelta(days=6)).isoformat(),
        'movies': [],
    })
    with app.app_context():
        account = db.session.get(User, user)
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.showtimes_zip = '02465'
        prefs.showtimes_radius_miles = 15
        prefs.showtimes_lat = 42.35
        prefs.showtimes_lng = -71.23
        db.session.add(ShowtimesCache(
            cache_key='02465:6', payload_json=covered,
            fetched_at=now - timedelta(days=3),
        ))
        db.session.add(ShowtimesCache(
            cache_key='amc:02465:15', payload_json=covered, fetched_at=now,
        ))
        db.session.commit()
        app.config['TESTING'] = False
        app.config['CINEMA_API_KEY'] = 'cinema-key'
        app.config['AMC_API_KEY'] = 'amc-key'
        with patch('services.showtimes._fetch_pages') as cinema_fetch, \
             patch('services.amc_showtimes.fetch_amc_movies', return_value=[]) as amc_fetch:
            result = load_in_theaters(account, prefs)
        cinema_fetch.assert_not_called()
        amc_fetch.assert_called_once()
        cinema_at = ShowtimesCache.query.filter_by(cache_key='02465:6').one().fetched_at
        amc_at = ShowtimesCache.query.filter_by(cache_key='amc:02465:15').one().fetched_at
        assert abs((cinema_at - amc_at).total_seconds()) < 2
        assert ' at ' in result['refreshed_label']
        assert ' at ' in result['next_refresh_label']
    _joint_attempts.clear()


def test_assigned_trakt_id_sticks_on_the_listing(app, user):
    from services.showtimes import apply_listing_links, assign_listing

    with app.app_context():
        account = db.session.get(User, user)
        db.session.add(CachedMedia(
            media_type='movie', trakt_id=715370, title='Wild Horse Nine', year=2026,
        ))
        db.session.commit()
        message = assign_listing('amc:82937', 715370, account)
        movies = [{
            'isa_id': 'amc:82937',
            'title': 'Wild Horse Nine',
            'year': None,
            'trakt_id': None,
        }]
        apply_listing_links(movies)
    assert message is None
    assert movies[0]['trakt_id'] == 715370
    assert movies[0]['title'] == 'Wild Horse Nine'
    assert movies[0]['year'] == 2026


def test_unmatched_listing_stays_gone_after_dismiss(app, client, user):
    movies = [{
        'isa_id': 'amc:999',
        'title': 'Dirty Listing',
        'year': 2026,
        'trakt_id': None,
        'theaters': [{'name': 'AMC', 'miles': 2.0, 'days': [
            {'label': 'Soon', 'times': [{'label': '7:30 PM'}]},
        ]}],
    }, {
        'isa_id': 'amc:1000',
        'title': 'Kept Listing',
        'year': 2026,
        'trakt_id': None,
        'theaters': [{'name': 'AMC', 'miles': 3.0, 'days': [
            {'label': 'Soon', 'times': [{'label': '8:00 PM'}]},
        ]}],
    }]
    with app.app_context():
        account = db.session.get(User, user)
        account.theaters_enabled = True
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.showtimes_zip = '10001'
        prefs.showtimes_radius_miles = 6
        db.session.add(ShowtimesCache(
            cache_key='10001:6',
            payload_json=json.dumps(movies),
            fetched_at=datetime.utcnow(),
        ))
        db.session.commit()
        app.config['CINEMA_API_KEY'] = 'test-key'

    login_client(client, app, user)
    html = client.get('/theaters').get_data(as_text=True)
    assert 'Dirty Listing' in html
    assert 'Kept Listing' in html
    assert 'data-action="theater-dismiss"' in html
    resp = client.post('/api/theaters/dismiss', json={'listing_key': 'amc:999'})
    assert resp.status_code == 200
    assert resp.get_json()['dismissed'] is True
    html = client.get('/theaters').get_data(as_text=True)
    assert 'Dirty Listing' not in html
    assert 'Kept Listing' in html
    blank = client.post('/api/theaters/dismiss', json={'listing_key': '   '})
    assert blank.status_code == 400


def test_background_refresh_downloads_when_the_saved_list_is_4_days_old(app, user):
    from services.showtimes import _joint_attempts, refresh_due_theaters

    _joint_attempts.clear()
    now = datetime.utcnow()
    today = now.date()
    covered = json.dumps({
        'coverage_from': (today - timedelta(days=5)).isoformat(),
        'coverage_through': today.isoformat(),
        'movies': [],
    })
    with app.app_context():
        account = db.session.get(User, user)
        account.theaters_enabled = True
        account.is_active_account = True
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.showtimes_zip = '02465'
        prefs.showtimes_radius_miles = 15
        prefs.showtimes_lat = 42.35
        prefs.showtimes_lng = -71.23
        db.session.add(ShowtimesCache(
            cache_key='02465:6', payload_json=covered,
            fetched_at=now - timedelta(days=5),
        ))
        db.session.add(ShowtimesCache(
            cache_key='amc:02465:15', payload_json=covered,
            fetched_at=now - timedelta(days=5),
        ))
        db.session.commit()
        app.config['TESTING'] = False
        app.config['CINEMA_API_KEY'] = 'cinema-key'
        app.config['AMC_API_KEY'] = 'amc-key'
        with patch('services.showtimes._fetch_pages', return_value={'data': []}) as cinema_fetch, \
             patch('services.amc_showtimes.fetch_amc_movies', return_value=[]):
            assert refresh_due_theaters() == 1
        cinema_fetch.assert_called_once()
        fetched = ShowtimesCache.query.filter_by(cache_key='02465:6').one().fetched_at
        assert fetched > now - timedelta(minutes=1)
    _joint_attempts.clear()


def test_background_refresh_leaves_a_fresh_list_alone(app, user):
    from services.showtimes import _joint_attempts, refresh_due_theaters

    _joint_attempts.clear()
    now = datetime.utcnow()
    today = now.date()
    covered = json.dumps({
        'coverage_from': today.isoformat(),
        'coverage_through': (today + timedelta(days=6)).isoformat(),
        'movies': [],
    })
    with app.app_context():
        account = db.session.get(User, user)
        account.theaters_enabled = True
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.showtimes_zip = '02465'
        prefs.showtimes_radius_miles = 15
        db.session.add(ShowtimesCache(
            cache_key='02465:6', payload_json=covered, fetched_at=now,
        ))
        db.session.add(ShowtimesCache(
            cache_key='amc:02465:15', payload_json=covered, fetched_at=now,
        ))
        db.session.commit()
        app.config['TESTING'] = False
        app.config['CINEMA_API_KEY'] = 'cinema-key'
        app.config['AMC_API_KEY'] = 'amc-key'
        with patch('services.showtimes._fetch_pages') as cinema_fetch, \
             patch('services.amc_showtimes.fetch_amc_movies') as amc_fetch:
            assert refresh_due_theaters() == 0
        cinema_fetch.assert_not_called()
        amc_fetch.assert_not_called()
    _joint_attempts.clear()
