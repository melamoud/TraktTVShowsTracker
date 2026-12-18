# Changes log

## 2026-12-17 — Reviewed older than this leaves that title

- **Reviewed older than this** on Latest movies and Latest shows hides the rows below the one you clicked. That title stays on the list and in the badge
- **Caught up as of now** still reviews the newest title too

## 2026-12-16 — In theaters refreshes on its own every 4 days

- The saved list downloads in the background when it is **4 days** old, on the same pass as the other nav lists (about every 2 hours). The badge can change before you open the page
- The download still covers the next **7 days** and skips days already saved

## 2026-12-11 — Alerts stay where you were

- **Ack**, **Dismiss**, **Restore**, **Pin**, and the other card actions keep your place in the list. The page no longer jumps back to the top

## 2026-12-11 — Dismiss an In theaters listing that is not on Trakt

- **Dismiss** on a listing with no Trakt movie removes it from In theaters. A refresh does not bring it back
- Android **1.0.49** shows **Dismiss** next to **Search** on those cards

## 2026-12-11 — Actor search keeps its filters and no longer locks the database

- **Titles** on a favorite actor uses the same Search screen, including Shows or Movies if that is what you last chose
- Search still downloads cast for the page, so favorite actors and the purple match stay. SQLite waits and uses a write-ahead log, so that download no longer blocks opening a title
- Android **1.0.48**: **Titles** on a show’s cast opens Search. 1.0.47 stayed on the show and reloaded it

## 2026-12-10 — In theaters shows when the lists last refreshed

- **In theaters** shows **Last refresh** and **Next refresh** under the page heading
- The free theater feed and AMC update on that same clock. **Refresh** updates both together

## 2026-12-09 — Print a full filtered list to PDF

- **Print / PDF** on My movies, My shows, and Alerts opens every title for the current filters, across all pages, as the same cards
- The browser print dialog can save that page as a PDF. Weekly, daily, and monthly print the calendar on screen. Grouped show alerts are expanded

## 2026-12-09 — Nav badge drops the last dismissed title

- **Skip**, **Hide recommendation**, and **Reviewed older than this** reload the nav count. Dismissing the last title on the page no longer leaves the old **1/x** up. The badge hides when that pile is empty
- A hidden recommendation stays out of the Recommended count even if it is still in the saved Trakt list
- Android **1.0.47** refreshes the overflow badges after those same actions

## 2026-12-07 — Favorite actors turn a title purple

- A favorite actor in the saved cast is a **Preference match**, same as a genre or keyword. The card, **Matches only**, and the nav badge count it. A hidden genre still wins
- Favorite-actor alerts still use **Only matching my genres or keywords** for the alert itself
- Android **1.0.46** draws that match in purple, with a bar on the card. A theater card with no Trakt id has Search. **Use this title** / **Use for listing** saves the picked movie on that listing
- An AMC film saved with no year (Paper Tiger) is looked up on AMC, then matched to the Trakt title for that year
- A short AMC title matches one longer Trakt title for that year, so Ramayana becomes Ramayana: Rise of a Legend
- Theater titles that dropped a year, a subtitle, an anniversary, or a sensory screening are matched again. Wild Horse Nine is the 2026 film. A card that still has no Trakt id has a Search button that opens Search in this app
- A listing with no year and no ids matches when one Trakt movie has that title, so Married To The Mob becomes Married to the Mob (1988). Two films with the same name stay on Search

## 2026-12-06 — Movies playing in nearby theaters

- **In theaters** is a Latest-style movie list for showtimes in the next 7 days around the zip on **Preferences**. Default radius is 6 miles. Each account has its own zip. The nav badge is **matches / new**
- **Skip** drops a movie from that list only. **Log**, **Set lists…**, watched, and **Found on…** work the same way as on Latest. Watched and listed titles are hidden by default
- Trakt still supplies the purple preference match, favorite actors, watched and list tags, and **Log** / **Set lists…** / **Found on…**
- Theater name, distance, days, start times, a cinema link, and a Maps link come from the free API Cinéma plan (`CINEMA_API_KEY`)
- A saved list lasts 4 days. The next download asks only for days not already saved, and the list still covers 7 days
- **Admin → Users** turns In theaters on per account. Until then that person does not see the nav item, the page, or the zip
- Android **1.0.42** has the same In theaters list, zip and radius on Preferences, and an admin **In theaters** checkbox. The menu item stays hidden until an admin allows that account
- AMC theaters are added from the AMC developer API (`AMC_API_KEY`) out to the saved radius, up to 25 miles. The free feed still stops at 6 miles. Android **1.0.43** lets Preferences store that wider radius
- Updated [In theaters](help/user/in_theaters.md), [Android app](help/user/android.md), and [Theater showtimes](help/admin/showtimes.md)

## 2026-12-06 — Rec nav badge updates when a title is listed

- Adding a title to a list or marking it watched clears the nav-badge cache, so Rec shows/movies no longer keep the old **matches / remaining** count
- **Refresh** on Recommended reloads Trakt and recomputes that badge
- Android **1.0.41** reloads the same badge after **Log**, **Set lists**, or **Refresh**
- Updated [Recommended movies](help/user/recommended_movies.md) and [Android app](help/user/android.md)

## 2026-12-05 — Log a title from Latest and Recommendations

- **Log** on a Latest or Recommended card opens one dialog. Lists use the same checkboxes as **Set lists…**, including **Apply my defaults** and **Remove from all lists**, plus mark watched and a rating. Save stores them together, so the card does not leave after the first action. **Set lists…** itself is unchanged
- Android **1.0.40** has the same **Log** button on Latest and Recommended cards
- Updated [Latest movies](help/user/latest_movies.md), [Latest shows](help/user/latest_shows.md), [Recommended movies](help/user/recommended_movies.md), [Recommended shows](help/user/recommended_shows.md), and [Android app](help/user/android.md)

## 2026-12-05 — List pages save cast for the titles on screen

- Latest, Recommendations, Search, My movies/shows, and Alerts download cast for a title on the current page when it is not already saved, then show favorite-actor names from that cast
- Titles that already have cast are not fetched again
- The Trakt calls for that page no longer touch the database from a background thread, so Recommendations does not error while cast is saved
- Updated [Latest movies](help/user/latest_movies.md), [Recommended movies](help/user/recommended_movies.md), [Search](help/user/search.md), [My movies](help/user/my_movies.md), and [Preferences](help/user/preferences.md)

## 2026-12-04 — Rating sources on the card (1.0.39)

- The Trakt score is a star and a percent. The vote count stays in the tooltip
- The same line adds the IMDb score when Trakt has one. A title with neither score does not get a blank line
- IMDb loads the first time a title is on a Latest, Search, Recommendations, or My list page, then stays stored
- Updated [Latest movies](help/user/latest_movies.md) and [Android app](help/user/android.md)

## 2026-12-04 — Trakt community rating on cards (1.0.38)

- Cards and the title page show Trakt’s community score as a percent plus the vote count, the same score as the Trakt title page. A title with no votes does not get a blank line
- Existing catalog rows are filled once from the Trakt payload already stored (`scripts/fill_trakt_ratings.py`). New Latest, Search, and Recommended titles keep the score when Trakt sends it
- Updated [Latest movies](help/user/latest_movies.md) and [Android app](help/user/android.md)

## 2026-12-04 — List pages build only the current page of cards

- Latest, Recommendations, and Search still scan the filtered list for the total and the page count, then build cards only for the page on screen (10, 50, or 100, or 20 on Search)
- Changing a filter no longer waits while cards are built for every matching title
- Updated [Latest movies](help/user/latest_movies.md)

## 2026-12-04 — Latest opens without another Trakt detail fetch

- Opening Latest was still waiting several seconds after the list cache was already fresh, because a missing runtime (common on shows) triggered a new Trakt summary for the visible cards
- The page now renders the stored title and poster URL. Trakt is not called again just to fill runtime or download the poster file
- Updated [Latest movies](help/user/latest_movies.md)

