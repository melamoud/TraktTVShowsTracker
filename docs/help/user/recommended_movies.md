# Recommended movies

Personalized movie picks from Trakt — the same Recommendations feed as on Trakt.tv.

The nav badge is **matches / remaining** (e.g. `3/12`): purple preference matches over cached recs after hide watched, hide wishlist / titles already on your lists, hidden genres, skips, and **Hide recommendation**. Genre tabs, Matches only, availability chips, and title search do not change the badge. **Skip** and **Hide recommendation** update it, including when that was the last title on the page. If recommendations have not been cached yet, or nothing is left in the pile, the badge is hidden.

## Source

Uses Trakt’s `/recommendations/movies` API (requires your Trakt login). Results are ordered by Trakt’s recommendation ranking.

## Categories

Genre tabs come from **your Preferences genres** (plus **All**). Selecting a genre asks Trakt for recommendations filtered to that genre slug (same idea as Trakt.tv category browsing).

## Filters

- **Hide list titles** (default on) — drop titles already on your Wishlist or any personal list  
- **Hide watched** (default on) — drop titles you’ve already watched  
- **On my services** — keep only titles TMDB lists on a streaming service you marked in Preferences  
- **Matches only** — purple preference matches only (a genre, a keyword, or a favorite actor in the saved cast)  
- Hidden genres from Preferences are always dropped (even with Matches only off)  
- **10 / 50 / 100** per page  
- **Filter titles…** — as you type, keep recommendations whose title contains that text, across every page (not remembered)
- **More filters** — year range, actor (jumps to Search), and genres (any selected); remembered for this page. **Hide these countries** in Preferences drops those titles here, same as hidden genres
- **Upcoming / Theater window / Streaming** — same availability chips/filters as My / Latest

The recommendation list is refreshed in the background on the admin **Trakt read cache** interval (default every 2 hours; set it to 24 for daily). Opening this page uses that local copy. Trakt is called on open only when the copy is older than that interval, or when you click **Refresh**. The nav badge is that same warmed list. Adding a title to a list or marking it watched updates the badge on the next load. **Refresh** reloads Trakt and the badge together. Wishlist/watched **tags** always come from the same local title state as My / Latest, so a watch on another screen shows up here immediately.

## Highlights

- **Purple** tags — which of your genres/keywords matched (same as Latest)
- **Favorite actors** — names under the **Match** line when the cast includes one of yours; no line otherwise. Cast for the titles on this page is downloaded once if it is not already saved  
- **Plays on your services** — teal highlight for services you own that list the title (needs `TMDB_API_KEY`)  
- **Found on** / **Found on…** — same local labels as My / Search; **Search** in the picker opens that service for the title  
- **Log** — the same list checkboxes as **Set lists…** (including **Apply my defaults** and **Remove from all lists**), plus mark watched and a rating. The card stays until you save. **Set lists…** itself is unchanged
- **Set lists…** — multi-select Wishlist + your Trakt personal lists (hide unused lists under Preferences)  
- **Rate…** / **Favorite** — same Trakt rating and favorites as on trakt.tv  
- **Skip** — removes this title from Recommended in this app only. Similar titles can still appear. It does not add a list and does not tell Trakt “Not interested”
- **Hide recommendation** — same as Trakt.tv “Not interested”; removes it from future Trakt recommendations  

Set services and genres under Preferences for the best experience.
