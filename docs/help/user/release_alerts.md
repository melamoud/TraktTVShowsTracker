# Alerts

In-app messages under **Alerts** in the nav (badge = **new/active**, e.g. `3/12`). By default they cover titles on your **Wishlist** only. Turn on **Alerts** for other lists under **Preferences → Trakt lists** if you want those too (park/archive lists can stay off).

This is separate from **Streaming vs Found on** (where a title plays / where you found it).

## What you can get

| Alert | Meaning |
|-------|---------|
| **Movie release date** | A listed movie’s release day arrives |
| **Added to a streaming service** | A **new** service brand starts carrying that listed title. Multiple brands share **one** alert card listing every vendor. Dismissing it, then a later new vendor, makes that same card active again. Channel/tier renames like “Paramount Plus Apple TV channel” after Premium, or “Netflix Standard with Ads” after Netflix, do **not** re-alert |
| **New season on a streaming service** | A season of a listed show shows up on TMDB streaming (or gains a new vendor) — e.g. Fauda S5 appearing on Netflix. Separate Preferences toggle. One card per season, vendors listed together. The card shows the date we first saw it on a service (or when a new vendor appeared), so old ones are easy to dismiss. Does **not** fire if you already watched that season (or a later one) |
| **New episode or season** | An episode aired; if a full season drops the same day, one season alert instead. A show premiere is announced by its S01E01 episode alert — there is no separate show “release” alert |
| **Added to a list** | You add a movie or show you have **not** already watched to Wishlist or a personal list in this app (Set lists or Wishlist). Immediate — not the 4-hour schedule. A title you have already watched does not alert. Uncheck this type in Preferences to opt out |
| **New title with a favorite actor** | A **recent** movie or show just listed on Latest/catalog includes an actor you favorited. Same year cutoff as Latest’s recent-years filter, so an old title that Trakt only just re-listed does not alert. Credits are checked on those new titles only — the app does not search each actor’s filmography. Skips titles already on your lists or watched, and titles listed before you favorited the actor. By default only titles matching your **genres or keywords**. Uncheck that extra box (or the whole type) in Preferences to change this |
| **New user signed up** | Admins only — first login of a new account |

## When they stop

- Movie marked watched. **Added to a list**, **favorite actor**, and **now streaming** alerts for that movie are not created, and any still open are dismissed
- Show you have already watched (any plays, or caught up on aired episodes). Those same title alerts are not created. Episode and season alerts still arrive for a show you have not finished. A title-level **now streaming** card does not. **New season on a streaming service** skips a season you already watched. Streaming alerts for a caught-up show stay paused until a new episode airs. An episode alert does **not** mean the show is still on Wishlist — Trakt may already have removed it after the first watch ([Wishlist vs lists](wishlist))  
- Title no longer on any **alert-enabled** list (Preferences → Trakt lists → **Alerts**; default Wishlist). **Favorite actor** alerts are catalog-based, not list-scoped; they skip titles you already listed or watched  
- Title has a genre you **hide** in Preferences (wins over liked genres, keywords, and favorite-actor matches) 

A batch of episodes airing the same day only counts as a **season** alert when the **whole** season drops that day. If more episodes air later (weekly or a partial drop), you get **per-episode** alerts instead.

**Print / PDF** opens every alert for the current filters (Inbox, dismissed, sort, No Found on, title filter, and grouped shows expanded) and the browser print dialog can save that as a PDF.

## Reading an alert card

Each alert is a compact card: poster with a badge for **what happened**, then the title. Posters are cached when the alert is written (and again when you open Alerts) so the home-screen widget is not a blank tile. When the title matches your genres, keywords, or a favorite actor in the saved cast, the same purple **Preference match** tags as Latest appear (matched genres and keywords).

| Badge | Meaning |
|-------|---------|
| **Episode** | One new episode (`S3E5`) — has **Progress** |
| **Season** | A full season dropped the same day (one alert, not one per episode) — has **Progress** |
| **Streaming** | The title (or a new season of it) appeared on a service — **Progress** still opens the show |
| **Movie** | Movie release or streaming |
| **List** | You added the title to a list |
| **Actor** | A newly listed title includes a favorite actor |
| **Admin** | New user login |

Episode titles put the number **and episode name** together — **The Ark S3E9 Critical Failure**. The kind of alert is plain text on that line: **Now streaming on Kanopy**, **Season streaming on Netflix**, **Released**, **Added to Wishlist**, **Favorite actor: Lior Raz**. **Active** stays a chip. Air / added dates sit in a tooltip (hover on the website), not a second sentence.

