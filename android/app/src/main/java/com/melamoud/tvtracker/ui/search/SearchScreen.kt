package com.melamoud.tvtracker.ui.search

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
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
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import android.graphics.RenderEffect
import android.os.Build
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asComposeRenderEffect
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.melamoud.tvtracker.R
import com.melamoud.tvtracker.di.ActorSearchRequest
import com.melamoud.tvtracker.ui.components.CheckMenuItem
import com.melamoud.tvtracker.ui.components.ConfirmDialog
import com.melamoud.tvtracker.ui.components.FeedbackDialog
import com.melamoud.tvtracker.ui.components.FilterMenuButton
import com.melamoud.tvtracker.ui.components.FoundOnDialog
import com.melamoud.tvtracker.ui.components.ListsDialog
import com.melamoud.tvtracker.ui.components.MediaCard
import com.melamoud.tvtracker.ui.components.MoreFiltersButton
import com.melamoud.tvtracker.ui.components.PageJumpDialog
import com.melamoud.tvtracker.ui.components.RateDialog
import com.melamoud.tvtracker.ui.components.ReloadOnResume
import com.melamoud.tvtracker.di.TitleSearchRequest
import com.melamoud.tvtracker.ui.components.ServerRefreshBox
import com.melamoud.tvtracker.ui.theme.Danger
import com.melamoud.tvtracker.ui.theme.TextMuted

