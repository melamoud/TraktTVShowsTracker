# My movies

Movies on your Trakt **Wishlist** and **personal lists** (the ones you show in Preferences), with local metadata (poster, description, genres). Watch history alone does **not** put a title here. When the cast includes a favorite actor, the card lists those names; cards without one do not add a blank line. Cast for the titles on this page is downloaded once if it is not already saved.

**Trakt Watchlist warning:** marking a movie watched **removes it from Wishlist**. Keep titles you still want on My movies on a **personal list**. Details: [Wishlist vs lists](wishlist).

Opening this page uses a local cache. **Watchlist and personal-list membership** are SQLite on load. The hourly catalog job and the screen-cache job (admin **Trakt read cache** interval, default 2 hours) check Trakt `last_activities` when that copy is stale, so a move on trakt.tv shows up without this page waiting on Trakt. **Refresh from Trakt** and **Set lists** still pull immediately. Progress-style objects use that same interval. Watch / rate / list actions in this app update the same local rows that Latest, Recs, and Alerts read. Sorted by in-progress first, then most recently watched; not-started titles last.

## Filters

- **Lists…** — which Wishlist / personal lists to include (same checklist style as Set lists)
- **Watched** — among those lists, watched titles only  
- **Both** — every title on the selected lists (watched and not)  
- **Unwatched** — among those lists, titles that are not watched yet
- **No Found on** — only titles that do not have **Found on** yet, so you can set it. Remembered. Covers every page.
- **Filter titles…** — as you type, keeps titles whose name contains that text, across every page (backfills missing local titles first; not remembered; see [Search](search) for Trakt-wide search)
- **More filters** — year (`2018` or `2015-2020`), actor (jumps to Search), and genres (any selected). To drop a country (for example India) from Latest and Recommendations, use Preferences → **Hide these countries**. The country name appears on the card when Trakt has it
- **View: List / Newest aired / Weekly / Daily / Monthly** — switch to a **Newest aired** sort (movies sorted by release date, newest released first, future releases hidden; pins stay on top) or a Trakt-style **calendar** of upcoming releases limited to your current **Lists…** selection and status filter; click an entry to open the title. Mode is remembered.
- **Upcoming / Theater window / Streaming** — release & streaming availability (chips under the poster). Theater = public release within ±30 days; Upcoming = more than 30 days out; Streaming = TMDB lists a subscription/free vendor. Remembered like status and view.

## Paging

Long lists are paged (10 / 50 / 100 per page, same as Latest). Only the current page of titles is loaded and enriched.

**Print / PDF** opens every title for the current filters (all pages, including the title box and More filters) in a print view. In the browser print dialog, choose **Save as PDF**. Weekly, daily, and monthly print the calendar you are looking at.

Filter choices and page size are remembered for your account when you leave and come back.

## Actions

- **Pin / Unpin** — keep a title in the pinned group at the top (local only). In **Newest aired**, pins still sort by release date among themselves
- **Set lists…** — set Wishlist + Trakt personal list membership (checkboxes = actual membership; **Apply my defaults** / **Remove from all lists**)
- **Rate…** — set or clear a 1–10 Trakt rating (same as trakt.tv)

Open the title page for **Write review…** (posts a Trakt comment; optional spoiler). Episode reviews are only in the Progress panel for shows. The Android app also has **Feedback** on the movie card and the title page: a 1–10 rating and an optional review, saved together.
- **Favorite / Unfavorite** — add or remove from Trakt favorites
- **Mark watched / Unwatch** — syncs to Trakt (**Unwatch** asks for confirmation first)
- **Streaming** / **Plays on your services** — TMDB availability (same as Latest); highlighted when it matches services in Preferences  
- **Found on…** — multi-select where *you* found it (local only; see [Streaming](streaming)). Each row has **Search** to open that service for the title without saving first.
- Open the title for full detail, IMDb, Trakt, trailer

List membership ↔ watched works both ways (mark watched from a list, or put a watched title onto lists).
