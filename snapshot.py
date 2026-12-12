"""Fetch today's schedules/standings and write them in the app's own game format.
Mirrors parse()/tvOf()/normGroup() in index.html so the app can use it as a fallback."""
import json, urllib.request, datetime, sys

API = "https://site.api.espn.com/apis/"
TEAMS = {
    "nyy": ("baseball", "mlb", "NYY", "NYM"),
    "nyr": ("hockey", "nhl", "NYR", "NYI"),
    "nym": ("baseball", "mlb", "NYM", "NYY"),
    "nyi": ("hockey", "nhl", "NYI", "NYR"),
}

def get(u):
    try:
        return json.load(urllib.request.urlopen(u, timeout=20))
    except Exception as e:
        print("fail", u, e, file=sys.stderr)
        return None

def score(c):
    s = c.get("score")
    if s is None: return None
    return s.get("displayValue", s.get("value")) if isinstance(s, dict) else s

def tv_of(c, ha):
    out = []
    for b in c.get("broadcasts") or []:
        if b.get("media"):
            mk = ((b.get("market") or {}).get("type") or "").lower(); names = [b["media"].get("shortName")]
        else:
            mk = str(b.get("market") or "").lower(); names = b.get("names") or []
        if mk in ("national", ha): out += names
    seen = []
    for n in out:
        if n and "MLB.TV" not in n and n not in seen: seen.append(n)
    return seen[:3]

def parse(ev, key):
    comps = ev.get("competitions") or []
    if not comps: return None
    c = comps[0]; ab = TEAMS[key][2]
    cs = c.get("competitors") or []
    me = next((x for x in cs if (x.get("team", {}).get("abbreviation") or "").upper() == ab), None)
    op = next((x for x in cs if x is not me), None)
    if not me or not op: return None
    st = (c.get("status") or {}).get("type") or (ev.get("status") or {}).get("type") or {}
    ot = op.get("team") or {}; oab = (ot.get("abbreviation") or "").upper()
    logo = ((ot.get("logos") or [{}])[0].get("href")) or ot.get("logo") or ""
    win = True if me.get("winner") is True else False if op.get("winner") is True else None
    return {"id": str(ev["id"]), "key": key, "date": c.get("date") or ev.get("date"),
            "home": me.get("homeAway") == "home",
            "opp": {"abbr": oab, "name": ot.get("shortDisplayName") or ot.get("name") or ot.get("displayName") or oab, "logo": logo},
            "my": score(me), "their": score(op), "state": st.get("state") or "pre",
            "detail": st.get("shortDetail") or st.get("detail") or "",
            "ppd": any(w in (st.get("name") or "") for w in ("POSTPONED", "CANCELED", "SUSPENDED")),
            "tv": tv_of(c, me.get("homeAway")), "win": win, "rival": oab == TEAMS[key][3],
            "venue": ((c.get("venue") or {}).get("fullName")) or ""}

def stat(e, *names):
    for nm in names:
        for s in e.get("stats") or []:
            if s.get("name") == nm:
                return s.get("displayValue", str(s.get("value", "")))
    return ""

def find_group(node, ab):
    best = None
    def walk(n):
        nonlocal best
        e = (n.get("standings") or {}).get("entries")
        if e and any((x["team"].get("abbreviation") or "").upper() == ab for x in e) and (best is None or len(e) < len(best[1])):
            best = (n.get("name") or "", e)
        for ch in n.get("children") or []: walk(ch)
    walk(node)
    if not best: return None
    rows = []
    for e in best[1]:
        t = e["team"]
        rows.append({"abbr": (t.get("abbreviation") or "").upper(), "name": t.get("shortDisplayName") or t.get("name") or t.get("displayName"),
                     "logo": ((t.get("logos") or [{}])[0].get("href")) or "",
                     "w": stat(e, "wins"), "l": stat(e, "losses"), "otl": stat(e, "otLosses"), "pts": stat(e, "points"),
                     "gb": stat(e, "gamesBehind"), "pct": stat(e, "winPercent"), "gp": stat(e, "gamesPlayed"),
                     "rw": stat(e, "regWins"), "row": stat(e, "rotWins")})
    return {"name": best[0], "rows": rows}

def row_of(e):
    t = e["team"]
    return {"abbr": (t.get("abbreviation") or "").upper(), "name": t.get("shortDisplayName") or t.get("name") or t.get("displayName"),
            "logo": ((t.get("logos") or [{}])[0].get("href")) or "",
            "w": stat(e, "wins"), "l": stat(e, "losses"), "otl": stat(e, "otLosses"), "pts": stat(e, "points"),
            "gb": stat(e, "gamesBehind"), "pct": stat(e, "winPercent"), "gp": stat(e, "gamesPlayed"),
            "rw": stat(e, "regWins"), "row": stat(e, "rotWins")}