@Composable
fun SearchScreen(
    viewModel: SearchViewModel,
    baseUrl: String,
    pendingActor: ActorSearchRequest?,
    onConsumeActor: () -> Unit,
    pendingTitle: TitleSearchRequest? = null,
    onConsumeTitle: () -> Unit = {},
    onAssigned: () -> Unit = {},
    onProgress: (Int) -> Unit,
    onOpenDetail: (String, Int) -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    var showPageJump by remember { mutableStateOf(false) }
    LaunchedEffect(pendingActor) {
        if (pendingActor != null) {
            val id = pendingActor.traktId
            if (id != null && id > 0) viewModel.searchActor(id, pendingActor.name)
            else viewModel.beginActorNameSearch(pendingActor.name)
            onConsumeActor()
        }
    }
    LaunchedEffect(pendingTitle) {
        val request = pendingTitle
        val title = request?.title?.trim().orEmpty()
        if (title.length >= 2) {
            viewModel.beginTitleSearch(title, request?.listingId.orEmpty())
            onConsumeTitle()
        }
    }
    LaunchedEffect(state.assigned) {
        if (state.assigned) {
            viewModel.consumeAssigned()
            onAssigned()
        }
    }
    val typeLabel = when (state.type) {
        "movie" -> "Movies"
        "show" -> "Shows"
        else -> "Type"
    }
    val advancedCount = (if (state.year.isNotBlank()) 1 else 0) +
        state.genres.size + state.countries.size
    ReloadOnResume(viewModel::reloadFromServer)

    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = state.query,
            onValueChange = viewModel::onQuery,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
            placeholder = { Text(stringResource(R.string.search_hint)) },
            leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
            trailingIcon = {
                Row {
                    IconButton(onClick = viewModel::search) {
                        Icon(Icons.Default.Search, contentDescription = stringResource(R.string.search_hint))
                    }
                    IconButton(onClick = viewModel::reloadFromServer) {
                        Icon(Icons.Default.Refresh, contentDescription = stringResource(R.string.refresh))
                    }
                }
            },
            singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { viewModel.search() }),
        )
        if (state.actorName.isBlank()) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                OutlinedTextField(
                    value = state.actorSearchQuery,
                    onValueChange = viewModel::onActorQueryChange,
                    modifier = Modifier.weight(1f),
                    placeholder = { Text("Search actor…") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    keyboardActions = KeyboardActions(onSearch = { viewModel.searchActors() }),
                )
                IconButton(onClick = viewModel::searchActors) {
                    Icon(Icons.Default.Search, contentDescription = "Search actors")
                }
            }
            if (state.actorSearchResults.isNotEmpty()) {
                Row(
                    Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    state.actorSearchResults.forEach { person ->
                        FilterChip(
                            selected = false,
                            onClick = { viewModel.selectActor(person) },
                            label = { Text(person.name) },
                        )
                    }
                }
            }
            if (state.actorSearchLoading) {
                CircularProgressIndicator(modifier = Modifier.padding(horizontal = 16.dp))
            }
        }
        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (state.actorName.isNotBlank()) {
                FilterChip(
                    selected = true,
                    onClick = viewModel::clearActor,
                    label = { Text("Actor: ${state.actorName}") },
                )
            }
            FilterMenuButton(typeLabel) { _ ->
                CheckMenuItem("Movies", state.type == "both" || state.type == "movie") {
                    viewModel.setType(
                        when (state.type) {
                            "both" -> "show"
                            "show" -> "both"
                            else -> "both"
                        }
                    )
                }
                CheckMenuItem("Shows", state.type == "both" || state.type == "show") {
                    viewModel.setType(
                        when (state.type) {
                            "both" -> "movie"
                            "movie" -> "both"
                            else -> "both"
                        }
                    )
                }
            }
            FilterChip(
                selected = state.hideWatched,
                onClick = { viewModel.setHideWatched(!state.hideWatched) },
                label = { Text("Not watched") },
            )
            FilterChip(
                selected = state.hideLists,
                onClick = { viewModel.setHideLists(!state.hideLists) },
                label = { Text("Not in lists") },
            )
            MoreFiltersButton(advancedCount) {
                YearSection(state.year) { viewModel.setYear(it) }
                GenreSection(state.genres, state.genreChoices) { viewModel.toggleGenre(it) }
            }
        }
        Text(
            "${state.total} results · page ${state.page}/${state.pages}",
            color = TextMuted,
            modifier = Modifier.padding(horizontal = 16.dp, vertical = 4.dp),
        )
        ServerRefreshBox(
            isRefreshing = state.loading && state.items.isNotEmpty(),
            onRefresh = viewModel::reloadFromServer,
            modifier = Modifier.weight(1f),
        ) {
            when {
                state.loading && state.items.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                state.error != null && state.items.isEmpty() -> Text(state.error ?: "", color = Danger, modifier = Modifier.padding(16.dp))
                state.items.isEmpty() -> Text(
                    when {
                        state.actorId != null -> "No titles found for this actor."
                        state.query.trim().length >= 2 -> stringResource(R.string.empty_search_no_results)
                        else -> stringResource(R.string.empty_search)
                    },
                    color = TextMuted,
                    modifier = Modifier.padding(24.dp),
                )
                else -> LazyColumn(contentPadding = PaddingValues(12.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(state.items, key = { "${it.mediaType}-${it.traktId}" }) { item ->
                        val uriHandler = LocalUriHandler.current
                        val mt = item.mediaType ?: "movie"
                        val known = item.watched || item.onWatchlist || item.listNames.isNotEmpty()
                        val gray = if (known && Build.VERSION.SDK_INT >= 31) {
                            Modifier.graphicsLayer {
                                alpha = 0.9f
                                renderEffect = RenderEffect.createColorFilterEffect(
                                    android.graphics.ColorMatrixColorFilter(
                                        android.graphics.ColorMatrix().apply { setSaturation(0.45f) },
                                    ),
                                ).asComposeRenderEffect()
                            }
                        } else if (known) {
                            Modifier.graphicsLayer { alpha = 0.55f }
                        } else {
                            Modifier
                        }
                        Box(gray) {
                        MediaCard(
                            item = item,
                            baseUrl = baseUrl,
                            showProgress = item.mediaType == "show",
                            onPin = { viewModel.pin(item) },
                            onLists = { viewModel.openLists(item) },
                            onFoundOn = { viewModel.openFoundOn(item) },
                            onWatched = { viewModel.confirmWatch(item) },
                            onRate = { viewModel.openRate(item) },
                            onFeedback = { viewModel.openFeedback(item) },
                            onFavorite = { viewModel.favorite(item) },
                            onProgress = if (item.mediaType == "show") ({ onProgress(item.traktId) }) else null,
                            onImdb = item.imdbId?.takeIf { it.isNotBlank() }?.let { id ->
                                { try { uriHandler.openUri("https://www.imdb.com/title/$id/") } catch (_: Exception) {} }
                            },
                            onTrailer = item.trailerUrl?.takeIf { it.isNotBlank() }?.let { url ->
                                { try { uriHandler.openUri(url) } catch (_: Exception) {} }
                            },
                            onTrakt = { try { uriHandler.openUri("https://trakt.tv/${mt}s/${item.slug ?: item.traktId}") } catch (_: Exception) {} },
                            onOpen = {
                                item.mediaType?.let { onOpenDetail(it, item.traktId) }
                            },
                            onUseListing = if (
                                state.assignListingId.isNotBlank() && item.mediaType != "show" && item.traktId > 0
                            ) {
                                { viewModel.assignListing(item) }
                            } else {
                                null
                            },
                        )
                        }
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
            message = item.title,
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
private fun YearSection(
    value: String,
    onChange: (String) -> Unit,
) {
    var text by remember(value) { mutableStateOf(value) }
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Year", style = MaterialTheme.typography.labelMedium, color = TextMuted)
        OutlinedTextField(
            value = text,
            onValueChange = { text = it },
            label = { Text("Year or range") },
            placeholder = { Text("2018 or 2015-2020") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Done),
            keyboardActions = KeyboardActions(onDone = { onChange(text) }),
        )
        TextButton(onClick = { onChange(text) }, modifier = Modifier.align(Alignment.End)) { Text("Apply") }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun GenreSection(
    selected: Set<String>,
    choices: List<String>,
    onToggle: (String) -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Text("Genres", style = MaterialTheme.typography.labelMedium, color = TextMuted)
        if (choices.isEmpty()) {
            Text("No genres available", color = TextMuted)
        } else {
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                choices.forEach { genre ->
                    val active = selected.contains(genre)
                    FilterChip(
                        selected = active,
                        onClick = { onToggle(genre) },
                        label = { Text(genre.replaceFirstChar { it.uppercase() }) },
                    )
                }
            }
        }
    }
}
