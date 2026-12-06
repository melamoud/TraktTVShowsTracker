"""Nearby theater listings: grouping, and the page using a saved snapshot."""

import json
from datetime import date, datetime

from models import CachedMedia, ShowtimesCache, UserPreference, db
from services.showtimes import _drop_before, _merge_movies, _missing_range, miles_to_km, normalize_payload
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


def test_theaters_page_uses_saved_snapshot_and_trakt_card(app, client, user):
    with app.app_context():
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
