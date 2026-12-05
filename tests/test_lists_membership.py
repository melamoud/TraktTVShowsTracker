"""Trakt personal lists + Set lists membership API tests."""

from unittest.mock import patch

import pytest

from models import (
    CachedMedia, Notification, UserListMembership, UserMediaState, UserPreference, db,
)
from tests.conftest import login_client


@pytest.fixture(autouse=True)
def _skip_membership_bulk_sync():
    """Membership tests stub last_activities so they do not hit Trakt."""
    with patch('routes.catalog_routes.ensure_user_media_fresh', return_value=False):
        yield


def test_lists_membership_get_wishlist_first(app, client, user):
    """GET membership returns Wishlist first, then visible personal lists."""
    with app.app_context():
        db.session.add(UserMediaState(
            user_id=user, media_type='movie', trakt_id=42, on_watchlist=True
        ))
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.hidden_list_ids_json = '["99"]'
        prefs.default_selected_list_ids_json = '["watchlist"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'maybe', 'name': 'Maybe later', 'item_count': 3},
        {'id': '99', 'slug': 'ignore', 'name': 'Ignore me', 'item_count': 1},
    ]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item') as contains:
        resp = client.get('/api/lists/membership/movie/42')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True
    ids = [row['id'] for row in data['lists']]
    assert ids[0] == 'watchlist'
    assert data['lists'][0]['selected'] is True
    assert ids == ['watchlist', '10']
    assert '99' not in ids
    assert data['defaults'] == ['watchlist']
    # Dialog open must not paginate personal lists (hangs on 2nd+ title).
    contains.assert_not_called()


def test_lists_membership_get_applies_default_selected(app, client, user):
    """Defaults are returned for Apply my defaults, but checkboxes stay off when not on lists."""
    with app.app_context():
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.default_selected_list_ids_json = '["watchlist", "10"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'a', 'name': 'List 1', 'item_count': 1},
        {'id': '20', 'slug': 'b', 'name': 'List 2', 'item_count': 1},
    ]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item', return_value=False):
        resp = client.get('/api/lists/membership/movie/99')
    data = resp.get_json()
    by_id = {row['id']: row for row in data['lists']}
    assert by_id['watchlist']['selected'] is False
    assert by_id['watchlist']['on_list'] is False
    assert by_id['10']['selected'] is False
    assert by_id['20']['selected'] is False
    assert data['defaults'] == ['watchlist', '10']


def test_lists_membership_get_empty_after_clear_not_defaults(app, client, user):
    """After clear-all, reopen must not re-check Auto-select defaults."""
    with app.app_context():
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.default_selected_list_ids_json = '["watchlist", "10"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'a', 'name': 'List 1', 'item_count': 1},
    ]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist'), \
         patch('routes.catalog_routes.trakt_client.remove_from_list'), \
         patch('services.user_media_sync.note_user_media_write'):
        # Simulate a title that was cleared (no membership rows / watchlist).
        cleared = client.post(
            '/api/lists/membership/show/77',
            json={'selected': []},
        )
        assert cleared.status_code == 200
        resp = client.get('/api/lists/membership/show/77')
    data = resp.get_json()
    by_id = {row['id']: row for row in data['lists']}
    assert by_id['watchlist']['selected'] is False
    assert by_id['10']['selected'] is False
    assert data['defaults'] == ['watchlist', '10']


def test_lists_membership_get_actual_when_already_on_list(app, client, user):
    """When already on a list, selected mirrors membership — not Auto-select defaults."""
    with app.app_context():
        db.session.add(UserMediaState(
            user_id=user, media_type='movie', trakt_id=88, on_watchlist=True
        ))
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.default_selected_list_ids_json = '["watchlist", "10"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'a', 'name': 'List 1', 'item_count': 1},
        {'id': '20', 'slug': 'b', 'name': 'List 2', 'item_count': 1},
    ]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item', return_value=False):
        resp = client.get('/api/lists/membership/movie/88')
    data = resp.get_json()
    by_id = {row['id']: row for row in data['lists']}
    assert by_id['watchlist']['selected'] is True
    assert by_id['watchlist']['on_list'] is True
    assert by_id['10']['selected'] is False
    assert by_id['10']['on_list'] is False
    assert by_id['20']['selected'] is False
    assert data['defaults'] == ['watchlist', '10']


def test_lists_membership_get_actual_personal_only(app, client, user):
    """On a personal list only: defaults that are off-list stay unchecked."""
    with app.app_context():
        db.session.add(UserListMembership(
            user_id=user, list_id='20', media_type='show', trakt_id=5
        ))
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.default_selected_list_ids_json = '["watchlist", "10"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'a', 'name': 'List 1', 'item_count': 1},
        {'id': '20', 'slug': 'b', 'name': 'List 2', 'item_count': 1},
    ]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal):
        resp = client.get('/api/lists/membership/show/5')
    by_id = {row['id']: row for row in resp.get_json()['lists']}
    assert by_id['watchlist']['selected'] is False
    assert by_id['10']['selected'] is False
    assert by_id['20']['selected'] is True
    assert by_id['20']['on_list'] is True