## 2026-12-04 — Nav screens refresh in the background

- A screen-cache job reloads Latest, Recommendations, list membership, hidden titles, and the calendar on the admin **Trakt read cache** interval (default every 2 hours; set it to 24 for daily)
- Opening those pages reads the local copy and calls Trakt only when that copy is older than the same interval, or when you click **Refresh**
- Rec streaming lookups are skipped when they were checked inside that window, so a title with no offers is not fetched again on every visit
- Updated [System configuration](help/admin/system_config.md), [Recommended movies](help/user/recommended_movies.md), [Recommended shows](help/user/recommended_shows.md), [Latest movies](help/user/latest_movies.md), [My movies](help/user/my_movies.md), [My shows](help/user/my_shows.md), and [Search](help/user/search.md)

## 2026-12-03 — Skip a recommendation, and any list hides it (1.0.37)

- **Skip** removes that title from Recommended in this app. It is not a Trakt list and does not send “Not interested,” so similar titles can still appear
- **Hide list titles** (the old Hide wishlist switch) now drops a title that is on your Wishlist or any personal list
- Updated [Recommended movies](help/user/recommended_movies.md) and [Recommended shows](help/user/recommended_shows.md)

## 2026-12-03 — Favorite actors on cards (1.0.36)

- Latest, Recommendations, Search, My movies/shows, Alerts, and the title page list favorite-actor names when that title’s saved cast includes one. The line sits under **Match**. Cards with none do not add a blank row
- The Android app shows the same line on those cards, alerts, and the title page
- Updated [Latest movies](help/user/latest_movies.md), [Preferences](help/user/preferences.md), and [Android app](help/user/android.md)

## 2026-11-26 — Hide countries in Preferences (1.0.35)

- Trakt’s primary country (one code, such as India) is stored on each title and shown on the card and title page
- **Preferences → Hide these countries** works like **Hide these genres**: those titles stay off Latest and Recommendations, and they do not get the purple match or an alert. My lists and Search still show them
- Updated [Preferences](help/user/preferences.md), [My movies](help/user/my_movies.md), and [Android app](help/user/android.md)

## 2026-11-20 — Search dims watched and listed titles, and drops the match on a hidden genre (1.0.29)

- **Not watched** and **Not in lists** stay on Search (on by default). Turning either off keeps those titles in the results, dimmed and tagged
- A genre in **Hide these genres** still appears in Search, and it cancels the purple preference match
- Updated [Search](help/user/search.md) and [Android app](help/user/android.md)

## 2026-11-16 — No title alerts for something you already watched

- **Added to a list**, **now streaming**, and **favorite actor** do not alert for a movie or show you have already watched. Open alerts of those types are dismissed
- A favorite-actor alert also skips an old title that only just reappeared in the catalog. It uses the same recent-years cutoff as Latest
- Episode, season, and new-season-on-a-service alerts are unchanged
- Updated [Alerts](help/user/release_alerts.md)

## 2026-11-15 — Latest aired saves when air times are mixed

- Catalog sync was skipping the latest episode on shows that mix a midnight stamp (`00:00Z`, 8pm Eastern the evening before) with a timed one, so the date never saved
- The latest episode is chosen in the scheduler timezone, same as the rest of the air dates. A date-only day still stays on that calendar day

## 2026-11-13 — Latest skips Not-interested and already-reviewed titles (1.0.28)

- **Hiding not interested** (on by default, website and app): titles you marked **Hide recommendation** — here, in the app, or on Trakt.tv — no longer show on Latest
- Setting the review marker remembers every title at or below it. A later Trakt edit that lifts one of them to the top no longer brings it back. **Clear marker** forgets them
- Nav badges follow both rules
- One-time, after deploy: `python scripts/backfill_reviewed_titles.py` remembers the titles below markers set before this change
- Updated [Latest movies](help/user/latest_movies.md), [Latest shows](help/user/latest_shows.md), [Review markers](help/user/review_markers.md), and [Android app](help/user/android.md)

## 2026-11-13 — Disney+ search finds the working page first

- **Found on** / **Plays on** Disney+ links search Google only on `disneyplus.com/browse` pages, with the title in quotes (for example `site:disneyplus.com/browse "Coven Academy" 2026`)
- Regional (`/en-xx/…`) and older Disney+ links that fail to open no longer rank above the `browse/entity-…` page
- Updated [Streaming vs Found on](help/user/streaming.md)

## 2026-11-10 — Series progress is the first show button (1.0.27)

- On a show, **Series progress** is the first action on the title page and on list cards, so it is on screen without scrolling
- The buttons after it follow how often they are used: **Set lists**, **Feedback**, **Mark watched**, **Found on**, then pin, favorite, rate, and links
- Updated [Android app](help/user/android.md) and [Search](help/user/search.md)

## 2026-11-09 — Google Calendar reconnects when the login is refused

- A refused Google login (often a Testing-mode refresh token that expired after 7 days) no longer skips every meeting
- A login that can only see the Gmail address is not treated as calendar access. The website sends you to Google to allow the calendar
- Saving a title’s lists checks that title only, and calls Google only when it has a future date
- Updated [Google Calendar](help/user/calendar.md) and [Preferences](help/user/preferences.md)
- Updated [Preferences](help/user/preferences.md) and [Setup](SETUP.md)

## 2026-10-30 — Android matches the missing website actions (1.0.26)

- The title page has **Pin** / **Unpin**. List cards and Alerts still keep pin in the ⋮ menu
- My, Latest, and Recommended **More** filters can **Search actor**. Preferences favorite actors have **Titles**
- My and Search cards link to IMDb, Trailer, and Trakt from the ⋮ menu. Cards show genres, and a gold **Preference match** line when the server sends it
- Progress can **Mark series watched**. **Rate / Review** loads the existing Trakt rating and review and can mark that episode watched
- Preferences can **Create on Trakt** and **Delete** a personal list
- Updated [Android app](help/user/android.md)

## 2026-10-23 — Watched episode stays watched

- A show at 100% still comes back to **Unwatched episodes** and the home-screen widget when a later episode has aired and is not in the watch list
- An episode that is already checked off stays finished, even when the show’s last-watch time is the evening before that air date. The website and the app read the same row
- Updated [My shows](help/user/my_shows.md)

## 2026-10-21 — Alert mark watched + movie/show feedback (1.0.24)

- Alerts for a movie, or for a show as a title (list add, favorite actor, now streaming), have **Mark watched**. Episode, season, and season-on-a-service alerts stay on **Progress**
- A show that is already caught up, or a movie already watched, does not show that button
- Android movie and show cards, search, recommendations, and the title page have **Feedback**: rating plus an optional Trakt review
- Updated [Alerts](help/user/release_alerts.md), [Android app](help/user/android.md), and [My movies](help/user/my_movies.md)

## 2026-10-19 — 8pm Eastern episode air times

- An episode timestamp of `00:00 UTC` is 8pm Eastern during daylight time, so it counts as aired that evening. A bare release date, and the calendar day for a midnight stamp, stay on the labeled day
- Opening My Shows does not rebuild a finished show from a partial watch list. The show comes back to **Unwatched episodes** only when an episode has aired locally and Trakt has not counted it yet
- The movies widget lists released titles you have not watched
- Updated [Alerts](help/user/release_alerts.md), [My shows](help/user/my_shows.md), and [Android app](help/user/android.md)

## 2026-10-17 — Caught-up shows pick up a new episode (1.0.23)

- A show at 100% comes back onto **Unwatched episodes** when a later episode has aired, and the **Watched** label comes off until you catch up
- That episode’s alert stays in Inbox until that episode is watched, instead of being cleared because the show used to be caught up
- Adding a show you already finished shows **Watched** on the list-add alert
- Updated [Alerts](help/user/release_alerts.md) and [My shows](help/user/my_shows.md)

