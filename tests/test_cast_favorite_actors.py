"""Cast cache + favorite-actor preference tests."""

from datetime import datetime
from unittest.mock import patch

from models import (
    CachedMedia, CachedPerson, MediaCastMember, User, UserFavoriteActor,
    UserMediaState, db,
)
from tests.conftest import login_client


def _seed_media(app, *, tmdb_id=None):
    with app.app_context():
        media = CachedMedia(
            media_type='movie',
            trakt_id=100,
            title='Test Movie',
            year=2020,
            tmdb_id=tmdb_id,
        )
        db.session.add(media)
        db.session.commit()
        return media.id


SAMPLE_PEOPLE = {
    'cast': [
        {
            'characters': ['Hero'],
            'person': {
                'name': 'Ada Actor',
                'ids': {'trakt': 501, 'slug': 'ada-actor', 'tmdb': 9001, 'imdb': 'nm1'},
            },
        },
        {
            'characters': ['Villain'],
            'person': {
                'name': 'Bea Player',
                'ids': {'trakt': 502, 'slug': 'bea-player', 'tmdb': 9002},
            },
        },
        {
            'character': 'Sidekick',
            'person': {
                'name': 'Cara Cast',
                'ids': {'trakt': 503, 'slug': 'cara-cast'},
            },
        },
    ],
}


def test_media_detail_shows_cast_and_expand(app, client, user):
    """Detail page fetches Trakt people and renders main cast."""
    _seed_media(app)
    login_client(client, app, user)
    with patch(
        'services.trakt_client.fetch_media_people',
        return_value=SAMPLE_PEOPLE,
    ) as fetch, patch(
        'services.sync_jobs.enrich_media_details_for_display',
    ), patch(
        'routes.catalog_routes.sync_providers_for_media',
    ), patch(
        'services.cast_service.ensure_cast_headshots', return_value=0,
    ):
        resp = client.get('/catalog/movie/100')
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'Ada Actor' in html
    assert 'Bea Player' in html
    assert 'favorite-actor-add' in html
    fetch.assert_called_once()

    with app.app_context():
        assert CachedPerson.query.filter_by(trakt_id=501).one().name == 'Ada Actor'
        media = CachedMedia.query.filter_by(media_type='movie', trakt_id=100).one()
        assert media.cast_fetched_at is not None
        assert MediaCastMember.query.filter_by(cached_media_id=media.id).count() == 3


def test_cast_for_detail_merges_duplicate_person(app, user):
    """Same person credited twice (dual role) yields one row with both characters."""
    from models import User
    from services.cast_service import cast_for_detail, sync_cast_for_media

    _seed_media(app)
    dupe_people = {
        'cast': [
            {
                'characters': ['Hero'],
                'person': {'name': 'Ada Actor', 'ids': {'trakt': 501}},
            },
            {
                'characters': ['Secret Twin'],
                'person': {'name': 'Ada Actor', 'ids': {'trakt': 501}},
            },
            {
                'characters': ['Villain'],
                'person': {'name': 'Bea Player', 'ids': {'trakt': 502}},
            },
        ],
    }
    with app.app_context():
        media = CachedMedia.query.filter_by(media_type='movie', trakt_id=100).one()
        user_obj = db.session.get(User, user)
        with patch(
            'services.trakt_client.fetch_media_people', return_value=dupe_people,
        ), patch(
            'services.cast_service.ensure_cast_headshots', return_value=0,
        ):
            rows = cast_for_detail(media, user_obj)
    assert [r['trakt_id'] for r in rows] == [501, 502]
    assert rows[0]['characters'] == ['Hero', 'Secret Twin']


