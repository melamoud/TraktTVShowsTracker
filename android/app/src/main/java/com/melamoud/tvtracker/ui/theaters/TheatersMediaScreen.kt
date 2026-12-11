package com.melamoud.tvtracker.ui.theaters

import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.melamoud.tvtracker.R
import com.melamoud.tvtracker.ui.components.CheckMenuItem
import com.melamoud.tvtracker.ui.components.ConfirmDialog
import com.melamoud.tvtracker.ui.components.FeedbackDialog
import com.melamoud.tvtracker.ui.components.FilterMenuButton
import com.melamoud.tvtracker.ui.components.filterByTitle
import com.melamoud.tvtracker.ui.components.FoundOnDialog
import com.melamoud.tvtracker.ui.components.ListsDialog
import com.melamoud.tvtracker.ui.components.LogDialog
import com.melamoud.tvtracker.ui.components.MediaCard
import com.melamoud.tvtracker.ui.components.PageJumpDialog
import com.melamoud.tvtracker.ui.components.RateDialog
import com.melamoud.tvtracker.ui.components.ReloadOnResume
import com.melamoud.tvtracker.ui.theme.Danger
import com.melamoud.tvtracker.ui.theme.TextMuted

@Composable
fun TheatersMediaScreen(
    viewModel: TheatersMediaViewModel,
    baseUrl: String,
    onOpenDetail: (String, Int) -> Unit,
    onSearchTitle: (String, String) -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val visibleItems = state.items.filterByTitle(state.query)
    var showPageJump by remember { mutableStateOf(false) }
    ReloadOnResume(viewModel::reload)

    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = state.query,
            onValueChange = viewModel::setQuery,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
            placeholder = { Text(stringResource(R.string.list_search_hint)) },
            leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
            trailingIcon = {
                IconButton(onClick = viewModel::refresh) {
                    Icon(Icons.Default.Refresh, contentDescription = stringResource(R.string.refresh))
                }
            },
            singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { viewModel.applyQuery() }),
        )
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            BooleanFilterButton("Match only", state.matchOnly, viewModel::setMatchOnly)
            BooleanFilterButton("Hide watched", state.hideWatched, viewModel::setHideWatched)
            BooleanFilterButton("Hide lists", state.hideLists, viewModel::setHideLists)
        }
        if (state.zipCode.isNotBlank()) {
            Text(
                "Zip ${state.zipCode} · ${state.radius} mi · ${state.total} titles · page ${state.page}/${state.pages}",
                color = TextMuted,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
            )
        }
        if (state.notice.isNotBlank()) {
            Text(
                state.notice,
                color = TextMuted,
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
            )
        }
        Box(Modifier.weight(1f).fillMaxWidth()) {
            when {
                state.loading && state.items.isEmpty() ->
                    Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                state.error != null && state.items.isEmpty() ->
                    Text(state.error ?: "", color = Danger, modifier = Modifier.padding(16.dp))
                visibleItems.isEmpty() && state.query.isNotBlank() ->
                    Text(stringResource(R.string.list_filter_empty), color = TextMuted, modifier = Modifier.padding(24.dp))
                state.items.isEmpty() ->
                    Text(stringResource(R.string.empty_list), color = TextMuted, modifier = Modifier.padding(24.dp))
                else -> LazyColumn(
                    contentPadding = PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    items(visibleItems, key = { "${it.traktId}-${it.title}" }) { item ->
                        val uriHandler = LocalUriHandler.current
                        val onTrakt = item.traktId > 0
                        MediaCard(
                            item = item,
                            baseUrl = baseUrl,
                            showProgress = false,
                            showPin = false,
                            setListsInline = true,
                            watchInOverflow = true,
                            hideRecommendationInline = true,
                            onPin = {},
                            onLog = if (onTrakt) {{ viewModel.openLog(item) }} else null,
                            onLists = { if (onTrakt) viewModel.openLists(item) },
                            onFoundOn = { if (onTrakt) viewModel.openFoundOn(item) },
                            onWatched = { if (onTrakt) viewModel.confirmWatch(item) },
                            onRate = { if (onTrakt) viewModel.openRate(item) },
                            onFeedback = { if (onTrakt) viewModel.openFeedback(item) },
                            onFavorite = { if (onTrakt) viewModel.favorite(item) },
                            onHideRecommendation = if (onTrakt) {{ viewModel.hideRecommendation(item) }} else null,
                            onSkip = if (onTrakt) {{ viewModel.skip(item) }} else null,
                            onImdb = item.imdbId?.takeIf { onTrakt }?.let { { uriHandler.openUri("https://www.imdb.com/title/$it/") } },
                            onTrailer = item.trailerUrl?.takeIf { onTrakt }?.let { { uriHandler.openUri(it) } },
                            onTrakt = if (onTrakt) {{ uriHandler.openUri("https://trakt.tv/movies/${item.slug ?: item.traktId}") }} else null,
                            onOpen = if (onTrakt) {{ onOpenDetail("movie", item.traktId) }} else null,
                            onSearch = if (onTrakt) null else {{ onSearchTitle(item.title, item.listingId) }},
                            onDismissListing = if (onTrakt || item.dismissKey.isBlank()) null else {{ viewModel.dismissListing(item) }},
                        )
                    }
                    if (state.pages > 1) {
                        item {
                            Row(
                                Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceEvenly,
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                TextButton(
                                    onClick = { viewModel.setPage(state.page - 1) },
                                    enabled = state.page > 1,
                                ) { Text("Previous") }
                                TextButton(onClick = { showPageJump = true }) {
                                    Text("${state.page}/${state.pages}")
                                }
                                TextButton(
                                    onClick = { viewModel.setPage(state.page + 1) },
                                    enabled = state.page < state.pages,
                                ) { Text("Next") }
                            }
                        }
                    }
                }
            }
        }
        if (showPageJump) {
            PageJumpDialog(
                current = state.page,
                pages = state.pages,
                onConfirm = { page ->
                    showPageJump = false
                    viewModel.setPage(page)
                },
                onDismiss = { showPageJump = false },
            )
        }
    }
    state.watchConfirm?.let { item ->
        ConfirmDialog(
            title = if (item.watched) "Unwatch?" else "Mark watched?",
            message = "${item.title} will sync to Trakt.",
            confirmLabel = if (item.watched) "Unwatch" else "Mark watched",
            onConfirm = viewModel::applyWatch,
            onDismiss = viewModel::dismissWatch,
        )
    }
    state.rateTarget?.let { item ->
        RateDialog(current = item.rating, onSave = viewModel::applyRate, onDismiss = viewModel::dismissRate)
    }
    state.feedbackTarget?.let { item ->
        FeedbackDialog(
            title = item.title,
            load = { viewModel.loadFeedback(item) },
            save = { viewModel.saveFeedback(item, it) },
            onSaved = viewModel::feedbackSaved,
            onDismiss = viewModel::dismissFeedback,
        )
    }
    state.logDialog?.let { dialog ->
        LogDialog(
            title = dialog.item.title,
            mediaType = "movie",
            currentRating = dialog.item.rating,
            lists = dialog.lists,
            defaults = dialog.defaults,
            onApply = viewModel::applyLog,
            onDismiss = viewModel::dismissLog,
        )
    }
    state.listsDialog?.let { dialog ->
        ListsDialog(
            title = dialog.item.title,
            lists = dialog.lists,
            defaults = dialog.defaults,
            onApply = viewModel::applyLists,
            onDismiss = viewModel::dismissLists,
        )
    }
    state.foundOnDialog?.let { dialog ->
        FoundOnDialog(
            selected = dialog.item.foundOn,
            choices = dialog.choices,
            choiceLinks = dialog.choiceLinks.ifEmpty { dialog.item.foundOnChoiceLinks },
            onApply = viewModel::applyFoundOn,
            onDismiss = viewModel::dismissFoundOn,
        )
    }
}

@Composable
private fun BooleanFilterButton(
    label: String,
    value: Boolean,
    onChange: (Boolean) -> Unit,
) {
    FilterMenuButton(if (value) "$label ✓" else label) { dismiss ->
        CheckMenuItem("On", value) { onChange(true); dismiss() }
        CheckMenuItem("Off", !value) { onChange(false); dismiss() }
    }
}
