package com.melamoud.tvtracker.data.repo

import com.melamoud.tvtracker.data.api.AuthLog
import com.melamoud.tvtracker.data.api.TvTrackerApi
import com.melamoud.tvtracker.data.api.dto.ActionRequest
import com.melamoud.tvtracker.data.api.dto.AdminSchedulerSaveRequest
import com.melamoud.tvtracker.data.api.dto.AdminStreamingServiceActionRequest
import com.melamoud.tvtracker.data.api.dto.AlertCounts
import com.melamoud.tvtracker.data.api.dto.toAlertCounts
import com.melamoud.tvtracker.data.api.dto.AlertsResponse
import com.melamoud.tvtracker.data.api.dto.AssignListingRequest
import com.melamoud.tvtracker.data.api.dto.DismissListingRequest
import com.melamoud.tvtracker.data.api.dto.CommentResponse
import com.melamoud.tvtracker.data.api.dto.FavoriteActorResponse
import com.melamoud.tvtracker.data.api.dto.FeedbackResponse
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarConnectResponse
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarReminderRequest
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarSelectRequest
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarStatusDto
import com.melamoud.tvtracker.data.api.dto.FoundOnChoicesResponse
import com.melamoud.tvtracker.data.api.dto.FoundOnResponse
import com.melamoud.tvtracker.data.api.dto.LatestMediaResponse
import com.melamoud.tvtracker.data.api.dto.ListsResponse
import com.melamoud.tvtracker.data.api.dto.MediaDetailResponse
import com.melamoud.tvtracker.data.api.dto.MyMediaResponse
import com.melamoud.tvtracker.data.api.dto.PeopleSearchResponse
import com.melamoud.tvtracker.data.api.dto.PreferencesResponse
import com.melamoud.tvtracker.data.api.dto.PreferencesSaveRequest
import com.melamoud.tvtracker.data.api.dto.PrefsReminderRequest
import com.melamoud.tvtracker.data.api.dto.ProgressResponse
import com.melamoud.tvtracker.data.api.dto.RecommendedMediaResponse
import com.melamoud.tvtracker.data.api.dto.SearchResponse
import com.melamoud.tvtracker.data.api.dto.TheatersResponse
import com.melamoud.tvtracker.data.api.dto.SimpleResponse
import com.melamoud.tvtracker.data.api.dto.SyncCatalogResponse
import com.melamoud.tvtracker.data.api.dto.WidgetResponse

