package com.melamoud.tvtracker.data.api

import com.melamoud.tvtracker.data.api.dto.ActionRequest
import com.melamoud.tvtracker.data.api.dto.AdminActionResponse
import com.melamoud.tvtracker.data.api.dto.AdminSchedulerSaveRequest
import com.melamoud.tvtracker.data.api.dto.AdminStreamingServiceActionRequest
import com.melamoud.tvtracker.data.api.dto.AdminStreamingServicesResponse
import com.melamoud.tvtracker.data.api.dto.AdminDashboardResponse
import com.melamoud.tvtracker.data.api.dto.AdminUsersResponse
import com.melamoud.tvtracker.data.api.dto.AlertsResponse
import com.melamoud.tvtracker.data.api.dto.AssignListingRequest
import com.melamoud.tvtracker.data.api.dto.DismissListingRequest
import com.melamoud.tvtracker.data.api.dto.AuthCompleteRequest
import com.melamoud.tvtracker.data.api.dto.AuthStartResponse
import com.melamoud.tvtracker.data.api.dto.CommentResponse
import com.melamoud.tvtracker.data.api.dto.CreateListRequest
import com.melamoud.tvtracker.data.api.dto.FavoriteActorResponse
import com.melamoud.tvtracker.data.api.dto.FavoriteResponse
import com.melamoud.tvtracker.data.api.dto.FeedbackResponse
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarConnectResponse
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarReminderRequest
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarSelectRequest
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarStatusDto
import com.melamoud.tvtracker.data.api.dto.FoundOnChoicesResponse
import com.melamoud.tvtracker.data.api.dto.FoundOnResponse
import com.melamoud.tvtracker.data.api.dto.LatestMediaResponse
import com.melamoud.tvtracker.data.api.dto.ListsResponse
import com.melamoud.tvtracker.data.api.dto.MeResponse
import com.melamoud.tvtracker.data.api.dto.MediaDetailResponse
import com.melamoud.tvtracker.data.api.dto.MyMediaResponse
import com.melamoud.tvtracker.data.api.dto.PinResponse
import com.melamoud.tvtracker.data.api.dto.PreferencesResponse
import com.melamoud.tvtracker.data.api.dto.PreferencesSaveRequest
import com.melamoud.tvtracker.data.api.dto.PrefsReminderRequest
import com.melamoud.tvtracker.data.api.dto.ProgressResponse
import com.melamoud.tvtracker.data.api.dto.RatingResponse
import com.melamoud.tvtracker.data.api.dto.RecommendedMediaResponse
import com.melamoud.tvtracker.data.api.dto.PeopleSearchResponse
import com.melamoud.tvtracker.data.api.dto.SearchResponse
import com.melamoud.tvtracker.data.api.dto.SimpleResponse
import com.melamoud.tvtracker.data.api.dto.SyncCatalogResponse
import com.melamoud.tvtracker.data.api.dto.TheatersResponse
import com.melamoud.tvtracker.data.api.dto.WatchedResponse
import com.melamoud.tvtracker.data.api.dto.WidgetResponse
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

interface TvTrackerApi {
    @GET("/api/v1/auth/start")
    suspend fun authStart(): AuthStartResponse

    @POST("/api/v1/auth/complete")
    suspend fun authComplete(@Body body: AuthCompleteRequest): MeResponse

    @POST("/api/v1/logout")
    suspend fun logout(): SimpleResponse

    @GET("/api/v1/me")
    suspend fun me(): MeResponse

    @GET("/api/v1/widget")
    suspend fun widget(@Query("mode") mode: String): WidgetResponse

