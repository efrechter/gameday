# Game Day — family sports hub for Troy & Donna

A Christmas gift: a single-page web app that runs full screen on an iPad (added to the
home screen from Safari) and shows schedules, live scores and standings for four teams.

- **Troy:** Yankees (MLB) and Rangers (NHL)
- **Donna:** Mets (MLB) and Islanders (NHL)

The person working on this does not review code. Build, test and push changes yourself,
then explain the result in plain words.

## Files

| File | What it is |
|---|---|
| `index.src.html` | **The source. Edit this one.** All HTML, CSS and JS in one file. Contains the placeholder `/*SNAPSHOT*/null`. |
| `snapshot.py` | Build script. Fetches today's data from ESPN, embeds it plus all team logos into the source, writes `index.html`. |
| `index.html` | **The built app that gets deployed.** Never edit by hand; regenerate it. |
| `icon.png` | Home-screen icon (512×512). |
| `history.py` / `history.json` | Team history data for the History tab (see Features). Run `python3 history.py` to rebuild. |

## Build

```
pip install pillow          # first time only
python3 snapshot.py index.src.html index.html
```

The script prints game counts per team, the standings it found, and the file size (~740 KB).
The embedded snapshot is only a fallback (offline, or where fetch is blocked). When online,
the app always loads fresh data itself.

## Deploy

GitHub Pages from the `main` branch, root folder. Commit and push `index.html`, `history.json` and
`icon.png` (keep `index.src.html`, `snapshot.py` and this file in the repo too).
The iPad picks up a new version on next open, or at the latest at the app's own 4 AM reload.

## Data (all free, no keys; ESPN's public site API, CORS-enabled)

- Team schedule: `site.api.espn.com/apis/site/v2/sports/{hockey|baseball}/{nhl|mlb}/teams/{nyr|nyi|nyy|nym}/schedule?season=Y&seasontype=2|3`
  - NHL season year = the year it ends (Dec 2026 → 2027). In Nov–Mar the MLB code fetches both last and next season.
- Live: `.../{sport}/{league}/scoreboard` (optionally `?dates=YYYYMMDD`)
- Game details (box score, scoring plays, injuries, odds/predictor, last 5, leaders, Vivid Seats tickets): `.../{sport}/{league}/summary?event=ID`
- Standings: `site.api.espn.com/apis/v2/sports/{sport}/{league}/standings?level=3` (walk `children` to find the smallest group containing the team)
- Logos are embedded as small WebP data URIs (`SNAP.logos`, keyed `nhl:NYR` etc.) so they work offline and in previews.
- Optional SeatGeek prices: user pastes a SeatGeek Client ID in Settings (`api.seatgeek.com/2/events`). StubHub, TickPick and Gametime have no public price access; the app only links to their search pages.

## Features (all in index.src.html)

