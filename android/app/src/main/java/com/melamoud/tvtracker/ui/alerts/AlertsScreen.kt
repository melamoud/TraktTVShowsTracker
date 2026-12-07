package com.melamoud.tvtracker.ui.alerts

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.PushPin
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.outlined.PushPin
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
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
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import coil.compose.AsyncImage
import com.melamoud.tvtracker.R
import com.melamoud.tvtracker.data.api.absoluteUrl
import com.melamoud.tvtracker.data.api.dto.AlertEntryDto
import com.melamoud.tvtracker.data.api.dto.AlertItemDto
import com.melamoud.tvtracker.ui.components.CheckMenuItem
import com.melamoud.tvtracker.ui.components.ConfirmDialog
import com.melamoud.tvtracker.ui.components.FoundOnDialog
import com.melamoud.tvtracker.ui.components.ListsDialog
import com.melamoud.tvtracker.ui.components.RateDialog
import com.melamoud.tvtracker.ui.components.ReloadOnResume
import com.melamoud.tvtracker.ui.components.ScrollableActionRow
import com.melamoud.tvtracker.ui.components.ServerRefreshBox
import com.melamoud.tvtracker.ui.components.filterAlertsByTitle
import com.melamoud.tvtracker.ui.components.ServiceLinksLine
import com.melamoud.tvtracker.ui.theme.AccentGold
import com.melamoud.tvtracker.ui.theme.MatchPurple
import com.melamoud.tvtracker.ui.theme.SurfaceAlt
import com.melamoud.tvtracker.ui.theme.TextMuted

