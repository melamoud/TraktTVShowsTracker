# Theater showtimes

**In theaters** needs each person’s location and one free showtimes key for the server. Trakt and TMDB do not include which cinema is playing a movie, or at what time.

## Location

Each user sets this on **Preferences**:

- **Zip** — their US zip code. It is turned into a map point when they save.
- **Radius** — miles around that zip. Default **6**. Maximum 25. AMC uses the full radius. The free plan still stops at 10 km, so other theaters only appear inside 6 miles.

Two people can use different zips. A snapshot is cached per zip and radius, so the same neighborhood is not downloaded twice.

## Key

Create a free account at [api-cinema.com](https://api-cinema.com/en/signup) and put the key in `.env`:

```
CINEMA_API_KEY=your_key_here
```

The free plan is €0: 100 requests a week, personal use. Restart the server (`stop.bat` then `run.bat`).

AMC theaters use a second key, from [developers.amctheatres.com](https://developers.amctheatres.com/). AMC has to approve it. Put it in `.env` as `AMC_API_KEY` and restart. Until that key is set, the page says AMC is not loaded.

The first download covers the next 7 days and matches films to Trakt by TMDB id, so lists, watched, and favorite actors work. The page shows **Last refresh** and **Next refresh**. The saved list refreshes on its own every 4 days, on the same background pass as the other nav lists (about every 2 hours). That pass downloads when the 4 days are up. Days already saved are not requested again. The free feed and AMC update together. **Refresh** updates both lists immediately.