def test_lists_membership_get_wishlist_not_default_when_off(app, client, user):
    """Wishlist stays unchecked when not on it; defaults are separate."""
    with app.app_context():
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.default_selected_list_ids_json = '["10"]'
        db.session.commit()

    login_client(client, app, user)
    personal = [{'id': '10', 'slug': 'a', 'name': 'List 1', 'item_count': 1}]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item', return_value=False):
        resp = client.get('/api/lists/membership/movie/5')
    data = resp.get_json()
    by_id = {row['id']: row for row in data['lists']}
    assert by_id['watchlist']['selected'] is False
    assert by_id['10']['selected'] is False
    assert data['defaults'] == ['10']


def test_lists_membership_post_updates_watchlist_and_list(app, client, user):
    """POST applies watchlist + personal list add/remove diffs."""
    with app.app_context():
        db.session.add(UserMediaState(
            user_id=user, media_type='show', trakt_id=7, on_watchlist=True
        ))
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '55', 'slug': 'keepers', 'name': 'Keepers', 'item_count': 2},
    ]

    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item') as contains, \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist') as rm_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_list') as rm_list:
        resp = client.post(
            '/api/lists/membership/show/7',
            json={'selected': ['55']},
        )

    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True
    assert data['on_watchlist'] is False
    rm_wl.assert_called_once()
    add_wl.assert_not_called()
    add_list.assert_called_once()
    rm_list.assert_not_called()
    contains.assert_not_called()

    with app.app_context():
        st = UserMediaState.query.filter_by(user_id=user, media_type='show', trakt_id=7).one()
        assert st.on_watchlist is False


def test_lists_membership_post_watchlist_plus_list_no_duplicate_state(app, client, user):
    """
    Adding Wishlist + a personal list must not double-insert UserMediaState.

    set_list_membership/_upsert_state creates the row; membership POST used to
    INSERT again from a stale ``st is None`` and hit UNIQUE constraint.
    """
    login_client(client, app, user)
    personal = [{'id': '55', 'slug': 'keepers', 'name': 'Keepers', 'item_count': 1}]

    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist'), \
         patch('routes.catalog_routes.trakt_client.remove_from_list'), \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/membership/movie/4965',
            json={'selected': ['watchlist', '55']},
        )

    assert resp.status_code == 200, resp.get_json()
    assert resp.get_json()['success'] is True
    assert resp.get_json()['on_watchlist'] is True
    add_wl.assert_called_once()
    add_list.assert_called_once()
    with app.app_context():
        rows = UserMediaState.query.filter_by(
            user_id=user, media_type='movie', trakt_id=4965,
        ).all()
        assert len(rows) == 1
        assert rows[0].on_watchlist is True


def test_lists_membership_post_errors_are_sanitized(app, client, user):
    """API failures must not return SQLAlchemy / SQL details to the client."""
    login_client(client, app, user)
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=[]), \
         patch(
             'routes.catalog_routes.trakt_client.add_to_watchlist',
             side_effect=RuntimeError('UNIQUE constraint failed: user_media_state'),
         ):
        resp = client.post(
            '/api/lists/membership/movie/1',
            json={'selected': ['watchlist']},
        )
    assert resp.status_code == 400
    data = resp.get_json()
    assert data['success'] is False
    assert 'UNIQUE' not in data['message']
    assert 'user_media_state' not in data['message']
    assert 'Could not update lists' in data['message']


def test_lists_membership_post_empty_selected_removes_all(app, client, user):
    """Uncheck all + Save removes Wishlist and personal-list membership."""
    from models import UserListMembership

    with app.app_context():
        db.session.add(UserMediaState(
            user_id=user, media_type='movie', trakt_id=9, on_watchlist=True
        ))
        db.session.add(UserListMembership(
            user_id=user, list_id='55', media_type='movie', trakt_id=9,
        ))
        db.session.commit()

    login_client(client, app, user)
    personal = [
        {'id': '55', 'slug': 'keepers', 'name': 'Keepers', 'item_count': 2},
        {'id': '66', 'slug': 'later', 'name': 'Later', 'item_count': 4},
    ]

    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.list_contains_item') as contains, \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist') as rm_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_list') as rm_list, \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/membership/movie/9',
            json={'selected': []},
        )

    assert resp.status_code == 200
    data = resp.get_json()
    assert data['success'] is True
    assert data['on_watchlist'] is False
    assert data['selected'] == []
    rm_wl.assert_called_once()
    removed = {call.args[1] for call in rm_list.call_args_list}
    assert removed == {'55', '66'}
    add_wl.assert_not_called()
    add_list.assert_not_called()
    # Clear-all must not paginate every personal list (that was the hang).
    contains.assert_not_called()

    with app.app_context():
        st = UserMediaState.query.filter_by(
            user_id=user, media_type='movie', trakt_id=9,
        ).one()
        assert st.on_watchlist is False
        left = UserListMembership.query.filter_by(
            user_id=user, media_type='movie', trakt_id=9,
        ).count()
        assert left == 0