## 2026-10-14 — Meeting reminders (1.0.22)

- Preferences sets one reminder for every Google Calendar meeting: **Popup**, **Email**, or **None**
- Default is a popup 1 day before. The lead time can be minutes, hours, or days (up to 28 days)
- Saving the reminder updates meetings already on the calendar
- The reminder fields stack on the Preferences page: the notification choice, then how long before, then Save
- If Google drops the connection on one meeting, that meeting is skipped and the rest of the sync continues
- Updated [Google Calendar](help/user/calendar.md)

## 2026-10-14 — Dedicated calendar for meetings (1.0.21)

- Preferences on the website and in the Android app recommends a Google calendar used only for TV Tracker, so movie and episode meetings stay off your personal calendar
- Updated [Google Calendar](help/user/calendar.md) and [Preferences](help/user/preferences.md)

## 2026-10-14 — Google Calendar meetings (1.0.19)

- Preferences (web and Android) can connect a Google account and pick one calendar
- Wishlist and Auto-select lists get an all-day meeting when a movie is in theaters, when a movie later appears on a streaming service you use, and when a show episode airs on one of those services. Movies already streaming the first time they are seen are not copied onto today
- The meeting includes the overview, genres, runtime, and cast
- Server needs `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` before Connect works

## 2026-10-13 — Card action buttons scroll sideways (1.0.18)

- Watch / Rate / Dismiss and the other card actions stay one full label each. When they don’t fit, swipe the row left or right. No scrollbar; an arrow on the edge means more buttons are that way
- Same row on My, Search, Latest, Recommended, Alerts (including the show-group row), the title page, and the season header on Progress
- Updated [Android app](help/user/android.md)

## 2026-10-08 — Anime is its own hide genre (1.0.17)

- **Anime** is a separate genre from **animation**. Hiding animation no longer stands in for anime, and adding anime does not clear animation
- Extra genres typed on Preferences stay in the box after save, so a later save does not drop them
- Updated [Preferences](help/user/preferences.md)

## 2026-10-04 — Latest marker loads only newer titles

- Setting a review marker no longer rebuilds the whole Latest feed. Website, Android, and nav badges load titles at or newer than the marker timestamp; same-second titles under the marker are still dropped afterward
- **Show reviewed** still loads the older dimmed history
- Watched, lists, genres, match, search, and availability filters still apply to that smaller set

## 2026-10-04 — Latest / Recs nav badges (1.0.16)

- Nav badges are **matches / remaining pile** (`3/12`), not matches-only and not the reviewed history
- **Latest:** purple matches over unreviewed titles (above the review marker), after hide watched, hide personal lists, hidden genres, and recent years. Tooltip: Matches / unreviewed
- **Recommended:** purple matches over remaining cached recs, after hide watched, hide lists including wishlist, and hidden genres. Tooltip: Matches / remaining. No badge until recs have been cached
- Same counts on the website nav, Android ⋮ menu, and `/api/v1/me`
- Updated [Latest movies](help/user/latest_movies.md), [Latest shows](help/user/latest_shows.md), [Recommended movies](help/user/recommended_movies.md), [Recommended shows](help/user/recommended_shows.md), [Overview](help/user/overview.md), and [Android app](help/user/android.md)

## 2026-10-04 — New alerts use a gold frame (1.0.15)

- Unacked alerts are a thick gold card frame plus a gold title bar (web and Android). The small “New” chip is gone
- Widget Inbox/Alerts new rows use a solid gold background
- Updated [Alerts](help/user/release_alerts.md), [Notifications](help/user/notifications.md), and [Android app](help/user/android.md)

## 2026-10-04 — Alerts badge is new/unread; Unack (1.0.14)

- Nav badge is **new/active** (`3/12`), not new-only. Same on the website and Android
- **Unack** on an active acked alert puts it back in Inbox (web and app). No Unack-all
- Updated [Alerts](help/user/release_alerts.md), [Notifications](help/user/notifications.md), and [Android app](help/user/android.md)

## 2026-10-04 — Alerts Inbox and Ack (1.0.13)

- New alerts stay in place with a gold highlight; **Ack** drops the highlight without hiding the card. **Inbox** filters to those gold rows only (ungrouped — a show group does not move)
- Alerts that already existed are not marked new
- Home-screen widget gains a fourth mode, **Inbox**, and gold-highlights new rows on the Alerts view
- Updated [Alerts](help/user/release_alerts.md), [Notifications](help/user/notifications.md), [Android app](help/user/android.md), and [Overview](help/user/overview.md)

## 2026-10-04 — Write review loads again (Trakt comments URL)

- Opening **Write review…** called `/users/me/comments/shows`, which Trakt now rejects with 400. The path is `/users/me/comments/all/shows` (same for movies and episodes)

## 2026-10-03 — Episode watch no longer re-downloads the watchlist

- Watching an episode (or rating one, or creating/deleting a list) now stores Trakt `last_activities` the same way Watch / Set lists already did. Opening Latest after Progress no longer full-pulls membership
- Fingerprint fetches log which clocks moved (`reason=fingerprint:watchlist`)
- Updated [Troubleshooting](help/admin/troubleshooting.md)

## 2026-10-03 — Hourly membership check for every user

- Latest / My / Recs / Search stay on SQLite for watchlist / watched / list tags (no `last_activities` on each open)
- The catalog job (~60m) now probes `last_activities` for **every active account** and full-pulls only when that user’s clocks moved
- **Set lists** still probes before checkboxes so Save cannot write stale ticks back to Trakt; **Refresh from Trakt** is still the immediate pull
- Cross-device / trakt.tv edits land on the next hourly run (or Refresh / Set lists)

## 2026-09-29 — Alert type labels are regular text again (1.0.12)

- **Now streaming on …** / **Released** / **New episode** are normal sentence text, not gold framed chips. **Active** is still a chip
- Updated [Alerts](help/user/release_alerts.md)

## 2026-09-29 — Alert type chips match; Now streaming on … (1.0.11)

- Copy is **Now streaming on Netflix** (and **Season streaming on …**) so the service name reads as a sentence
- Type labels use regular body text (not colored framed chips); **Active** stays the chip
- Updated [Alerts](help/user/release_alerts.md)

## 2026-09-29 — Alert title line is one scan, not two sentences (1.0.10)

- Episode name sits next to **S3E9**; streaming and list alerts put the service / list names in the type tag instead of a second gray sentence
- Air and added dates are a hover tooltip on the website (not a separate line). Android omits them
- Updated [Alerts](help/user/release_alerts.md) and [Android help](help/user/android.md)

## 2026-09-27 — Grouped alerts keep the show name on one line (1.0.9)

- A grouped show with several episode codes no longer squeezes the title into a narrow column; the name stays one line and the **S#E#** list wraps beside it or onto the next line (app and web)
- Updated [Alerts](help/user/release_alerts.md)

## 2026-09-27 — Found on on its own highlighted row (1.0.8)

- **Found on** is no longer squeezed onto the same line as **Plays on your services** (Alerts was the worst case); it gets its own gold-highlighted row above streaming lines on web and Android
- Same layout on My, Search, Latest, Recs, and title pages
- Updated [Streaming vs Found on](help/user/streaming.md) and [Alerts](help/user/release_alerts.md)

## 2026-09-27 — Recommendations: show last cache when Trakt 500s

- Trakt’s `/recommendations/movies` and `/recommendations/shows` were returning HTTP 500 while other APIs worked; the page now falls back to the last cached list with a clear warning instead of an empty feed

## 2026-09-27 — Alerts: Dismiss instead of Mark read (1.0.7)

- **Dismiss** / **Restore** replace **Mark read** / **Mark unread** on Alerts (web and Android) so it is not confused with marking a title watched — dismissing only clears the alert badge (and hides the row when Hide dismissed is on); it does not delete the alert
- Filters and bulk action use the same wording: **Hide dismissed** / **Show dismissed**, **Dismiss all**
- Updated [Alerts](help/user/release_alerts.md) and [Android help](help/user/android.md)

