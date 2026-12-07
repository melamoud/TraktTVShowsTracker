package com.melamoud.tvtracker.ui.preferences

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.melamoud.tvtracker.data.api.dto.AlertPrefsDto
import com.melamoud.tvtracker.data.api.dto.CountryChoiceDto
import com.melamoud.tvtracker.data.api.dto.CustomServiceDto
import com.melamoud.tvtracker.data.api.dto.FavoriteActorDto
import com.melamoud.tvtracker.data.api.dto.GoogleCalendarStatusDto
import com.melamoud.tvtracker.data.api.dto.ListPreferenceDto
import com.melamoud.tvtracker.data.api.dto.ListPrefsSaveRequest
import com.melamoud.tvtracker.data.api.dto.MarkerActionDto
import com.melamoud.tvtracker.data.api.dto.MarkersDto
import com.melamoud.tvtracker.data.api.dto.PreferencesSaveRequest
import com.melamoud.tvtracker.data.api.dto.StreamingServiceDto
import com.melamoud.tvtracker.data.repo.CatalogRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class PreferencesUiState(
    val loading: Boolean = false,
    val saving: Boolean = false,
    val error: String? = null,
    val saveError: String? = null,
    val saved: Boolean = false,
    val isAdmin: Boolean = false,
    val defaults: List<StreamingServiceDto> = emptyList(),
    val customs: List<CustomServiceDto> = emptyList(),
    val commonGenres: List<String> = emptyList(),
    val genres: List<String> = emptyList(),
    val keywords: List<String> = emptyList(),
    val excludedGenres: List<String> = emptyList(),
    val excludedCountries: List<String> = emptyList(),
    val countryChoices: List<CountryChoiceDto> = emptyList(),
    val lists: List<ListPreferenceDto> = emptyList(),
    val listsError: String? = null,
    val alerts: AlertPrefsDto = AlertPrefsDto(),
    val favoriteActors: List<FavoriteActorDto> = emptyList(),
    val prefsReminderDisabled: Boolean = false,
    val prefsReminderSnoozeUntil: String? = null,
    val markers: MarkersDto = MarkersDto(),
    val actorBusy: Boolean = false,
    val listBusy: Boolean = false,
    val googleCalendar: GoogleCalendarStatusDto? = null,
    val googleCalendarBusy: Boolean = false,
    val theatersEnabled: Boolean = false,
    val showtimesZip: String = "",
    val showtimesRadius: String = "6",
)