def test_detail_page_opens_with_duplicate_cast_credit(app, client, user):
    """A title whose Trakt cast credits someone twice still opens (web + app API)."""
    _seed_media(app)
    login_client(client, app, user)
    dupe_people = {
        'cast': [
            {
                'characters': ['Hero'],
                'person': {'name': 'Ada Actor', 'ids': {'trakt': 501}},
            },
            {
                'characters': ['Secret Twin'],
                'person': {'name': 'Ada Actor', 'ids': {'trakt': 501}},
            },
        ],
    }
    with patch(
        'services.trakt_client.fetch_media_people', return_value=dupe_people,
    ), patch(
        'services.sync_jobs.enrich_media_details_for_display',
    ), patch(
        'routes.catalog_routes.sync_providers_for_media',
    ), patch(
        'services.cast_service.ensure_cast_headshots', return_value=0,
    ):
        resp = client.get('/catalog/movie/100')
        assert resp.status_code == 200
        assert 'Ada Actor' in resp.get_data(as_text=True)
        api_resp = client.get('/api/v1/catalog/movie/100')
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    assert payload['success'] is True
    cast = payload['cast']
    assert [a['trakt_id'] for a in cast] == [501]


def test_ensure_cast_headshots_uses_credits_once_and_skips_cached(app, user):
    """One TMDB credits call; download only missing people; second pass is a no-op."""
    from pathlib import Path

    from services.cast_service import ensure_cast_headshots, sync_cast_for_media

    _seed_media(app, tmdb_id=55)
    with app.app_context():
        media = CachedMedia.query.filter_by(media_type='movie', trakt_id=100).one()
        with patch('services.trakt_client.fetch_media_people', return_value=SAMPLE_PEOPLE):
            credits = sync_cast_for_media(media)

        profiles = {
            9001: 'https://image.tmdb.org/t/p/w185/ada.jpg',
            9002: 'https://image.tmdb.org/t/p/w185/bea.jpg',
        }
        cached_ids: set[int] = set()

        def fake_download(pid, url):
            cached_ids.add(int(pid))
            return f'/cache/actors/{pid}'

        def fake_path(pid):
            return Path(f'person_{pid}.jpg') if int(pid) in cached_ids else None

        with patch('services.tmdb_client.is_configured', return_value=True), \
             patch('services.tmdb_client.get_cast_profile_urls', return_value=profiles) as credits_api, \
             patch('services.cast_service.cache_remote_headshot', side_effect=fake_download) as download, \
             patch('services.cast_service.local_actor_path', side_effect=fake_path):
            n = ensure_cast_headshots(media, credits)
        assert n == 2
        credits_api.assert_called_once_with('movie', 55)
        assert download.call_count == 2

        ada = CachedPerson.query.filter_by(trakt_id=501).one()
        assert ada.headshot_url == '/cache/actors/501'

        with patch('services.tmdb_client.is_configured', return_value=True), \
             patch('services.tmdb_client.get_cast_profile_urls') as credits_api2, \
             patch('services.cast_service.cache_remote_headshot') as download2, \
             patch('services.cast_service.local_actor_path', side_effect=fake_path):
            n2 = ensure_cast_headshots(media, credits)
        assert n2 == 0
        credits_api2.assert_not_called()
        download2.assert_not_called()


def test_api_favorite_actor_toggles_and_prefs_remove(app, client, user):
    """Favorite actor API stores locally; Preferences can remove."""
    _seed_media(app)
    login_client(client, app, user)
    with patch('services.trakt_client.fetch_media_people', return_value=SAMPLE_PEOPLE), \
         patch('services.sync_jobs.enrich_media_details_for_display'), \
         patch('routes.catalog_routes.sync_providers_for_media'), \
         patch('services.cast_service.ensure_cast_headshots', return_value=0):
        client.get('/catalog/movie/100')

    with patch('services.cast_service.ensure_person_headshot', return_value=None):
        resp = client.post('/api/favorite-actor/501', json={'action': 'add'})
    assert resp.status_code == 200
    assert resp.get_json()['favorited'] is True

    with app.app_context():
        person = CachedPerson.query.filter_by(trakt_id=501).one()
        assert UserFavoriteActor.query.filter_by(
            user_id=user, person_id=person.id,
        ).count() == 1

    prefs = client.get('/preferences')
    assert prefs.status_code == 200
    assert 'Ada Actor' in prefs.get_data(as_text=True)

    resp = client.post('/preferences', data={
        'remove_favorite_actor_ids': ['501'],
        'lists_prefs_present': '1',
        'alerts_prefs_present': '1',
        'alert_release_day': '1',
        'alert_new_streaming': '1',
        'alert_episode_aired': '1',
        'alert_list_add': '1',
        'alert_season_streaming': '1',
        'alert_favorite_actor': '1',
    }, follow_redirects=True)
    assert resp.status_code == 200

    with app.app_context():
        assert UserFavoriteActor.query.filter_by(user_id=user).count() == 0