## 2026-09-26 — Found on… from Alerts (1.0.6)

- Website Alerts cards (and grouped show headers) get a **Found on…** button when the alert is tied to a title
- Android Alerts: **Found on** in the ⋮ menu loads the full service picker (same as My); also available on grouped show rows
- Updated [Alerts](help/user/release_alerts.md) and [Streaming vs Found on](help/user/streaming.md)

## 2026-09-21 — Widget confirm dialog shows its buttons (1.0.5)

- The home-screen widget confirm screen was a floating window with the Mark watched dialog inside it, so on Android 15 the **Cancel** and **Mark watched** buttons were clipped
- That screen is now a normal translucent page, so the dialog sizes to its content and both buttons are visible
- Updated [Android help](help/user/android.md)

## 2026-09-20 — Widget mark-watched advances summary like web Progress

- After `c437a8b` cleared `progress_payload_json` on summary sync, mark-watched from the home-screen widget still wrote to Trakt but left `next_episode_*` stale, so the widget kept showing the same episode while web Progress looked correct (it re-fetches from Trakt)
- Mark-watched now refreshes the show progress summary from Trakt when the full payload is missing (same outcome as opening Progress on the web); if that fails, it still clears the marked next episode locally so the widget drops it
- Updated [Android help](help/user/android.md)

## 2026-09-19 — Widget mark watched + Android Search empty state (1.0.4)