private val AlertActionHeight = 40.dp

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun AlertsScreen(
    viewModel: AlertsViewModel,
    baseUrl: String,
    isAdmin: Boolean,
    onProgress: (Int) -> Unit,
    onOpenDetail: (String, Int) -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    val visibleEntries = state.entries.filterAlertsByTitle(state.query)
    val uriHandler = LocalUriHandler.current
    ReloadOnResume(viewModel::reload)
    Column(Modifier.fillMaxSize()) {
        OutlinedTextField(
            value = state.query,
            onValueChange = viewModel::setQuery,
            modifier = Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 6.dp),
            placeholder = { Text(stringResource(R.string.list_search_hint)) },
            leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
            singleLine = true,
            keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
            keyboardActions = KeyboardActions(onSearch = { viewModel.applyQuery() }),
        )
        Row(
            Modifier
                .fillMaxWidth()
                .horizontalScroll(rememberScrollState())
                .padding(horizontal = 12.dp, vertical = 8.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            FilterChip(
                selected = state.inbox,
                onClick = { viewModel.setInbox(!state.inbox) },
                label = {
                    Text(
                        if (state.newCount > 0) "Inbox (${state.newCount})" else "Inbox",
                    )
                },
            )
            FilterChip(
                selected = state.noFoundOn,
                onClick = { viewModel.setNoFoundOn(!state.noFoundOn) },
                label = { Text("No Found on") },
            )
            FilterChip(
                selected = state.hideRead,
                onClick = { viewModel.setHideRead(!state.hideRead) },
                label = { Text(if (state.hideRead) "Hide dismissed" else "Show dismissed") },
            )
            FilterChip(
                selected = state.sort == "desc",
                onClick = { viewModel.setSort(if (state.sort == "desc") "asc" else "desc") },
                label = { Text(if (state.sort == "desc") "Newest first" else "Oldest first") },
            )
            if (!state.inbox) {
                FilterChip(
                    selected = state.groupShows,
                    onClick = { viewModel.setGroupShows(!state.groupShows) },
                    label = { Text(if (state.groupShows) "Grouped by show" else "One row each") },
                )
            }
            if (state.newCount > 0) {
                TextButton(onClick = viewModel::ackAll) { Text("Ack all (${state.newCount})") }
            }
            if (state.unreadCount > 0) {
                TextButton(onClick = viewModel::readAll) { Text("Dismiss all (${state.unreadCount})") }
            }
            Text("${state.unreadCount} active", color = TextMuted)
            if (isAdmin) {
                OutlinedButton(onClick = viewModel::runReleaseCheck) { Text("Run alert check") }
            }
            IconButton(onClick = viewModel::reload) {
                Icon(Icons.Default.Refresh, contentDescription = stringResource(R.string.refresh))
            }
        }
        ServerRefreshBox(
            isRefreshing = state.loading && visibleEntries.isNotEmpty(),
            onRefresh = viewModel::reload,
            modifier = Modifier.weight(1f),
        ) {
            when {
                state.loading && state.entries.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                state.error != null && state.entries.isEmpty() -> Text(state.error ?: "", modifier = Modifier.padding(16.dp))
                state.loading && visibleEntries.isEmpty() -> Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
                visibleEntries.isEmpty() && state.query.isNotBlank() -> Text(
                    stringResource(R.string.list_filter_empty),
                    color = TextMuted,
                    modifier = Modifier.padding(24.dp),
                )
                state.entries.isEmpty() -> Text(
                    if (state.inbox) "No new alerts." else stringResource(R.string.empty_alerts),
                    color = TextMuted,
                    modifier = Modifier.padding(24.dp),
                )
                else -> LazyColumn(contentPadding = PaddingValues(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    visibleEntries.forEach { entry ->
                        if (entry.kind == "group") {
                            val key = "show-${entry.traktId}"
                            val expanded = key in state.expandedKeys
                            item(key = key) {
                                AlertGroupCard(
                                    entry = entry,
                                    baseUrl = baseUrl,
                                    expanded = expanded,
                                    onToggle = { viewModel.toggleExpanded(key) },
                                    onPin = {
                                        val id = entry.traktId ?: return@AlertGroupCard
                                        viewModel.pin("show", id, !entry.alertsPinned)
                                    },
                                    onProgress = { entry.traktId?.let(onProgress) },
                                    onOpenDetail = { entry.traktId?.let { onOpenDetail("show", it) } },
                                    onFoundOn = entry.traktId?.let { { viewModel.openFoundOn(entry) } },
                                )
                            }
                            if (expanded) {
                                items(entry.items, key = { "child-${it.id}" }) { item ->
                                AlertItemCard(
                                    item = item,
                                    baseUrl = baseUrl,
                                    nested = true,
                                    onProgress = onProgress,
                                    onOpenDetail = onOpenDetail,
                                    onToggleRead = { viewModel.toggleRead(item) },
                                    onAck = { viewModel.ack(item) },
                                    onUnack = { viewModel.unack(item) },
                                    onPin = {
                                        val mt = item.mediaType
                                        val id = item.traktId
                                        if (mt != null && id != null) {
                                            viewModel.pin(mt, id, !item.alertsPinned)
                                        }
                                    },
                                    onWatch = if (item.offersMarkWatched()) {
                                        { viewModel.confirmWatch(item) }
                                    } else {
                                        null
                                    },
                                    onLists = item.mediaType?.let { mt -> item.traktId?.let { { viewModel.openLists(item) } } },
                                    onFoundOn = item.mediaType?.let { mt -> item.traktId?.let { { viewModel.openFoundOn(item) } } },
                                    onRate = item.mediaType?.let { mt -> item.traktId?.let { { viewModel.openRate(item) } } },
                                )
                                }
                            }
                        } else {
                            val single = entry.item ?: return@forEach
                            item(key = "n-${single.id}") {
                                AlertItemCard(
                                    item = single,
                                    baseUrl = baseUrl,
                                    nested = false,
                                    onProgress = onProgress,
                                    onOpenDetail = onOpenDetail,
                                    onToggleRead = { viewModel.toggleRead(single) },
                                    onAck = { viewModel.ack(single) },
                                    onUnack = { viewModel.unack(single) },
                                    onPin = {
                                        val mt = single.mediaType
                                        val id = single.traktId
                                        if (mt != null && id != null) {
                                            viewModel.pin(mt, id, !single.alertsPinned)
                                        }
                                    },
                                    onWatch = if (single.offersMarkWatched()) {
                                        { viewModel.confirmWatch(single) }
                                    } else {
                                        null
                                    },
                                    onLists = single.mediaType?.let { mt -> single.traktId?.let { { viewModel.openLists(single) } } },
                                    onFoundOn = single.mediaType?.let { mt -> single.traktId?.let { { viewModel.openFoundOn(single) } } },
                                    onRate = single.mediaType?.let { mt -> single.traktId?.let { { viewModel.openRate(single) } } },
                                )
                            }
                        }
                    }
                }
            }
        }
    }
    state.watchConfirm?.let { item ->
        val name = item.mediaTitle ?: item.title
        ConfirmDialog(
            title = "Mark watched?",
            message = if (item.mediaType == "show") {
                "This marks all aired episodes of $name watched on Trakt."
            } else {
                "$name will be marked watched on Trakt."
            },
            confirmLabel = "Mark watched",
            onConfirm = viewModel::applyWatch,
            onDismiss = viewModel::dismissWatch,
        )
    }
    state.rateTarget?.let { item ->
        RateDialog(current = null, onSave = viewModel::applyRate, onDismiss = viewModel::dismissRate)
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
            choiceLinks = dialog.choiceLinks,
            onApply = viewModel::applyFoundOn,
            onDismiss = viewModel::dismissFoundOn,
        )
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AlertGroupCard(
    entry: AlertEntryDto,
    baseUrl: String,
    expanded: Boolean,
    onToggle: () -> Unit,
    onPin: () -> Unit,
    onProgress: () -> Unit,
    onOpenDetail: () -> Unit,
    onFoundOn: (() -> Unit)? = null,
) {
    val dimmed = entry.unreadCount == 0
    val isNew = entry.newCount > 0
    val titleInk = if (isNew) Color(0xFF1A1200) else Color.Unspecified
    Card(
        colors = CardDefaults.cardColors(
            containerColor = if (isNew) AccentGold.copy(alpha = 0.16f) else SurfaceAlt,
        ),
        border = if (isNew) BorderStroke(3.dp, AccentGold) else null,
        elevation = CardDefaults.cardElevation(defaultElevation = if (isNew) 6.dp else 0.dp),
        modifier = Modifier
            .alpha(if (dimmed) 0.55f else 1f)
            .clickable(onClick = onToggle),
    ) {
        Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            AlertPoster(baseUrl, entry.posterUrl, entry.title ?: "", entry.kindLabel ?: "Show")
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                FlowRow(
                    Modifier
                        .fillMaxWidth()
                        .then(
                            if (isNew) {
                                Modifier
                                    .clip(RoundedCornerShape(6.dp))
                                    .background(AccentGold)
                                    .padding(horizontal = 8.dp, vertical = 5.dp)
                            } else Modifier
                        ),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(2.dp),
                ) {
                    Text(
                        entry.title ?: "Show",
                        fontWeight = FontWeight.SemiBold,
                        color = titleInk,
                        maxLines = 1,
                        softWrap = false,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.clickable(onClick = onOpenDetail),
                    )
                    entry.episodeCodes.forEachIndexed { index, code ->
                        Text(
                            text = if (index == 0) code else "· $code",
                            color = if (isNew) titleInk else AccentGold,
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.titleSmall,
                            maxLines = 1,
                            softWrap = false,
                        )
                    }
                }
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    if (entry.newCount > 0) {
                        Text("${entry.newCount} new", color = AccentGold, style = MaterialTheme.typography.labelMedium)
                    }
                    if (entry.unreadCount > 0) {
                        Text("${entry.unreadCount} active", color = AccentGold, style = MaterialTheme.typography.labelMedium)
                    }
                    Text(
                        if (expanded) "Tap to hide ${entry.items.size} alerts" else "Tap to show ${entry.items.size} alerts",
                        color = TextMuted,
                        style = MaterialTheme.typography.labelMedium,
                    )
                }
                ScrollableActionRow {
                    OutlinedButton(
                        onClick = onProgress,
                        contentPadding = PaddingValues(horizontal = 10.dp),
                        modifier = Modifier.height(AlertActionHeight),
                    ) {
                        Text("Progress", maxLines = 1, softWrap = false)
                    }
                    OutlinedButton(
                        onClick = onToggle,
                        contentPadding = PaddingValues(horizontal = 10.dp),
                        modifier = Modifier.height(AlertActionHeight),
                    ) {
                        Icon(
                            if (expanded) Icons.Default.ExpandLess else Icons.Default.ExpandMore,
                            contentDescription = null,
                            modifier = Modifier.size(18.dp),
                        )
                        Text(
                            if (expanded) "Hide alerts" else "Show ${entry.items.size} alerts",
                            maxLines = 1,
                            softWrap = false,
                        )
                    }
                    OutlinedButton(
                        onClick = onOpenDetail,
                        contentPadding = PaddingValues(horizontal = 10.dp),
                        modifier = Modifier.height(AlertActionHeight),
                    ) {
                        Text("Details", maxLines = 1, softWrap = false)
                    }
                    Box {
                        var expandedMenu by remember { mutableStateOf(false) }
                        IconButton(onClick = { expandedMenu = true }) {
                            Icon(Icons.Default.MoreVert, contentDescription = "More")
                        }
                        DropdownMenu(
                            expanded = expandedMenu,
                            onDismissRequest = { expandedMenu = false },
                        ) {
                            onFoundOn?.let { action ->
                                DropdownMenuItem(
                                    text = { Text("Found on") },
                                    onClick = { expandedMenu = false; action() },
                                )
                            }
                            DropdownMenuItem(
                                text = {
                                    Row(verticalAlignment = Alignment.CenterVertically) {
                                        Icon(
                                            if (entry.alertsPinned) Icons.Filled.PushPin else Icons.Outlined.PushPin,
                                            contentDescription = null,
                                            modifier = Modifier.padding(end = 8.dp).size(18.dp),
                                        )
                                        Text(if (entry.alertsPinned) "Unpin" else "Pin")
                                    }
                                },
                                onClick = { expandedMenu = false; onPin() },
                            )
                        }
                    }
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun AlertItemCard(
    item: AlertItemDto,
    baseUrl: String,
    nested: Boolean,
    onProgress: (Int) -> Unit,
    onOpenDetail: (String, Int) -> Unit,
    onToggleRead: () -> Unit,
    onAck: () -> Unit = {},
    onUnack: () -> Unit = {},
    onPin: () -> Unit,
    onWatch: (() -> Unit)? = null,
    onLists: (() -> Unit)? = null,
    onFoundOn: (() -> Unit)? = null,
    onRate: (() -> Unit)? = null,
) {
    val title = item.displayTitle?.takeIf { it.isNotBlank() }
        ?: listOfNotNull(
            item.mediaTitle?.takeIf { it.isNotBlank() } ?: item.title.takeIf { it.isNotBlank() },
            item.episodeCode?.takeIf { it.isNotBlank() },
        ).joinToString(" ").ifBlank { item.title }
    val titleInk = if (item.isNew) Color(0xFF1A1200) else Color.Unspecified
    Card(
        colors = CardDefaults.cardColors(
            containerColor = if (item.isNew) AccentGold.copy(alpha = 0.16f) else SurfaceAlt,
        ),
        border = if (item.isNew) BorderStroke(3.dp, AccentGold) else null,
        elevation = CardDefaults.cardElevation(defaultElevation = if (item.isNew) 6.dp else 0.dp),
        modifier = Modifier
            .padding(start = if (nested) 20.dp else 0.dp)
            .alpha(if (item.isRead) 0.55f else 1f)
            .then(
                if (item.mediaType != null && item.traktId != null) {
                    Modifier.clickable { onOpenDetail(item.mediaType, item.traktId) }
                } else Modifier
            ),
    ) {
        Row(Modifier.padding(12.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            if (!nested) {
                AlertPoster(baseUrl, item.posterUrl, title, item.kindLabel)
            }
            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                FlowRow(
                    Modifier
                        .fillMaxWidth()
                        .then(
                            if (item.isNew) {
                                Modifier
                                    .clip(RoundedCornerShape(6.dp))
                                    .background(AccentGold)
                                    .padding(horizontal = 8.dp, vertical = 5.dp)
                            } else Modifier
                        ),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalArrangement = Arrangement.spacedBy(2.dp),
                ) {
                    Text(
                        item.mediaTitle?.takeIf { it.isNotBlank() } ?: item.title,
                        fontWeight = FontWeight.SemiBold,
                        color = titleInk,
                    )
                    if (!item.episodeCode.isNullOrBlank()) {
                        Text(
                            item.episodeCode,
                            color = if (item.isNew) titleInk else AccentGold,
                            fontWeight = FontWeight.Bold,
                        )
                    }
                    if (!item.episodeName.isNullOrBlank()) {
                        Text(item.episodeName, fontWeight = FontWeight.SemiBold, color = titleInk)
                    }
                    if (!item.typeLabel.isNullOrBlank()) {
                        Text(
                            item.typeLabel,
                            color = if (item.isNew) Color(0xFF4A3A10) else TextMuted,
                            style = MaterialTheme.typography.bodyMedium,
                            fontWeight = FontWeight.Normal,
                        )
                    }
                    if (item.titleWatched) {
                        Text(
                            "Watched",
                            color = if (item.isNew) titleInk else AccentGold,
                            fontWeight = FontWeight.Bold,
                            style = MaterialTheme.typography.labelLarge,
                        )
                    }
                    if (!item.isRead && !item.isNew) {
                        Text(
                            "Active",
                            color = AccentGold,
                            style = MaterialTheme.typography.labelMedium,
                            modifier = Modifier
                                .clip(RoundedCornerShape(4.dp))
                                .background(AccentGold.copy(alpha = 0.14f))
                                .padding(horizontal = 6.dp, vertical = 2.dp),
                        )
                    }
                }
                val match = item.match
                if (match?.matched == true) {
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(4.dp),
                    ) {
                        AlertMatchChip("Preference match")
                        match.genres.forEach { AlertMatchChip(it) }
                        match.keywords.forEach { AlertMatchChip(it) }
                    }
                }
                val favActors = item.favoriteActors.filter { it.isNotBlank() }
                if (favActors.isNotEmpty()) {
                    Text(
                        "Favorite actors: ${favActors.joinToString(", ")}",
                        color = MatchPurple,
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                if (item.foundOn.isNotEmpty() || item.foundOnLinks.isNotEmpty()) {
                    ServiceLinksLine(
                        prefix = "Found on:",
                        links = item.foundOnLinks,
                        fallbackLabels = item.foundOn,
                        emphasized = true,
                    )
                }
                if (item.otherProviders.isNotEmpty() || item.otherProviderLinks.isNotEmpty()) {
                    ServiceLinksLine(
                        prefix = if (item.myProviders.isNotEmpty()) "Also streaming:" else "Streaming:",
                        links = item.otherProviderLinks,
                        fallbackLabels = item.otherProviders,
                        color = TextMuted,
                    )
                }
                if (item.myProviders.isNotEmpty() || item.myProviderLinks.isNotEmpty()) {
                    ServiceLinksLine(
                        prefix = "Plays on your services:",
                        links = item.myProviderLinks,
                        fallbackLabels = item.myProviders,
                    )
                }
                ScrollableActionRow {
                    if (item.mediaType == "show" && item.traktId != null) {
                        OutlinedButton(
                            onClick = { onProgress(item.traktId) },
                            contentPadding = PaddingValues(horizontal = 10.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) {
                            Text("Progress", maxLines = 1, softWrap = false)
                        }
                    }
                    onWatch?.let {
                        OutlinedButton(
                            onClick = it,
                            contentPadding = PaddingValues(horizontal = 10.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) { Text("Mark watched", maxLines = 1, softWrap = false) }
                    }
                    onRate?.let {
                        OutlinedButton(
                            onClick = it,
                            contentPadding = PaddingValues(horizontal = 10.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) { Text("Rate", maxLines = 1, softWrap = false) }
                    }
                    if (item.isNew) {
                        TextButton(
                            onClick = onAck,
                            contentPadding = PaddingValues(horizontal = 8.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) {
                            Text("Ack", maxLines = 1, softWrap = false)
                        }
                    } else if (!item.isRead) {
                        TextButton(
                            onClick = onUnack,
                            contentPadding = PaddingValues(horizontal = 8.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) {
                            Text("Unack", maxLines = 1, softWrap = false)
                        }
                    }
                    TextButton(
                        onClick = onToggleRead,
                        contentPadding = PaddingValues(horizontal = 8.dp),
                        modifier = Modifier.height(AlertActionHeight),
                    ) {
                        Text(if (item.isRead) "Restore" else "Dismiss", maxLines = 1, softWrap = false)
                    }
                    if (!item.link.isNullOrBlank() && (item.mediaType == null || item.traktId == null)) {
                        val handler = LocalUriHandler.current
                        OutlinedButton(
                            onClick = { try { handler.openUri(item.link) } catch (_: Exception) {} },
                            contentPadding = PaddingValues(horizontal = 10.dp),
                            modifier = Modifier.height(AlertActionHeight),
                        ) {
                            Text("View", maxLines = 1, softWrap = false)
                        }
                    }
                    val hasOverflow = onLists != null || onFoundOn != null || (item.mediaType != null && item.traktId != null)
                    if (hasOverflow) {
                        Box {
                            var expandedMenu by remember { mutableStateOf(false) }
                            IconButton(onClick = { expandedMenu = true }) {
                                Icon(Icons.Default.MoreVert, contentDescription = "More")
                            }
                            DropdownMenu(
                                expanded = expandedMenu,
                                onDismissRequest = { expandedMenu = false },
                            ) {
                                onLists?.let { action ->
                                    DropdownMenuItem(
                                        text = { Text("Lists") },
                                        onClick = { expandedMenu = false; action() },
                                    )
                                }
                                onFoundOn?.let { action ->
                                    DropdownMenuItem(
                                        text = { Text("Found on") },
                                        onClick = { expandedMenu = false; action() },
                                    )
                                }
                                if (item.mediaType != null && item.traktId != null) {
                                    DropdownMenuItem(
                                        text = {
                                            Row(verticalAlignment = Alignment.CenterVertically) {
                                                Icon(
                                                    if (item.alertsPinned) Icons.Filled.PushPin else Icons.Outlined.PushPin,
                                                    contentDescription = null,
                                                    modifier = Modifier.padding(end = 8.dp).size(18.dp),
                                                )
                                                Text(if (item.alertsPinned) "Unpin" else "Pin")
                                            }
                                        },
                                        onClick = { expandedMenu = false; onPin() },
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun AlertMatchChip(label: String) {
    Text(
        label,
        color = MatchPurple,
        style = MaterialTheme.typography.labelMedium,
        modifier = Modifier
            .clip(RoundedCornerShape(4.dp))
            .background(MatchPurple.copy(alpha = 0.14f))
            .padding(horizontal = 8.dp, vertical = 3.dp),
    )
}

@Composable
private fun AlertPoster(
    baseUrl: String,
    posterUrl: String?,
    title: String,
    kindLabel: String?,
) {
    Box {
        AsyncImage(
            model = absoluteUrl(baseUrl, posterUrl),
            contentDescription = title,
            contentScale = ContentScale.Crop,
            modifier = Modifier
                .width(64.dp)
                .height(96.dp)
                .clip(RoundedCornerShape(6.dp)),
        )
        if (!kindLabel.isNullOrBlank()) {
            Text(
                kindLabel,
                color = Color.White,
                style = MaterialTheme.typography.labelSmall,
                fontWeight = FontWeight.Bold,
                modifier = Modifier
                    .padding(4.dp)
                    .clip(RoundedCornerShape(4.dp))
                    .background(Color(0xCC0B1220))
                    .padding(horizontal = 5.dp, vertical = 2.dp),
            )
        }
    }
}

private val EpisodeAlertTypes = setOf("episode_aired", "season_aired", "season_streaming")

/** Movie alerts, and show alerts that are about the title rather than one episode or season. */
private fun AlertItemDto.offersMarkWatched(): Boolean {
    if (titleWatched || traktId == null) return false
    return when (mediaType) {
        "movie" -> true
        "show" -> alertType !in EpisodeAlertTypes
        else -> false
    }
}
