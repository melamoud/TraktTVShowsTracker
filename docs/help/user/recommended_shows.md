# Recommended shows

Personalized series picks from Trakt — the same Recommendations feed as on Trakt.tv.

The nav badge is **matches / remaining**, the same remaining cached pile as [Recommended movies](recommended_movies). **Skip** and **Hide recommendation** update it, including when that was the last title on the page. It stays hidden until this account has a recommendations cache, and it hides again when nothing is left in the pile.

## Source

Uses Trakt’s `/recommendations/shows` API (requires your Trakt login).

## Categories

Genre tabs come from **your Preferences genres** (plus **All**). Selecting a genre filters Trakt recommendations to that category.

## Filters

- **Hide list titles** (default on) — Wishlist or any personal list
- **Skip** — this title only, in this app. Similar shows can still appear. Not a list, and not Trakt “Not interested”  
- **Hide watched** (default on)  
- **On my services** — only titles available on services you marked in Preferences  
- **Matches only** — purple preference matches  
- Hidden genres from Preferences are always dropped  
- **10 / 50 / 100** per page  
- **Filter titles…** — as you type, keep recommendations whose title contains that text, across every page  
- **More filters** — year range, actor (jumps to Search), and genres (any selected). Countries are hidden from Preferences, same as hidden genres

## Highlights

- Purple genre/keyword match tags  
- **Plays on your services** teal callout when TMDB lists one of your services  
- **Found on** / **Found on…** — same local labels as My / Search  
- **Log** — the same list checkboxes as **Set lists…**, plus mark watched and a rating, saved together so the card stays until you are done
- **Set lists…** — Wishlist + personal Trakt lists (multi-select)  
- **Rate…** / **Favorite** — same Trakt rating and favorites as on trakt.tv  
- **Skip** — removes this show from Recommended here only
- **Hide recommendation** — Trakt “Not interested”; drops it from future picks  

See also Help → Recommended movies for the shared workflow. The list is refreshed in the background on the admin Trakt read-cache interval (default every 2 hours). Opening this page uses that copy and calls Trakt only when it is older than that interval, or when you click **Refresh**. Watched/list tags come from the same local title state as My / Latest.
