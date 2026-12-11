package com.melamoud.tvtracker.data.api.dto

import com.google.gson.annotations.SerializedName

data class UserDto(
    val id: Int,
    val username: String,
    @SerializedName("is_admin") val isAdmin: Boolean = false,
    @SerializedName("theaters_enabled") val theatersEnabled: Boolean = false,
    @SerializedName("csrf_token") val csrfToken: String? = null,
    @SerializedName("unread_alerts") val unreadAlerts: Int = 0,
    @SerializedName("new_alerts") val newAlerts: Int = 0,
    @SerializedName("latest_movies_matches") val latestMoviesMatches: Int = 0,
    @SerializedName("latest_movies_remaining") val latestMoviesRemaining: Int = 0,
    @SerializedName("latest_shows_matches") val latestShowsMatches: Int = 0,
    @SerializedName("latest_shows_remaining") val latestShowsRemaining: Int = 0,
    @SerializedName("recommended_movies_matches") val recommendedMoviesMatches: Int = 0,
    @SerializedName("recommended_movies_remaining") val recommendedMoviesRemaining: Int = 0,
    @SerializedName("recommended_shows_matches") val recommendedShowsMatches: Int = 0,
    @SerializedName("recommended_shows_remaining") val recommendedShowsRemaining: Int = 0,
    @SerializedName("theaters_matches") val theatersMatches: Int = 0,
    @SerializedName("theaters_remaining") val theatersRemaining: Int = 0,
)

data class AlertCounts(
    val newCount: Int = 0,
    val unreadCount: Int = 0,
    val latestMoviesBadge: String? = null,
    val latestShowsBadge: String? = null,
    val recommendedMoviesBadge: String? = null,
    val recommendedShowsBadge: String? = null,
    val theatersBadge: String? = null,
    val fromMe: Boolean = false,
)

fun catalogBadgeLabel(matches: Int, remaining: Int): String? =
    if (remaining > 0) "$matches/$remaining" else null

fun UserDto.toAlertCounts() = AlertCounts(
    newCount = newAlerts,
    unreadCount = unreadAlerts,
    latestMoviesBadge = catalogBadgeLabel(latestMoviesMatches, latestMoviesRemaining),
    latestShowsBadge = catalogBadgeLabel(latestShowsMatches, latestShowsRemaining),
    recommendedMoviesBadge = catalogBadgeLabel(recommendedMoviesMatches, recommendedMoviesRemaining),
    recommendedShowsBadge = catalogBadgeLabel(recommendedShowsMatches, recommendedShowsRemaining),
    theatersBadge = catalogBadgeLabel(theatersMatches, theatersRemaining),
    fromMe = true,
)

data class AssignListingRequest(
    @SerializedName("isa_id") val isaId: String,
    @SerializedName("trakt_id") val traktId: Int,
)

data class DismissListingRequest(
    @SerializedName("listing_key") val listingKey: String,
)

data class SimpleResponse(
    val success: Boolean,
    val message: String? = null,
)

data class AuthStartResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("authorize_url") val authorizeUrl: String? = null,
)

data class AuthCompleteRequest(
    val token: String,
)

data class MeResponse(
    val success: Boolean,
    val message: String? = null,
    val user: UserDto? = null,
)

data class AvailDto(
    val upcoming: Boolean = false,
    val theater: Boolean = false,
    val streaming: Boolean = false,
    @SerializedName("on_my_services") val onMyServices: Boolean = false,
    @SerializedName("released_at") val releasedAt: String? = null,
)

data class AvailChipDto(
    val kind: String? = null,
    val label: String? = null,
)

data class NextEpDto(
    val date: String? = null,
    val label: String? = null,
    val title: String? = null,
)

data class ServiceLinkDto(
    val label: String = "",
    val url: String? = null,
)

data class CountryChoiceDto(
    val code: String = "",
    val name: String = "",
)

data class CardMatchDto(
    val matched: Boolean = false,
    val genres: List<String> = emptyList(),
    val keywords: List<String> = emptyList(),
)

data class RatingChipDto(
    val text: String? = null,
    val kind: String? = null,
)

