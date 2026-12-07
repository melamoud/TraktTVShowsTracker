# In theaters

Same kind of list as Latest movies: poster, overview, purple **Preference match**, favorite actors, and the card actions. The extra block under each card is the nearby showtimes.

An admin turns this on for your account under **Admin → Users**. Until then the nav item, this page, and the zip on Preferences stay hidden. The Android app works the same way: the overflow item, the list, and the zip fields stay hidden until that account is allowed.

Movies with a public showtime in the next 7 days, near the zip on **Preferences**. The radius is yours, up to **25 miles**. AMC theaters use that full radius. Other theaters come from the free showtimes plan, which stops at **6 miles**. Each account has its own zip.

The nav badge is **matches / new** (for example `3/12`): purple preference matches over movies you have not watched, listed, or skipped. **Matches only**, the title filter, and page size do not change the badge. The badge stays hidden until showtimes have been loaded once.

- **Skip** removes that movie from this list only. Trakt is not told.
- **Log**, **Set lists…**, **Rate…**, **Favorite**, **Mark watched**, and **Found on…** work the same way as on Latest.
- **Hide recommendation** is Trakt “Not interested”.
- A listing the cinema published without a Trakt match has no buttons. The card says it is not on Trakt.

**Hiding watched** and **Hiding list titles** are on by default, so a movie leaves the list after you log it onto a list or mark it watched.

Each theater line shows distance, a **Theater** link, a **Maps** link, and the days and start times. A time is a link when the listing has a ticket page.

The page reuses a saved list for **4 days**. The next download asks only for days that are not already saved, and the list still covers **7 days**. **Refresh** does the same: it fills in new days and does not download a day again.

Set the zip and radius under **Preferences**. If the page asks for a key, an admin creates a free account at [api-cinema.com](https://api-cinema.com/en/signup) and puts the key in `.env` as `CINEMA_API_KEY`. That plan is €0. AMC listings need a separate vendor key from [developers.amctheatres.com](https://developers.amctheatres.com/), saved as `AMC_API_KEY`. AMC has to approve that key before those theaters appear.
