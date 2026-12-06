# Theater showtimes

**In theaters** needs each person’s location and one free showtimes key for the server. Trakt and TMDB do not include which cinema is playing a movie, or at what time.

## Location

Each user sets this on **Preferences**:

- **Zip** — their US zip code. It is turned into a map point when they save.
- **Radius** — miles around that zip. Default **6**. Maximum 6. The free plan stops at 10 km.

Two people can use different zips. A snapshot is cached per zip and radius, so the same neighborhood is not downloaded twice.

## Key

Create a free account at [api-cinema.com](https://api-cinema.com/en/signup) and put the key in `.env`:

```
CINEMA_API_KEY=your_key_here
```

The free plan is €0: 100 requests a week, personal use. Restart the server (`stop.bat` then `run.bat`).

The first open of **In theaters** downloads the next 7 days and matches films to Trakt by TMDB id, so lists, watched, and favorite actors work. Later opens reuse that copy for 4 days. The next download asks only for days that are not already saved. **Refresh** fills in those new days and does not download a day again.