data class MediaItemDto(
    @SerializedName("media_type") val mediaType: String? = null,
    @SerializedName("trakt_id") val traktId: Int = 0,
    val title: String = "",
    val year: Int? = null,
    val overview: String? = null,
    @SerializedName("poster_url") val posterUrl: String? = null,
    val genres: List<String> = emptyList(),
    val country: String? = null,
    @SerializedName("country_name") val countryName: String? = null,
    val watched: Boolean = false,
    @SerializedName("on_watchlist") val onWatchlist: Boolean = false,
    @SerializedName("list_names") val listNames: List<String> = emptyList(),
    val pinned: Boolean = false,
    val rating: Int? = null,
    val favorited: Boolean = false,
    @SerializedName("progress_percent") val progressPercent: Double? = null,
    @SerializedName("episodes_aired") val episodesAired: Int? = null,
    @SerializedName("episodes_completed") val episodesCompleted: Int? = null,
    @SerializedName("next_episode_season") val nextEpisodeSeason: Int? = null,
    @SerializedName("next_episode_number") val nextEpisodeNumber: Int? = null,
    @SerializedName("next_episode_title") val nextEpisodeTitle: String? = null,
    @SerializedName("last_episode_aired_at") val lastEpisodeAiredAt: String? = null,
    @SerializedName("last_episode_label") val lastEpisodeLabel: String? = null,
    @SerializedName("next_ep") val nextEp: NextEpDto? = null,
    @SerializedName("my_providers") val myProviders: List<String> = emptyList(),
    @SerializedName("other_providers") val otherProviders: List<String> = emptyList(),
    @SerializedName("found_on") val foundOn: List<String> = emptyList(),
    @SerializedName("found_on_links") val foundOnLinks: List<ServiceLinkDto> = emptyList(),
    @SerializedName("found_on_choice_links") val foundOnChoiceLinks: List<ServiceLinkDto> = emptyList(),
    @SerializedName("my_provider_links") val myProviderLinks: List<ServiceLinkDto> = emptyList(),
    @SerializedName("other_provider_links") val otherProviderLinks: List<ServiceLinkDto> = emptyList(),
    val avail: AvailDto? = null,
    @SerializedName("avail_chips") val availChips: List<AvailChipDto> = emptyList(),
    @SerializedName("imdb_id") val imdbId: String? = null,
    @SerializedName("trailer_url") val trailerUrl: String? = null,
    val slug: String? = null,
    val network: String? = null,
    val runtime: Int? = null,
    @SerializedName("trakt_rating") val traktRating: Double? = null,
    @SerializedName("trakt_votes") val traktVotes: Int? = null,
    val ratings: List<RatingChipDto>? = null,
    @SerializedName("is_marker") val isMarker: Boolean = false,
    @SerializedName("older_than_marker") val olderThanMarker: Boolean = false,
    val match: CardMatchDto? = null,
    @SerializedName("favorite_actors") val favoriteActors: List<String> = emptyList(),
    @SerializedName("on_trakt") val onTrakt: Boolean = true,
    @SerializedName("listing_id") val listingId: String = "",
    @SerializedName("dismiss_key") val dismissKey: String = "",
    val theaters: List<TheaterDto> = emptyList(),
)

data class TheaterTimeDto(
    val label: String = "",
    @SerializedName("booking_url") val bookingUrl: String = "",
)

data class TheaterDayDto(
    val label: String = "",
    val times: List<TheaterTimeDto> = emptyList(),
)

data class TheaterDto(
    val name: String = "",
    @SerializedName("miles_label") val milesLabel: String = "",
    val address: String = "",
    val website: String = "",
    @SerializedName("maps_url") val mapsUrl: String = "",
    val days: List<TheaterDayDto> = emptyList(),
)

data class FilterListDto(
    val id: String,
    val name: String,
    val kind: String? = null,
    val selected: Boolean = false,
)

data class MyMediaResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("media_type") val mediaType: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val filter: String? = null,
    @SerializedName("filter_lists") val filterLists: List<FilterListDto> = emptyList(),
    @SerializedName("selected_lists") val selectedLists: List<String> = emptyList(),
    @SerializedName("selected_names") val selectedNames: List<String> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    @SerializedName("per_page") val perPage: Int = 50,
    val total: Int = 0,
    val q: String? = null,
    val avail: String? = null,
    @SerializedName("no_found_on") val noFoundOn: Boolean = false,
    val display: String? = null,
    val calendar: CalendarDto? = null,
    val title: String? = null,
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
    val year: String? = null,
    val genres: List<String> = emptyList(),
    @SerializedName("genre_choices") val genreChoices: List<String> = emptyList(),
    @SerializedName("countries") val countries: List<String> = emptyList(),
    @SerializedName("country_choices") val countryChoices: List<CountryChoiceDto> = emptyList(),
)

