"""Tests for models and default seed data."""

from models import MediaProviderAvailability, StreamingService, User, db
from services.seed import seed_default_streaming_services
from services.streaming_matcher import match_preferences, serialize_prefs
from models import CachedMedia, UserPreference, UserStreamingService


def test_seed_default_services(app):
    """Default streaming services are seeded at app start and are idempotent."""
    with app.app_context():
        assert StreamingService.query.filter_by(name='Netflix').first() is not None
        # Second call inserts nothing
        assert seed_default_streaming_services() == 0


def test_preference_match_highlight(app, user):
    """Genre/keyword preferences produce a match highlight."""
    with app.app_context():
        u = db.session.get(User, user)
        prefs = u.preferences or UserPreference(user_id=u.id)
        g, k = serialize_prefs(['drama'], ['heist'])
        prefs.genres_json = g
        prefs.keywords_json = k
        db.session.add(prefs)

        media = CachedMedia(
            media_type='movie',
            trakt_id=42,
            title='Ocean Job',
            overview='A clever heist in the city',
            genres_json='["drama","crime"]',
        )
        db.session.add(media)
        db.session.commit()

        result = match_preferences(media, u)
        assert result['matched'] is True
        assert 'drama' in [x.lower() for x in result['genres']] or result['keywords']


def test_excluded_genre_wins_over_match(app, user):
    """Hide-genre overlap beats a liked genre on the same title."""
    from services.streaming_matcher import media_has_excluded_genre

    with app.app_context():
        u = db.session.get(User, user)
        prefs = u.preferences
        prefs.genres_json = '["drama"]'
        prefs.excluded_genres_json = '["animation"]'
        media = CachedMedia(
            media_type='movie',
            trakt_id=199,
            title='Drawn Drama',
            genres_json='["drama","animation"]',
        )
        db.session.add(media)
        db.session.commit()
        assert match_preferences(media, u)['matched'] is False
        assert media_has_excluded_genre(media, u) is True
        comedy = CachedMedia(
            media_type='movie', trakt_id=200, title='Only Drama',
            genres_json='["drama"]',
        )
        assert media_has_excluded_genre(comedy, u) is False


def test_preference_match_ignores_streaming(app, user):
    """Owned streaming services alone must not purple-highlight a title."""
    with app.app_context():
        u = db.session.get(User, user)
        netflix = StreamingService.query.filter_by(name='Netflix').first()
        assert netflix is not None
        db.session.add(UserStreamingService(
            user_id=u.id,
            streaming_service_id=netflix.id,
            custom_name=None,
        ))

        media = CachedMedia(
            media_type='movie',
            trakt_id=99,
            title='Random Flick',
            overview='No preference keywords here',
            genres_json='["comedy"]',
        )
        db.session.add(media)
        db.session.flush()
        db.session.add(MediaProviderAvailability(
            cached_media_id=media.id,
            provider_name='Netflix',
            offer_type='flatrate',
        ))
        db.session.commit()

        result = match_preferences(media, u)
        assert result['matched'] is False
        assert result['streaming'] == []


def test_upsert_stores_trakt_community_rating(app):
    """A full Trakt payload keeps the community score, and a stub does not clear it."""
    from services.sync_jobs import upsert_cached_media

    with app.app_context():
        row = upsert_cached_media('movie', {
            'title': 'Tuner',
            'year': 2025,
            'rating': 7.602,
            'votes': 5716,
            'ids': {'trakt': 88001, 'slug': 'tuner'},
        })
        db.session.commit()
        assert row.trakt_rating_label == '★ 76%'

        again = upsert_cached_media('movie', {
            'title': 'Tuner',
            'ids': {'trakt': 88001},
        })
        db.session.commit()
        assert again.trakt_rating == row.trakt_rating
        assert again.trakt_votes == 5716
        assert again.trakt_rating_label == '★ 76%'


def test_external_ratings_keep_imdb_score(app):
    """The ratings payload keeps the IMDb score next to the Trakt star."""
    from services.sync_jobs import _apply_external_ratings, upsert_cached_media

    with app.app_context():
        row = upsert_cached_media('movie', {
            'title': 'Tron Legacy',
            'year': 2010,
            'ids': {'trakt': 88002, 'slug': 'tron-legacy-2010'},
        })
        _apply_external_ratings(row, {
            'trakt': {'rating': 7.1811, 'votes': 18447},
            'imdb': {'rating': 6.8},
            'rotten_tomatoes': {'rating': 51, 'user_rating': 64},
            'letterboxd': {'rating': 3.26},
        })
        db.session.commit()
        texts = [bit['text'] for bit in row.rating_bits]
        assert texts == ['★ 72%', 'IMDb 6.8']
        assert row.rating_bits[0]['title'] == 'Trakt rating, 18,447 votes'