class CatalogRepository(private val api: TvTrackerApi) {
    suspend fun preferences(): Result<PreferencesResponse> =
        runCatching { api.preferences() }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun googleCalendar(): Result<GoogleCalendarStatusDto> =
        runCatching { api.googleCalendar() }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun googleCalendarConnect(): Result<GoogleCalendarConnectResponse> =
        runCatching { api.googleCalendarConnect() }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun googleCalendarSelect(calendarId: String): Result<SimpleResponse> =
        runCatching { api.googleCalendarSelect(GoogleCalendarSelectRequest(calendarId)) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun googleCalendarReminder(method: String, amount: Int, unit: String): Result<SimpleResponse> =
        runCatching { api.googleCalendarReminder(GoogleCalendarReminderRequest(method, amount, unit)) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun googleCalendarDisconnect(): Result<SimpleResponse> =
        runCatching { api.googleCalendarDisconnect() }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun savePreferences(body: PreferencesSaveRequest): Result<SimpleResponse> =
        runCatching { api.savePreferences(body) }

    suspend fun prefsReminder(action: String): Result<SimpleResponse> =
        runCatching { api.prefsReminder(PrefsReminderRequest(action)) }

    suspend fun myMedia(
        kind: String,
        filter: String? = null,
        avail: String? = null,
        noFoundOn: Boolean? = null,
        query: String? = null,
        display: String? = null,
        calDate: String? = null,
        perPage: Int? = null,
        page: Int = 1,
        refresh: Boolean = false,
        lists: List<String>? = null,
        year: String? = null,
        genres: List<String>? = null,
        countries: List<String>? = null,
    ): Result<MyMediaResponse> = runCatching {
        api.myMedia(
            kind = kind,
            filter = filter,
            avail = avail,
            noFoundOn = noFoundOn?.let { if (it) 1 else 0 },
            query = query?.takeIf { it.length >= 2 },
            display = display,
            calDate = calDate,
            perPage = perPage,
            page = page,
            refresh = if (refresh) 1 else null,
            listsSet = if (lists != null) 1 else null,
            lists = lists,
            year = year,
            genres = genres,
            genresSet = if (genres != null) 1 else null,
            countries = countries,
            countriesSet = if (countries != null) 1 else null,
        )
    }.recoverCatching { e ->
        throw IllegalStateException(AuthLog.userMessage(e), e)
    }

    suspend fun peopleSearch(query: String): Result<PeopleSearchResponse> = runCatching {
        api.peopleSearch(query)
    }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun search(
        query: String,
        type: String,
        page: Int,
        hideWatched: Boolean? = null,
        hideLists: Boolean? = null,
        year: String? = null,
        genres: List<String>? = null,
        persistGenres: Boolean = false,
        countries: List<String>? = null,
        persistCountries: Boolean = false,
        actor: Int? = null,
        actorQ: String? = null,
        refresh: Boolean = false,
    ): Result<SearchResponse> = runCatching {
        api.search(
            query = query,
            type = type,
            page = page,
            hideWatched = hideWatched?.let { if (it) 1 else 0 },
            hideLists = hideLists?.let { if (it) 1 else 0 },
            year = year,
            genre = genres?.takeIf { persistGenres },
            genresSet = if (persistGenres) 1 else null,
            countries = countries?.takeIf { persistCountries },
            countriesSet = if (persistCountries) 1 else null,
            actor = actor,
            actorQ = actorQ,
            refresh = if (refresh) 1 else null,
        )
    }.recoverCatching { e ->
        throw IllegalStateException(AuthLog.userMessage(e), e)
    }

    suspend fun progress(traktId: Int, refresh: Boolean = false): Result<ProgressResponse> =
        runCatching { api.progress(traktId, if (refresh) 1 else null) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun widget(mode: String): Result<WidgetResponse> =
        runCatching { api.widget(mode) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun alertCounts(): AlertCounts =
        runCatching {
            val user = api.me().user
            user?.toAlertCounts() ?: AlertCounts()
        }.getOrDefault(AlertCounts())

    suspend fun alerts(
        hideRead: Boolean? = null,
        sort: String? = null,
        groupShows: Boolean? = null,
        inbox: Boolean? = null,
        noFoundOn: Boolean? = null,
        query: String? = null,
    ): Result<AlertsResponse> =
        runCatching {
            api.alerts(
                hideRead?.let { if (it) 1 else 0 },
                sort,
                groupShows?.let { if (it) 1 else 0 },
                inbox?.let { if (it) 1 else 0 },
                noFoundOn?.let { if (it) 1 else 0 },
                query?.trim()?.takeIf { it.length >= 2 },
            )
        }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun alertRead(id: Int, read: Boolean) = runCatching {
        if (read) api.alertRead(id) else api.alertUnread(id)
    }

    suspend fun alertAck(id: Int) = runCatching { api.alertAck(id) }

    suspend fun alertUnack(id: Int) = runCatching { api.alertUnack(id) }

    suspend fun alertsReadAll() = runCatching { api.alertsReadAll() }

    suspend fun alertsAckAll() = runCatching { api.alertsAckAll() }

    suspend fun pin(mediaType: String, traktId: Int, pin: Boolean) = runCatching {
        api.pin(mediaType, traktId, ActionRequest(action = if (pin) "pin" else "unpin"))
    }

    suspend fun alertsPin(mediaType: String, traktId: Int, pin: Boolean) = runCatching {
        api.alertsPin(mediaType, traktId, ActionRequest(action = if (pin) "pin" else "unpin"))
    }

    suspend fun watched(mediaType: String, traktId: Int, watched: Boolean) = runCatching {
        api.watched(mediaType, traktId, ActionRequest(action = if (watched) "add" else "remove"))
    }

    suspend fun rating(mediaType: String, traktId: Int, rating: Int?) = runCatching {
        api.rating(mediaType, traktId, ActionRequest(rating = rating, action = if (rating == null) "clear" else null))
    }

    suspend fun favorite(mediaType: String, traktId: Int, favorite: Boolean) = runCatching {
        api.favorite(mediaType, traktId, ActionRequest(action = if (favorite) "add" else "remove"))
    }

    suspend fun listsGet(mediaType: String, traktId: Int): Result<ListsResponse> =
        runCatching { api.listsGet(mediaType, traktId) }

    suspend fun listsSet(mediaType: String, traktId: Int, selected: List<String>): Result<ListsResponse> =
        runCatching { api.listsSet(mediaType, traktId, ActionRequest(selected = selected)) }

    suspend fun createList(name: String): Result<SimpleResponse> =
        runCatching { api.createList(com.melamoud.tvtracker.data.api.dto.CreateListRequest(name)) }

    suspend fun deleteList(listId: String): Result<SimpleResponse> =
        runCatching { api.deleteList(listId) }

    suspend fun episodeWatched(
        ids: Map<String, Any>,
        showTraktId: Int,
        season: Int,
        episode: Int,
        watched: Boolean,
    ) = runCatching {
        api.episodeWatched(
            ActionRequest(
                action = if (watched) "add" else "remove",
                ids = ids,
                showTraktId = showTraktId,
                season = season,
                episode = episode,
            )
        )
    }

    suspend fun seasonWatched(traktId: Int, season: Int, watched: Boolean) = runCatching {
        if (watched) api.seasonWatched(traktId, season) else api.seasonUnwatched(traktId, season)
    }

    suspend fun catalogDetail(mediaType: String, traktId: Int): Result<MediaDetailResponse> =
        runCatching { api.catalogDetail(mediaType, traktId) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun foundOnChoices(title: String? = null, year: Int? = null): Result<FoundOnChoicesResponse> =
        runCatching { api.foundOnChoices(title, year) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun foundOn(mediaType: String, traktId: Int, labels: List<String>): Result<FoundOnResponse> =
        runCatching { api.foundOn(mediaType, traktId, ActionRequest(serviceLabels = labels)) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun favoriteActor(personId: Int, favorite: Boolean): Result<FavoriteActorResponse> =
        runCatching {
            api.favoriteActor(personId, ActionRequest(action = if (favorite) "add" else "remove"))
        }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun feedback(mediaType: String, traktId: Int): Result<FeedbackResponse> =
        runCatching { api.feedback(mediaType, traktId) }
            .recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun comment(
        mediaType: String,
        traktId: Int,
        text: String,
        spoiler: Boolean,
        commentId: Int?,
    ): Result<CommentResponse> =
        runCatching {
            api.comment(
                mediaType,
                traktId,
                ActionRequest(comment = text, spoiler = spoiler, commentId = commentId),
            )
        }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun latestMedia(
        kind: String,
        query: String? = null,
        page: Int = 1,
        avail: String? = null,
        hideWatched: Boolean? = null,
        hideLists: Boolean? = null,
        matchOnly: Boolean? = null,
        recentYears: Boolean? = null,
        showReviewed: Boolean? = null,
        hideNotInterested: Boolean? = null,
        perPage: Int? = null,
        loadOlder: Boolean? = null,
        year: String? = null,
        genres: List<String>? = null,
        countries: List<String>? = null,
    ): Result<LatestMediaResponse> = runCatching {
        api.latestMedia(
            kind = kind,
            query = query?.takeIf { it.length >= 2 },
            page = page,
            avail = avail,
            hideWatched = hideWatched?.let { if (it) 1 else 0 },
            hideLists = hideLists?.let { if (it) 1 else 0 },
            matchOnly = matchOnly?.let { if (it) 1 else 0 },
            recentYears = recentYears?.let { if (it) 1 else 0 },
            showReviewed = showReviewed?.let { if (it) 1 else 0 },
            hideNotInterested = hideNotInterested?.let { if (it) 1 else 0 },
            perPage = perPage,
            loadOlder = loadOlder?.let { if (it) 1 else 0 },
            year = year,
            genres = genres?.takeIf { it.isNotEmpty() },
            countries = countries,
            countriesSet = if (countries != null) 1 else null,
        )
    }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun recommendations(
        kind: String,
        query: String? = null,
        page: Int = 1,
        avail: String? = null,
        category: String? = null,
        hideWatched: Boolean? = null,
        hideWishlist: Boolean? = null,
        onMyServices: Boolean? = null,
        matchOnly: Boolean? = null,
        perPage: Int? = null,
        refresh: Boolean = false,
        year: String? = null,
        genres: List<String>? = null,
        countries: List<String>? = null,
    ): Result<RecommendedMediaResponse> = runCatching {
        api.recommendations(
            kind = kind,
            query = query?.takeIf { it.length >= 2 },
            page = page,
            avail = avail,
            category = category,
            hideWatched = hideWatched?.let { if (it) 1 else 0 },
            hideWishlist = hideWishlist?.let { if (it) 1 else 0 },
            onMyServices = onMyServices?.let { if (it) 1 else 0 },
            matchOnly = matchOnly?.let { if (it) 1 else 0 },
            perPage = perPage,
            refresh = if (refresh) 1 else null,
            year = year,
            genres = genres?.takeIf { it.isNotEmpty() },
            countries = countries,
            countriesSet = if (countries != null) 1 else null,
        )
    }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun reviewMarkerSet(mediaType: String, traktId: Int) = runCatching {
        api.reviewMarkerSet(mediaType, traktId)
    }

    suspend fun reviewMarkerClear(mediaType: String) = runCatching {
        api.reviewMarkerClear(mediaType)
    }

    suspend fun reviewMarkerCaughtUp(mediaType: String) = runCatching {
        api.reviewMarkerCaughtUp(mediaType)
    }

    suspend fun syncCatalog(mediaType: String) = runCatching {
        api.syncCatalog(mediaType)
    }

    suspend fun theaters(
        query: String? = null,
        page: Int = 1,
        hideWatched: Boolean? = null,
        hideLists: Boolean? = null,
        matchOnly: Boolean? = null,
        refresh: Boolean = false,
    ): Result<TheatersResponse> = runCatching {
        api.theaters(
            query = query?.takeIf { it.length >= 2 },
            page = page,
            hideWatched = hideWatched?.let { if (it) 1 else 0 },
            hideLists = hideLists?.let { if (it) 1 else 0 },
            matchOnly = matchOnly?.let { if (it) 1 else 0 },
            refresh = if (refresh) 1 else null,
        )
    }.recoverCatching { e -> throw IllegalStateException(AuthLog.userMessage(e), e) }

    suspend fun skipTheater(mediaType: String, traktId: Int) = runCatching {
        api.skipTheater(mediaType, traktId)
    }

    suspend fun dismissTheaterListing(listingKey: String) = runCatching {
        val response = api.dismissTheaterListing(DismissListingRequest(listingKey))
        if (!response.success) {
            throw IllegalStateException(response.message ?: "Could not dismiss that listing")
        }
    }

    suspend fun assignTheaterListing(listingId: String, traktId: Int) = runCatching {
        val response = api.assignTheaterListing(AssignListingRequest(listingId, traktId))
        if (!response.success) throw IllegalStateException(response.message ?: "Could not save that movie on the listing")
    }

    suspend fun skipRecommendation(mediaType: String, traktId: Int) = runCatching {
        api.skipRecommendation(mediaType, traktId)
    }

    suspend fun hideRecommendation(mediaType: String, traktId: Int) = runCatching {
        api.hideRecommendation(mediaType, traktId)
    }

    suspend fun adminDashboard() = runCatching { api.adminDashboard() }
    suspend fun adminRunReleaseCheck() = runCatching { api.adminRunReleaseCheck() }
    suspend fun adminUsers() = runCatching { api.adminUsers() }
    suspend fun adminToggleActive(userId: Int) = runCatching { api.adminToggleActive(userId) }
    suspend fun adminToggleAdmin(userId: Int) = runCatching { api.adminToggleAdmin(userId) }
    suspend fun adminToggleTheaters(userId: Int) = runCatching { api.adminToggleTheaters(userId) }
    suspend fun adminRevokeSessions(userId: Int) = runCatching { api.adminRevokeSessions(userId) }
    suspend fun adminDeleteLocal(userId: Int) = runCatching { api.adminDeleteLocal(userId) }
    suspend fun adminScheduler() = runCatching { api.adminScheduler() }

    suspend fun adminSchedulerSave(body: AdminSchedulerSaveRequest) = runCatching {
        api.adminSchedulerSave(body)
    }

    suspend fun adminStreamingServices() = runCatching { api.adminStreamingServices() }

    suspend fun adminStreamingServicesAction(body: AdminStreamingServiceActionRequest) = runCatching {
        api.adminStreamingServicesAction(body)
    }
}