def find_conf(node, ab):
    """Mirrors findConf() in index.src.html: the conference/league whose divisions include the team."""
    has = lambda n: any((x["team"].get("abbreviation") or "").upper() == ab for x in (n.get("standings") or {}).get("entries") or [])
    ch = node.get("children") or []
    if ch and all((c.get("standings") or {}).get("entries") for c in ch) and any(has(c) for c in ch):
        return {"name": node.get("name") or "", "divs": [{"name": c.get("name") or "", "rows": [row_of(e) for e in c["standings"]["entries"]]} for c in ch]}
    for c in ch:
        r = find_conf(c, ab)
        if r: return r
    return None

now = datetime.date.today(); y, m = now.year, now.month - 1  # m zero-based like JS
def seasons(league):
    if league == "nhl": return [y + 1 if m >= 7 else y]
    if m >= 10: return [y, y + 1]
    if m <= 2: return [y - 1, y]
    return [y]

games, meta, stand, conf = {}, {}, {}, {}
for key, (sport, league, ab, _) in TEAMS.items():
    out = {}
    for s in seasons(league):
        for ty in (2, 3):
            d = get(f"{API}site/v2/sports/{sport}/{league}/teams/{key}/schedule?season={s}&seasontype={ty}")
            if not d: continue
            t = d.get("team") or {}
            meta.setdefault(key, {})
            if t.get("logo"): meta[key]["logo"] = t["logo"]
            if ty == 2 and t.get("recordSummary"): meta[key]["record"] = t["recordSummary"]
            for ev in d.get("events") or []:
                g = parse(ev, key)
                if g: out[g["id"]] = g
    gl = sorted(out.values(), key=lambda g: g["date"])
    # keep the file small: from the last 5 finished games onward
    post = [i for i, g in enumerate(gl) if g["state"] == "post"]
    cut = post[-5] if len(post) >= 5 else 0
    games[key] = [g for g in gl[:cut] if g["rival"]] + gl[cut:]  # keep every crosstown game for the season tally

mlb_season = y if m >= 10 else (y - 1 if m <= 2 else y)
for sport, league, q in (("hockey", "nhl", ""), ("baseball", "mlb", f"&season={mlb_season}")):
    d = get(f"{API}v2/sports/{sport}/{league}/standings?level=3{q}")
    if not d: continue
    for key, (sp, lg, ab, _) in TEAMS.items():
        if lg == league:
            g = find_group(d, ab)
            if g: stand[key] = g
            c = find_conf(d, ab)
            if c: conf[key] = c

# Logos for every team in both leagues, embedded as small WebP images
import base64, io
from PIL import Image
logos = {}
for sport, league in (("hockey", "nhl"), ("baseball", "mlb")):
    d = get(f"{API}v2/sports/{sport}/{league}/standings")
    teams = []
    def walk(n):
        for e in (n.get("standings") or {}).get("entries") or []: teams.append(e["team"])
        for ch in n.get("children") or []: walk(ch)
    if d: walk(d)
    for t in teams:
        ab = (t.get("abbreviation") or "").upper()
        href = ((t.get("logos") or [{}])[0].get("href")) or f"https://a.espncdn.com/i/teamlogos/{league}/500/{ab.lower()}.png"
        path = href.split("espncdn.com", 1)[-1]
        try:
            px = 320 if ab in ("NYY", "NYM", "NYR", "NYI") else 128
            raw = urllib.request.urlopen(f"https://a.espncdn.com/combiner/i?img={path}&h={px}&w={px}", timeout=20).read()
            im = Image.open(io.BytesIO(raw)).convert("RGBA"); im.thumbnail((px, px))
            buf = io.BytesIO(); im.save(buf, "WEBP", quality=88, method=6)
            logos[f"{league}:{ab}"] = "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()
        except Exception as e:
            print("logo fail", ab, e, file=sys.stderr)
print("logos", len(logos), sum(len(v) for v in logos.values()))

