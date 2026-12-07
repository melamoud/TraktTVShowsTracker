"""Nearby theater listings: grouping, and the page using a saved snapshot."""

import json
from datetime import date, datetime

from models import CachedMedia, ShowtimesCache, User, UserPreference, db
from services.amc_showtimes import movies_from_showtimes, theatres_from_locations
from services.showtimes import (
    _drop_before, _merge_movies, _missing_range, clamp_radius, miles_to_km,
    normalize_payload, preferred_radius,
)
from tests.conftest import login_client


def _payload():
    return {
        'data': [{
            'startsAt': '2026-12-06T19:30:00',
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
