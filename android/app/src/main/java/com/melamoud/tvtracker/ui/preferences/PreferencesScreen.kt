package com.melamoud.tvtracker.ui.preferences

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.FilterChip
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.Alignment
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import coil.compose.AsyncImage
import com.melamoud.tvtracker.R
import com.melamoud.tvtracker.data.api.absoluteUrl
import com.melamoud.tvtracker.data.api.dto.CustomServiceDto
import com.melamoud.tvtracker.ui.components.ConfirmDialog
import com.melamoud.tvtracker.ui.components.ReloadOnResume
import com.melamoud.tvtracker.ui.theme.Danger
import com.melamoud.tvtracker.ui.theme.Ok
import com.melamoud.tvtracker.ui.theme.SurfaceAlt
import com.melamoud.tvtracker.ui.theme.TextMuted

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun PreferencesScreen(
    viewModel: PreferencesViewModel,
    baseUrl: String,
    onHelp: () -> Unit,
    onOpenUrl: (String) -> Unit,
    onActorTitles: (Int, String) -> Unit,
) {
    val state by viewModel.state.collectAsStateWithLifecycle()

    if (state.loading && state.defaults.isEmpty()) {
        Column(
            Modifier.fillMaxSize(),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) { CircularProgressIndicator() }
        return
    }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        ReloadOnResume(viewModel::load)
        var confirmDisconnect by remember { mutableStateOf(false) }
        var newListName by remember { mutableStateOf("") }
        var listToDelete by remember { mutableStateOf<Pair<String, String>?>(null) }
        if (confirmDisconnect) {
            ConfirmDialog(
                title = "Disconnect Google Calendar?",
                message = "Upcoming meetings this app created are removed. Past meetings stay on the calendar.",
                confirmLabel = "Disconnect",
                destructive = true,
                onConfirm = {
                    confirmDisconnect = false
                    viewModel.disconnectGoogle()
                },
                onDismiss = { confirmDisconnect = false },
            )
        }
        listToDelete?.let { (id, name) ->
            ConfirmDialog(
                title = "Delete list?",
                message = "Delete \"$name\" from Trakt? Watch history is kept. This cannot be undone.",
                confirmLabel = "Delete",
                destructive = true,
                onConfirm = {
                    listToDelete = null
                    viewModel.deleteList(id)
                },
                onDismiss = { listToDelete = null },
            )
        }
        val gcal = state.googleCalendar
        ExpandableSection("Google Calendar") {
            Text(
                "Meetings are added for movies (in theaters or on your streaming services) and for episodes of shows on your services. Only Wishlist and Auto-select lists. The meeting includes cast and the other details TV Tracker knows. Create a calendar in Google that is only for TV Tracker, and pick that one, so these meetings stay off your personal calendar.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            if (gcal != null) {
                MeetingReminderEditor(
                    method = gcal.reminderMethod,
                    amount = gcal.reminderAmount,
                    unit = gcal.reminderUnit,
                    busy = state.googleCalendarBusy,
                    onSave = viewModel::saveGoogleReminder,
                )
            }
            when {
                gcal == null -> CircularProgressIndicator()
                !gcal.configured -> Text(
                    "Google Calendar is not set up on this server yet.",
                    color = TextMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
                !gcal.connected -> {
                    Button(
                        onClick = { viewModel.connectGoogle(onOpenUrl) },
                        enabled = !state.googleCalendarBusy,
                    ) { Text("Connect Google account") }
                    Text(
                        "Google asks which account to use. Then pick a calendar here.",
                        color = TextMuted,
                        style = MaterialTheme.typography.bodySmall,
                    )
                    gcal.error?.let { Text(it, color = Danger) }
                }
                else -> {
                    Text("Connected as ${gcal.email.orEmpty()}")
                    if (!gcal.calendarName.isNullOrBlank()) {
                        Text("Writing to ${gcal.calendarName}", color = TextMuted, style = MaterialTheme.typography.bodySmall)
                    }
                    OutlinedButton(
                        onClick = { confirmDisconnect = true },
                        enabled = !state.googleCalendarBusy,
                    ) { Text("Disconnect Google account") }
                    gcal.error?.let { Text(it, color = Danger) }
                    gcal.calendars.forEach { cal ->
                        Row(
                            Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            RadioButton(
                                selected = cal.id == gcal.calendarId,
                                onClick = { viewModel.selectGoogleCalendar(cal.id) },
                                enabled = !state.googleCalendarBusy,
                            )
                            Text(if (cal.primary) "${cal.name} (primary)" else cal.name)
                        }
                    }
                    if (gcal.calendars.isEmpty() && gcal.error == null) {
                        Text("This account has no calendar you can edit.", color = TextMuted)
                    }
                }
            }
        }

        state.error?.let { Text(it, color = Danger) }
        state.saveError?.let { Text(it, color = Danger) }
        if (state.saved) {
            Text("Preferences saved", color = Ok)
        }

        if (state.theatersEnabled) {
            ExpandableSection("In theaters") {
                Text(
                    "US zip and radius. AMC uses this radius, up to 25 miles. Other theaters stop at 6 miles.",
                    color = TextMuted,
                    style = MaterialTheme.typography.bodySmall,
                )
                OutlinedTextField(
                    value = state.showtimesZip,
                    onValueChange = viewModel::setShowtimesZip,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("US zip") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                )
                OutlinedTextField(
                    value = state.showtimesRadius,
                    onValueChange = viewModel::setShowtimesRadius,
                    modifier = Modifier.fillMaxWidth(),
                    label = { Text("Radius (miles, 1–25)") },
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                )
            }
        }

        ExpandableSection("Streaming services") {
            Text("Select the services you subscribe to:", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            state.defaults.forEach { svc ->
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Checkbox(
                        checked = svc.selected,
                        onCheckedChange = { viewModel.toggleService(svc.id) },
                    )
                    Text(svc.name)
                }
            }
            if (state.customs.isNotEmpty()) {
                Spacer(Modifier.height(8.dp))
                Text("Custom services:", color = TextMuted, style = MaterialTheme.typography.bodySmall)
                state.customs.forEach { custom ->
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Text(custom.name)
                        IconButton(onClick = { viewModel.removeCustom(custom.id) }) {
                            Icon(Icons.Default.Delete, contentDescription = "Remove", tint = Danger)
                        }
                    }
                }
            }
            AddCustomServiceDialog(onAdd = viewModel::addCustom)
            if (state.customs.isNotEmpty()) {
                Spacer(Modifier.height(8.dp))
                Text("Custom services:", color = TextMuted, style = MaterialTheme.typography.bodySmall)
                state.customs.forEach { custom ->
                    CustomServiceRow(custom, onUpdate = { template, note, suggest ->
                        viewModel.updateCustom(custom.id, template, note, suggest)
                    }, onRemove = { viewModel.removeCustom(custom.id) })
                }
            }
        }

        ExpandableSection("Genres") {
            Text("Tap to like or dislike. Liked genres make Latest/Recommendations match.", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                state.commonGenres.forEach { genre ->
                    val selected = state.genres.map { it.lowercase() }.contains(genre.lowercase())
                    FilterChip(
                        selected = selected,
                        onClick = { viewModel.toggleGenre(genre) },
                        label = { Text(genre) },
                    )
                }
            }
            AddTagRow(
                placeholder = "Add genre…",
                onAdd = viewModel::addGenre,
            )
            if (state.genres.isNotEmpty()) {
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    state.genres.forEach { genre ->
                        InputChipWithRemove(label = genre, onRemove = { viewModel.removeGenre(genre) })
                    }
                }
            }
        }

        ExpandableSection("Keywords") {
            Text("Comma-separated keywords that should count as a match.", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            OutlinedTextField(
                value = state.keywords.joinToString(", "),
                onValueChange = viewModel::setKeywords,
                modifier = Modifier.fillMaxWidth(),
                placeholder = { Text("e.g. superhero, time travel, zombie") },
                singleLine = true,
            )
            if (state.keywords.isNotEmpty()) {
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    state.keywords.forEach { keyword ->
                        InputChipWithRemove(label = keyword, onRemove = { viewModel.removeKeyword(keyword) })
                    }
                }
            }
        }

        ExpandableSection("Hide these countries") {
            Text(
                "Same as hide genres. Checked countries stay off Latest and Recommendations.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                state.countryChoices.forEach { country ->
                    val selected = state.excludedCountries.contains(country.code)
                    FilterChip(
                        selected = selected,
                        onClick = { viewModel.toggleExcludedCountry(country.code) },
                        label = { Text(country.name) },
                    )
                }
            }
        }

        ExpandableSection("Excluded genres") {
            Text("Titles with these genres are hidden everywhere.", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            FlowRow(
                horizontalArrangement = Arrangement.spacedBy(6.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                state.commonGenres.forEach { genre ->
                    val selected = state.excludedGenres.map { it.lowercase() }.contains(genre.lowercase())
                    FilterChip(
                        selected = selected,
                        onClick = { viewModel.toggleExcludedGenre(genre) },
                        label = { Text(genre) },
                    )
                }
            }
            AddTagRow(
                placeholder = "Add excluded genre…",
                onAdd = viewModel::addExcludedGenre,
            )
            if (state.excludedGenres.isNotEmpty()) {
                FlowRow(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    state.excludedGenres.forEach { genre ->
                        InputChipWithRemove(label = genre, onRemove = { viewModel.removeExcludedGenre(genre) })
                    }
                }
            }
        }

        ExpandableSection("Alerts") {
            Text("Choose which in-app notifications you receive.", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            AlertToggle("Release day reminders", "release_day", state.alerts.releaseDay, viewModel::setAlert)
            AlertToggle("New streaming availability", "new_streaming", state.alerts.newStreaming, viewModel::setAlert)
            AlertToggle("New episode aired", "episode_aired", state.alerts.episodeAired, viewModel::setAlert)
            AlertToggle("Title added to a list", "list_add", state.alerts.listAdd, viewModel::setAlert)
            AlertToggle("Season now streaming", "season_streaming", state.alerts.seasonStreaming, viewModel::setAlert)
            AlertToggle("Favorite actor appearance", "favorite_actor", state.alerts.favoriteActor, viewModel::setAlert)
            AlertToggle("Only when actor title matches prefs", "favorite_actor_match_only", state.alerts.favoriteActorMatchOnly, viewModel::setAlert)
            if (state.isAdmin) {
                AlertToggle("New user login", "new_user_login", state.alerts.newUserLogin, viewModel::setAlert)
            }
        }

        ExpandableSection("Lists") {
            Text(
                "Choose which Trakt lists appear, which are pre-selected in Set lists, and which generate alerts.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            state.listsError?.let { Text(it, color = Danger) }
            state.lists.forEach { list ->
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(list.name)
                        if (list.kind != "watchlist") {
                            TextButton(
                                onClick = { listToDelete = list.id to list.name },
                                enabled = !state.listBusy,
                                contentPadding = androidx.compose.foundation.layout.PaddingValues(0.dp),
                            ) { Text("Delete", color = Danger) }
                        }
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text("Show", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        Checkbox(checked = !list.hidden, onCheckedChange = { viewModel.toggleListHidden(list.id) })
                        Text("Default", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        Checkbox(checked = list.defaultSelected, onCheckedChange = { viewModel.toggleListDefault(list.id) })
                        Text("Alert", style = MaterialTheme.typography.labelSmall, color = TextMuted)
                        Checkbox(checked = list.alertEnabled, onCheckedChange = { viewModel.toggleListAlert(list.id) })
                    }
                }
            }
            OutlinedTextField(
                value = newListName,
                onValueChange = { newListName = it },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("New list name") },
                singleLine = true,
                enabled = !state.listBusy,
            )
            TextButton(
                onClick = {
                    viewModel.createList(newListName)
                    newListName = ""
                },
                enabled = newListName.isNotBlank() && !state.listBusy,
            ) { Text("Create on Trakt") }
            Text(
                "Creates a private list on trakt.tv. Delete removes the list there. Watch history is kept.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
        }

        ExpandableSection("Favorite actors") {
            Text("Actors marked as favorite on title pages. Titles opens Search for that person.", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            if (state.favoriteActors.isEmpty()) {
                Text("No favorite actors yet. Add them from a title's cast list.", color = TextMuted)
            } else {
                state.favoriteActors.forEach { actor ->
                    Row(
                        Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        AsyncImage(
                            model = absoluteUrl(baseUrl, actor.headshotUrl),
                            contentDescription = actor.name,
                            modifier = Modifier.size(40.dp),
                        )
                        Text(actor.name, modifier = Modifier.weight(1f))
                        TextButton(onClick = { onActorTitles(actor.traktId, actor.name) }) { Text("Titles") }
                        IconButton(
                            onClick = { viewModel.removeFavoriteActor(actor.traktId) },
                            enabled = !state.actorBusy,
                        ) {
                            Icon(Icons.Default.Delete, contentDescription = "Remove", tint = Danger)
                        }
                    }
                }
            }
        }

        ExpandableSection("Review markers") {
            Text(
                "Review markers dim older titles in the Latest feeds. Use the Latest screens to set a new marker, or clear/catch up here.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            listOf("movie" to "Movies", "show" to "Shows").forEach { (mediaType, label) ->
                val marker = if (mediaType == "movie") state.markers.movie else state.markers.show
                Row(
                    Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text(
                        if (marker != null) "$label: up to ${marker.title}" else "$label: no marker",
                        modifier = Modifier.weight(1f),
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                        TextButton(onClick = { viewModel.markerClear(mediaType) }) { Text("Clear") }
                        TextButton(onClick = { viewModel.markerCaughtUp(mediaType) }) { Text("Caught up") }
                    }
                }
            }
        }

        ExpandableSection("Preferences reminder") {
            Text(
                "Control the banner that reminds you to fill preferences. Snooze hides it for 24 hours.",
                color = TextMuted,
                style = MaterialTheme.typography.bodySmall,
            )
            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text("Disable reminder permanently", style = MaterialTheme.typography.bodyMedium)
                Checkbox(
                    checked = state.prefsReminderDisabled,
                    onCheckedChange = viewModel::setPrefsReminderDisabled,
                )
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedButton(onClick = viewModel::snoozeReminder) { Text("Snooze 24h") }
                OutlinedButton(onClick = viewModel::enableReminder) { Text("Enable now") }
            }
            state.prefsReminderSnoozeUntil?.let {
                Text("Snoozed until $it", color = TextMuted, style = MaterialTheme.typography.bodySmall)
            }
        }

        Button(
            onClick = viewModel::save,
            enabled = !state.saving,
            modifier = Modifier.fillMaxWidth(),
        ) {
            if (state.saving) {
                CircularProgressIndicator(modifier = Modifier.height(18.dp))
            } else {
                Text(stringResource(R.string.save))
            }
        }
        OutlinedButton(
            onClick = onHelp,
            modifier = Modifier.fillMaxWidth(),
        ) { Text("Help") }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun MeetingReminderEditor(
    method: String,
    amount: Int,
    unit: String,
    busy: Boolean,
    onSave: (String, String, String) -> Unit,
) {
    var chosenMethod by remember(method) { mutableStateOf(if (method.isBlank()) "popup" else method) }
    var chosenAmount by remember(amount) { mutableStateOf(amount.toString()) }
    var chosenUnit by remember(unit) { mutableStateOf(if (unit.isBlank()) "days" else unit) }
    Text("Reminder for every meeting", style = MaterialTheme.typography.bodyMedium)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        listOf("popup" to "Popup", "email" to "Email", "none" to "None").forEach { (value, label) ->
            FilterChip(
                selected = chosenMethod == value,
                onClick = { chosenMethod = value },
                label = { Text(label) },
                enabled = !busy,
            )
        }
    }
    Text("How long before", color = TextMuted, style = MaterialTheme.typography.bodySmall)
    OutlinedTextField(
        value = chosenAmount,
        onValueChange = { raw -> chosenAmount = raw.filter { it.isDigit() }.take(5) },
        label = { Text("Amount") },
        singleLine = true,
        enabled = !busy,
        modifier = Modifier.fillMaxWidth(),
    )
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        listOf("minutes" to "Minutes", "hours" to "Hours", "days" to "Days").forEach { (value, label) ->
            FilterChip(
                selected = chosenUnit == value,
                onClick = { chosenUnit = value },
                label = { Text(label) },
                enabled = !busy,
            )
        }
    }
    Text(
        "Meetings are all-day, so this is before midnight at the start of that day. 1 day before is midnight the day before.",
        color = TextMuted,
        style = MaterialTheme.typography.bodySmall,
    )
    Button(
        onClick = { onSave(chosenMethod, chosenAmount, chosenUnit) },
        enabled = !busy,
    ) { Text("Save reminder") }
}

@Composable
private fun ExpandableSection(title: String, content: @Composable () -> Unit) {
    var expanded by remember { mutableStateOf(true) }
    Card(
        modifier = Modifier.fillMaxWidth(),
        colors = CardDefaults.cardColors(containerColor = SurfaceAlt),
    ) {
        Column(Modifier.padding(12.dp)) {
            Row(
                Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween,
            ) {
                Text(title, style = MaterialTheme.typography.titleSmall)
                IconButton(onClick = { expanded = !expanded }) {
                    Icon(
                        if (expanded) Icons.Default.ExpandLess else Icons.Default.ExpandMore,
                        contentDescription = if (expanded) "Collapse" else "Expand",
                    )
                }
            }
            if (expanded) {
                Spacer(Modifier.height(8.dp))
                content()
            }
        }
    }
}

@Composable
private fun AddTagRow(placeholder: String, onAdd: (String) -> Unit) {
    var text by remember { mutableStateOf("") }
    Row(
        Modifier.fillMaxWidth().padding(vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        OutlinedTextField(
            value = text,
            onValueChange = { text = it },
            modifier = Modifier.weight(1f),
            placeholder = { Text(placeholder) },
            singleLine = true,
        )
        OutlinedButton(
            onClick = {
                onAdd(text)
                text = ""
            },
            enabled = text.isNotBlank(),
        ) { Icon(Icons.Default.Add, contentDescription = "Add") }
    }
}

@Composable
private fun InputChipWithRemove(label: String, onRemove: () -> Unit) {
    FilterChip(
        selected = true,
        onClick = onRemove,
        label = { Text(label) },
        trailingIcon = { Icon(Icons.Default.Close, contentDescription = "Remove", modifier = Modifier.height(16.dp)) },
    )
}

@Composable
private fun AddCustomServiceDialog(onAdd: (String, String, String, String, Boolean) -> Unit) {
    var open by remember { mutableStateOf(false) }
    var name by remember { mutableStateOf("") }
    var url by remember { mutableStateOf("") }
    var template by remember { mutableStateOf("") }
    var note by remember { mutableStateOf("") }
    var suggest by remember { mutableStateOf(false) }

    OutlinedButton(
        onClick = { open = true },
        modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
    ) { Text("Add custom service") }

    if (open) {
        AlertDialog(
            onDismissRequest = { open = false },
            title = { Text("Custom service") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(value = name, onValueChange = { name = it }, label = { Text("Name") }, singleLine = true)
                    OutlinedTextField(value = url, onValueChange = { url = it }, label = { Text("URL (optional)") }, singleLine = true)
                    OutlinedTextField(value = template, onValueChange = { template = it }, label = { Text("Search template (optional)") }, singleLine = true)
                    OutlinedTextField(value = note, onValueChange = { note = it }, label = { Text("Note (optional)") }, singleLine = true)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = suggest, onCheckedChange = { suggest = it })
                        Text("Suggest as default service", style = MaterialTheme.typography.bodySmall)
                    }
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        onAdd(name, url, template, note, suggest)
                        name = ""
                        url = ""
                        template = ""
                        note = ""
                        suggest = false
                        open = false
                    },
                    enabled = name.isNotBlank(),
                ) { Text("Add") }
            },
            dismissButton = { TextButton(onClick = { open = false }) { Text("Cancel") } },
        )
    }
}