def test_favorite_actor_makes_the_title_a_purple_match(app, user):
    from models import User
    from services.streaming_matcher import match_preferences

    with app.app_context():
        media = CachedMedia(
            media_type='movie', trakt_id=100, title='Test Movie', year=2026,
            genres_json='["comedy"]', cast_fetched_at=datetime(2026, 12, 1),
        )
        ada = CachedPerson(trakt_id=501, name='Ada Actor')
        db.session.add_all([media, ada])
        db.session.flush()
        db.session.add_all([
            MediaCastMember(cached_media_id=media.id, person_id=ada.id, sort_order=0),
            UserFavoriteActor(user_id=user, person_id=ada.id),
        ])
        db.session.commit()
        account = db.session.get(User, user)
        result = match_preferences(media, account)
        assert result['matched'] is True
        assert result['actors'] == ['Ada Actor']
        hidden = match_preferences(media, account, include_actors=False)
        assert hidden['matched'] is False


def test_favorite_actor_names_follow_cast_order_and_skip_others(app, user):
    """Card names are favorites only, in cast order, with duplicates collapsed."""
    from services.cast_service import favorite_actor_names_by_media

    with app.app_context():
        media = CachedMedia(
            media_type='movie', trakt_id=100, title='Test Movie', year=2026,
            cast_fetched_at=datetime(2026, 12, 1),
        )
        plain = CachedMedia(
            media_type='movie', trakt_id=101, title='No Stars', year=2026,
        )
        ada = CachedPerson(trakt_id=501, name='Ada Actor')
        bea = CachedPerson(trakt_id=502, name='Bea Player')
        db.session.add_all([media, plain, ada, bea])
        db.session.flush()
        db.session.add_all([
            MediaCastMember(
                cached_media_id=media.id, person_id=bea.id, sort_order=0,
            ),
            MediaCastMember(
                cached_media_id=media.id, person_id=ada.id, sort_order=1,
            ),
            UserFavoriteActor(user_id=user, person_id=ada.id),
        ])
        db.session.commit()
        account = db.session.get(User, user)
        names = favorite_actor_names_by_media(account, [media.id, plain.id])
        assert names[media.id] == ['Ada Actor']
        assert plain.id not in names


def test_page_downloads_cast_only_when_missing(app, user):
    """A list page asks Trakt for cast only for titles that have none saved."""
    from services.cast_service import ensure_cast_for_page, favorite_actor_names_by_media

    with app.app_context():
        missing = CachedMedia(media_type='movie', trakt_id=300, title='Needs Cast', year=2020)
        saved = CachedMedia(
            media_type='movie', trakt_id=301, title='Has Cast', year=2020,
            cast_fetched_at=datetime(2026, 12, 1),
        )
        db.session.add_all([missing, saved])
        db.session.commit()
        payload = {
            'cast': [{
                'person': {'name': 'Ada Actor', 'ids': {'trakt': 501}},
                'character': 'Lead',
            }],
        }
        app.config['TESTING'] = False
        try:
            with patch(
                'services.cast_service.trakt_client.fetch_media_people',
                return_value=payload,
            ) as fetch:
                ensure_cast_for_page([missing, saved])
        finally:
            app.config['TESTING'] = True
        assert fetch.call_count == 1
        assert fetch.call_args.args == ('movie', 300)
        account = db.session.get(User, user)
        db.session.add(UserFavoriteActor(
            user_id=user,
            person_id=CachedPerson.query.filter_by(trakt_id=501).one().id,
        ))
        db.session.commit()
        names = favorite_actor_names_by_media(account, [missing.id])
        assert names[missing.id] == ['Ada Actor']
        assert saved.cast_fetched_at is not None


