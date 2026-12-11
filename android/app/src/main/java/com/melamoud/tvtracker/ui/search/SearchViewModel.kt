package com.melamoud.tvtracker.ui.search

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.melamoud.tvtracker.data.api.dto.AlertCounts
import com.melamoud.tvtracker.data.api.dto.CountryChoiceDto
import com.melamoud.tvtracker.data.api.dto.MediaItemDto
import com.melamoud.tvtracker.data.api.dto.PersonDto
import com.melamoud.tvtracker.data.repo.CatalogRepository
import com.melamoud.tvtracker.ui.components.FeedbackDraft
import com.melamoud.tvtracker.ui.media.FoundOnDialogState
import com.melamoud.tvtracker.ui.media.ListsDialogState
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class SearchUiState(
    val query: String = "",
    val type: String = "both",
    val hideWatched: Boolean = true,
    val hideLists: Boolean = true,
    val year: String = "",
    val genres: Set<String> = emptySet(),
    val genreChoices: List<String> = listOf(
        "action", "adventure", "animation", "anime", "comedy", "crime", "documentary",
        "drama", "family", "fantasy", "history", "horror", "music", "mystery",
        "romance", "science fiction", "thriller", "war", "western", "reality",
    ),
    val countries: Set<String> = emptySet(),
    val countryChoices: List<CountryChoiceDto> = emptyList(),
    val loading: Boolean = false,
    val error: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val page: Int = 1,
    val pages: Int = 1,
    val total: Int = 0,
    val listsDialog: ListsDialogState? = null,
    val foundOnDialog: FoundOnDialogState? = null,
    val foundOnChoices: List<String> = emptyList(),
    val rateTarget: MediaItemDto? = null,
    val feedbackTarget: MediaItemDto? = null,
    val watchConfirm: MediaItemDto? = null,
    val actorId: Int? = null,
    val actorName: String = "",
    val actorSearchQuery: String = "",
    val actorSearchResults: List<PersonDto> = emptyList(),
    val actorSearchLoading: Boolean = false,
    val assignListingId: String = "",
    val assigned: Boolean = false,
)