    @GET("/api/v1/my/{kind}")
    suspend fun myMedia(
        @Path("kind") kind: String,
        @Query("filter") filter: String? = null,
        @Query("avail") avail: String? = null,
        @Query("no_found_on") noFoundOn: Int? = null,
        @Query("q") query: String? = null,
        @Query("display") display: String? = null,
        @Query("cal_date") calDate: String? = null,
        @Query("page") page: Int = 1,
        @Query("per_page") perPage: Int? = null,
        @Query("refresh") refresh: Int? = null,
        @Query("lists_set") listsSet: Int? = null,
        @Query("lists") lists: List<String>? = null,
        @Query("year") year: String? = null,
        @Query("genre") genres: List<String>? = null,
        @Query("genres_set") genresSet: Int? = null,
        @Query("country") countries: List<String>? = null,
        @Query("countries_set") countriesSet: Int? = null,
    ): MyMediaResponse

    @GET("/api/v1/people/search")
    suspend fun peopleSearch(@Query("q") query: String): PeopleSearchResponse

    @GET("/api/v1/search")
    suspend fun search(
        @Query("q") query: String,
        @Query("type") type: String = "both",
        @Query("page") page: Int = 1,
        @Query("hide_watched") hideWatched: Int? = null,
        @Query("hide_lists") hideLists: Int? = null,
        @Query("year") year: String? = null,
        @Query("genre") genre: List<String>? = null,
        @Query("genres_set") genresSet: Int? = null,
        @Query("country") countries: List<String>? = null,
        @Query("countries_set") countriesSet: Int? = null,
        @Query("actor") actor: Int? = null,
        @Query("actor_q") actorQ: String? = null,
        @Query("refresh") refresh: Int? = null,
    ): SearchResponse

    @GET("/api/v1/shows/{traktId}/progress")
    suspend fun progress(
        @Path("traktId") traktId: Int,
        @Query("refresh") refresh: Int? = null,
    ): ProgressResponse

    @GET("/api/v1/alerts")
    suspend fun alerts(
        @Query("hide_read") hideRead: Int? = null,
        @Query("sort") sort: String? = null,
        @Query("group_shows") groupShows: Int? = null,
        @Query("inbox") inbox: Int? = null,
        @Query("no_found_on") noFoundOn: Int? = null,
        @Query("q") query: String? = null,
    ): AlertsResponse

    @POST("/api/v1/alerts/read-all")
    suspend fun alertsReadAll(): SimpleResponse

    @POST("/api/v1/alerts/ack-all")
    suspend fun alertsAckAll(): SimpleResponse

    @POST("/api/v1/alerts/{id}/read")
    suspend fun alertRead(@Path("id") id: Int): SimpleResponse

    @POST("/api/v1/alerts/{id}/ack")
    suspend fun alertAck(@Path("id") id: Int): SimpleResponse

    @POST("/api/v1/alerts/{id}/unack")
    suspend fun alertUnack(@Path("id") id: Int): SimpleResponse

    @POST("/api/v1/alerts/{id}/unread")
    suspend fun alertUnread(@Path("id") id: Int): SimpleResponse

    @POST("/api/v1/alerts/pin/{mediaType}/{traktId}")
    suspend fun alertsPin(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): PinResponse

    @POST("/api/v1/pin/{mediaType}/{traktId}")
    suspend fun pin(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): PinResponse

    @POST("/api/v1/watched/{mediaType}/{traktId}")
    suspend fun watched(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): WatchedResponse

    @POST("/api/v1/rating/{mediaType}/{traktId}")
    suspend fun rating(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): RatingResponse

    @POST("/api/v1/favorite/{mediaType}/{traktId}")
    suspend fun favorite(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): FavoriteResponse

    @GET("/api/v1/lists/membership/{mediaType}/{traktId}")
    suspend fun listsGet(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): ListsResponse

    @POST("/api/v1/lists/membership/{mediaType}/{traktId}")
    suspend fun listsSet(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): ListsResponse

    @POST("/api/v1/lists/create")
    suspend fun createList(@Body body: CreateListRequest): SimpleResponse

    @POST("/api/v1/lists/{listId}/delete")
    suspend fun deleteList(@Path("listId") listId: String): SimpleResponse

    @POST("/api/v1/episode/watched")
    suspend fun episodeWatched(@Body body: ActionRequest): WatchedResponse

