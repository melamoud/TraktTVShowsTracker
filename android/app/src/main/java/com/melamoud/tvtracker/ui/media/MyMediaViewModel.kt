package com.melamoud.tvtracker.ui.media

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.melamoud.tvtracker.data.api.dto.AlertCounts
import com.melamoud.tvtracker.data.api.dto.CalendarDto
import com.melamoud.tvtracker.data.api.dto.FilterListDto
import com.melamoud.tvtracker.data.api.dto.ListMembershipDto
import com.melamoud.tvtracker.data.api.dto.MediaItemDto
import com.melamoud.tvtracker.data.api.dto.ServiceLinkDto
import com.melamoud.tvtracker.data.repo.CatalogRepository
import com.melamoud.tvtracker.ui.components.DebouncedTitleQuery
import com.melamoud.tvtracker.ui.components.FeedbackDraft
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class MyMediaUiState(
    val loading: Boolean = false,
    val error: String? = null,
    val items: List<MediaItemDto> = emptyList(),
    val filter: String = "lists",
    val avail: String = "",
    val noFoundOn: Boolean = false,
    val display: String = "",
    val calDate: String? = null,
    val calendar: CalendarDto? = null,
    val query: String = "",
    val page: Int = 1,
    val pages: Int = 1,
    val perPage: Int = 50,
    val total: Int = 0,
    val filterLists: List<FilterListDto> = emptyList(),
    val year: String = "",
    val genres: List<String> = emptyList(),
    val genreChoices: List<String> = emptyList(),
    val countries: List<String> = emptyList(),
    val countryChoices: List<com.melamoud.tvtracker.data.api.dto.CountryChoiceDto> = emptyList(),
    val listsDialog: ListsDialogState? = null,
    val foundOnDialog: FoundOnDialogState? = null,
    val foundOnChoices: List<String> = emptyList(),
    val rateTarget: MediaItemDto? = null,
    val feedbackTarget: MediaItemDto? = null,
    val watchConfirm: MediaItemDto? = null,
    val listCreateDialog: Boolean = false,
    val listDeleteConfirm: FilterListDto? = null,
    val listActionBusy: Boolean = false,
    val listActionMessage: String? = null,
)

data class ListsDialogState(
    val item: MediaItemDto,
    val lists: List<ListMembershipDto>,
    val defaults: List<String>,
)

data class FoundOnDialogState(
    val item: MediaItemDto,
    val choices: List<String>,
    val choiceLinks: List<ServiceLinkDto> = emptyList(),
)