data class ReviewMarkerDto(
    @SerializedName("trakt_id") val traktId: Int,
    val title: String,
    @SerializedName("listed_at") val listedAt: String? = null,
)

data class LatestMediaResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("media_type") val mediaType: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    @SerializedName("per_page") val perPage: Int = 50,
    val total: Int = 0,
    val q: String? = null,
    val avail: String? = null,
    val title: String? = null,
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
    @SerializedName("hide_watched") val hideWatched: Boolean = true,
    @SerializedName("hide_lists") val hideLists: Boolean = true,
    @SerializedName("match_only") val matchOnly: Boolean = false,
    @SerializedName("recent_years") val recentYears: Boolean = true,
    @SerializedName("show_reviewed") val showReviewed: Boolean = false,
    @SerializedName("hide_not_interested") val hideNotInterested: Boolean = true,
    @SerializedName("has_more_older") val hasMoreOlder: Boolean = false,
    val marker: ReviewMarkerDto? = null,
    @SerializedName("marker_page") val markerPage: Int? = null,
    val year: String? = null,
    val genres: List<String> = emptyList(),
    @SerializedName("genre_choices") val genreChoices: List<String> = emptyList(),
    @SerializedName("countries") val countries: List<String> = emptyList(),
    @SerializedName("country_choices") val countryChoices: List<CountryChoiceDto> = emptyList(),
)

data class SyncCatalogResponse(
    val success: Boolean,
    val message: String? = null,
    val count: Int? = null,
)

data class StreamingServiceDto(
    val id: Int,
    val name: String,
    val selected: Boolean = false,
)

data class CustomServiceDto(
    val id: Int = 0,
    val name: String,
    val url: String? = null,
    @SerializedName("search_template") val searchTemplate: String? = null,
    val note: String? = null,
    @SerializedName("suggest_default") val suggestDefault: Boolean = false,
)

data class ListPreferenceDto(
    val id: String,
    val name: String,
    val kind: String = "list",
    val hidden: Boolean = false,
    @SerializedName("default_selected") val defaultSelected: Boolean = false,
    @SerializedName("alert_enabled") val alertEnabled: Boolean = false,
)

data class MarkerDto(
    @SerializedName("trakt_id") val traktId: Int,
    val title: String,
)

data class MarkersDto(
    val movie: MarkerDto? = null,
    val show: MarkerDto? = null,
)

data class GoogleCalendarChoiceDto(
    val id: String,
    val name: String,
    val primary: Boolean = false,
)

data class GoogleCalendarStatusDto(
    val success: Boolean = false,
    val message: String? = null,
    val configured: Boolean = false,
    val connected: Boolean = false,
    val email: String? = null,
    @SerializedName("calendar_id") val calendarId: String? = null,
    @SerializedName("calendar_name") val calendarName: String? = null,
    val calendars: List<GoogleCalendarChoiceDto> = emptyList(),
    val error: String? = null,
    @SerializedName("reminder_method") val reminderMethod: String = "popup",
    @SerializedName("reminder_amount") val reminderAmount: Int = 1,
    @SerializedName("reminder_unit") val reminderUnit: String = "days",
)

data class GoogleCalendarReminderRequest(
    val method: String,
    val amount: Int,
    val unit: String,
)

data class GoogleCalendarConnectResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("authorize_url") val authorizeUrl: String? = null,
)

data class GoogleCalendarSelectRequest(
    @SerializedName("calendar_id") val calendarId: String,
)