    @POST("/api/v1/shows/{traktId}/seasons/{season}/watched")
    suspend fun seasonWatched(
        @Path("traktId") traktId: Int,
        @Path("season") season: Int,
    ): WatchedResponse

    @POST("/api/v1/shows/{traktId}/seasons/{season}/unwatched")
    suspend fun seasonUnwatched(
        @Path("traktId") traktId: Int,
        @Path("season") season: Int,
    ): WatchedResponse

    @GET("/api/v1/catalog/{mediaType}/{traktId}")
    suspend fun catalogDetail(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): MediaDetailResponse

    @GET("/api/v1/found-on/choices")
    suspend fun foundOnChoices(
        @Query("title") title: String? = null,
        @Query("year") year: Int? = null,
    ): FoundOnChoicesResponse

    @POST("/api/v1/found-on/{mediaType}/{traktId}")
    suspend fun foundOn(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): FoundOnResponse

    @POST("/api/v1/favorite-actor/{personId}")
    suspend fun favoriteActor(
        @Path("personId") personId: Int,
        @Body body: ActionRequest,
    ): FavoriteActorResponse

    @GET("/api/v1/feedback/{mediaType}/{traktId}")
    suspend fun feedback(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): FeedbackResponse

    @POST("/api/v1/comment/{mediaType}/{traktId}")
    suspend fun comment(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
        @Body body: ActionRequest,
    ): CommentResponse

    @GET("/api/v1/preferences")
    suspend fun preferences(): PreferencesResponse

    @GET("/api/v1/google-calendar")
    suspend fun googleCalendar(): GoogleCalendarStatusDto

    @POST("/api/v1/google-calendar/connect")
    suspend fun googleCalendarConnect(): GoogleCalendarConnectResponse

    @POST("/api/v1/google-calendar/select")
    suspend fun googleCalendarSelect(@Body body: GoogleCalendarSelectRequest): SimpleResponse

    @POST("/api/v1/google-calendar/reminder")
    suspend fun googleCalendarReminder(@Body body: GoogleCalendarReminderRequest): SimpleResponse

    @POST("/api/v1/google-calendar/disconnect")
    suspend fun googleCalendarDisconnect(): SimpleResponse

    @POST("/api/v1/preferences")
    suspend fun savePreferences(@Body body: PreferencesSaveRequest): SimpleResponse

    @POST("/api/v1/prefs-reminder")
    suspend fun prefsReminder(@Body body: PrefsReminderRequest): SimpleResponse

    @GET("/api/v1/theaters")
    suspend fun theaters(
        @Query("q") query: String? = null,
        @Query("page") page: Int = 1,
        @Query("hide_watched") hideWatched: Int? = null,
        @Query("hide_lists") hideLists: Int? = null,
        @Query("match_only") matchOnly: Int? = null,
        @Query("refresh") refresh: Int? = null,
    ): TheatersResponse

    @POST("/api/v1/theaters/assign")
    suspend fun assignTheaterListing(@Body body: AssignListingRequest): SimpleResponse

    @POST("/api/v1/theaters/dismiss")
    suspend fun dismissTheaterListing(@Body body: DismissListingRequest): SimpleResponse

    @POST("/api/v1/theaters/{mediaType}/{traktId}/skip")
    suspend fun skipTheater(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): SimpleResponse

    @GET("/api/v1/latest/{kind}")
    suspend fun latestMedia(
        @Path("kind") kind: String,
        @Query("q") query: String? = null,
        @Query("page") page: Int = 1,
        @Query("avail") avail: String? = null,
        @Query("hide_watched") hideWatched: Int? = null,
        @Query("hide_lists") hideLists: Int? = null,
        @Query("match_only") matchOnly: Int? = null,
        @Query("recent_years") recentYears: Int? = null,
        @Query("show_reviewed") showReviewed: Int? = null,
        @Query("hide_not_interested") hideNotInterested: Int? = null,
        @Query("per_page") perPage: Int? = null,
        @Query("load_older") loadOlder: Int? = null,
        @Query("year") year: String? = null,
        @Query("genre") genres: List<String>? = null,
        @Query("country") countries: List<String>? = null,
        @Query("countries_set") countriesSet: Int? = null,
    ): LatestMediaResponse

