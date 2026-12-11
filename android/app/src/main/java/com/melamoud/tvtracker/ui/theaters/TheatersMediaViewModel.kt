package com.melamoud.tvtracker.ui.theaters

import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.lifecycle.viewModelScope
import com.melamoud.tvtracker.data.api.dto.AlertCounts
import com.melamoud.tvtracker.data.api.dto.MediaItemDto
import com.melamoud.tvtracker.data.repo.CatalogRepository
import com.melamoud.tvtracker.ui.components.DebouncedTitleQuery
import com.melamoud.tvtracker.ui.components.FeedbackDraft
import com.melamoud.tvtracker.ui.media.FoundOnDialogState
import com.melamoud.tvtracker.ui.media.ListsDialogState
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch

data class TheatersMediaUiState(
    val loading: Boolean = false,
    val error: String? = null,
    val notice: String = "",
    val zipCode: String = "",
    val radius: Int = 6,
    val items: List<MediaItemDto> = emptyList(),
    val query: String = "",
    val hideWatched: Boolean = true,
    val hideLists: Boolean = true,
    val matchOnly: Boolean = false,
    val page: Int = 1,
    val pages: Int = 1,
    val total: Int = 0,
    val refresh: Boolean = false,
    val foundOnChoices: List<String> = emptyList(),
    val listsDialog: ListsDialogState? = null,
    val logDialog: ListsDialogState? = null,
    val foundOnDialog: FoundOnDialogState? = null,
    val rateTarget: MediaItemDto? = null,
    val feedbackTarget: MediaItemDto? = null,
    val watchConfirm: MediaItemDto? = null,
)

class TheatersMediaViewModel(
    private val repo: CatalogRepository,
    private val onUnread: (AlertCounts) -> Unit,
) : ViewModel() {
    private val mediaType = "movie"
    private val _state = MutableStateFlow(TheatersMediaUiState())
    val state: StateFlow<TheatersMediaUiState> = _state.asStateFlow()
    private var loadSeq = 0
    private val titleQuery = DebouncedTitleQuery(viewModelScope) {
        _state.value = _state.value.copy(page = 1)
        reload()
    }

    init { reload() }

    fun reload() {
        val seq = ++loadSeq
        viewModelScope.launch {
            val s = _state.value
            _state.value = s.copy(loading = true, error = null)
            val result = repo.theaters(
                query = s.query,
                page = s.page,
                hideWatched = s.hideWatched,
                hideLists = s.hideLists,
                matchOnly = s.matchOnly,
                refresh = s.refresh,
            )
            if (seq != loadSeq) return@launch
            _state.value = result.fold(
                onSuccess = {
                    s.copy(
                        loading = false,
                        error = null,
                        refresh = false,
                        notice = it.notice,
                        zipCode = it.zipCode,
                        radius = it.radius,
                        items = it.items,
                        page = it.page,
                        pages = it.pages,
                        total = it.total,
                        hideWatched = it.hideWatched,
                        hideLists = it.hideLists,
                        matchOnly = it.matchOnly,
                        foundOnChoices = it.foundOnChoices.ifEmpty { s.foundOnChoices },
                    )
                },
                onFailure = { s.copy(loading = false, refresh = false, error = it.message) },
            )
        }
    }

    fun refresh() {
        _state.value = _state.value.copy(page = 1, refresh = true)
        reload()
    }

    fun setQuery(value: String) {
        _state.value = _state.value.copy(query = value)
        titleQuery.onChange(value)
    }

    fun applyQuery() { titleQuery.applyNow(_state.value.query) }

    fun setPage(page: Int) {
        _state.value = _state.value.copy(page = page)
        reload()
    }

    fun setHideWatched(value: Boolean) {
        _state.value = _state.value.copy(hideWatched = value, page = 1)
        reload()
    }

    fun setHideLists(value: Boolean) {
        _state.value = _state.value.copy(hideLists = value, page = 1)
        reload()
    }

    fun setMatchOnly(value: Boolean) {
        _state.value = _state.value.copy(matchOnly = value, page = 1)
        reload()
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

    fun openLog(item: MediaItemDto) {
        viewModelScope.launch {
            repo.listsGet(mediaType, item.traktId).onSuccess {
                _state.value = _state.value.copy(
                    logDialog = ListsDialogState(item, it.lists, it.defaults),
                )
            }
        }
    }

    fun dismissLog() { _state.value = _state.value.copy(logDialog = null) }

    fun applyLog(selected: List<String>, markWatched: Boolean, rating: Int?) {
        val dialog = _state.value.logDialog ?: return
        _state.value = _state.value.copy(logDialog = null)
        viewModelScope.launch {
            val mt = dialog.item.mediaType ?: mediaType
            repo.listsSet(mt, dialog.item.traktId, selected)
            if (markWatched) repo.watched(mt, dialog.item.traktId, true)
            if (rating != null) repo.rating(mt, dialog.item.traktId, rating)
            onUnread(repo.alertCounts())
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
    fun applyFoundOn(labels: List<String>) {
        val dialog = _state.value.foundOnDialog ?: return
        _state.value = _state.value.copy(foundOnDialog = null)
        viewModelScope.launch {
            repo.foundOn(mediaType, dialog.item.traktId, labels)
            reload()
        }
    }

    fun dismissListing(item: MediaItemDto) {
        val key = item.dismissKey
        if (key.isBlank()) return
        viewModelScope.launch {
            repo.dismissTheaterListing(key).onSuccess { reload() }
        }
    }

    fun skip(item: MediaItemDto) {
        viewModelScope.launch {
            repo.skipTheater(mediaType, item.traktId).onSuccess {
                onUnread(repo.alertCounts())
                reload()
            }
        }
    }

    fun hideRecommendation(item: MediaItemDto) {
        viewModelScope.launch {
            repo.hideRecommendation(mediaType, item.traktId).onSuccess { reload() }
        }
    }

    companion object {
        fun factory(repo: CatalogRepository, onUnread: (AlertCounts) -> Unit) =
            object : ViewModelProvider.Factory {
                @Suppress("UNCHECKED_CAST")
                override fun <T : ViewModel> create(modelClass: Class<T>): T =
                    TheatersMediaViewModel(repo, onUnread) as T
            }
    }
}