- **Home-screen widget** mark-watched works again when the progress payload was cleared by summary sync: the server resolves episode ids from cached next-episode ids or a live Trakt seasons fetch; the widget shows a toast if mark fails
- **Android Search** adds an explicit Search action and distinguishes “type then search” from “no results”
- APK builds are copied to `\\echo\AudioBooks\_TMP\` (see `.cursor/rules/copy-apk.mdc`)
- Updated [Android help](help/user/android.md)

## 2026-09-15 — Reviewed titles hidden, page jump, cleaner alerts, and version display

- **Latest Movies/Shows** now hide titles at or older than the review marker by default; a **Show reviewed** toggle was added to the web toolbar and the app's Latest actions menu
- List pagination on Android now shows **Current/Total** as a tappable button that opens a **Go to page** dialog (Latest, Recommended, My Media, Search)
- Android **Alerts** cards were reorganized: **Progress** is the first inline action on show alerts, and **Lists**, **Found on**, and **Pin/Unpin** moved to the ⋮ menu
- Android app version is now shown in the top bar and above the bottom navigation bar; adopted the Straw-Barry-Media rule that bumps `versionName`/`versionCode` on every APK-impacting change (now **1.0.1**)
- Updated [Android help](help/user/android.md)

## 2026-08-30 — Compact filter toolbars with a "More filters" sheet

- Android list screens (My, Latest, Recommended, Search) now keep the most-used filters on the main row and move year, genres, per-page, and refresh options into a **More** bottom sheet with an active-filter badge
- Updated [Android help](help/user/android.md) to describe the new filter bar layout

## 2026-08-30 — Android app reaches full web parity

- Latest Movies/Shows, Recommended Movies/Shows, and full Preferences are now in the Android app, with the same filters, review markers, list management, and external links as the website
- My Shows/Movies adds a calendar grid view, year/genre filters, and **Refresh Trakt**
- Search adds actor search and year/genre filters
- Progress adds episode rating/comment and **Refresh from Trakt**
- Alerts get inline **Watch**, **Lists**, **Found on**, and **Rate** actions
- Admin screen adds dashboard stats, streaming-service defaults, pending suggestions, and scheduler editing
- Updated [Android help](help/user/android.md) to reflect the new screens

## 2026-08-29 — No-confirm review marker; marker page indicator; clearer Hide recommendation feedback

- **Reviewed older than this** sets the marker immediately with no confirmation dialog or success alert
- Latest pagination underlines the page that contains your review marker so you can jump to the oldest page with unreviewed titles
- **Hide recommendation** on Latest/Search/Title now gives inline feedback without removing the row, since the action only affects future Trakt recommendations, not the local feed; on the Recommended page the row still disappears because it is filtered from that list

## 2026-08-28 — Streaming alerts stopped bouncing unread

- Netflix vs **Netflix Standard with Ads** (and similar leftover keys) no longer marks the same Now streaming / Season on stream card unread every night

## 2026-08-28 — Found on on Search, Latest, and Recs

- Search, Latest, and Recommended cards show **Found on** chips and **Found on…** (same as My)
- Android **Found on…** picker has a **Search** link per service, same as the website (opens that site for the title without saving first)

## 2026-08-27 — Hide genres and quieter alerts

- Preferences **Hide these genres** is a blocklist: those titles never appear on Latest or Recommended, and they never alert — even when they also match a liked genre, keyword, or favorite actor. Hide wins if a genre is in both lists
- Favorite-actor alerts default to titles that would be purple on Latest (**Only matching my genres or keywords**); uncheck to hear about every new catalog title with those actors
- Season-on-stream skips a season you already watched (or a later one) and shows the date we first saw it on a service
- Alert cards (web and Android) show the same purple **Preference match** genre/keyword tags as Latest

## 2026-08-27 — Alert posters for the widget

- New alerts download a local poster when they are created, and Alerts (web / app / widget) fills any still-missing artwork on load. You no longer have to open the title page first for the widget tile to show a picture

## 2026-08-26 — Favorite-actor alerts; separate Preferences toggles

- **New title with a favorite actor** alerts when a just-listed catalog movie/show includes someone you favorited. Credits are loaded for those new titles only (no per-actor filmography polling). Existing catalog is baselined; titles already on your lists or watched, and titles listed before you favorited the actor, are skipped
- Preferences → Alerts now has a checkbox per type, including **New season on a streaming service** (no longer bundled with title-level streaming) and **New title with a favorite actor**. Defaults are on; uncheck to opt out

## 2026-08-26 — Season-on-stream alerts; one streaming card per title

- **Added to a streaming service** keeps a single card per title listing every vendor; a new vendor marks that same card unread again
- New **Season on stream** alert when a season of a listed show appears on TMDB streaming (or gains a vendor), e.g. Fauda S5 on Netflix

## 2026-08-23 — Calendar, progress counts, and Theater use local air times

- My Calendar and **Next: SxEy · date** store Trakt episode times in the scheduler timezone (`01:00Z` → previous evening), not the UTC calendar day
- Last-aired no longer copies *today’s* date-only calendar row (that counted a 9pm episode all afternoon); seasons fetch supplies the clock time
- **x / y episodes watched** and caught-up / streaming-alert pause ignore Trakt’s UTC `aired` count until the episode has aired locally
- Theater / Upcoming chips ignore a show `released_at` that is years after the premiere year (Outer Banks S5 date was not a theatrical window). Run `python scripts/fix_show_released_at.py` once per environment to clear those rows

## 2026-08-23 — Local air dates, merged streaming alerts, Newest aired sort

- Episode air times display and sort in the scheduler timezone (America/New_York): Trakt’s `01:00Z` is the previous evening, not tomorrow
- Progress no longer labels a still-future local air time as already aired just because Trakt’s UTC progress flag flipped
- Same-title **Now streaming** alerts collapse to one card listing every vendor; unread if any vendor is unread; Mark read clears them all
- Newest aired uses that local last-episode day (Lanterns was under Outer Banks because last-aired was empty and fell back to the Aug 17 premiere)

## 2026-08-23 — Newest aired hid shows like Lanterns

- Newest aired dropped shows whose last-aired date was never cached (first seed ran before premiere, then waited 30 days)
- Those shows now appear from episode counts / premiere date, and the cache job re-seeds as soon as progress knows episodes aired

## 2026-08-23 — No confirm on Hide recommendation or Mark watched

- Website **Hide recommendation** and **Mark watched** run immediately (no approve dialog). **Unwatch** still confirms

## 2026-08-23 — Android home-screen widget

- Add a resizable **TV Tracker** widget with **Shows Progress**, **Movies**, and **Alerts** (switch on the widget). Header shows the app icon and **TV Tracker ·** mode
- Shows: newest aired, one line per show with a next episode to watch (caught-up shows are hidden); remaining count; checkmark marks that episode after confirm
- Movies: newest aired; checkmark marks the movie watched after confirm
- Alerts: grouped by show; tap the arrow to expand. Title/poster opens the app on that title
- List scrolls. Does not change the website’s List vs Newest aired setting

## 2026-08-23 — Latest was stuck: wrong Trakt page + future sort dates

- Newest catalog refresh used a `limit=1` pagination probe, so it asked Trakt for page ~137000 (item count) instead of the real newest page of 100. No new titles landed for days
- Theatrical dates (e.g. Avengers: Doomsday in December) were overwriting Latest’s sort key, pinning unreleased 2026 titles at the top. Sort is Trakt DB `updated_at` again
- Watchlist/list sync no longer rewrites that sort key or replaces catalog JSON with a list payload

## 2026-08-22 — Alert when you add a title to a list

- Adding a movie or show to Wishlist or a personal list (Set lists or Wishlist) creates an in-app **Added to a list** alert immediately
- Opt out under Preferences → Alerts → **Added to a list** (default on)

## 2026-08-22 — Android alert Progress stays one line

- Grouped **Show N alerts** no longer squeezes **Progress** onto two lines (`progre` / `ss`)
- **Progress** matches the height of **Mark read** and **Pin** on episode rows

## 2026-08-22 — Create and delete Trakt lists from Preferences

- Preferences → **Trakt lists** can **Create on Trakt** (private personal list) and **Delete** a list
- Both write to trakt.tv; Delete also clears local membership and Alerts/auto-select checkmarks for that list

## 2026-08-22 — Alerts pin, sort, type, and show groups

- **Pin** a show or movie on Alerts (website and Android) so all of that title’s alerts — including future episodes — stay above unpinned ones (the show, not one episode)
- **Newest first** / **Oldest first** time sort is remembered (app + web); pins still float to the top
- Poster badge is **Episode / Season / Streaming / Movie / Admin**; episode titles include **S3E5**
- **Grouped by show** (default) collapses a show’s episode alerts; **Show N alerts** expands them to indent and handle one by one
- **Progress** is on every show-linked alert (including Streaming). Watched episode alerts clear when you open Alerts

## 2026-08-20 — Wishlist vs personal lists (Help)

- Help documents Trakt’s Watchlist rule: the first movie play or **any one episode** removes the title from Wishlist. Use a personal list (e.g. TV Show Favs) for titles you want to keep on My Shows/Movies
- New Help topic **Wishlist vs lists**; linked from Getting started, Preferences, My movies/shows, Progress, and Alerts

## 2026-08-19 — Streaming alerts ignore TMDB channel renames

- **Now on …** alerts key on the service brand (e.g. Paramount Plus), not packaging strings like “Apple TV channel” / Premium / Essential
- Stops false alerts when TMDB renames or adds another channel listing for a service you already saw (e.g. Red Alert)

## 2026-08-19 — Choose which lists generate alerts

- Preferences → **Trakt lists** has an **Alerts** column. Default is **Wishlist only**, so park/archive lists stay quiet
- Check a personal list there if you still want release / streaming / episode alerts for those titles
- Global alert-type toggles (release, streaming, episodes) still apply on top

## 2026-08-18 — Shorter page copy; Help on each screen

- Dropped the gray intro under each heading. A **?** next to the title opens that screen’s Help page
- List pages use **Filter this page…** (not Search) so it is obvious they do not find new titles; nav **Search** is still Trakt-wide
- Confusing pills and buttons have tooltips (Matches only, Lists…, Hide read, Search actor, and similar)

## 2026-08-17 — Title-page Back returns to Search (and other lists)

- The in-app **← Back** on a movie/show title page goes to the page you opened it from (Search, My, Latest, Recs, Alerts), not always Latest movies/shows

## 2026-08-16 — Don’t put dropped shows back on Wishlist

- My Shows/Movies always check Trakt `last_activities` (the 2h cache TTL no longer skips that). Moving Silo / Daredevil / etc. off Wishlist onto a “stop watching” list on trakt.tv was invisible for hours; opening **Set lists** and Save then wrote the old ticks back to Trakt
- Unchecking Wishlist **or** a personal list (e.g. TV Show Favs) on Save always removes it on Trakt, even if the local row already said off — a later sync was putting those titles back on My Shows
- After an in-app list save, store `last_activities` so the next page load does not full-pull lists and re-import a lagging Trakt GET

## 2026-08-16 — Set Found on from Android lists

- My Shows, My Movies, and Search cards can set **Found on…** from the ⋮ menu (same picker as the website and the title page)
- List and Search JSON include `found_on_choices`; the app can also load them from `GET /api/v1/found-on/choices`

## 2026-08-16 — Compact alert cards

- Alerts put episode name and air date on the title line; movies show the release date (not “available on”)
- Also streaming sits above Found on / Plays on (those two share a row); older episode “Available on:” suffixes are hidden

## 2026-08-16 — Database backup in a private repo

- Live `instance/trakttv.db` is no longer part of the code repo. Backup with `push-db.bat` to the private `TraktTVShowsTracker-db` repo. The app path is unchanged.

## 2026-08-16 — Android movie and show title pages

- Tap a title on My Shows, My Movies, Search, or Alerts to open the same kind of page as the website: poster, overview, genres, streaming, Found on, actions, and cast
- Lists, rate, favorite, watched, Found on…, write review, and series progress work from that page; IMDb / Trailer / Homepage / Trakt open in the browser
- Cast **Titles** jumps to Search for that actor; **Favorite** is the same local favorite-actor toggle as Preferences

## 2026-08-16 — Actor lives in More filters (next to Year)

- Search, Latest, Rec, and My put **Actor** in **More filters** on the Year row so the toolbar stays one line
- List pages still jump to Search via **Search actor**; Search uses the same form as title / year / genres

## 2026-08-16 — Search Back uses the Trakt read cache

- Title and actor Search results are stored locally for the admin TTL (same as Recs / My)
- Browser Back (and repeating the same query) no longer re-hits Trakt; **Refresh from Trakt** on Search forces a new pull

## 2026-08-16 — Search movies/shows by actor

- Search accepts an actor name or a favorite-actor pick (plus optional title); results use the same hide-watched / lists / year / genre / type filters
- Latest, Rec, and My toolbars can jump to that Search; Cast and Preferences actor names have a **Titles** link

## 2026-08-15 — Android: remember filters; Found on opens the service

- The app no longer sends default My / Search / Alerts filters on first load (that was overwriting the saved website choices). Changing a filter still saves it for both app and web
- Availability (Upcoming / Theater / Streaming) is remembered the same way as status and List vs Newest aired
- **Found on** and streaming chips on the app are links, same as the website (title search when the service has one)

## 2026-08-15 — Found on on Android alerts and My cards

- Alert cards resolve Found on even for older rows that only stored the show name (no trakt id)
- My Shows / Search cards now show **Found on** the same way as the website

## 2026-08-15 — Android: last aired vs next episode

- Alert cards and My Shows use **Latest aired** for the episode that already aired; the upcoming one is labeled **Next:** with its date (same as the website)

## 2026-08-15 — Search year + genre filters

- Main Search (web + Android) has **Year** (`2018` or `2015-2020`) and multi-select **Genres** (match any). A title is still required; filters narrow Trakt hits locally
- My / Latest / Rec hide the same filters under **More filters** so they do not take space until needed; year/genre can stand alone there
- Choices are remembered per page like other view filters

## 2026-08-15 — Newest aired: among pins, still newest episode/release first

- Pin only lifts titles above unpinned ones. Two pinned shows (or movies) now sort by last aired / release date, not by who was pinned last

## 2026-08-15 — Newest aired sort matches pin + latest episode/release

- **Newest aired** is newest-first (shows: last episode air date; movies: release date) with pins still on top — same on the website and Android
- Caught-up shows stay in that view; they used to disappear, which made the sort look broken
- Switching List ↔ Newest aired reloads from the server; the Android app no longer sends `display=list` on first load (that overwrote the saved view and could race the tap)

## 2026-08-14 — GitHub screenshots

- README (and Android README) show My Shows, Progress, Recommended Movies, Alerts, and the Android My Shows screen

## 2026-08-14 — Non-commercial license

- Repository is licensed under PolyForm Noncommercial 1.0.0 (copyright Nir Melamoud). Commercial use needs written permission.

## 2026-08-14 — Android launcher icon

- Home-screen icon is the TV + radar mark instead of the placeholder T

## 2026-08-14 — Android: Alerts update after Progress; pull-to-refresh

- Marking an episode or season watched on Progress reloads Alerts (and the unread badge) as soon as you go back — the list no longer stays stale until you kill the app
- Every screen can pull down to refresh, or tap the refresh icon. That reloads from the TV Tracker server, not a full Trakt pull

## 2026-08-14 — Found on on alert cards

- Alerts (website and Android) show **Found on** from the title, plus labeled Streaming / Plays on your services — same as My / title pages

## 2026-08-13 — Android cards and filters compacted

- My / Search filters are dropdowns with checkmarks (one button each) instead of chip rows
- Title cards keep **Progress** and **Watch**; pin / lists / rate / favorite live in the ⋮ menu

## 2026-08-13 — Android app (My / Search / Alerts / Progress)

- Native Kotlin client in `android/` talks to `https://tvtracker.melamoud.com:8300` the same way AudioBooks Review does (HTTPS, bundled cert, cookie session)
- Login is Trakt OAuth in a Custom Tab, then a one-time token (`tvtracker://oauth`) becomes a Flask session
- `/api/v1` JSON for My movies/shows, Search, Progress, Alerts, and the existing list/watch/rate/favorite writes
- Latest and Recommended screens are not in this build