data class PreferencesResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("is_admin") val isAdmin: Boolean = false,
    val defaults: List<StreamingServiceDto> = emptyList(),
    val customs: List<CustomServiceDto> = emptyList(),
    @SerializedName("common_genres") val commonGenres: List<String> = emptyList(),
    val genres: List<String> = emptyList(),
    val keywords: List<String> = emptyList(),
    @SerializedName("excluded_genres") val excludedGenres: List<String> = emptyList(),
    @SerializedName("excluded_countries") val excludedCountries: List<String> = emptyList(),
    @SerializedName("country_choices") val countryChoices: List<CountryChoiceDto> = emptyList(),
    val lists: List<ListPreferenceDto> = emptyList(),
    @SerializedName("lists_error") val listsError: String? = null,
    val alerts: AlertPrefsDto? = null,
    @SerializedName("favorite_actors") val favoriteActors: List<FavoriteActorDto> = emptyList(),
    @SerializedName("prefs_reminder_disabled") val prefsReminderDisabled: Boolean = false,
    @SerializedName("prefs_reminder_snooze_until") val prefsReminderSnoozeUntil: String? = null,
    val markers: MarkersDto = MarkersDto(),
    @SerializedName("theaters_enabled") val theatersEnabled: Boolean = false,
    @SerializedName("showtimes_zip") val showtimesZip: String = "",
    @SerializedName("showtimes_radius") val showtimesRadius: Int = 6,
)

data class AlertPrefsDto(
    @SerializedName("release_day") val releaseDay: Boolean = true,
    @SerializedName("new_streaming") val newStreaming: Boolean = true,
    @SerializedName("episode_aired") val episodeAired: Boolean = true,
    @SerializedName("list_add") val listAdd: Boolean = true,
    @SerializedName("season_streaming") val seasonStreaming: Boolean = true,
    @SerializedName("favorite_actor") val favoriteActor: Boolean = true,
    @SerializedName("favorite_actor_match_only") val favoriteActorMatchOnly: Boolean = true,
    @SerializedName("new_user_login") val newUserLogin: Boolean = false,
)

data class FavoriteActorDto(
    @SerializedName("trakt_id") val traktId: Int,
    val name: String,
    @SerializedName("headshot_url") val headshotUrl: String? = null,
)

data class PersonDto(
    @SerializedName("trakt_id") val traktId: Int,
    val name: String,
    @SerializedName("headshot_url") val headshotUrl: String? = null,
)

data class PeopleSearchResponse(
    val success: Boolean,
    val message: String? = null,
    val people: List<PersonDto> = emptyList(),
)

data class ListPrefsSaveRequest(
    @SerializedName("shown_ids") val shownIds: List<String> = emptyList(),
    @SerializedName("default_ids") val defaultIds: List<String> = emptyList(),
    @SerializedName("alert_ids") val alertIds: List<String> = emptyList(),
)

data class MarkerActionDto(
    val action: String,
)

data class PreferencesSaveRequest(
    @SerializedName("service_ids") val serviceIds: List<Int> = emptyList(),
    @SerializedName("remove_custom_ids") val removeCustomIds: List<Int> = emptyList(),
    @SerializedName("custom_services") val customServices: List<CustomServiceDto> = emptyList(),
    val genres: List<String> = emptyList(),
    val keywords: List<String> = emptyList(),
    @SerializedName("excluded_genres") val excludedGenres: List<String> = emptyList(),
    @SerializedName("excluded_countries") val excludedCountries: List<String> = emptyList(),
    val lists: List<ListPreferenceDto> = emptyList(),
    @SerializedName("lists_prefs") val listsPrefs: ListPrefsSaveRequest? = null,
    val alerts: AlertPrefsDto? = null,
    @SerializedName("remove_favorite_actor_ids") val removeFavoriteActorIds: List<Int> = emptyList(),
    @SerializedName("prefs_reminder_disabled") val prefsReminderDisabled: Boolean? = null,
    @SerializedName("marker_actions") val markerActions: Map<String, MarkerActionDto> = emptyMap(),
    @SerializedName("showtimes_zip") val showtimesZip: String? = null,
    @SerializedName("showtimes_radius") val showtimesRadius: Int? = null,
)

data class TheatersResponse(
    val success: Boolean,
    val message: String? = null,
    val notice: String = "",
    @SerializedName("zip_code") val zipCode: String = "",
    val radius: Int = 6,
    val items: List<MediaItemDto> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    @SerializedName("per_page") val perPage: Int = 50,
    val total: Int = 0,
    val q: String? = null,
    @SerializedName("hide_watched") val hideWatched: Boolean = true,
    @SerializedName("hide_lists") val hideLists: Boolean = true,
    @SerializedName("match_only") val matchOnly: Boolean = false,
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
)