class PreferencesViewModel(
    private val repo: CatalogRepository,
) : ViewModel() {
    private val _state = MutableStateFlow(PreferencesUiState())
    val state: StateFlow<PreferencesUiState> = _state.asStateFlow()

    init { load() }

    fun load() {
        viewModelScope.launch {
            _state.value = _state.value.copy(loading = true, error = null, saved = false)
            repo.preferences().fold(
                onSuccess = {
                    _state.value = _state.value.copy(
                        loading = false,
                        error = null,
                        isAdmin = it.isAdmin,
                        defaults = it.defaults,
                        customs = it.customs,
                        commonGenres = it.commonGenres,
                        genres = it.genres,
                        keywords = it.keywords,
                        excludedGenres = it.excludedGenres,
                        excludedCountries = it.excludedCountries,
                        countryChoices = it.countryChoices,
                        lists = it.lists,
                        listsError = it.listsError,
                        alerts = it.alerts ?: AlertPrefsDto(),
                        favoriteActors = it.favoriteActors,
                        prefsReminderDisabled = it.prefsReminderDisabled,
                        prefsReminderSnoozeUntil = it.prefsReminderSnoozeUntil,
                        markers = it.markers,
                        theatersEnabled = it.theatersEnabled,
                        showtimesZip = it.showtimesZip,
                        showtimesRadius = it.showtimesRadius.toString(),
                    )
                },
                onFailure = { _state.value = _state.value.copy(loading = false, error = it.message) },
            )
            loadGoogleCalendar()
        }
    }

    fun loadGoogleCalendar() {
        viewModelScope.launch {
            repo.googleCalendar().fold(
                onSuccess = {
                    _state.value = _state.value.copy(googleCalendar = it, googleCalendarBusy = false)
                },
                onFailure = {
                    _state.value = _state.value.copy(
                        googleCalendarBusy = false,
                        googleCalendar = GoogleCalendarStatusDto(
                            success = false,
                            error = it.message ?: "Could not load Google Calendar",
                        ),
                    )
                },
            )
        }
    }

    fun connectGoogle(onUrl: (String) -> Unit) {
        viewModelScope.launch {
            _state.value = _state.value.copy(googleCalendarBusy = true, saveError = null)
            repo.googleCalendarConnect().fold(
                onSuccess = { resp ->
                    val url = resp.authorizeUrl
                    if (resp.success && !url.isNullOrBlank()) {
                        _state.value = _state.value.copy(googleCalendarBusy = false)
                        onUrl(url)
                    } else {
                        _state.value = _state.value.copy(
                            googleCalendarBusy = false,
                            saveError = resp.message ?: "Could not start Google sign-in",
                        )
                    }
                },
                onFailure = {
                    _state.value = _state.value.copy(googleCalendarBusy = false, saveError = it.message)
                },
            )
        }
    }

    fun selectGoogleCalendar(calendarId: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(googleCalendarBusy = true, saveError = null)
            repo.googleCalendarSelect(calendarId).fold(
                onSuccess = { resp ->
                    if (!resp.success) {
                        _state.value = _state.value.copy(
                            googleCalendarBusy = false,
                            saveError = resp.message ?: "Could not save the calendar",
                        )
                    } else {
                        loadGoogleCalendar()
                    }
                },
                onFailure = {
                    _state.value = _state.value.copy(googleCalendarBusy = false, saveError = it.message)
                },
            )
        }
    }

    fun saveGoogleReminder(method: String, amount: String, unit: String) {
        val count = amount.trim().toIntOrNull()
        if (count == null || count < 0) {
            _state.value = _state.value.copy(saveError = "Enter a whole number for how long before.")
            return
        }
        viewModelScope.launch {
            _state.value = _state.value.copy(googleCalendarBusy = true, saveError = null)
            repo.googleCalendarReminder(method, count, unit).fold(
                onSuccess = { resp ->
                    if (!resp.success) {
                        _state.value = _state.value.copy(
                            googleCalendarBusy = false,
                            saveError = resp.message ?: "Could not save the reminder",
                        )
                    } else {
                        loadGoogleCalendar()
                    }
                },
                onFailure = {
                    _state.value = _state.value.copy(googleCalendarBusy = false, saveError = it.message)
                },
            )
        }
    }

    fun disconnectGoogle() {
        viewModelScope.launch {
            _state.value = _state.value.copy(googleCalendarBusy = true, saveError = null)
            repo.googleCalendarDisconnect().fold(
                onSuccess = { loadGoogleCalendar() },
                onFailure = {
                    _state.value = _state.value.copy(googleCalendarBusy = false, saveError = it.message)
                },
            )
        }
    }

    fun toggleService(id: Int) {
        val current = _state.value.defaults.find { it.id == id }?.selected ?: false
        _state.value = _state.value.copy(
            defaults = _state.value.defaults.map {
                if (it.id == id) it.copy(selected = !current) else it
            },
            saved = false,
        )
    }

    fun addCustom(name: String, url: String, searchTemplate: String, note: String, suggestDefault: Boolean) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return
        _state.value = _state.value.copy(
            customs = _state.value.customs + CustomServiceDto(
                name = trimmed,
                url = url.trim().ifEmpty { null },
                searchTemplate = searchTemplate.trim().ifEmpty { null },
                note = note.trim().ifEmpty { null },
                suggestDefault = suggestDefault,
            ),
            saved = false,
        )
    }

    fun updateCustom(id: Int, searchTemplate: String, note: String, suggestDefault: Boolean) {
        _state.value = _state.value.copy(
            customs = _state.value.customs.map {
                if (it.id == id) it.copy(
                    searchTemplate = searchTemplate.trim().ifEmpty { null },
                    note = note.trim().ifEmpty { null },
                    suggestDefault = suggestDefault,
                ) else it
            },
            saved = false,
        )
    }

    fun removeCustom(id: Int) {
        _state.value = _state.value.copy(
            customs = _state.value.customs.filter { it.id != id },
            saved = false,
        )
    }

    fun toggleGenre(genre: String) {
        val g = genre.trim().lowercase()
        val current = _state.value.genres.map { it.lowercase() }.toSet()
        _state.value = _state.value.copy(
            genres = if (g in current) _state.value.genres.filter { it.lowercase() != g } else _state.value.genres + genre.trim(),
            saved = false,
        )
    }

    fun addGenre(genre: String) {
        val g = genre.trim()
        if (g.isEmpty()) return
        val current = _state.value.genres.map { it.lowercase() }.toSet()
        if (g.lowercase() !in current) {
            _state.value = _state.value.copy(
                genres = _state.value.genres + g,
                saved = false,
            )
        }
    }

    fun removeGenre(genre: String) {
        _state.value = _state.value.copy(
            genres = _state.value.genres.filter { it.lowercase() != genre.lowercase() },
            saved = false,
        )
    }

    fun setKeywords(text: String) {
        _state.value = _state.value.copy(
            keywords = text.split(',').map { it.trim() }.filter { it.isNotEmpty() },
            saved = false,
        )
    }

    fun removeKeyword(keyword: String) {
        _state.value = _state.value.copy(
            keywords = _state.value.keywords.filter { it.lowercase() != keyword.lowercase() },
            saved = false,
        )
    }

    fun toggleExcludedCountry(code: String) {
        val c = code.trim().lowercase()
        val current = _state.value.excludedCountries.toSet()
        _state.value = _state.value.copy(
            excludedCountries = if (c in current) {
                _state.value.excludedCountries.filter { it != c }
            } else {
                _state.value.excludedCountries + c
            },
            saved = false,
        )
    }

    fun toggleExcludedGenre(genre: String) {
        val g = genre.trim().lowercase()
        val current = _state.value.excludedGenres.map { it.lowercase() }.toSet()
        _state.value = _state.value.copy(
            excludedGenres = if (g in current) {
                _state.value.excludedGenres.filter { it.lowercase() != g }
            } else {
                _state.value.excludedGenres + genre.trim()
            },
            saved = false,
        )
    }

    fun addExcludedGenre(genre: String) {
        val g = genre.trim()
        if (g.isEmpty()) return
        val current = _state.value.excludedGenres.map { it.lowercase() }.toSet()
        if (g.lowercase() !in current) {
            _state.value = _state.value.copy(
                excludedGenres = _state.value.excludedGenres + g,
                saved = false,
            )
        }
    }

    fun removeExcludedGenre(genre: String) {
        _state.value = _state.value.copy(
            excludedGenres = _state.value.excludedGenres.filter { it.lowercase() != genre.lowercase() },
            saved = false,
        )
    }

    fun setAlert(key: String, value: Boolean) {
        val current = _state.value.alerts
        val updated = when (key) {
            "release_day" -> current.copy(releaseDay = value)
            "new_streaming" -> current.copy(newStreaming = value)
            "episode_aired" -> current.copy(episodeAired = value)
            "list_add" -> current.copy(listAdd = value)
            "season_streaming" -> current.copy(seasonStreaming = value)
            "favorite_actor" -> current.copy(favoriteActor = value)
            "favorite_actor_match_only" -> current.copy(favoriteActorMatchOnly = value)
            "new_user_login" -> current.copy(newUserLogin = value)
            else -> current
        }
        _state.value = _state.value.copy(alerts = updated, saved = false)
    }

    fun setPrefsReminderDisabled(value: Boolean) {
        _state.value = _state.value.copy(prefsReminderDisabled = value, saved = false)
    }

    fun snoozeReminder() {
        viewModelScope.launch {
            repo.prefsReminder("snooze").onSuccess { load() }
        }
    }

    fun enableReminder() {
        viewModelScope.launch {
            repo.prefsReminder("enable").onSuccess { load() }
        }
    }

    fun toggleListHidden(id: String) {
        _state.value = _state.value.copy(
            lists = _state.value.lists.map {
                if (it.id == id) it.copy(hidden = !it.hidden) else it
            },
            saved = false,
        )
    }

    fun toggleListDefault(id: String) {
        _state.value = _state.value.copy(
            lists = _state.value.lists.map {
                if (it.id == id) it.copy(defaultSelected = !it.defaultSelected) else it
            },
            saved = false,
        )
    }

    fun toggleListAlert(id: String) {
        _state.value = _state.value.copy(
            lists = _state.value.lists.map {
                if (it.id == id) it.copy(alertEnabled = !it.alertEnabled) else it
            },
            saved = false,
        )
    }

    fun markerClear(mediaType: String) {
        viewModelScope.launch {
            repo.reviewMarkerClear(mediaType)
            _state.value = _state.value.copy(
                markers = when (mediaType) {
                    "movie" -> _state.value.markers.copy(movie = null)
                    "show" -> _state.value.markers.copy(show = null)
                    else -> _state.value.markers
                },
            )
        }
    }

    fun markerCaughtUp(mediaType: String) {
        viewModelScope.launch {
            repo.reviewMarkerCaughtUp(mediaType)
            load()
        }
    }

    fun createList(name: String) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return
        viewModelScope.launch {
            _state.value = _state.value.copy(listBusy = true, saveError = null)
            repo.createList(trimmed).onSuccess {
                _state.value = _state.value.copy(listBusy = false)
                load()
            }.onFailure {
                _state.value = _state.value.copy(listBusy = false, saveError = it.message)
            }
        }
    }

    fun deleteList(id: String) {
        viewModelScope.launch {
            _state.value = _state.value.copy(listBusy = true, saveError = null)
            repo.deleteList(id).onSuccess {
                _state.value = _state.value.copy(listBusy = false)
                load()
            }.onFailure {
                _state.value = _state.value.copy(listBusy = false, saveError = it.message)
            }
        }
    }

    fun removeFavoriteActor(traktId: Int) {
        viewModelScope.launch {
            _state.value = _state.value.copy(actorBusy = true)
            repo.favoriteActor(traktId, false).onSuccess {
                _state.value = _state.value.copy(
                    favoriteActors = _state.value.favoriteActors.filter { it.traktId != traktId },
                    actorBusy = false,
                    saved = false,
                )
            }.onFailure {
                _state.value = _state.value.copy(actorBusy = false, saveError = it.message)
            }
        }
    }

    fun setShowtimesZip(value: String) {
        _state.value = _state.value.copy(
            showtimesZip = value.filter { it.isDigit() }.take(5),
            saved = false,
        )
    }

    fun setShowtimesRadius(value: String) {
        _state.value = _state.value.copy(
            showtimesRadius = value.filter { it.isDigit() }.take(2),
            saved = false,
        )
    }

    fun save() {
        viewModelScope.launch {
            val s = _state.value
            _state.value = s.copy(saving = true, saveError = null, saved = false)
            val shownIds = s.lists.filter { !it.hidden }.map { it.id }
            val defaultIds = s.lists.filter { it.defaultSelected }.map { it.id }
            val alertIds = s.lists.filter { it.alertEnabled }.map { it.id }
            val body = PreferencesSaveRequest(
                serviceIds = s.defaults.filter { it.selected }.map { it.id },
                removeCustomIds = emptyList(),
                customServices = s.customs,
                genres = s.genres,
                keywords = s.keywords,
                excludedGenres = s.excludedGenres,
                excludedCountries = s.excludedCountries,
                lists = s.lists,
                listsPrefs = ListPrefsSaveRequest(
                    shownIds = shownIds,
                    defaultIds = defaultIds,
                    alertIds = alertIds,
                ),
                alerts = s.alerts,
                removeFavoriteActorIds = emptyList(),
                prefsReminderDisabled = s.prefsReminderDisabled,
                showtimesZip = if (s.theatersEnabled) s.showtimesZip else null,
                showtimesRadius = if (s.theatersEnabled) s.showtimesRadius.toIntOrNull() else null,
            )
            repo.savePreferences(body).fold(
                onSuccess = { _state.value = _state.value.copy(saving = false, saveError = null, saved = true) },
                onFailure = { _state.value = _state.value.copy(saving = false, saveError = it.message, saved = false) },
            )
        }
    }

    companion object {
        fun factory(repo: CatalogRepository) = object : ViewModelProvider.Factory {
            @Suppress("UNCHECKED_CAST")
            override fun <T : ViewModel> create(modelClass: Class<T>): T =
                PreferencesViewModel(repo) as T
        }
    }
}