## 2026-08-13 — Trakt call log (source + user)

- Every cache object decision is logged as `Cache user_media hit user=friend calls=0 source=http GET /my/shows` (also `probe` / `fetch` with `calls=` for Trakt HTTP count)
- Scheduler catalog sync, alerts, and progress jobs log the same way (`reason=scheduler` / `alerts` / `job`) so page-load hits are not mistaken for “Trakt was never called”
- HTTP 429 / 4xx are still logged as warnings; successful per-request Trakt calls are not
- Admins can watch this live from **Admin → Trakt cache log**

## 2026-08-13 — Cache-first Trakt reads

- Page loads (including browser Back) read local SQLite for watchlist, lists, calendar, progress, recommendations, and Search results
- Trakt is contacted when that **object** is older than the admin TTL (default 2 hours, **Admin → Scheduler**), after **Refresh from Trakt**, or when an in-app write could not update the local object
- Progress / My / Alerts share one show-progress cache — marking an episode watched updates card counts and alert cleanup without a follow-up Trakt GET
- In-app writes no longer probe `/sync/last_activities`; changes made only on trakt.tv appear at the next TTL expiry or manual refresh

## 2026-08-13 — Alerts auto-read when you watch

- On each alert refresh, unread **movie release/streaming** alerts mark read if the movie is watched
- Unread **episode** alerts mark read when that episode is watched on Trakt; **season** alerts when every episode in the drop is watched
- Clicking **Watch** (Progress), **Mark season watched**, or **Mark watched** in the app also marks matching alerts read immediately

## 2026-08-13 — Progress drawer survives Trakt rate limits

- List membership sync no longer fetches seasons for every personal-list show (that loop kept calling Trakt after HTTP 429 and starved Progress)
- Remaining batch work (list items, title backfill) stops on the first 429
- Short burst 429s retry once; quota 429s fail fast instead of blocking the worker
- Progress panel returns 429 with a **Retry** button instead of a 502 traceback

## 2026-08-12 — Trakt link on every title card

- Latest / Recommended / Search / My cards now include a **Trakt** button (same as title detail), next to IMDb / Trailer

## 2026-08-12 — Search: hide watched / list titles by default

- Search filters: **Not watched** and **Not in lists** (Wishlist + personal lists), both on by default
- Choices remembered like Latest / My; **Show watched** / **In lists** to include them again
- **Movies** / **Shows** are toggle pills on the same filter row (both on by default) instead of a dropdown

## 2026-08-12 — Cast + favorite actors

- Title detail shows Trakt cast (main few, expand for all) with local **☆ Favorite** per actor
- Favorite actors managed in Preferences
- Cast headshots: one TMDB credits call per title; each person image cached once under `instance/actor_cache` and reused
- Ready for a future alert/highlight on new titles featuring your actors (not built yet)

## 2026-08-12 — Show catch-up is dynamic (no stalled 100% alerts)

- Alerts treat a show as finished only from Progress episode counts (or a Progress-stamped 100%), not a bare cached `progress_percent=100`
- Episode calendar alerts still run for watchlist/watched shows so a new season is not skipped by stale catch-up
- Partial same-day drops (some episodes aired, more later) alert per episode, not as a full-season drop
- **Mark series watched** / show Watch no longer invents local show `progress_percent=100` — % comes from Progress aired/completed

## 2026-08-12 — Fix alerts scheduler boot + 4h EST clock

- Scheduler now starts inside an app context (was silently failing since Aug 9: “Working outside of application context”)
- Media alerts default: every **4 hours at :00 America/New_York** (12am/4am/8am/12pm/4pm/8pm) — no run 2 minutes after restart
- Admins can force **Run alert check now** from Admin, Scheduler, or the Alerts page
- Alert job logs under the `app` logger so runs show up in `logs/app.log`

## 2026-08-11 — Found on dialog: Search per service

- **Found on…** dialog: each service row has a **Search** link that opens that site for the title (same URLs as chips) without selecting/saving first

## 2026-08-11 — Disney+ chips use Google site search

- Disney+ no longer deep-links to `disneyplus.com/search` (404); **Found on** / **Plays on** open a Google `site:disneyplus.com` title search instead

## 2026-08-11 — Progress air dates readable + trust Trakt aired flag

- Progress episode rows show the full air date (no ellipsis); blue bar = not aired yet, not a queue
- When Trakt progress already counts an episode as aired, Progress trusts that over a still-future `first_aired` timestamp
- Alerts: **Hide read** filter (default on, remembered) to cut clutter

## 2026-08-10 — Set lists checkboxes match membership only

- After **Remove from all lists**, reopening Set lists stays empty (Auto-select defaults are only via **Apply my defaults**, not re-applied on open)

## 2026-08-10 — Set lists dialog clarifies membership

- Renamed **Add to lists…** to **Set lists…** (add, update, and clear)
- Checkboxes show **actual membership** when already on a list; Auto-select defaults only for first-time add
- Dialog adds status line, **Apply my defaults**, and **Remove from all lists**

## 2026-08-10 — My Shows/Movies are list-scoped only

- **Watched / Both / Unwatched** are status filters inside the selected **Lists…** — watch history alone no longer puts a title on My shows/movies

## 2026-08-10 — Found on chips link to services

- **Found on** and **Plays on your services** chips open the service in a new tab (title search for Netflix/Prime/etc.)
- Custom services support a **Search template** in Preferences (`<title>` placeholder, e.g. `https://toflx.com/search?q=<title>`)

## 2026-08-10 — Episode ratings + Trakt reviews

- Progress panel: each episode has **Watch** plus **Rate / Review** (dialog with rating, review text, optional mark-watched — one Save)
- Dialog **lazy-loads** your existing Trakt rating + comment for that episode (and updates the comment in place when you already have one)
- Progress list load does not fetch all episode ratings up front
- Movie/show **title detail** only: **Write review…** posts/updates a Trakt comment with optional spoiler flag (min. 5 words)