data class CategoryDto(
    val slug: String,
    val label: String,
)

data class RecommendedMediaResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("media_type") val mediaType: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    @SerializedName("per_page") val perPage: Int = 50,
    val total: Int = 0,
    val q: String? = null,
    val avail: String? = null,
    val title: String? = null,
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
    val categories: List<CategoryDto> = emptyList(),
    val category: String = "all",
    @SerializedName("hide_watched") val hideWatched: Boolean = true,
    @SerializedName("hide_wishlist") val hideWishlist: Boolean = true,
    @SerializedName("on_my_services") val onMyServices: Boolean = false,
    @SerializedName("match_only") val matchOnly: Boolean = false,
    @SerializedName("has_match_prefs") val hasMatchPrefs: Boolean = false,
    @SerializedName("user_service_names") val userServiceNames: List<String> = emptyList(),
    val genres: List<String> = emptyList(),
    val year: String? = null,
    @SerializedName("genre_choices") val genreChoices: List<String> = emptyList(),
    @SerializedName("countries") val countries: List<String> = emptyList(),
    @SerializedName("country_choices") val countryChoices: List<CountryChoiceDto> = emptyList(),
)

data class SearchResponse(
    val success: Boolean,
    val message: String? = null,
    val q: String? = null,
    @SerializedName("search_type") val searchType: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    @SerializedName("per_page") val perPage: Int = 20,
    val total: Int = 0,
    @SerializedName("hide_watched") val hideWatched: Boolean = true,
    @SerializedName("hide_lists") val hideLists: Boolean = true,
    val year: String? = null,
    val genres: List<String> = emptyList(),
    @SerializedName("genre_choices") val genreChoices: List<String> = emptyList(),
    @SerializedName("countries") val countries: List<String> = emptyList(),
    @SerializedName("country_choices") val countryChoices: List<CountryChoiceDto> = emptyList(),
    @SerializedName("fetch_error") val fetchError: String? = null,
    @SerializedName("actor_q") val actorQ: String? = null,
    @SerializedName("actor_id") val actorId: Int? = null,
    @SerializedName("actor_name") val actorName: String? = null,
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
)

data class EpisodeIdsDto(
    val trakt: Int? = null,
    val tvdb: Int? = null,
    val imdb: String? = null,
    val tmdb: Int? = null,
)

data class EpisodeDto(
    val number: Int = 0,
    val title: String? = null,
    val ids: EpisodeIdsDto? = null,
    @SerializedName("trakt_id") val traktId: Int? = null,
    val watched: Boolean = false,
    val aired: Boolean = true,
    @SerializedName("air_label") val airLabel: String? = null,
)

data class SeasonDto(
    val number: Int = 0,
    val label: String? = null,
    @SerializedName("is_specials") val isSpecials: Boolean = false,
    val episodes: List<EpisodeDto> = emptyList(),
    @SerializedName("all_watched") val allWatched: Boolean = false,
    val aired: Int = 0,
    val completed: Int = 0,
    @SerializedName("default_open") val defaultOpen: Boolean = false,
)

data class NextEpisodeDto(
    val season: Int? = null,
    val number: Int? = null,
    val title: String? = null,
    val ids: EpisodeIdsDto? = null,
)

data class ProgressResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("trakt_id") val traktId: Int = 0,
    val title: String? = null,
    @SerializedName("poster_url") val posterUrl: String? = null,
    @SerializedName("progress_aired") val progressAired: Int = 0,
    @SerializedName("progress_completed") val progressCompleted: Int = 0,
    @SerializedName("next_episode") val nextEpisode: NextEpisodeDto? = null,
    val seasons: List<SeasonDto> = emptyList(),
)

