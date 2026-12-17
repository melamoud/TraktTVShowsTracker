# In theaters

Same kind of list as Latest movies: poster, overview, purple **Preference match**, favorite actors, and the card actions. The extra block under each card is the nearby showtimes.

An admin turns this on for your account under **Admin → Users**. Until then the nav item, this page, and the zip on Preferences stay hidden. The Android app works the same way: the overflow item, the list, and the zip fields stay hidden until that account is allowed.

Movies with a public showtime in the next 7 days, near the zip on **Preferences**. The radius is yours, up to **25 miles**. AMC theaters use that full radius. Other theaters come from the free showtimes plan, which stops at **6 miles**. Each account has its own zip.

The nav badge is **matches / new** (for example `3/12`): purple preference matches over movies you have not watched, listed, or skipped. A movie already on a list or the wishlist stays out of both numbers even when **Hide list titles** is off, so it can still sit at the top of the page. **Matches only**, the title filter, and page size do not change the badge. The badge stays hidden until showtimes have been loaded once, and it hides again when nothing new is left.

- **Skip** removes that movie from this list only. Trakt is not told.
- **Log**, **Set lists…**, **Rate…**, **Favorite**, **Mark watched**, and **Found on…** work the same way as on Latest.
- **Hide recommendation** is Trakt “Not interested”.
- A listing with no year and no ids is attached when one Trakt movie has that title. A listing that is still unmatched says it is not on Trakt. **Search** opens Search in this app with that title filled in. **Use this title** on a result saves that movie on the listing, and the card then has the usual actions. **Dismiss** removes that unmatched listing from this list. A later refresh does not put it back.

**Hiding watched** and **Hiding list titles** are on by default, so a movie leaves the list after you log it onto a list or mark it watched.

Each theater line shows distance, a **Theater** link, a **Maps** link, and the days and start times. A time is a link when the listing has a ticket page.

The page shows **Last refresh** and **Next refresh**. The saved list refreshes on its own every **4 days**, on the same background pass as the other nav lists (about every 2 hours). That pass downloads when the 4 days are up, so the badge can change before you open the page. The list still covers the next **7 days**, and days already saved are not downloaded again. The free feed and AMC update together. Opening the page downloads too, if that pass has not run yet. **Refresh** updates both lists immediately.

Set the zip and radius under **Preferences**. If the page asks for a key, an admin creates a free account at [api-cinema.com](https://api-cinema.com/en/signup) and puts the key in `.env` as `CINEMA_API_KEY`. That plan is €0. AMC listings need a separate vendor key from [developers.amctheatres.com](https://developers.amctheatres.com/), saved as `AMC_API_KEY`. AMC has to approve that key before those theaters appear.