## 2026-08-09 — Global loading overlay during refresh and navigation

- A full-page **loading overlay** with a spinner now covers the screen whenever a server action is in progress or a page is leaving
- Applies to **Refresh from Trakt**, **Load older Trakt page**, all `[data-action]` buttons (watchlist, watched, pin, favorite, review markers, etc.), form submissions, and normal page navigation
- The overlay dims the page and blocks further clicks, preventing accidental double-actions while Trakt calls are in flight
- Disabled buttons are now visually muted so it’s obvious a click was already registered

## 2026-08-07 — Admin scheduler controls

- New **Admin → Scheduler** page lets admins change background sync schedules without editing `.env` or restarting the server
- Catalog sync and media alerts can each run on an **interval** (every N minutes/hours) or **daily at a specific time** (e.g. `08:00` and `20:00`)
- Jobs can be individually enabled/disabled from the UI; saved settings apply immediately to the running scheduler
- The first interval-based media alerts run after boot still respects the `ALERTS_STARTUP_DELAY_SECONDS` delay; cron schedules and later UI changes are unaffected
- Settings are stored in the new `scheduler_config` table; env values are only used as defaults on the first app start
- Manual **Run alert check now** and **Reset to defaults** buttons are on the same page

## 2026-08-07 — My Shows renders from cache only (instant pages)