data class AlertItemDto(
    val id: Int = 0,
    @SerializedName("alert_type") val alertType: String? = null,
    @SerializedName("type_label") val typeLabel: String? = null,
    val title: String = "",
    val message: String? = null,
    val headline: String? = null,
    val link: String? = null,
    @SerializedName("media_type") val mediaType: String? = null,
    @SerializedName("trakt_id") val traktId: Int? = null,
    @SerializedName("payload_key") val payloadKey: String? = null,
    @SerializedName("is_read") val isRead: Boolean = false,
    @SerializedName("is_new") val isNew: Boolean = false,
    @SerializedName("created_at") val createdAt: String? = null,
    @SerializedName("poster_url") val posterUrl: String? = null,
    @SerializedName("media_title") val mediaTitle: String? = null,
    @SerializedName("my_providers") val myProviders: List<String> = emptyList(),
    @SerializedName("other_providers") val otherProviders: List<String> = emptyList(),
    @SerializedName("found_on") val foundOn: List<String> = emptyList(),
    @SerializedName("found_on_links") val foundOnLinks: List<ServiceLinkDto> = emptyList(),
    @SerializedName("my_provider_links") val myProviderLinks: List<ServiceLinkDto> = emptyList(),
    @SerializedName("other_provider_links") val otherProviderLinks: List<ServiceLinkDto> = emptyList(),
    val year: Int? = null,
    @SerializedName("last_episode_aired_at") val lastEpisodeAiredAt: String? = null,
    @SerializedName("last_episode_label") val lastEpisodeLabel: String? = null,
    @SerializedName("kind_label") val kindLabel: String? = null,
    @SerializedName("episode_code") val episodeCode: String? = null,
    @SerializedName("episode_name") val episodeName: String? = null,
    val hint: String? = null,
    @SerializedName("display_title") val displayTitle: String? = null,
    @SerializedName("alerts_pinned") val alertsPinned: Boolean = false,
    @SerializedName("title_watched") val titleWatched: Boolean = false,
    val match: MatchDto? = null,
    @SerializedName("favorite_actors") val favoriteActors: List<String> = emptyList(),
)

data class AlertEntryDto(
    val kind: String = "single",
    @SerializedName("media_type") val mediaType: String? = null,
    @SerializedName("trakt_id") val traktId: Int? = null,
    val title: String? = null,
    @SerializedName("poster_url") val posterUrl: String? = null,
    @SerializedName("kind_label") val kindLabel: String? = null,
    @SerializedName("alerts_pinned") val alertsPinned: Boolean = false,
    @SerializedName("episode_codes") val episodeCodes: List<String> = emptyList(),
    @SerializedName("unread_count") val unreadCount: Int = 0,
    @SerializedName("new_count") val newCount: Int = 0,
    val items: List<AlertItemDto> = emptyList(),
    val item: AlertItemDto? = null,
)

data class AlertsResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("unread_count") val unreadCount: Int = 0,
    @SerializedName("new_count") val newCount: Int = 0,
    @SerializedName("hide_read") val hideRead: Boolean = true,
    val sort: String = "desc",
    @SerializedName("group_shows") val groupShows: Boolean = true,
    val inbox: Boolean = false,
    @SerializedName("no_found_on") val noFoundOn: Boolean = false,
    val items: List<AlertItemDto> = emptyList(),
    val entries: List<AlertEntryDto> = emptyList(),
)

data class ActionRequest(
    val action: String? = null,
    val rating: Int? = null,
    val selected: List<String>? = null,
    val ids: Map<String, Any>? = null,
    @SerializedName("show_trakt_id") val showTraktId: Int? = null,
    val season: Int? = null,
    val episode: Int? = null,
    @SerializedName("service_labels") val serviceLabels: List<String>? = null,
    val comment: String? = null,
    val spoiler: Boolean? = null,
    @SerializedName("comment_id") val commentId: Int? = null,
)

data class PinResponse(
    val success: Boolean,
    val message: String? = null,
    val pinned: Boolean = false,
)

data class WatchedResponse(
    val success: Boolean,
    val message: String? = null,
    val watched: Boolean = false,
    val added: Int? = null,
    val deleted: Int? = null,
    val season: Int? = null,
)

data class RatingResponse(
    val success: Boolean,
    val message: String? = null,
    val rating: Int? = null,
)

data class FavoriteResponse(
    val success: Boolean,
    val message: String? = null,
    val favorited: Boolean = false,
)

data class ListMembershipDto(
    val id: String,
    val name: String,
    val kind: String? = null,
    val selected: Boolean = false,
    @SerializedName("on_list") val onList: Boolean = false,
)