    @POST("/api/v1/review-marker/{mediaType}/{traktId}")
    suspend fun reviewMarkerSet(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): SimpleResponse

    @POST("/api/v1/review-marker/{mediaType}/clear")
    suspend fun reviewMarkerClear(
        @Path("mediaType") mediaType: String,
    ): SimpleResponse

    @POST("/api/v1/review-marker/{mediaType}/caught-up")
    suspend fun reviewMarkerCaughtUp(
        @Path("mediaType") mediaType: String,
    ): SimpleResponse

    @POST("/api/v1/sync-catalog/{mediaType}")
    suspend fun syncCatalog(
        @Path("mediaType") mediaType: String,
    ): SyncCatalogResponse

    @GET("/api/v1/recommendations/{kind}")
    suspend fun recommendations(
        @Path("kind") kind: String,
        @Query("q") query: String? = null,
        @Query("page") page: Int = 1,
        @Query("avail") avail: String? = null,
        @Query("category") category: String? = null,
        @Query("hide_watched") hideWatched: Int? = null,
        @Query("hide_wishlist") hideWishlist: Int? = null,
        @Query("on_my_services") onMyServices: Int? = null,
        @Query("match_only") matchOnly: Int? = null,
        @Query("per_page") perPage: Int? = null,
        @Query("refresh") refresh: Int? = null,
        @Query("year") year: String? = null,
        @Query("genre") genres: List<String>? = null,
        @Query("country") countries: List<String>? = null,
        @Query("countries_set") countriesSet: Int? = null,
    ): RecommendedMediaResponse

    @POST("/api/v1/recommendations/{mediaType}/{traktId}/skip")
    suspend fun skipRecommendation(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): SimpleResponse

    @POST("/api/v1/recommendations/{mediaType}/{traktId}/hide")
    suspend fun hideRecommendation(
        @Path("mediaType") mediaType: String,
        @Path("traktId") traktId: Int,
    ): SimpleResponse

    @GET("/api/v1/admin/dashboard")
    suspend fun adminDashboard(): AdminDashboardResponse

    @POST("/api/v1/admin/run-release-check")
    suspend fun adminRunReleaseCheck(): AdminActionResponse

    @GET("/api/v1/admin/users")
    suspend fun adminUsers(): AdminUsersResponse

    @POST("/api/v1/admin/users/{userId}/toggle-active")
    suspend fun adminToggleActive(@Path("userId") userId: Int): AdminActionResponse

    @POST("/api/v1/admin/users/{userId}/toggle-admin")
    suspend fun adminToggleAdmin(@Path("userId") userId: Int): AdminActionResponse

    @POST("/api/v1/admin/users/{userId}/toggle-theaters")
    suspend fun adminToggleTheaters(@Path("userId") userId: Int): AdminActionResponse

    @POST("/api/v1/admin/users/{userId}/revoke-sessions")
    suspend fun adminRevokeSessions(@Path("userId") userId: Int): AdminActionResponse

    @POST("/api/v1/admin/users/{userId}/delete-local")
    suspend fun adminDeleteLocal(@Path("userId") userId: Int): AdminActionResponse

    @GET("/api/v1/admin/scheduler")
    suspend fun adminScheduler(): AdminActionResponse

    @POST("/api/v1/admin/scheduler")
    suspend fun adminSchedulerSave(@Body body: AdminSchedulerSaveRequest): AdminActionResponse

    @GET("/api/v1/admin/streaming-services")
    suspend fun adminStreamingServices(): AdminStreamingServicesResponse

    @POST("/api/v1/admin/streaming-services")
    suspend fun adminStreamingServicesAction(@Body body: AdminStreamingServiceActionRequest): AdminActionResponse
}