def test_lists_membership_post_removes_watchlist_even_if_local_stale(app, client, user):
    """Unchecked Wishlist always calls Trakt remove (local cache may be wrong)."""
    login_client(client, app, user)
    personal = []

    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist') as rm_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl:
        resp = client.post(
            '/api/lists/membership/show/3',
            json={'selected': []},
        )

    assert resp.status_code == 200
    assert resp.get_json()['on_watchlist'] is False
    rm_wl.assert_called_once()
    add_wl.assert_not_called()


def test_lists_membership_post_removes_unchecked_list_even_if_local_stale(
    app, client, user,
):
    """Unchecked personal lists always call Trakt remove (Favs leftover → My Shows)."""
    login_client(client, app, user)
    personal = [
        {'id': '21576412', 'slug': 'tv-show-favs-favorites', 'name': 'TV Show Favs Favorites'},
        {'id': '36680464', 'slug': 'stop-watching-mid-way', 'name': 'Stop watching mid way'},
    ]

    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist'), \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_list') as rm_list, \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/membership/show/145781',
            json={'selected': ['36680464']},
        )

    assert resp.status_code == 200
    add_wl.assert_not_called()
    add_list.assert_called_once()
    removed = {call.args[1] for call in rm_list.call_args_list}
    assert '21576412' in removed


def test_preferences_list_show_and_default(app, client, user):
    """Preferences stores show/hide, auto-select, and alert lists independently."""
    login_client(client, app, user)
    personal = [
        {'id': '10', 'slug': 'a', 'name': 'Alpha', 'item_count': 1},
        {'id': '20', 'slug': 'b', 'name': 'Beta', 'item_count': 2},
        {'id': '30', 'slug': 'c', 'name': 'Gamma', 'item_count': 0},
    ]
    with patch('routes.user_routes.trakt_client.get_personal_lists', return_value=personal):
        resp = client.post('/preferences', data={
            'lists_prefs_present': '1',
            'known_list_ids': ['10', '20', '30'],
            'show_list_ids': ['10', '20'],  # 30 hidden
            'default_list_ids': ['watchlist', '10'],  # 20 shown but not auto
            'alert_list_ids': ['watchlist', '20'],  # alerts on wishlist + beta
            'genres': '',
            'keywords': '',
        }, follow_redirects=True)
    assert resp.status_code == 200
    with app.app_context():
        prefs = UserPreference.query.filter_by(user_id=user).one()
        assert prefs.hidden_list_ids_json == '["30"]'
        assert prefs.default_selected_list_ids_json == '["10", "watchlist"]'
        assert prefs.alert_enabled_list_ids_json == '["20", "watchlist"]'


def test_create_trakt_list_writes_to_trakt(app, client, user):
    login_client(client, app, user)
    created = {'id': '99', 'slug': 'park', 'name': 'Park', 'item_count': 0}
    with patch(
        'routes.user_routes.trakt_client.create_personal_list', return_value=created,
    ) as create, patch(
        'routes.user_routes.trakt_client.get_personal_lists', return_value=[created],
    ), patch(
        'services.user_media_sync.note_user_media_write',
    ) as note:
        resp = client.post('/api/lists/create', json={'name': '  Park  '})
    assert resp.status_code == 200
    assert resp.get_json()['success'] is True
    assert resp.get_json()['list']['id'] == '99'
    create.assert_called_once()
    assert create.call_args.args[1] == 'Park'
    note.assert_called()


def test_create_trakt_list_requires_name(app, client, user):
    login_client(client, app, user)
    resp = client.post('/api/lists/create', json={'name': '   '})
    assert resp.status_code == 400


def test_delete_trakt_list_writes_to_trakt_and_clears_local(app, client, user):
    login_client(client, app, user)
    with app.app_context():
        db.session.add(UserListMembership(
            user_id=user, list_id='20', media_type='show', trakt_id=7,
        ))
        prefs = UserPreference.query.filter_by(user_id=user).one()
        prefs.alert_enabled_list_ids_json = '["20", "watchlist"]'
        prefs.default_selected_list_ids_json = '["20"]'
        prefs.hidden_list_ids_json = '[]'
        db.session.commit()
    with patch(
        'routes.user_routes.trakt_client.delete_personal_list', return_value=None,
    ) as delete, patch(
        'routes.user_routes.trakt_client.get_personal_lists', return_value=[],
    ), patch(
        'services.user_media_sync.note_user_media_write',
    ) as note:
        resp = client.post('/api/lists/20/delete')
    assert resp.status_code == 200
    delete.assert_called_once()
    note.assert_called()
    with app.app_context():
        assert UserListMembership.query.filter_by(user_id=user, list_id='20').count() == 0
        prefs = UserPreference.query.filter_by(user_id=user).one()
        assert '20' not in (prefs.alert_enabled_list_ids_json or '')
        assert '20' not in (prefs.default_selected_list_ids_json or '')