@Composable
private fun CustomServiceRow(
    custom: CustomServiceDto,
    onUpdate: (String, String, Boolean) -> Unit,
    onRemove: () -> Unit,
) {
    var template by remember(custom.id) { mutableStateOf(custom.searchTemplate.orEmpty()) }
    var note by remember(custom.id) { mutableStateOf(custom.note.orEmpty()) }
    var suggest by remember(custom.id) { mutableStateOf(custom.suggestDefault) }
    Column(Modifier.fillMaxWidth().padding(vertical = 6.dp)) {
        Text(custom.name, fontWeight = FontWeight.SemiBold)
        OutlinedTextField(
            value = template,
            onValueChange = { template = it; onUpdate(template, note, suggest) },
            label = { Text("Search template") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        OutlinedTextField(
            value = note,
            onValueChange = { note = it; onUpdate(template, note, suggest) },
            label = { Text("Note") },
            singleLine = true,
            modifier = Modifier.fillMaxWidth(),
        )
        Row(verticalAlignment = Alignment.CenterVertically) {
            Checkbox(checked = suggest, onCheckedChange = { suggest = it; onUpdate(template, note, suggest) })
            Text("Suggest as default", style = MaterialTheme.typography.bodySmall, modifier = Modifier.weight(1f))
            IconButton(onClick = onRemove) { Icon(Icons.Default.Delete, contentDescription = "Remove", tint = Danger) }
        }
    }
}

@Composable
private fun AlertToggle(label: String, key: String, checked: Boolean, onToggle: (String, Boolean) -> Unit) {
    Row(
        Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Text(label, style = MaterialTheme.typography.bodyMedium)
        Checkbox(
            checked = checked,
            onCheckedChange = { onToggle(key, it) },
        )
    }
}