class SearchViewModel(
    private val repo: CatalogRepository,
    private val onUnread: (AlertCounts) -> Unit,
) : ViewModel() {
    private val _state = MutableStateFlow(SearchUiState())
    val state: StateFlow<SearchUiState> = _state.asStateFlow()
    private var persistHideWatched = false
    private var persistHideLists = false
    private var persistYear = false
    private var persistGenres = false
    private var persistCountries = false
    private var searchGeneration = 0

    init {
        loadPrefs()
    }

    private fun loadPrefs() {
        viewModelScope.launch {
            repo.search(query = "", type = _state.value.type, page = 1).onSuccess {
                val cur = _state.value
                _state.value = cur.copy(
                    hideWatched = if (persistHideWatched) cur.hideWatched else it.hideWatched,
                    hideLists = if (persistHideLists) cur.hideLists else it.hideLists,
                    year = if (persistYear) cur.year else (it.year ?: cur.year),
                    genres = if (persistGenres) cur.genres else it.genres.toSet(),
                    genreChoices = it.genreChoices.ifEmpty { cur.genreChoices },
                    countries = if (persistCountries) cur.countries else it.countries.toSet(),
                    countryChoices = it.countryChoices.ifEmpty { cur.countryChoices },
                    foundOnChoices = it.foundOnChoices.ifEmpty { cur.foundOnChoices },
                )
            }
        }
    }

    fun onQuery(value: String) { _state.value = _state.value.copy(query = value) }

    fun searchActor(traktId: Int, name: String) {
        _state.value = _state.value.copy(actorId = traktId, actorName = name, query = "")
        search()
    }

    fun beginTitleSearch(title: String, listingId: String = "") {
        val trimmed = title.trim()
        if (trimmed.length < 2) return
        _state.value = _state.value.copy(
            query = trimmed,
            type = "movie",
            actorId = null,
            actorName = "",
            actorSearchQuery = "",
            actorSearchResults = emptyList(),
            assignListingId = listingId.trim(),
            assigned = false,
        )
        search()
    }

    fun consumeAssigned() {
        _state.value = _state.value.copy(assigned = false, assignListingId = "")
    }

    fun assignListing(item: MediaItemDto) {
        val listingId = _state.value.assignListingId
        if (listingId.isBlank() || item.traktId <= 0) return
        viewModelScope.launch {
            _state.value = _state.value.copy(loading = true, error = null)
            repo.assignTheaterListing(listingId, item.traktId).onSuccess {
                _state.value = _state.value.copy(loading = false, assigned = true)
            }.onFailure {
                _state.value = _state.value.copy(loading = false, error = it.message)
            }
        }
    }

    fun beginActorNameSearch(name: String) {
        val trimmed = name.trim()
        if (trimmed.length < 2) return
        _state.value = _state.value.copy(
            actorId = null,
            actorName = "",
            actorSearchQuery = trimmed,
            query = "",
        )
        searchActors()
    }

    fun clearActor() {
        _state.value = _state.value.copy(actorId = null, actorName = "", items = emptyList(), total = 0)
    }

    fun onActorQueryChange(value: String) {
        _state.value = _state.value.copy(actorSearchQuery = value)
    }

    fun searchActors() {
        val q = _state.value.actorSearchQuery.trim()
        if (q.length < 2) {
            _state.value = _state.value.copy(actorSearchResults = emptyList())
            return
        }
        viewModelScope.launch {
            _state.value = _state.value.copy(actorSearchLoading = true)
            repo.peopleSearch(q).onSuccess {
                _state.value = _state.value.copy(actorSearchResults = it.people, actorSearchLoading = false)
            }.onFailure {
                _state.value = _state.value.copy(actorSearchLoading = false, error = it.message)
            }
        }
    }

    fun selectActor(person: PersonDto) {
        _state.value = _state.value.copy(
            actorSearchResults = emptyList(),
            actorSearchQuery = "",
        )
        searchActor(person.traktId, person.name)
    }

    fun reloadFromServer() {
        val s = _state.value
        if (s.query.trim().length >= 2 || s.actorId != null) search()
    }

    fun search() {
        val s0 = _state.value
        val q = s0.query.trim()
        if (q.length < 2 && s0.actorId == null) {
            _state.value = s0.copy(items = emptyList(), error = null, total = 0)
            return
        }
        val generation = ++searchGeneration
        viewModelScope.launch {
            val s = _state.value
            _state.value = s.copy(loading = true, error = null, page = 1)
            load(s.copy(page = 1), generation = generation)
        }
    }

    fun setType(type: String) { _state.value = _state.value.copy(type = type); if (canSearch()) search() }
    fun setHideWatched(value: Boolean) {
        persistHideWatched = true
        _state.value = _state.value.copy(hideWatched = value)
        if (canSearch()) search()
    }
    fun setHideLists(value: Boolean) {
        persistHideLists = true
        _state.value = _state.value.copy(hideLists = value)
        if (canSearch()) search()
    }
    fun setYear(value: String) {
        persistYear = true
        _state.value = _state.value.copy(year = value)
    }
    fun applyYear() { if (canSearch()) search() }
    fun toggleGenre(label: String) {
        persistGenres = true
        val cur = _state.value.genres.toMutableSet()
        if (!cur.add(label)) cur.remove(label)
        _state.value = _state.value.copy(genres = cur)
        if (canSearch()) search()
    }
    fun toggleCountry(code: String) {
        persistCountries = true
        val cur = _state.value.countries.toMutableSet()
        if (!cur.add(code)) cur.remove(code)
        _state.value = _state.value.copy(countries = cur)
        if (canSearch()) search()
    }

    private fun canSearch(): Boolean {
        val s = _state.value
        return s.query.trim().length >= 2 || s.actorId != null
    }

    fun setPage(page: Int) {
        if (!canSearch()) return
        val generation = ++searchGeneration
        viewModelScope.launch {
            val s = _state.value.copy(page = page)
            _state.value = s.copy(loading = true, error = null)
            load(s, generation = generation)
        }
    }

    fun refreshFromTrakt() {
        val generation = ++searchGeneration
        viewModelScope.launch {
            val s = _state.value
            _state.value = s.copy(loading = true, error = null)
            load(s.copy(page = 1), refresh = true, generation = generation)
        }
    }

    private suspend fun load(s: SearchUiState, generation: Int, refresh: Boolean = false) {
        val result = repo.search(
            query = s.query.trim(),
            type = s.type,
            page = s.page,
            hideWatched = s.hideWatched.takeIf { persistHideWatched },
            hideLists = s.hideLists.takeIf { persistHideLists },
            year = s.year.trim().takeIf { persistYear },
            genres = s.genres.toList().takeIf { persistGenres },
            persistGenres = persistGenres,
            countries = s.countries.toList().takeIf { persistCountries },
            persistCountries = persistCountries,
            actor = s.actorId,
            actorQ = s.actorName.takeIf { it.isNotBlank() },
            refresh = refresh,
        )
        if (generation != searchGeneration) return
        _state.value = result.fold(
            onSuccess = {
                s.copy(
                    loading = false,
                    items = it.items,
                    page = it.page,
                    pages = it.pages,
                    total = it.total,
                    hideWatched = it.hideWatched,
                    hideLists = it.hideLists,
                    year = it.year ?: s.year,
                    genres = if (it.genres.isNotEmpty() || s.genres.isEmpty()) it.genres.toSet() else s.genres,
                    genreChoices = it.genreChoices.ifEmpty { s.genreChoices },
                    countries = if (persistCountries) s.countries else it.countries.toSet(),
                    countryChoices = it.countryChoices.ifEmpty { s.countryChoices },
                    foundOnChoices = it.foundOnChoices.ifEmpty { s.foundOnChoices },
                    error = it.fetchError,
                    actorId = it.actorId ?: s.actorId,
                    actorName = it.actorName?.takeIf { name -> name.isNotBlank() } ?: s.actorName,
                )
            },
            onFailure = { s.copy(loading = false, error = it.message) },
        )
    }

    fun openLists(item: MediaItemDto) {
        viewModelScope.launch {
            repo.listsGet(item.mediaType ?: "movie", item.traktId).onSuccess {
                _state.value = _state.value.copy(listsDialog = ListsDialogState(item, it.lists, it.defaults))
            }
        }
    }
    fun dismissLists() { _state.value = _state.value.copy(listsDialog = null) }
    fun applyLists(selected: List<String>) {
        val dialog = _state.value.listsDialog ?: return
        _state.value = _state.value.copy(listsDialog = null)
        viewModelScope.launch {
            repo.listsSet(dialog.item.mediaType ?: "movie", dialog.item.traktId, selected)
            onUnread(repo.alertCounts())
            search()
        }
    }

    fun openFoundOn(item: MediaItemDto) {
        val cached = _state.value.foundOnChoices
        val links = item.foundOnChoiceLinks
        if (cached.isNotEmpty() && links.isNotEmpty()) {
            _state.value = _state.value.copy(foundOnDialog = FoundOnDialogState(item, cached, links))
            return
        }
        viewModelScope.launch {
            repo.foundOnChoices(item.title, item.year).onSuccess {
                _state.value = _state.value.copy(
                    foundOnChoices = it.choices.ifEmpty { cached },
                    foundOnDialog = FoundOnDialogState(
                        item,
                        it.choices.ifEmpty { cached },
                        it.choiceLinks.ifEmpty { links },
                    ),
                )
            }
        }
    }
    fun dismissFoundOn() { _state.value = _state.value.copy(foundOnDialog = null) }
    fun applyFoundOn(labels: List<String>) {
        val dialog = _state.value.foundOnDialog ?: return
        _state.value = _state.value.copy(foundOnDialog = null)
        viewModelScope.launch {
            repo.foundOn(dialog.item.mediaType ?: "movie", dialog.item.traktId, labels)
            search()
        }
    }

    fun confirmWatch(item: MediaItemDto) { _state.value = _state.value.copy(watchConfirm = item) }
    fun dismissWatch() { _state.value = _state.value.copy(watchConfirm = null) }
    fun applyWatch() {
        val item = _state.value.watchConfirm ?: return
        _state.value = _state.value.copy(watchConfirm = null)
        viewModelScope.launch {
            repo.watched(item.mediaType ?: "movie", item.traktId, !item.watched)
            onUnread(repo.alertCounts())
            search()
        }
    }

    fun openRate(item: MediaItemDto) { _state.value = _state.value.copy(rateTarget = item) }
    fun dismissRate() { _state.value = _state.value.copy(rateTarget = null) }
    fun applyRate(score: Int?) {
        val item = _state.value.rateTarget ?: return
        _state.value = _state.value.copy(rateTarget = null)
        viewModelScope.launch {
            repo.rating(item.mediaType ?: "movie", item.traktId, score)
            search()
        }
    }

    fun openFeedback(item: MediaItemDto) { _state.value = _state.value.copy(feedbackTarget = item) }
    fun dismissFeedback() { _state.value = _state.value.copy(feedbackTarget = null) }
    fun feedbackSaved() {
        _state.value = _state.value.copy(feedbackTarget = null)
        search()
    }
    suspend fun loadFeedback(item: MediaItemDto) =
        repo.feedback(item.mediaType ?: "movie", item.traktId).getOrThrow()
    suspend fun saveFeedback(item: MediaItemDto, draft: FeedbackDraft) {
        val mt = item.mediaType ?: "movie"
        if (draft.ratingChanged) repo.rating(mt, item.traktId, draft.rating).getOrThrow()
        val text = draft.comment?.trim().orEmpty()
        if (text.isNotEmpty()) repo.comment(mt, item.traktId, text, draft.spoiler, draft.commentId).getOrThrow()
    }

    fun favorite(item: MediaItemDto) {
        viewModelScope.launch {
            repo.favorite(item.mediaType ?: "movie", item.traktId, !item.favorited)
            search()
        }
    }

    fun pin(item: MediaItemDto) {
        viewModelScope.launch {
            repo.pin(item.mediaType ?: "movie", item.traktId, !item.pinned)
            search()
        }
    }

    companion object {
        fun factory(repo: CatalogRepository, onUnread: (AlertCounts) -> Unit) = object : ViewModelProvider.Factory {
            @Suppress("UNCHECKED_CAST")
            override fun <T : ViewModel> create(modelClass: Class<T>): T = SearchViewModel(repo, onUnread) as T
        }
    }
}
