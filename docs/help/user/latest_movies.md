# Latest movies

Shows titles recently **added or changed in Trakt’s database**, newest Trakt activity first.

The nav badge is **matches / unreviewed** (e.g. `3/12`): purple preference matches over the remaining Latest pile. It follows hide watched, hide list titles, not interested, hidden genres, recent years, and the review marker (only titles *above* the marker that you have not already reviewed). It does **not** shrink when you toggle All titles, genre/keyword filters, availability chips, or title search. **Reviewed older than this** and **Hide recommendation** update it, and it hides when nothing unreviewed is left.

## Matches only + recent years (defaults)

Trakt can add **hundreds of updates per day**, and most are **metadata edits on old titles** — Trakt has **no** “first inserted” flag.

By default Latest applies two local filters:

1. **Recent years** — keep production year ≥ this year (or ≥ last year in Jan–Jun). Toggle **Include older years** to see classics that just got a DB edit.  
2. **Matches only** — purple preference matches (a genre, a keyword, or a favorite actor in the saved cast). Toggle **All titles** for the unfiltered (but still year-filtered) feed. **Hide these genres** in Preferences still applies on All titles.  
3. **Hide list titles** — hides titles already saved to your personal Trakt lists (e.g., “TV Show Favs”) so Latest only surfaces new discoveries. Toggle **Show list titles** to see them again.  
4. **Hiding not interested** — hides titles you marked **Hide recommendation** (Trakt “Not interested”), here or on Trakt.tv. The list is read from Trakt at most once per Trakt read-cache window (default 2 hours); a hide from this app or the Android app counts right away. Toggle **Show not interested** to see them again.  

Without genres/keywords, Matches only is empty — use the setup wizard / Preferences, or All titles.

**Filter titles…** filters the loaded Latest cache as you type (after your year / match / watched filters), across every page, by title. **More filters** adds year, actor (jumps to Search), and genres. **Hide these countries** in Preferences drops those titles here, same as hidden genres. For Trakt-wide search, use nav **Search**.

**Upcoming / Theater window / Streaming** chips and filter pills use public release date (±30 / >30 days) and TMDB streaming lists.

## Source

Uses Trakt’s official `/movies/updates` API — the closest public feed to “what just showed up / changed in Trakt’s DB”.

**Important:** Trakt does **not** expose a separate “first inserted into Trakt” timestamp. The same feed includes:

- brand-new titles entering Trakt’s DB, and  
- older titles when Trakt later edits their metadata  

Your **review marker** uses this Trakt DB activity time (not theatrical release date). Unreleased titles must not jump to the top of Latest just because their cinema date is in the future.

This is **not** the public release / “coming soon” calendar.

## How sync works

1. **First time** / **Refresh**: light pagination probe (`limit=100`, no extended), then **one newest** Trakt `/updates` page with `extended=full` (genres/overview for Matches-only).  
2. **Later visits**: uses your local catalog cache. A background job reloads the newest page on the admin **Trakt read cache** interval (default every 2 hours). Opening the page refreshes from Trakt only when that copy is older than the interval. It does not call Trakt again to fill runtime or download poster files; a poster URL already stored on the title is shown as-is.  
3. **Older pages**: loaded **only** when you click **Load older Trakt page** — never invent empty UI pages.  
4. **Hide watched**: uses the same local watched/wishlist cache as My pages (hourly catalog job, **Set lists**, or **Refresh from Trakt** — not on every click).  

The review marker only **dims** titles already in cache; it is not a sync depth target anymore. A title you already passed stays reviewed when a later Trakt edit lifts it back above the marker — see [Review markers](review_markers).

Trakt’s `/updates` API **cannot** filter by genre/keyword server-side. Matches-only filters locally after each page is cached (genres/overview come from `extended=full`).

## Features

- **Matches only / Show all**  
- **10 / 50 / 100** per page. Opening the page or changing a filter builds cards only for that page. Latest shows, Recommendations, and Search do the same (Search is 20 per page). My movies and My shows already loaded one page  
- **Hide watched** on by default  
- **Hide list titles** on by default (personal Trakt lists)  
- **Hiding not interested** on by default (titles you hid from Trakt recommendations)  
- Preference highlights (genres/keywords only), **Log** (the same list checkboxes as **Set lists…**, plus mark watched and a rating, saved together so the card stays until you are done), **Set lists…** / watched, **Rate…** / **Favorite**, review marker (set / clear), **Found on…**, **Hide recommendation**  
- Open a title for the full page; **← Back** returns here (not always to another Latest view)  
- Poster, description, country, genres, and scores when known: a star with the Trakt percent, and the IMDb score. A title with neither does not get a blank line
- **Favorite actors** — when this title’s cast includes someone you starred, their names appear under the **Match** line (purple). No extra line when none of them are in the cast. Cast for the titles on this page is downloaded once if it is not already saved, then kept  
- **Streaming:** read-only TMDB/JustWatch list (needs free `TMDB_API_KEY`)  
- **Hide recommendation:** sends Trakt a “Not interested” for this title; it disappears from future Trakt recommendations, and from Latest while **Hiding not interested** is on  

Filter and page-size choices are remembered for your account when you leave and return.

Collection alerts (release day, new streaming, episodes) are automatic for Wishlist / list titles — see [Alerts](release_alerts). **Found on** chips and **Found on…** work here the same as on My / Search (local labels; Search in the picker opens the service for that title).

## Sync window

Trakt only returns about the **last 29–30 days** of DB updates. Older change history cannot be re-pulled. Titles already saved locally stay in this app.

Trakt can record **thousands** of DB updates in a single day, so the first pages may all show today’s date when you use **Show all**. Prefer **Matches only** for day-to-day review.