data class ListsResponse(
    val success: Boolean,
    val message: String? = null,
    val title: String? = null,
    val lists: List<ListMembershipDto> = emptyList(),
    val defaults: List<String> = emptyList(),
    @SerializedName("on_watchlist") val onWatchlist: Boolean? = null,
    val selected: List<String>? = null,
)

data class MatchDto(
    val matched: Boolean = false,
    val genres: List<String> = emptyList(),
    val keywords: List<String> = emptyList(),
)

data class CastMemberDto(
    @SerializedName("trakt_id") val traktId: Int = 0,
    val name: String = "",
    val characters: List<String> = emptyList(),
    @SerializedName("episode_count") val episodeCount: Int? = null,
    val favorited: Boolean = false,
    @SerializedName("headshot_url") val headshotUrl: String? = null,
)

data class MediaDetailResponse(
    val success: Boolean,
    val message: String? = null,
    val item: MediaItemDto? = null,
    val homepage: String? = null,
    @SerializedName("trakt_listed_at") val traktListedAt: String? = null,
    @SerializedName("released_at") val releasedAt: String? = null,
    val match: MatchDto? = null,
    val providers: List<String> = emptyList(),
    @SerializedName("found_on_choices") val foundOnChoices: List<String> = emptyList(),
    val cast: List<CastMemberDto> = emptyList(),
    @SerializedName("main_cast_limit") val mainCastLimit: Int = 8,
    @SerializedName("trakt_url") val traktUrl: String? = null,
    @SerializedName("imdb_url") val imdbUrl: String? = null,
)

data class FoundOnResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("found_on") val foundOn: List<String> = emptyList(),
)

data class FoundOnChoicesResponse(
    val success: Boolean,
    val message: String? = null,
    val choices: List<String> = emptyList(),
    @SerializedName("choice_links") val choiceLinks: List<ServiceLinkDto> = emptyList(),
)

data class FeedbackResponse(
    val success: Boolean,
    val message: String? = null,
    val rating: Int? = null,
    val comment: String? = null,
    val spoiler: Boolean = false,
    @SerializedName("comment_id") val commentId: Int? = null,
    val review: Boolean = false,
)

data class CommentResponse(
    val success: Boolean,
    val message: String? = null,
    @SerializedName("comment_id") val commentId: Int? = null,
    val review: Boolean = false,
)

data class WidgetEpisodeIdsDto(
    val trakt: Int? = null,
    val tvdb: Int? = null,
    val tmdb: Int? = null,
    val imdb: String? = null,
)

data class WidgetItemDto(
    val id: String = "",
    val kind: String = "",
    @SerializedName("media_type") val mediaType: String? = null,
    @SerializedName("trakt_id") val traktId: Int? = null,
    val title: String = "",
    @SerializedName("poster_url") val posterUrl: String? = null,
    val subtitle: String? = null,
    @SerializedName("remaining_label") val remainingLabel: String? = null,
    @SerializedName("can_watch") val canWatch: Boolean = false,
    val season: Int? = null,
    val episode: Int? = null,
    @SerializedName("episode_ids") val episodeIds: WidgetEpisodeIdsDto? = null,
    @SerializedName("alert_id") val alertId: Int? = null,
    @SerializedName("group_key") val groupKey: String? = null,
    val expandable: Boolean = false,
    @SerializedName("child_count") val childCount: Int = 0,
    @SerializedName("unread_count") val unreadCount: Int = 0,
    @SerializedName("is_new") val isNew: Boolean = false,
    val items: List<WidgetItemDto> = emptyList(),
)

data class WidgetResponse(
    val success: Boolean,
    val message: String? = null,
    val mode: String = "shows",
    val items: List<WidgetItemDto> = emptyList(),
)

data class FavoriteActorResponse(
    val success: Boolean,
    val message: String? = null,
    val favorited: Boolean = false,
    @SerializedName("trakt_id") val traktId: Int? = null,
    val name: String? = null,
)

data class CalendarEventDto(
    @SerializedName("trakt_id") val traktId: Int = 0,
    @SerializedName("media_type") val mediaType: String? = null,
    val title: String = "",
    @SerializedName("poster_url") val posterUrl: String? = null,
    val label: String? = null,
)

data class CalendarDayDto(
    val date: String? = null,
    @SerializedName("in_month") val inMonth: Boolean = true,
    @SerializedName("is_today") val isToday: Boolean = false,
    val events: List<CalendarEventDto> = emptyList(),
)