class MyMediaViewModel(
    private val kind: String,
    private val repo: CatalogRepository,
    private val onUnread: (AlertCounts) -> Unit,
) : ViewModel() {
    private val _state = MutableStateFlow(MyMediaUiState())
    val state: StateFlow<MyMediaUiState> = _state.asStateFlow()
    private val mediaType = if (kind == "shows") "show" else "movie"
    private var loadSeq = 0
    private val titleQuery = DebouncedTitleQuery(viewModelScope) {
        _state.value = _state.value.copy(page = 1)
        reload()
    }
    private var persistFilter = false
    private var persistAvail = false
    private var persistNoFoundOn = false
    private var persistDisplay = false
    private var persistCountries = false

    fun reload(lists: List<String>? = null, refresh: Boolean = false) {
        val seq = ++loadSeq
        viewModelScope.launch {
            val s = _state.value
            _state.value = s.copy(loading = true, error = null)
            val result = repo.myMedia(
                kind = kind,
                filter = s.filter.takeIf { persistFilter },
                avail = s.avail.takeIf { persistAvail },
                noFoundOn = s.noFoundOn.takeIf { persistNoFoundOn },
                query = s.query,
                display = s.display.takeIf { persistDisplay && it.isNotBlank() },
                calDate = s.calDate,
                perPage = s.perPage,
                page = s.page,
                refresh = refresh,
                lists = lists,
                year = s.year,
                genres = s.genres,
                countries = s.countries.takeIf { persistCountries },
            )
            if (seq != loadSeq) return@launch
            _state.value = result.fold(
                onSuccess = {
                    _state.value.copy(
                        loading = false,
                        error = null,
                        items = it.items,
                        filter = it.filter ?: _state.value.filter,
                        avail = it.avail.orEmpty(),
                        noFoundOn = it.noFoundOn,
                        display = it.display ?: _state.value.display,
                        calendar = it.calendar,
                        page = it.page,
                        pages = it.pages,
                        perPage = it.perPage,
                        total = it.total,
                        filterLists = it.filterLists,
                        year = it.year ?: s.year,
                        genres = it.genres.ifEmpty { s.genres },
                        genreChoices = it.genreChoices.ifEmpty { s.genreChoices },
                        countries = it.countries,
                        countryChoices = it.countryChoices.ifEmpty { s.countryChoices },
                        foundOnChoices = it.foundOnChoices.ifEmpty { _state.value.foundOnChoices },
                    )
                },
                onFailure = { _state.value.copy(loading = false, error = it.message) },
            )
        }
    }

    fun setFilter(value: String) {
        persistFilter = true
        _state.value = _state.value.copy(filter = value, page = 1)
        reload()
    }
    fun setAvail(value: String) {
        persistAvail = true
        _state.value = _state.value.copy(avail = value, page = 1)
        reload()
    }
    fun setNoFoundOn(value: Boolean) {
        persistNoFoundOn = true
        _state.value = _state.value.copy(noFoundOn = value, page = 1)
        reload()
    }
    fun setDisplay(value: String) {
        persistDisplay = true
        _state.value = _state.value.copy(display = value, page = 1, calDate = null)
        reload()
    }
    fun setCalDate(value: String?) {
        _state.value = _state.value.copy(calDate = value, page = 1)
        reload()
    }
    fun setQuery(value: String) {
        _state.value = _state.value.copy(query = value)
        titleQuery.onChange(value)
    }
    fun applyQuery() { titleQuery.applyNow(_state.value.query) }
    fun setPage(page: Int) { _state.value = _state.value.copy(page = page); reload() }
    fun setPerPage(value: Int) { _state.value = _state.value.copy(perPage = value, page = 1); reload() }
    fun setYear(value: String) {
        _state.value = _state.value.copy(year = value.trim(), page = 1)
        reload()
    }

    fun toggleGenre(genre: String) {
        val g = genre.trim()
        val current = _state.value.genres.toSet()
        _state.value = _state.value.copy(
            genres = if (g in current) _state.value.genres.filter { it != g } else _state.value.genres + g,
            page = 1,
        )
        reload()
    }

    fun toggleCountry(code: String) {
        persistCountries = true
        val c = code.trim()
        val current = _state.value.countries.toSet()
        _state.value = _state.value.copy(
            countries = if (c in current) {
                _state.value.countries.filter { it != c }
            } else {
                _state.value.countries + c
            },
            page = 1,
        )
        reload()
    }

    fun refreshFromTrakt() {
        reload(refresh = true)
    }

    fun toggleList(id: String) {
        val selected = _state.value.filterLists.filter { it.selected }.map { it.id }.toMutableSet()
        if (id in selected) selected.remove(id) else selected.add(id)
        _state.value = _state.value.copy(page = 1)
        reload(lists = selected.toList())
    }

    fun pin(item: MediaItemDto) {
        viewModelScope.launch {
            repo.pin(mediaType, item.traktId, !item.pinned)
            reload()
        }
    }

    fun confirmWatch(item: MediaItemDto) { _state.value = _state.value.copy(watchConfirm = item) }
    fun dismissWatch() { _state.value = _state.value.copy(watchConfirm = null) }
    fun applyWatch() {
        val item = _state.value.watchConfirm ?: return
        _state.value = _state.value.copy(watchConfirm = null)
        viewModelScope.launch {
            repo.watched(mediaType, item.traktId, !item.watched)
            onUnread(repo.alertCounts())
            reload()
        }
    }

    fun openRate(item: MediaItemDto) { _state.value = _state.value.copy(rateTarget = item) }
    fun dismissRate() { _state.value = _state.value.copy(rateTarget = null) }
    fun applyRate(score: Int?) {
        val item = _state.value.rateTarget ?: return
        _state.value = _state.value.copy(rateTarget = null)
        viewModelScope.launch {
            repo.rating(mediaType, item.traktId, score)
            reload()
        }
    }

    fun openFeedback(item: MediaItemDto) { _state.value = _state.value.copy(feedbackTarget = item) }
    fun dismissFeedback() { _state.value = _state.value.copy(feedbackTarget = null) }
    fun feedbackSaved() {
        _state.value = _state.value.copy(feedbackTarget = null)
        reload()
    }
    suspend fun loadFeedback(item: MediaItemDto) =
        repo.feedback(item.mediaType ?: mediaType, item.traktId).getOrThrow()
    suspend fun saveFeedback(item: MediaItemDto, draft: FeedbackDraft) {
        val mt = item.mediaType ?: mediaType
        if (draft.ratingChanged) repo.rating(mt, item.traktId, draft.rating).getOrThrow()
        val text = draft.comment?.trim().orEmpty()
        if (text.isNotEmpty()) repo.comment(mt, item.traktId, text, draft.spoiler, draft.commentId).getOrThrow()
    }

    fun favorite(item: MediaItemDto) {
        viewModelScope.launch {
            repo.favorite(mediaType, item.traktId, !item.favorited)
            reload()
        }
    }

    fun openLists(item: MediaItemDto) {
        viewModelScope.launch {
            repo.listsGet(mediaType, item.traktId).onSuccess {
                _state.value = _state.value.copy(
                    listsDialog = ListsDialogState(item, it.lists, it.defaults),
                )
            }
        }
    }

    fun dismissLists() { _state.value = _state.value.copy(listsDialog = null) }
    fun applyLists(selected: List<String>) {
        val dialog = _state.value.listsDialog ?: return
        _state.value = _state.value.copy(listsDialog = null)
        viewModelScope.launch {
            repo.listsSet(mediaType, dialog.item.traktId, selected)
            onUnread(repo.alertCounts())
            reload()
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

    fun showCreateList() { _state.value = _state.value.copy(listCreateDialog = true) }
    fun dismissCreateList() { _state.value = _state.value.copy(listCreateDialog = false) }
    fun createList(name: String) {
        val trimmed = name.trim()
        if (trimmed.isEmpty()) return
        viewModelScope.launch {
            _state.value = _state.value.copy(listActionBusy = true, listActionMessage = null)
            repo.createList(trimmed).onSuccess {
                _state.value = _state.value.copy(
                    listCreateDialog = false,
                    listActionBusy = false,
                    listActionMessage = null,
                )
                reload()
            }.onFailure {
                _state.value = _state.value.copy(
                    listActionBusy = false,
                    listActionMessage = it.message,
                )
            }
        }
    }

    fun confirmDeleteList(list: FilterListDto) { _state.value = _state.value.copy(listDeleteConfirm = list) }
    fun dismissDeleteList() { _state.value = _state.value.copy(listDeleteConfirm = null) }
    fun deleteList() {
        val list = _state.value.listDeleteConfirm ?: return
        _state.value = _state.value.copy(listDeleteConfirm = null)
        viewModelScope.launch {
            _state.value = _state.value.copy(listActionBusy = true, listActionMessage = null)
            repo.deleteList(list.id).onSuccess {
                _state.value = _state.value.copy(listActionBusy = false, listActionMessage = null)
                reload()
            }.onFailure {
                _state.value = _state.value.copy(listActionBusy = false, listActionMessage = it.message)
            }
        }
    }

    fun applyFoundOn(labels: List<String>) {
        val dialog = _state.value.foundOnDialog ?: return
        _state.value = _state.value.copy(foundOnDialog = null)
        viewModelScope.launch {
            repo.foundOn(mediaType, dialog.item.traktId, labels)
            reload()
        }
    }

    companion object {
        fun factory(kind: String, repo: CatalogRepository, onUnread: (AlertCounts) -> Unit) =
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T =
                    MyMediaViewModel(kind, repo, onUnread) as T
            }
    }
}