def test_delete_watchlist_is_rejected(app, client, user):
    login_client(client, app, user)
    resp = client.post('/api/lists/watchlist/delete')
    assert resp.status_code == 400


def test_lists_membership_post_creates_list_add_alert(app, client, user):
    with app.app_context():
        db.session.add(CachedMedia(
            media_type='show', trakt_id=42, title='The Agency',
        ))
        db.session.commit()
    login_client(client, app, user)
    personal = [{'id': '55', 'slug': 'keepers', 'name': 'Keepers', 'item_count': 1}]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist'), \
         patch('routes.catalog_routes.trakt_client.add_to_list'), \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist'), \
         patch('routes.catalog_routes.trakt_client.remove_from_list'), \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/membership/show/42',
            json={'selected': ['watchlist', '55']},
        )
    assert resp.status_code == 200
    with app.app_context():
        notes = Notification.query.filter_by(user_id=user, alert_type='list_add').all()
        assert len(notes) == 1
        assert notes[0].title == 'The Agency'
        assert 'Wishlist' in notes[0].message
        assert 'Keepers' in notes[0].message


def test_lists_membership_post_no_alert_when_already_on_lists(app, client, user):
    with app.app_context():
        db.session.add(CachedMedia(media_type='show', trakt_id=42, title='The Agency'))
        db.session.add(UserMediaState(
            user_id=user, media_type='show', trakt_id=42, on_watchlist=True,
        ))
        db.session.add(UserListMembership(
            user_id=user, list_id='55', media_type='show', trakt_id=42,
        ))
        db.session.commit()
    login_client(client, app, user)
    personal = [{'id': '55', 'slug': 'keepers', 'name': 'Keepers', 'item_count': 1}]
    with patch('routes.catalog_routes.trakt_client.get_personal_lists', return_value=personal), \
         patch('routes.catalog_routes.trakt_client.add_to_watchlist') as add_wl, \
         patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist'), \
         patch('routes.catalog_routes.trakt_client.remove_from_list'), \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/membership/show/42',
            json={'selected': ['watchlist', '55']},
        )
    assert resp.status_code == 200
    add_wl.assert_not_called()
    add_list.assert_not_called()
    with app.app_context():
        assert Notification.query.filter_by(user_id=user, alert_type='list_add').count() == 0


def test_log_add_one_list_leaves_the_others(app, client, user):
    """Log adds the one chosen list and does not remove lists the title is already on."""
    from models import UserTraktList

    with app.app_context():
        db.session.add(UserTraktList(
            user_id=user, list_id='10', name='Maybe later', slug='maybe',
        ))
        db.session.add(UserTraktList(
            user_id=user, list_id='20', name='Keepers', slug='keepers',
        ))
        db.session.add(UserListMembership(
            user_id=user, list_id='10', media_type='movie', trakt_id=42,
        ))
        db.session.commit()

    login_client(client, app, user)
    with patch('routes.catalog_routes.trakt_client.add_to_list') as add_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_list') as rm_list, \
         patch('routes.catalog_routes.trakt_client.remove_from_watchlist') as rm_wl, \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post(
            '/api/lists/add-one/movie/42',
            json={'list_id': '20'},
        )
    assert resp.status_code == 200
    assert resp.get_json()['success'] is True
    add_list.assert_called_once()
    rm_list.assert_not_called()
    rm_wl.assert_not_called()
    with app.app_context():
        ids = {
            row.list_id
            for row in UserListMembership.query.filter_by(
                user_id=user, media_type='movie', trakt_id=42,
            ).all()
        }
        assert ids == {'10', '20'}


def test_watchlist_add_creates_list_add_alert(app, client, user):
    with app.app_context():
        db.session.add(CachedMedia(media_type='movie', trakt_id=9, title='Heat'))
        db.session.commit()
    login_client(client, app, user)
    with patch('routes.catalog_routes.trakt_client.add_to_watchlist'), \
         patch('services.user_media_sync.note_user_media_write'):
        resp = client.post('/api/watchlist/movie/9', json={'action': 'add'})
    assert resp.status_code == 200
    with app.app_context():
        note = Notification.query.filter_by(user_id=user, alert_type='list_add').one()
        assert note.title == 'Heat'
        assert 'Wishlist' in note.message