- **Home:** greeting + clock header; house-divided banner (next Rangers–Islanders / Yankees–Mets game) with the **bragging-rights** Troy-vs-Donna season tally; two columns (Troy / Donna) of team cards: next game with a "ticket" time box, TV channel, last result, record, Opening Day countdown in the off-season.
- **Home/Away:** every game carries `venue` (arena name). Cards and the day list show a HOME (filled) / AWAY (outlined) badge (`haH`) plus the arena; calendar chips are solid for home, outlined for away, with a key next to the filters.
- **Removed:** the winner's sticky note (Dec 2026, the user didn't like it). Startup clears the old `gd-note` key.
- **History tab:** team history only (the owner did not want general world history, and found two earlier layouts ugly/text-heavy). Two tabs: **On this day** and **Rivalries** (the owner likes Rivalries; keep its style). On this day = date arrows, **Game summary** (one card per crosstown pair: header with both logos and who leads on this date; then one game card per meeting on this date — year, arena, score with winner in green, OT/playoff tag, and 2–3 "stars of the game" from the ESPN box score; up to 4 then "Show all"; a lone game gets a "Last time they met / Next meeting" panel beside it; no meeting = "have never played each other on this date" (hockey: "since at least 1993") plus last/next meeting. The owner disliked the earlier big "2 vs 0" score block with chips. A card is hidden when its sport is out of season on the viewed date — hockey Oct 1–Jun 20, baseball Mar 15–Nov 5 — unless they actually met that day), a row of each team's record on this date (tap for the game list), then **Fun facts** cards with player photo: famous moments, titles/series wins from game data, verified player facts (trades, signings, milestones, debuts, honours) and up to 3 birthdays of players from the four teams.
  - Data file `history.json`, built by `python3 history.py` (takes ~10 min; Wikidata allows ~1 query/min): ESPN games (MLB from 1993, NHL from 1993–94) by MM-DD with playoff round/game/series/clinch; `stories` = arena, crowd and top 3 players for every crosstown game (keyed by ESPN id, from the summary endpoint); `python3 history.py --keep-people` reuses the birthdays/facts from the existing history.json and skips the slow Wikidata part; `MOMENTS` in history.py; `FACTS` and birthdays from `history_people.py` (facts are dropped automatically unless the date appears near a keyword in the player's Wikipedia article; birthdays come from Wikipedia's all-time roster pages + Wikidata birth date/photo/alive, ranked by years with the team). Photos load from Wikimedia Commons (`Special:FilePath`). Rebuild once or twice a year; newer games merge in from live data.
  - Cached in localStorage `gd-hist2` (refetched when GD_V changes). Home card `#htz` and one recap line from `hBest()` (moment/title/fact > crosstown meeting > living player's birthday); settings `histHome`, `recapHist`.
- **Christmas welcome** (`#xm`, `showXmas()`): full-screen overlay the first time the app opens on a device (until `gd-xmas` is set): snowfall, a wrapped present ("Tap to open"), confetti in team colors, then "Merry Christmas, Troy & Donna" (says "Surprise!" outside Dec 1–Jan 10), both people's team logos, the home screen message (`SET.message`/`messageFrom`, typed on the iPad — never put the personal message in the public code; a generic line is the fallback) and a "Let's go!" button that always lands on the Home screen. Settings → Home screen message → "Show the Christmas welcome" replays it. Opening the present plays `playGift()` (Web Audio: "Jingle Bells" chorus on a music-box tone with sleigh bells on every beat, ~7 s; owner asked for no intro sound before it); the tap itself unlocks iPad audio, so it plays even though the header Sound button starts off (owner asked for it). Muted only if Settings → Alert sounds is off. Photo frame waits while it is open.
- **Live display:** ESPN's raw clock ("20:00 - 1st") is shown as "1st period · 20:00 left" via `liveTxt()` (short form "1st · 20:00" on Call it cards). Live calendar chips get a red dot (`.chip.lv`); the day-list row shows Live tag + score on one line and the clock under it. Day-list styles target direct children only (`.gr div>span`) so inline tags stay inline.
- **Live game mode:** card becomes a mini scoreboard (period/clock, shots, last goal; baseball count, outs, runners diamond, batter/pitcher). Polls every 30 s during games.
- **Score alerts:** full-screen celebration in team colors when one of their teams scores; synthesized goal horn / crowd sound (Web Audio). The header button always starts as a plain "Sound off" on every page load (owner asked; no yellow "tap to turn on" state); tapping it turns sound on for that session (`S.sndOn`, not saved) and unlocks iPad audio. The Settings switch "Alert sounds" (`SET.sound`) is the master; turning it off also turns the button off.
- **Game details sheet:** tap any game. Line score, team stats, scoring summary, standouts; for upcoming games win chances, last 5, missing players, team leaders, tickets.
- **Calendar** (month grid, team filters), **Standings** (NHL / MLB toggle, plus Division / Wild card toggle saved in `gd-sview`). NHL shows WIN% computed as W/GP (ESPN gives none). Wild card view is computed from the conference's divisions (`findConf`, `S.conf`, snapshot `conf`): NHL top 3 per division + 2 WC, tiebreak points → fewer GP → regWins → ROW; MLB 3 division winners + 3 WC by win %, WC GB measured from WC3. Checked against ESPN's `playoffSeed`.
- **Stats tab** (`#stats`, between Standings and Games): pick one of the four teams (saved in `gd-stk`); header in team color with season label and team totals; **Team leaders** cards with ESPN headshots (NHL goals/assists/points/+/-/goalie wins/save %, MLB HR/RBI/AVG/hits/wins/K/ERA/saves; AVG, ERA and SV% only count qualified players — ESPN `isQualified`, else ≥40% of the top player's AB/IP/GP); then sortable tables (tap a column) of skaters/goalies or hitters/pitchers, 12 rows then "Show all". Data: `site.web.api.espn.com/apis/site/v2/sports/{sport}/{league}/teams/{nyr|…}/athletes/statistics?seasontype=2` (CORS ok; read stats by `name`, abbreviations repeat). If the current MLB season has no stats yet it falls back to `&season=Y-1`; in the baseball off-season a note says these are last season's numbers. Cached 30 min in memory.
- **Starting lineups** (game details sheet, before and during games, `lineupH()`): MLB = probable starting pitchers (summary `header.competitions[0].competitors[].probables`, with W–L and ERA) and the 1–9 batting order from summary `rosters[].roster[]` (`starter` + `batOrder`, appears ~2–4 h before first pitch). NHL = starting goalies from the **scoreboard** `competitors[].probables` (status Expected/Confirmed; the summary's `goalies` lists every goalie, not the starter), with stats from summary `goalies`. ESPN publishes no NHL skater lines. The open sheet re-checks every 2.5 min before a game; `lineupPoll()` (every 8 min, today's games within 10 h) refreshes details so the home card shows "Lineup is out · X pitching" / "Starting: X" / "In goal: X (expected)" (`luNote`).
- **Games tab:** "Call it" = daily pick'em on every NHL/MLB game today, who gets more right wins the day, all-time days won (`gd-daily`); "Daily question" = one trivia question per person per day about one of their own teams (`renderQuiz`, `qBuild`). The sport alternates by day (the in-season sport 2 days of 3 when only one is in season). Each question is one of: hand-checked classics in `QBANK` (keep facts certain — this is a gift), "In what year…?" from history.json moments/facts (wrong years never taken from the quoted text), or "who leads the team in…" from the Stats tab data (`qStats`; every stats response's team abbreviation is checked, because a mixed-up response was seen once). The day's two questions are frozen in `gd-quiz` with a tally (right/played/streak) and a `seen` list to avoid repeats; a right answer plays the cheer if sound is on. "Shootout" = two-player Rangers vs Islanders penalty shootout (`gd-shoot`). Before each shot the other person, in goal, secretly taps where to dive, then the shooter picks a spot (same spot = 90% save); a "Goalie: You pick / Computer" switch (`gd-shgk`) brings back the random goalie for solo play.
- **Read-aloud recap:** header button ("Morning recap"/"Today's recap") reads last night's results, crosstown point + series score, live games, today's games with TV, next games, Opening Day countdown, yesterday's Call it winner (`recapLines()`), with a caption bar (`#rcp`). Uses speechSynthesis; voice/speed in Settings (`recap`, `voice`, `recapRate` in `gd-settings`).
- **Photo frame:** after N idle minutes (no game on/soon) a full-screen slideshow of family photos + team slides, clock and next game. Family photos appear **only** here (owner asked, Dec 2026); the home screen message is text only.
- **Night mode:** dark palette between set hours. **Themed background:** ice rink Oct–Mar, ballpark Apr–Sep.
- **Settings tab** (hash `#options` — `#settings` is reserved by claude.ai): names, message, photos (stored in IndexedDB `gameday`), feature switches, frame timing, appearance, background, SeatGeek key, hide teams. Stored in `gd-settings`.

Keep existing localStorage keys/shape when changing things so the parents' saved data survives updates:
`gd-settings`, `gd-show`, `gd-lg`, `gd-sview`, `gd-hist2`, `gd-daily`, `gd-shoot`, `gd-shgk`, `gd-stk`, `gd-xmas`, `gd-quiz`, `gd-sound` (legacy).

## Design decisions the owner made

- Current look: navy header band with blue/orange "stadium lights" glow, Barlow Condensed + Barlow fonts, team-color card headers with faded logo watermarks, white cards on a light background (rink/ballpark texture).
- A "warm and personal" redesign (cream background, Plus Jakarta Sans, photo hero) was tried and **rejected** — don't go back to that direction.
- Plain dark mode for the whole app was disliked; dark only at night.
- Target device: probably a refurbished iPad 7th gen (iPadOS 18, A10 chip, 10.2") — keep animations and effects light. Must work on iPadOS 17+ Safari.

## Compatibility rules (learned the hard way)

- The main script must stay wrapped in `(function(){ ... })();`, **not** a bare `{ ... }` block. Older iPad Safari
  could not see `const CONFIG` from functions declared inside a bare block ("Can't find variable: CONFIG").
- Bump `GD_V` (early `<script>` in `<head>`) and the "(version …)" text in the loading message on every deploy.
  The version shows on the loading message and in the footer, and a startup error is printed on screen,
  so the owner can report exactly what the iPad shows.
- Startup shows the embedded snapshot immediately, then swaps in live data; every ESPN request times out after 12 s.
- Give newer CSS (e.g. `color-mix`) a plain fallback declaration before it.
- GitHub Pages lets devices cache the page for 10 minutes; add `?v=N` to the URL to force a fresh copy.
- Live URL: https://efrechter.github.io/gameday/ (repo efrechter/gameday).

## Testing tips

- ESPN blocks requests whose user agent says "HeadlessChrome". When testing live data with Playwright, launch with `channel="chromium"` (full browser) and an iPad user agent, and serve the folder over `python3 -m http.server`.
- To test the fallback path, block `site.api.espn.com` requests; the app should show the embedded snapshot.
- Headless WebKit on this Mac ignores Playwright mouse clicks (even on old builds); trigger buttons with `element.click()` via `page.evaluate`. Stub `speechSynthesis` with an init script to capture what the recap would say.
- Check iPad landscape (1180×820) and portrait (820×1180) screenshots before pushing.
- Playwright's default (private) WebKit context can't store Blobs in IndexedDB, so "Add photos" says "couldn't be read" there. Use `launch_persistent_context` to test photos; real Safari/home-screen apps are fine.

## Ideas not built yet

recorded voice clips as celebration sounds; syncing picks between devices (needs a small shared database); ESPN-style score ticker; "smooth mode" for older iPads.