data class CalendarDto(
    val period: String = "",
    val label: String = "",
    val anchor: String? = null,
    @SerializedName("prev_anchor") val prevAnchor: String? = null,
    @SerializedName("next_anchor") val nextAnchor: String? = null,
    val today: String? = null,
    val weekdays: List<String> = emptyList(),
    @SerializedName("extra_months") val extraMonths: List<String> = emptyList(),
    val days: List<CalendarDayDto> = emptyList(),
)

data class CreateListRequest(
    val name: String,
)

data class PrefsReminderRequest(
    val action: String,
)

data class AdminStatsDto(
    val users: Int = 0,
    @SerializedName("active_users") val activeUsers: Int = 0,
    @SerializedName("pending_suggestions") val pendingSuggestions: Int = 0,
    val services: Int = 0,
    @SerializedName("alert_events") val alertEvents: Int = 0,
    @SerializedName("tmdb_configured") val tmdbConfigured: Boolean = false,
)

data class AdminDashboardResponse(
    val success: Boolean,
    val message: String? = null,
    val stats: AdminStatsDto = AdminStatsDto(),
)

data class AdminUserDto(
    val id: Int,
    val username: String,
    @SerializedName("is_admin") val isAdmin: Boolean = false,
    @SerializedName("is_active_account") val isActiveAccount: Boolean = true,
    @SerializedName("theaters_enabled") val theatersEnabled: Boolean = false,
    @SerializedName("created_at") val createdAt: String? = null,
    @SerializedName("last_login_at") val lastLoginAt: String? = null,
)

data class AdminUsersResponse(
    val success: Boolean,
    val message: String? = null,
    val users: List<AdminUserDto> = emptyList(),
)

data class AdminActionResponse(
    val success: Boolean,
    val message: String? = null,
    val status: Map<String, Any>? = null,
    @SerializedName("is_active_account") val isActiveAccount: Boolean? = null,
    @SerializedName("is_admin") val isAdmin: Boolean? = null,
    @SerializedName("theaters_enabled") val theatersEnabled: Boolean? = null,
    val username: String? = null,
    val notified: Int? = null,
)

data class AdminStreamingServiceDto(
    val id: Int,
    val name: String,
    val url: String? = null,
    val note: String? = null,
    @SerializedName("is_default") val isDefault: Boolean = true,
)

data class AdminServiceSuggestionDto(
    val id: Int,
    val name: String,
    val url: String? = null,
    val note: String? = null,
    @SerializedName("user_id") val userId: Int? = null,
    @SerializedName("created_at") val createdAt: String? = null,
)

data class AdminStreamingServicesResponse(
    val success: Boolean,
    val message: String? = null,
    val services: List<AdminStreamingServiceDto> = emptyList(),
    val pending: List<AdminServiceSuggestionDto> = emptyList(),
)

data class AdminSchedulerResponse(
    val success: Boolean,
    val message: String? = null,
    val status: Map<String, Any>? = null,
)

data class AdminSchedulerSaveRequest(
    val action: String? = null,
    @SerializedName("catalog_sync_enabled") val catalogSyncEnabled: Boolean = false,
    @SerializedName("catalog_sync_mode") val catalogSyncMode: String = "interval",
    @SerializedName("catalog_sync_interval_minutes") val catalogSyncIntervalMinutes: Int = 60,
    @SerializedName("catalog_sync_cron_time") val catalogSyncCronTime: String = "08:00",
    @SerializedName("media_alerts_enabled") val mediaAlertsEnabled: Boolean = false,
    @SerializedName("media_alerts_mode") val mediaAlertsMode: String = "interval",
    @SerializedName("media_alerts_interval_hours") val mediaAlertsIntervalHours: Double = 4.0,
    @SerializedName("media_alerts_cron_time") val mediaAlertsCronTime: String = "08:00",
    @SerializedName("media_alerts_timezone") val mediaAlertsTimezone: String = "America/New_York",
    @SerializedName("trakt_read_cache_hours") val traktReadCacheHours: Double = 2.0,
)

data class AdminStreamingServiceActionRequest(
    val action: String,
    val name: String? = null,
    val url: String? = null,
    val note: String? = null,
    @SerializedName("suggestion_id") val suggestionId: Int? = null,
)