- My Shows/Movies pages no longer call Trakt for episode/progress data — the **Newest aired** view used to fire 10+ per-show API calls *while rendering*, taking 1–3 minutes whenever progress or last-aired data was stale. Both the newest-aired branch and the list view's per-page progress fill are gone
- The periodic media job (every `ALERTS_INTERVAL_HOURS`, default 6h) now maintains that cache: last-aired dates are derived for free from the My-calendar rows (window widened from 4 days to **33 days back / 33 days ahead** — same job, 2 calls instead of 1), list-only shows the calendar never covers get a sequential per-show seed, and progress refreshes for every show not known finished
- Throttle-aware: if the calendar fetch gets a 429, the whole per-show phase is skipped for that run; a 429 mid-seed stops the loop immediately. Nothing blocks a page either way
- Shows added on trakt.tv get seeded when the membership sync discovers them (bounded to a few per page load — a big list import can't slow a request; the job finishes the rest)
- **Refresh from Trakt** on My pages now queues a one-off background cycle (alerts + cache) instead of doing it inline; flash tells you to check back in a minute
- Show cards now append the **next episode's air date** (`Next: S02E01 — title · 2026-08-12`) from the cached calendar, and unwatched shows with an upcoming premiere get a Next line even without progress data

## 2026-08-07 — Alert runs back off under Trakt rate limits

- A 429 on the bulk calendar call no longer triggers per-show episode scans for every list-only show — that turned one throttle response into ~15 extra doomed calls. The run now skips fallbacks when throttled and catches up on the next run (the 3-day grace window means no episode is missed)
- A 429 mid-fallback stops the remaining per-show scans immediately
- Alert runs fetch only the shows calendar; the movies calendar was fetched on every run but never used by alerts

## 2026-08-07 — Fix duplicate show alerts (release + episode)

- Every new episode used to fire **two** alerts: "New episode" and "Released". Root cause: calendar sync stamped the *episode's* air date onto the show's `released_at`, and the date-keyed release payload then re-fired per episode. Show rows now only ever take their real premiere date (item-level episode dates ignored; `released_at` never moves later — existing polluted rows self-heal on the next sync)
- Shows no longer get release-day alerts at all: the S01E01 episode alert already announces a premiere, and full-season drops get the season alert. Movies keep **release-day** and **new-streaming** alerts unchanged
- Alerts page fallback button renamed **Open → View**; Preferences label clarified to "Movie release date"

## 2026-08-07 — Alerts page redesign

- Alert cards now show the poster, a linked title, a colored type tag (New episode / Season out / Released / Now streaming), and the episode line `S#E# — episode title · aired date`
- Streaming providers render as live tags (teal = on your services) instead of being baked into the message text; notifications now store `media_type`/`trakt_id` (auto-migrated) to power this
- Episode/season alerts get a **Progress** button that opens the progress side panel in place (previously "Open" navigated away to the full progress page); **Details** links to the title page

## 2026-08-07 — Episode alerts actually fire

- The alerts job was interval-only (every 12h) with no startup run, so frequent restarts meant it never ran; it now runs once ~2 minutes after boot, then every `ALERTS_INTERVAL_HOURS` (default 6h)
- Episode detection is **calendar-driven**: one bulk `/calendars/my` call per run covers every watchlisted or in-progress show for the whole 3-day grace window — no per-show scan queue, no rotation; newly added shows alert on the very next run
- List-only shows the calendar cannot cover (never watched, not watchlisted) fall back to a per-show Trakt fetch; suspected full-season drops confirm with a single extra call
- First-ever scan of a show now still alerts episodes/seasons aired within the 3-day grace window instead of swallowing them into the baseline
- Fixed Newest-aired refresh crashing with `'NoneType' object has no attribute 'id'` (login proxy was read inside worker threads)

## 2026-08-07 — Pin fix in Newest aired view

- **Pinned** titles sort at the top again in the My movies/shows **Newest aired** view; the mode used to ignore pins and sort purely by aired/release date

## 2026-08-07 — Latest movies/shows: hide list titles + stale-sort fix

- Latest movies/shows now default to **Hide list titles** (titles already on personal Trakt lists are hidden)
- Toggle **Show list titles** in the toolbar to see them again; choice is remembered per view
- Fixed `trakt_listed_at` sort key so catalog updates use the real Trakt `updated_at` instead of getting stuck on future release dates
- One-time startup migration repairs existing rows whose `trakt_listed_at` was set to a future release date

## 2026-08-06 — My Shows/Movies: Newest aired view

- New **Newest aired** view (beside List / Weekly / Daily / Monthly)
- Shows are sorted by the air date of their most recently aired episode (newest first)
- Movies are sorted by release date
- Titles whose latest episode / release is in the future are hidden
- Per-episode data is fetched from Trakt once and cached in `user_media_state.last_episode_aired_at`

## 2026-08-06 — Personal-list tags on all title cards

- Detail page, Latest, Search, and Recommendations now show personal-list tags (not just `Watchlist`)
- My Shows/Movies already showed personal-list tags; this fills the gap everywhere else
- Tag name comes from cached Trakt personal list names; missing list names default to "List"

## 2026-08-06 — My movies/shows calendar view

- **View: List / Weekly / Daily / Monthly** pills on My movies and My shows — Trakt-style calendar of episode air dates (shows) and movie releases from `/calendars/my`, filtered to the current Lists… / Watched selection
- Entries click through to the title detail page; calendar mode is remembered per view
- Calendar entries cached in `user_calendar_events`; failed Trakt fetches never blank the calendar

## 2026-08-06 — My lists sync / title search cache fixes

- In-app watchlist / list / watched / rating / favorite writes only advance matching Trakt activity fingerprint keys (no longer stamps unrelated remote watchlist/list adds as already synced)
- Failed watchlist/watched/list pulls do not advance the fingerprint (cache stays stale until a successful sync)
- My movies/shows title + availability filters backfill missing `CachedMedia` for the filtered set before applying `q=` / `avail=`

## 2026-08-06 — Ratings + favorites

- **Rate…** (1–10) and **Favorite / Unfavorite** on My, Latest, Recommended, Search, and title detail — syncs to Trakt like watchlist/watched
- Tags show current rating and Favorite; Refresh / auto-sync pulls `/sync/ratings` and `/sync/favorites`

## 2026-08-06 — Availability chips + filters

- Under-poster chips: **Upcoming** (>30 days out), **Theater window** (±30 days), **Streaming** / On your services
- Filter pills on My movies/shows, Latest, and Recommended (`avail=`)

## 2026-08-06 — Series progress side panel

- **Progress** / **Series progress** opens a right-hand drawer instead of leaving the page (My shows, Search, show detail)
- Episode/season watch actions refresh the panel in place; closing after edits reloads the list underneath

## 2026-08-05 — System-wide search

- Nav **Search** page: Trakt exact + broad title search with Latest-style cards (Add to lists / Watched / streaming)
- In-list **q** search on My movies/shows, Latest, and Recommended (full filtered set, not remembered)

## 2026-08-05 — Add to lists: clear-all remove fix

- Uncheck all lists + Save reliably removes Wishlist / personal-list membership (no longer re-paginates every Trakt list on save or dialog open)
- After list writes, refresh activities fingerprint so reload does not immediately full-sync (avoids 2nd-title rate-limit / hang)

## 2026-08-05 — My movies/shows: pin to top

- **Pin / Unpin** on My movies & My shows — local-only; pinned titles sort above everything else

## 2026-08-05 — My movies/shows: auto cache invalidation

- Opening My pages checks Trakt `/sync/last_activities` and re-syncs watchlist/watched/lists when they changed (no manual Refresh required for Trakt.tv edits)
- Latest + Recs also run that user-state check so Hide watched / wishlist tags stay accurate
- **Refresh from Trakt** remains as a force full pull

## 2026-08-05 — My movies/shows: streaming lines on cards

- My movies & My shows cards show **Streaming** / **Plays on your services** like Latest (TMDB providers)

## 2026-08-05 — My movies: Unwatched filter

- **Unwatched** pill on My movies — selected-list titles not marked watched

## 2026-08-05 — Remember screen filters per user

- Page size, watched/unwatched, Latest/Rec toggles, and My-list selection persist per user
- Returning via the nav (no query string) restores the last settings for that screen

## 2026-08-05 — My Shows cards: x/y watched + next episode

- Each show card shows episode counts and next-up (loaded for the current page only, cached ~12h)
- Full **Refresh from Trakt** still skips per-show progress (stays fast)

## 2026-08-05 — My Shows: Unwatched episodes excludes finished

- **Unwatched episodes** no longer keeps fully watched list titles (e.g. The Boys at 100%)
- Progress page writes real regular-season % into the local cache for that filter
- Refresh no longer invents `progress_percent=100` from play count alone

## 2026-08-05 — Guard whole-show Mark watched; season unwatch

- **Mark watched** / **Unwatch** on lists now confirm first; for shows they warn that *all* seasons go to (or leave) history
- Progress page: **Unwatch season** clears one season’s history without touching the rest
- Clarified that Refresh from Trakt is read-only (never writes history)

## 2026-08-05 — Series progress: mark season/series watched

- **Mark season watched** / **Mark series watched** on the progress page (Trakt history)
- Next-up row layout fixed so episode titles aren’t cramped beside Watch
- Season mark button sits outside the accordion so clicks reach the handler

## 2026-08-04 — Auto collection alerts

- Automatic in-app alerts for Wishlist + personal-list titles (release day, new streaming service, episode / full-season drop)
- Admin alert on a new user’s first login
- `AlertEvent` dedup/baselines; Preferences toggles per alert type
- Removed opt-in “Alert when streaming” button; Alerts page: mark read/unread, hide Mark-all when none unread
- Help: Alerts topic; Streaming vs Found on kept separate

## 2026-08-04 — My movies/shows: sort + no auto full-sync

- Sort by in-progress, then `last_watched_at` (newest first); never-started last
- Opening My pages uses local cache only; **Refresh from Trakt** does the slow full pull
- Watchlist fetch via `/users/me/watchlist/{type}/{sort_by}/{sort_how}` (`added/desc`)

## 2026-08-04 — Add to lists (Wishlist + personal Trakt lists)

- Replaced Add/Remove watchlist with **Add to lists…** multi-select (Wishlist first, then personal lists)
- Preferences: **Show in menu** vs **Auto-select** (Wishlist always shown; auto-select optional)
- My movies/shows: **Lists…** checklist filter (same prefs), paged 10/50/100 (current page only)
- Caches personal-list membership; syncs to Trakt watchlist + `/users/me/lists/…/items`

## 2026-08-04 — Trakt recommendations pages

- **Rec movies / Rec shows** — personalized Trakt `/recommendations` feed (same source as Trakt.tv)
- Genre category tabs from Preferences; hide wishlist / watched; “On my services” filter
- Clear **Plays on your services** highlight for owned streaming services (TMDB overlap)
- Purple genre/keyword match tags + Add to wishlist
- **Hide recommendation** (Trakt Not interested) removes a title from future picks
- Help docs + tests

## 2026-08-04 — Series progress specials vs watched counts

- Progress header counts / next-up ignore season 0 specials so finished season 1 no longer looks like “0 watched”
- Specials listed at the bottom; mark-watched fails on Trakt silent `added.episodes=0` no-ops

## 2026-08-02 — Latest lazy sync + numbered pager

- Removed hard 2-page Latest sync cap; first load pulls newest pages only (lazy older pages — avoids Trakt 429)  
- Cursor repair + seed oldest window page when cache is stuck on a single day  
- Numbered pager `< 1 2 3 … N >` on Latest (top and bottom); page count grows as older updates load  
- My lists: full Trakt watchlist/watched pagination (was truncating at ~10)  
- Note: Trakt `/updates` volume can be huge in one day — may redesign Latest if that stays painful  

## 2026-08-02 — Preference match = genres + keywords only

- Purple **Preference match** no longer includes owned streaming services (too many false positives)
- Help: Preferences page clarifies streaming is for Found-on / release alerts only

## 2026-08-02 — Phase II polish

- Latest: read-only **Streaming:** (TMDB); removed Found-on from Latest  
- My lists: multi-select Found-on with provider highlights; watchlist↔watched; default Wishlist  
- Local poster cache (Trakt forbids CDN hotlinking); detail/list enrich from `extended=full`  
- Admin: **Run release check now**; release-alert unit test  
- Help/docs + `docs/DEPLOYMENT.md` for tvtracker.melamoud.com  

## 2026-08-02 — Reverted Latest to Trakt DB updates (not release calendar)

- User intent is **Trakt DB add/change time**, not coming-soon releases — restored `/movies|/shows/updates`
- Kept hide-watched default + docs that Trakt has no separate `created_at`

## 2026-08-02 — Prefs custom services + help for 30-day limit

- Fixed saving/display of user custom streaming services (URL field no longer blocks submit; customs listed with remove)
- Documented Trakt ~30-day updates API limitation in Help / architecture

## 2026-08-02 — Catalog sync fix

- Trakt `/movies|/shows/updates` returns `[]` if `start_date` is older than ~29 days; sync now clamps the window
- Updates are oldest-first; sync now reads the **last** pages so “Latest” shows the newest Trakt activity
- Fixed Jinja typo on latest media overview truncation
- Login uses Trakt `ids.uuid` / username (numeric `ids.trakt` is often absent on `/users/settings`)

## 2026-08-02 — Initial scaffold (Phase 1)

- Created Flask + SQLite application mirroring AudioBooksReview patterns
- Trakt OAuth login; admin bootstrap via `ADMIN_TRAKT_USERNAMES`
- Latest movies/shows catalog with preference highlights, watchlist/watched actions, review markers
- User preferences (streaming services, genres, keywords) + custom service suggestions
- My movies / my shows filters; series progress with episode write-back
- TMDB watch-provider cache (US) + local “found on” labels + in-app release alerts
- Admin user management (disable, revoke sessions, delete local data, promote/demote)
- Help system (`docs/help/user|admin`), README, setup/architecture docs
- `run.bat` / `stop.bat` / `scripts/*`, pytest suite with mocked Trakt
- Git repository initialized (GitHub remote: create `melamoud/TraktTVShowsTracker` when `gh` is available)