# Game details (box score, scoring, stars) for recent and next games, trimmed to what the app reads
def trim(s):
    c = ((s.get("header") or {}).get("competitions") or [{}])[0]
    st = c.get("status") or {}
    comp = {"competitors": [{"homeAway": x.get("homeAway"),
                             "team": {"id": (x.get("team") or {}).get("id"), "abbreviation": (x.get("team") or {}).get("abbreviation")},
                             "score": x.get("score"), "hits": x.get("hits"), "errors": x.get("errors"),
                             "linescores": [{"displayValue": l.get("displayValue")} for l in x.get("linescores") or []],
                             "record": [r for r in x.get("record") or [] if r.get("type") == "total"]}
                            for x in c.get("competitors") or []],
            "status": {"type": st.get("type"),
                       "featuredAthletes": [{"name": a.get("name"), "displayName": a.get("displayName"),
                                             "athlete": {"shortName": (a.get("athlete") or {}).get("shortName")}}
                                            for a in st.get("featuredAthletes") or []]}}
    return {"header": {"competitions": [comp]},
            "boxscore": {"teams": [{"team": {"abbreviation": (t.get("team") or {}).get("abbreviation")},
                                    "statistics": [{"name": x.get("name"), "displayValue": x.get("displayValue")}
                                                   for x in t.get("statistics") or [] if "displayValue" in x]}
                                   for t in (s.get("boxscore") or {}).get("teams") or []]},
            "plays": [dict({k: p.get(k) for k in ("text", "period", "clock", "team", "awayScore", "homeScore")}, scoringPlay=True)
                      for p in s.get("plays") or [] if p.get("scoringPlay")],
            "gameInfo": {"venue": {"fullName": (((s.get("gameInfo") or {}).get("venue")) or {}).get("fullName")}},
            "seasonseries": [{"summary": x.get("summary"), "type": x.get("type")} for x in s.get("seasonseries") or []],
            "injuries": [{"team": {"abbreviation": (t.get("team") or {}).get("abbreviation")},
                          "injuries": [{"athlete": {"displayName": (i.get("athlete") or {}).get("displayName"),
                                                    "position": {"abbreviation": (((i.get("athlete") or {}).get("position")) or {}).get("abbreviation")}},
                                        "status": i.get("status"),
                                        "details": {"type": (i.get("details") or {}).get("type"), "returnDate": (i.get("details") or {}).get("returnDate")}}
                                       for i in t.get("injuries") or []]} for t in s.get("injuries") or []],
            "lastFiveGames": [{"team": {"abbreviation": (t.get("team") or {}).get("abbreviation")},
                               "events": [{"gameResult": e.get("gameResult")} for e in t.get("events") or []]} for t in s.get("lastFiveGames") or []],
            "leaders": [{"team": {"abbreviation": (t.get("team") or {}).get("abbreviation")},
                         "leaders": [{"displayName": c.get("displayName"),
                                      "leaders": [{"displayValue": l.get("displayValue"), "athlete": {"shortName": (l.get("athlete") or {}).get("shortName")}}
                                                  for l in (c.get("leaders") or [])[:1]]} for c in (t.get("leaders") or [])[:3]]}
                        for t in s.get("leaders") or [] if isinstance(t, dict) and t.get("team")],
            "predictor": s.get("predictor"),
            "pickcenter": [{"provider": {"name": (p.get("provider") or {}).get("name")},
                            "homeTeamOdds": {"moneyLine": (p.get("homeTeamOdds") or {}).get("moneyLine")},
                            "awayTeamOdds": {"moneyLine": (p.get("awayTeamOdds") or {}).get("moneyLine")}} for p in (s.get("pickcenter") or [])[:1]],
            "ticketsInfo": {"tickets": [t for t in ((s.get("ticketsInfo") or {}).get("tickets") or []) if t.get("type") == "event"]}}

details = {}
for key, gl in games.items():
    sport, league = TEAMS[key][0], TEAMS[key][1]
    pick = [g for g in gl if g["state"] == "post"][-2:] + [g for g in gl if g["state"] == "pre"][:1]
    for g in pick:
        if g["id"] in details: continue
        s2 = get(f"{API}site/v2/sports/{sport}/{league}/summary?event={g['id']}")
        if s2: details[g["id"]] = trim(s2)
print("details", len(details), len(json.dumps(details)))

# Today's full scoreboards (every game in both leagues), for the daily "Call it" game
from zoneinfo import ZoneInfo
day = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y%m%d")
today = {"day": day, "events": []}
for sport, league in (("hockey", "nhl"), ("baseball", "mlb")):
    d = get(f"{API}site/v2/sports/{sport}/{league}/scoreboard?dates={day}")
    for ev in (d or {}).get("events") or []:
        c = (ev.get("competitions") or [{}])[0]; st = (c.get("status") or {}).get("type") or {}
        today["events"].append({"lg": league, "ev": {"id": ev.get("id"), "date": ev.get("date"), "competitions": [{
            "date": c.get("date"), "status": {"type": {"state": st.get("state"), "shortDetail": st.get("shortDetail"), "name": st.get("name")}},
            "competitors": [{"homeAway": x.get("homeAway"), "winner": x.get("winner"), "score": x.get("score"),
                             "team": {"abbreviation": (x.get("team") or {}).get("abbreviation"), "shortDisplayName": (x.get("team") or {}).get("shortDisplayName")}}
                            for x in c.get("competitors") or []]}]}})
print("today", day, len(today["events"]))

snap = {"today": today, "details": details, "logos": logos, "at":datetime.datetime.now(datetime.timezone.utc).isoformat(), "mlbYear": mlb_season,
        "games": games, "meta": meta, "stand": stand, "conf": conf}
src = open(sys.argv[1]).read()
html = src.replace("/*SNAPSHOT*/null", json.dumps(snap, separators=(",", ":")))
open(sys.argv[2], "w").write(html)
print({k: len(v) for k, v in games.items()}, list(stand), len(html))