- **Now streaming** lists every new vendor in that type tag on **one** card. Movie **Released** keeps the date as a tooltip. **Found on** is its own highlighted row when set; **Also streaming** and **Plays on your services** stay on separate lines below.
- **Pin** a show or movie to keep *all* of its alerts at the top (including future episodes of that show). This is separate from pinning on My Shows / My Movies. Pinned titles stay time-ordered among themselves, then unpinned alerts follow.
- **Newest first** / **Oldest first** sorts by time. Choice is remembered. Pins still win over the clock.
- **Inbox** — filter that hides everything except **new** (gold) alerts. Each row is a single alert — show groups stay on All alerts; only the new child appears in Inbox. New cards use a **thick gold frame** and a **gold title bar** (no “New” chip). **Ack** drops that highlight and removes that alert from Inbox; the card stays in the full list until you **Dismiss** it. **Unack** puts an active alert back in Inbox. **Ack all** acks every new alert. Alerts that already existed when Inbox shipped are not marked new.
- **Grouped by show** (default on) collapses several episode alerts for the same show into one row: poster, show title, and the active **S#E#** list (oldest first). The show name stays on one line; episode codes sit beside it when they fit and wrap onto the next line when they do not. A thick gold frame on the group means at least one child is new — expand to **Ack** / **Unack** that episode. **Show N alerts** (▸) marks the row as expandable — tap it to indent each episode and **Progress** / **Ack** / **Unack** / **Dismiss** / **Pin** them. Pin always applies to the **show**, not one episode. **Ungroup** shows every alert as its own row. Movies, admin, **Added to a list**, and **favorite actor** alerts stay individual.
- Episode/season alerts have a **Progress** button that opens the progress **side panel** in place — mark episodes watched without leaving Alerts. **Details** goes to the full title page; **← Back** there returns to Alerts.
- **Mark watched** is on alerts for a **title**: a movie, or a show alert that is the show itself (added to a list, favorite actor, now streaming). It writes that movie, or every aired episode of that show, to Trakt. It is hidden once the title is already watched. Episode, full-season, and season-on-a-service alerts do not get it — use **Progress** for those.
- **Found on…** — set where you found the title (same picker as My / Search). On the website it is an action button on title-linked alerts (and show group headers); on Android it is in the ⋮ menu when the alert is tied to a movie or show.
- **Dismiss** / **Restore** — hides the alert (with **Hide dismissed**, the default) and acks it so it does not stay in Inbox. This does **not** delete the alert and does **not** mark the movie/show watched. **Restore** brings a dismissed alert back as active, not as new. **Dismiss all** does the same for every active alert.
- On the next **alert refresh**, movie release/streaming alerts auto-dismiss when the movie is watched on Trakt, and episode/season alerts auto-dismiss when that episode (or every episode in the season drop) is watched on Trakt.
- **Immediately** when you click **Watch** / **Mark season watched** / **Mark watched** in this app (Progress or title cards), matching alerts for that episode/season/movie are dismissed without waiting for the next refresh. On Android, the Alerts list also reloads when you return from Progress.
- **Hide dismissed** (default on) — only active alerts; toggle **Show dismissed** to browse older ones. Choice is remembered.
- **Filter titles…** — as you type, keep alerts whose show, movie, or episode title contains that text. It covers the whole list (not remembered). Clear the box to see every alert again.
- **No Found on** — only alerts for a movie or show that does not have **Found on** yet, so you can set it from the card. Remembered. Admin alerts with no title are hidden while this is on.

## Turning types / lists off

**Preferences → Trakt lists → Alerts** — pick which lists generate alerts (default: Wishlist only).

**Preferences → Alerts** — uncheck any alert **type**. Defaults are on.

## How they arrive

**Added to a list** is written as soon as you save Set lists or add to Wishlist. Other types are written in the background on the schedule under **Admin → Scheduler** (default: every 4 hours at :00 **America/New_York** — 12am / 4am / 8am / 12pm / 4pm / 8pm). You see them next login or page refresh. Admins can **Run alert check now** from Admin, Scheduler, or the Alerts page.

- Episode detection uses Trakt's **My calendar** bulk feed — one call per run covers every watchlisted or in-progress show, so a show you **just added** alerts on the very next run. Air dates follow the calendar day (`01:00 UTC` is 9pm Eastern the evening before; a midnight `00:00 UTC` stamp stays on that labeled day). List-only shows (never watched, not watchlisted) get a per-show fallback check.
- If Trakt is rate-limiting (HTTP 429), the run backs off instead of scanning shows one by one — nothing is lost; the next run catches up within the 3-day window.
- First scan after install (or for a newly added show) only alerts episodes/seasons aired within the last **3 days** — older history is baselined silently, so you never get a flood of ancient episodes.
- **Favorite actor** alerts only look at titles ingested in about the last week, and only notify for those listed in the last **3 days**. Older catalog is recorded as already seen.

Streaming-service alerts need a free `TMDB_API_KEY` in `.env`.