def test_latest_card_lists_favorite_actors_and_skips_the_rest(app, client, user):
    """Latest shows favorite-actor names under Match, and no line when there are none."""
    with app.app_context():
        hit = CachedMedia(
            media_type='movie', trakt_id=100, title='Star Hit', year=2026,
            trakt_listed_at=datetime(2026, 12, 2), feed_source='trakt_db_updates',
            genres_json='["Drama"]', cast_fetched_at=datetime(2026, 12, 1),
        )
        miss = CachedMedia(
            media_type='movie', trakt_id=101, title='Plain Miss', year=2026,
            trakt_listed_at=datetime(2026, 12, 1), feed_source='trakt_db_updates',
            genres_json='["Drama"]',
        )
        ada = CachedPerson(trakt_id=501, name='Ada Actor')
        bea = CachedPerson(trakt_id=502, name='Bea Player')
        db.session.add_all([hit, miss, ada, bea])
        db.session.flush()
        db.session.add(MediaCastMember(
            cached_media_id=hit.id, person_id=ada.id, sort_order=0,
        ))
        db.session.add(MediaCastMember(
            cached_media_id=hit.id, person_id=bea.id, sort_order=1,
        ))
        db.session.add(UserFavoriteActor(user_id=user, person_id=ada.id))
        db.session.commit()

    login_client(client, app, user)
    with patch('routes.catalog_routes.feed_count', return_value=2), patch(
        'routes.catalog_routes.ensure_catalog_through_marker'
    ), patch('routes.catalog_routes.catalog_has_more_older', return_value=False), patch(
        'services.sync_jobs.enrich_media_list_for_display'
    ):
        resp = client.get('/latest/movies?match_only=0')
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'Favorite actors: Ada Actor' in html
    assert 'Bea Player' not in html
    assert html.count('Favorite actors:') == 1
    assert 'fav-actors' in html


def test_my_movies_card_lists_favorite_actors(app, client, user):
    """My movies uses the same favorite-actor line when cast is already saved."""
    with app.app_context():
        media = CachedMedia(
            media_type='movie', trakt_id=100, title='Star Hit', year=2026,
            cast_fetched_at=datetime(2026, 12, 1),
        )
        ada = CachedPerson(trakt_id=501, name='Ada Actor')
        db.session.add_all([media, ada])
        db.session.flush()
        db.session.add(MediaCastMember(
            cached_media_id=media.id, person_id=ada.id, sort_order=0,
        ))
        db.session.add(UserFavoriteActor(user_id=user, person_id=ada.id))
        db.session.add(UserMediaState(
            user_id=user, media_type='movie', trakt_id=100, on_watchlist=True,
        ))
        db.session.commit()

    login_client(client, app, user)
    with patch('routes.user_routes.ensure_user_media_fresh', return_value=False), \
         patch('routes.user_routes.trakt_client.get_personal_lists', return_value=[]), \
         patch('routes.user_routes.ensure_media_cached'), \
         patch('routes.user_routes.enrich_media_list_for_display'):
        resp = client.get('/my/movies?lists_set=1&lists=watchlist&filter=lists')
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert 'Favorite actors: Ada Actor' in html


def test_api_favorite_actor_unknown_person(app, client, user):
    """Favoriting an actor never seen in cast returns 400."""
    login_client(client, app, user)
    resp = client.post('/api/favorite-actor/99999', json={'action': 'add'})
    assert resp.status_code == 400
    assert 'Unknown actor' in resp.get_json()['message']


def test_sqlite_waits_when_the_database_is_busy(app):
    """A second writer waits instead of failing after the default 5 seconds."""
    with app.app_context():
        timeout = db.session.execute(db.text('PRAGMA busy_timeout')).scalar()
    assert int(timeout) >= 30000
