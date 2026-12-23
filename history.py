#!/usr/bin/env python3
"""Build history.json: every Yankees, Mets, Rangers and Islanders game ESPN has
(baseball from 1993, hockey from 1993-94), grouped by calendar day, plus a short
list of famous moments (most from before ESPN's records start).

Run:  python3 history.py            (writes history.json next to this file)
      python3 history.py --verify   (also checks each moment's date against Wikipedia)
Rebuild once or twice a year so recent seasons are included."""
import json, sys, os, re, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
TEAMS = {"nyy": ("baseball", "mlb", "AL"), "nym": ("baseball", "mlb", "NL"),
         "nyr": ("hockey", "nhl", ""), "nyi": ("hockey", "nhl", "")}
UA = {"User-Agent": "GameDayApp/1.0"}
NOW = datetime.now(ET)

# Famous moments. date, team, text, Wikipedia article and a phrase that must appear in it (checked with --verify).
MOMENTS = [
  ("1923-04-18", "nyy", "Yankee Stadium opened, and Babe Ruth hit its first home run in a 4–1 win over the Red Sox.", "Yankee Stadium (1923)", "April 18, 1923"),
  ("1927-09-30", "nyy", "Babe Ruth hit his 60th home run of the season, a record that stood for 34 years.", "Babe Ruth", "September 30"),
  ("1932-10-01", "nyy", "Babe Ruth's \"called shot\" home run at Wrigley Field in Game 3 of the World Series.", "Babe Ruth's called shot", "October 1, 1932"),
  ("1939-07-04", "nyy", "Lou Gehrig gave his \"luckiest man on the face of the earth\" speech at Yankee Stadium.", "Lou Gehrig", "July 4, 1939"),
  ("1941-07-17", "nyy", "Joe DiMaggio's record 56-game hitting streak ended in Cleveland.", "Joe DiMaggio", "July 17, 1941"),
  ("1956-10-08", "nyy", "Don Larsen threw a perfect game in Game 5 of the World Series, the only one in World Series history.", "Don Larsen's perfect game", "October 8, 1956"),
  ("1961-10-01", "nyy", "Roger Maris hit his 61st home run, breaking Babe Ruth's single-season record.", "Roger Maris", "October 1, 1961"),
  ("1977-10-18", "nyy", "Reggie Jackson hit three home runs in Game 6 as the Yankees won the World Series. \"Mr. October\" was born.", "1977 World Series", "October 18"),
  ("1978-10-02", "nyy", "Bucky Dent's home run at Fenway Park won the one-game playoff against the Red Sox.", "Bucky Dent", "October 2, 1978"),
  ("1983-07-24", "nyy", "The \"Pine Tar Game\": George Brett's home run against the Yankees was taken away, then restored on appeal.", "Pine Tar Game", "July 24, 1983"),
  ("1998-05-17", "nyy", "David Wells threw a perfect game against the Twins at Yankee Stadium.", "David Wells", "May 17, 1998"),
  ("1999-07-18", "nyy", "David Cone threw a perfect game on Yogi Berra Day, with Don Larsen in the stands.", "David Cone", "July 18, 1999"),
  ("2003-10-16", "nyy", "Aaron Boone's walk-off home run in the 11th inning of Game 7 beat the Red Sox for the pennant.", "Aaron Boone", "October 16, 2003"),
  ("2008-09-21", "nyy", "The last game at the original Yankee Stadium, a 7–3 win over the Orioles.", "Yankee Stadium (1923)", "September 21, 2008"),
  ("2009-04-16", "nyy", "The first regular-season game at the new Yankee Stadium.", "Yankee Stadium", "April 16, 2009"),
  ("2011-07-09", "nyy", "Derek Jeter got his 3,000th hit, a home run, going 5 for 5.", "Derek Jeter", "July 9, 2011"),
  ("2011-09-19", "nyy", "Mariano Rivera earned his 602nd save, the most in baseball history.", "Mariano Rivera", "September 19, 2011"),
  ("2014-09-25", "nyy", "Derek Jeter's walk-off single won his final game at Yankee Stadium.", "Derek Jeter", "September 25, 2014"),
  ("2022-10-04", "nyy", "Aaron Judge hit his 62nd home run, setting the American League record.", "Aaron Judge", "October 4"),
  ("1962-04-11", "nym", "The Mets played their first game ever, losing 11–4 in St. Louis.", "1962 New York Mets season", "April 11"),
  ("1964-04-17", "nym", "Shea Stadium opened.", "Shea Stadium", "April 17, 1964"),
  ("1969-07-09", "nym", "Tom Seaver's \"Imperfect Game\": he retired the first 25 Cubs before a one-out single in the 9th.", "Tom Seaver", "July 9, 1969"),
  ("1969-10-16", "nym", "The Miracle Mets beat the Orioles in Game 5 to win their first World Series.", "1969 World Series", "October 16"),
  ("1977-06-15", "nym", "The Mets traded Tom Seaver to the Reds, a day fans called the \"Midnight Massacre\".", "Tom Seaver", "June 15, 1977"),
  ("1986-10-15", "nym", "The Mets won a 16-inning Game 6 in Houston to clinch the National League pennant.", "1986 National League Championship Series", "October 15"),
  ("1986-10-25", "nym", "Game 6: Mookie Wilson's ground ball rolled through Bill Buckner's legs and the Mets came back to win in the 10th.", "1986 World Series", "October 25"),
  ("1986-10-27", "nym", "The Mets beat the Red Sox in Game 7 to win the World Series.", "1986 World Series", "October 27"),
  ("1999-10-17", "nym", "Robin Ventura's \"grand slam single\" won NLCS Game 5 in the 15th inning.", "Grand Slam Single", "October 17, 1999"),
  ("2001-09-21", "nym", "Mike Piazza's home run beat the Braves in the first New York game after 9/11.", "Mike Piazza", "September 21, 2001"),
  ("2009-04-13", "nym", "The first regular-season game at Citi Field.", "Citi Field", "April 13, 2009"),
  ("2012-06-01", "nym", "Johan Santana threw the first no-hitter in Mets history.", "Johan Santana", "June 1, 2012"),
  ("1926-11-16", "nyr", "The Rangers played their first game, beating the Montreal Maroons 1–0 at Madison Square Garden.", "New York Rangers", "November 16, 1926"),
  ("1928-04-14", "nyr", "The Rangers won their first Stanley Cup, in only their second season.", "1928 Stanley Cup Final", "April 14"),
  ("1933-04-13", "nyr", "The Rangers won their second Stanley Cup.", "1933 Stanley Cup Final", "April 13"),
  ("1940-04-13", "nyr", "Bryan Hextall's overtime goal won the Rangers their third Stanley Cup.", "1940 Stanley Cup Final", "April 13"),
  ("1968-02-18", "nyr", "The Rangers played their first game at the new Madison Square Garden.", "Madison Square Garden", "February 18, 1968"),
  ("1994-05-25", "nyr", "Mark Messier guaranteed a win, then scored a hat trick in Game 6 against the Devils.", "Mark Messier", "hat trick"),
  ("1994-05-27", "nyr", "Stéphane Matteau's double-overtime goal in Game 7 beat the Devils and sent the Rangers to the Stanley Cup Final.", "Stéphane Matteau", "May 27, 1994"),
  ("1994-06-14", "nyr", "The Rangers beat the Canucks in Game 7 to win the Stanley Cup, ending a 54-year wait.", "1994 Stanley Cup Final", "June 14"),
  ("2006-01-12", "nyr", "The Rangers retired Mark Messier's number 11.", "Mark Messier", "January 12, 2006"),
  ("1972-10-07", "nyi", "The Islanders played their first game, losing 3–2 to the Atlanta Flames at Nassau Coliseum.", "1972–73 New York Islanders season", "October 7"),
  ("1980-05-24", "nyi", "Bob Nystrom's overtime goal won the Islanders their first Stanley Cup.", "1980 Stanley Cup Final", "May 24"),
  ("1981-01-24", "nyi", "Mike Bossy scored 50 goals in 50 games.", "Mike Bossy", "January 24, 1981"),
  ("1981-05-21", "nyi", "The Islanders won their second straight Stanley Cup.", "1981 Stanley Cup Final", "May 21"),
  ("1982-05-16", "nyi", "The Islanders won their third straight Stanley Cup.", "1982 Stanley Cup Final", "May 16"),
  ("1983-05-17", "nyi", "The Islanders swept the Oilers for their fourth straight Stanley Cup.", "1983 Stanley Cup Final", "May 17"),
  ("1987-04-18", "nyi", "The \"Easter Epic\" began: Game 7 against the Capitals went to a fourth overtime, and Pat LaFontaine won it early on Easter morning.", "Easter Epic", "LaFontaine"),
  ("1993-05-14", "nyi", "David Volek's overtime goal in Game 7 knocked out the two-time champion Penguins.", "David Volek", "1993"),
  ("2015-10-09", "nyi", "The Islanders played their first game at Barclays Center in Brooklyn.", "Barclays Center", "October 9, 2015"),
  ("2021-11-20", "nyi", "The Islanders opened UBS Arena.", "UBS Arena", "November 20, 2021"),
  # meetings between them
  ("1975-04-11", "nyi", "J.P. Parisé scored 11 seconds into overtime to knock the Rangers out of the playoffs.", "J. P. Parisé", "Rangers", "nyr"),
  ("1984-04-10", "nyi", "Ken Morrow's overtime goal in Game 5 knocked the Rangers out of the playoffs.", "Ken Morrow", "Rangers", "nyr"),
  ("1997-06-16", "nym", "The first regular-season Subway Series game: the Mets won 6–0 at Yankee Stadium behind Dave Mlicki.", "Subway Series", "June 16, 1997", "nyy"),
  ("2009-06-12", "nyy", "Luis Castillo dropped Alex Rodriguez's pop-up with two outs in the 9th, and the Yankees beat the Mets 9–8.", "Luis Castillo (second baseman)", "June 12, 2009", "nym"),
]

def get(url, tries=3):
  for i in range(tries):
    try:
      with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return json.load(r)
    except Exception as e:
      if i == tries - 1: print("  failed", url, e, file=sys.stderr); return {}
      time.sleep(1 + i)

def jobs():
  out = []
  for k, (sp, lg, _) in TEAMS.items():
    last = NOW.year + (1 if lg == "nhl" and NOW.month >= 8 else 0)
    for season in range(1993 if lg == "mlb" else 1994, last + 1):
      for st in (2, 3):
        out.append((k, sp, lg, season, st))
  return out

def fetch(j):
  k, sp, lg, season, st = j
  d = get(f"https://site.api.espn.com/apis/site/v2/sports/{sp}/{lg}/teams/{k}/schedule?season={season}&seasontype={st}")
  return j, d.get("events", [])

RIVAL = {"nyr": "NYI", "nyi": "NYR", "nyy": "NYM", "nym": "NYY"}

def story(k, gid):
  """Venue, attendance and two or three stars of a crosstown game, from ESPN's box score."""
  sp, lg, _ = TEAMS[k]
  d = get(f"https://site.api.espn.com/apis/site/v2/sports/{sp}/{lg}/summary?event={gid}")
  if not d: return None
  gi = d.get("gameInfo") or {}
  comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
  score = {c["team"]["abbreviation"]: int(float(c.get("score") or 0)) for c in comp.get("competitors", []) if c.get("team")}
  if len(score) != 2: return None
  win = max(score, key=score.get) if len(set(score.values())) == 2 else None
  cands = []
  for tm in (d.get("boxscore") or {}).get("players", []):
    ab = tm["team"]["abbreviation"]
    for grp in tm.get("statistics", []):
      lab = grp.get("labels") or []
      gname = grp.get("name") or grp.get("type") or ""
      for a in grp.get("athletes", []):
        st = dict(zip(lab, a.get("stats") or []))
        nm = (a.get("athlete") or {}).get("displayName", "").strip()
        if not nm: continue
        num = lambda x: int(float(st.get(x) or 0)) if re.match(r"^-?[\d.]+$", str(st.get(x) or "0")) else 0
        mine = 1 if ab == win else 0
        if lg == "nhl":
          if gname in ("forwards", "defenses"):
            g, a_ = num("G"), num("A")
            if g or a_ >= 2:
              line = (f"{g} goals" if g > 1 else "1 goal" if g else "") + (", " if g and a_ else "") + (f"{a_} assist{'s' if a_ > 1 else ''}" if a_ else "")
              if g >= 3: line = "Hat trick" + (f", {a_} assist{'s' if a_ > 1 else ''}" if a_ else "")
              cands.append((g * 3 + a_ * 2 + mine * 2, ab, nm, line))
          elif gname == "goalies":
            sv, ga = num("SV"), num("GA")
            if mine and sv:
              cands.append((4 + (6 if ga == 0 else 0) + sv / 10, ab, nm, f"Shutout, {sv} saves" if ga == 0 else f"{sv} saves"))
        else:
          if gname == "batting":
            hr, rbi, h = num("HR"), num("RBI"), num("H")
            if hr or rbi >= 2 or h >= 3:
              bits = ([f"{hr} HR" if hr > 1 else "HR"] if hr else []) + ([f"{rbi} RBI"] if rbi else []) + ([f"{h} hits"] if h >= 3 and not hr else [])
              cands.append((hr * 4 + rbi * 1.5 + h + mine * 2, ab, nm, ", ".join(bits)))
          elif gname == "pitching":
            dec = " ".join(n.get("text", "") for n in (a.get("notes") or []) if n.get("type") == "pitchingDecision")
            ip = st.get("IP", "0"); er = num("ER"); kk = num("K")
            if dec.startswith("W"):
              cands.append((5 + float(ip or 0) / 2, ab, nm, f"Win, {ip} IP, {er} ER" + (f", {kk} K" if kk >= 6 else "")))
            elif dec.startswith("S"):
              cands.append((3, ab, nm, "Save"))
  cands.sort(key=lambda c: -c[0])
  stars = [[c[1], c[2], c[3]] for c in cands[:3]]
  v = (gi.get("venue") or {}).get("fullName", "")
  return {"v": re.sub(r"\s+", " ", v).strip(), "a": int(gi.get("attendance") or 0), "s": stars}

def clean(s): return re.sub(r"\s+", " ", s or "").strip()

def round_name(lg, conf, ev, idx):
  c = ev["competitions"][0]
  notes = c.get("notes") or []
  h = (notes[0].get("headline") or "") if notes else ""
  h = re.sub(r"\s*-+\s*(game\s*\d+.*)?$", "", h, flags=re.I).strip().lower()
  slug = ((c.get("type") or {}).get("slug") or "")
  if lg == "mlb":
    if "world series" in h or slug == "final": return "World Series"
    if "wild card" in h or re.search(r"\b(al|nl)wc\b", h): return "Wild Card"
    if "championship" in h or re.search(r"\b(al|nl)cs\b", h) or slug == "semifinal": return conf + "CS"
    if "division" in h or re.search(r"\b(al|nl)ds\b", h) or slug == "quarterfinal": return conf + "DS"
    return "Wild Card" if h or slug else "Playoffs"
  if "qualif" in h: return "Qualifying Round"
  if re.search(r"\b(east|west)(ern)?\b.*\bfinals?\b", h) and "semi" not in h and "quarter" not in h: return "Conference Final"
  if "stanley cup final" in h: return "Stanley Cup Final"
  if "stanley cup semifinal" in h or "conference final" in h: return "Conference Final"
  if "quarterfinal" in h or "first round" in h or "1st round" in h: return "First Round"
  if "semifinal" in h or "second round" in h or "2nd round" in h: return "Second Round"
  return ["First Round", "Second Round", "Conference Final", "Stanley Cup Final"][min(idx, 3)]

def build():
  rows = []
  with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(fetch, jobs()))
  for (k, sp, lg, season, st), evs in res:
    conf = TEAMS[k][2]
    games = []
    seen = set()
    for ev in evs:
      c = ev["competitions"][0]
      if c["status"]["type"]["name"] != "STATUS_FINAL": continue
      me = [x for x in c["competitors"] if x["team"]["abbreviation"].lower() == k or x["team"].get("id") and x["team"]["abbreviation"].upper() == k.upper()]
      them = [x for x in c["competitors"] if x not in me]
      if not me or not them: continue
      me, them = me[0], them[0]
      sc = lambda x: int(float((x.get("score") or {}).get("value", (x.get("score") or {}).get("displayValue", 0)) or 0)) if isinstance(x.get("score"), dict) else int(x.get("score") or 0)
      ms, ts = sc(me), sc(them)
      dt = datetime.strptime(ev["date"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc).astimezone(ET)
      key = (dt.date(), them["team"]["abbreviation"], ms, ts)
      if key in seen: continue
      seen.add(key)
      det = c["status"]["type"].get("detail") or ""
      m = re.match(r"Final/(.+)", det)
      games.append({"dt": dt, "o": them["team"]["abbreviation"].strip(), "on": clean(them["team"].get("shortDisplayName")),
                    "ms": ms, "ts": ts, "h": 1 if me.get("homeAway") == "home" else 0, "x": m.group(1) if m else "", "ev": ev})
    games.sort(key=lambda g: g["dt"])
    if st == 3:
      # group into series by opponent in order
      series = []
      for g in games:
        if series and series[-1]["o"] == g["o"]: series[-1]["g"].append(g)
        else: series.append({"o": g["o"], "g": [g]})
      for i, s in enumerate(series):
        rn = round_name(lg, conf, s["g"][0]["ev"], i)
        w = l = 0
        for n, g in enumerate(s["g"]):
          if g["ms"] > g["ts"]: w += 1
          else: l += 1
          g["p"] = rn; g["n"] = n + 1; g["s"] = f"{w}-{l}"
        last = s["g"][-1]
        if last["ms"] > last["ts"]:
          last["c"] = 2 if rn in ("World Series", "Stanley Cup Final") else 1
        else:
          last["c"] = -1
    for g in games:
      rows.append([g["dt"].strftime("%m-%d"), g["dt"].year, k, g["o"], g["on"], g["ms"], g["ts"], g["h"], g["x"],
                   g.get("p", ""), g.get("n", 0), g.get("s", ""), g.get("c", 0),
                   g["ev"]["id"] if g["o"] == RIVAL[k] else ""])
  rows.sort(key=lambda r: (r[0], r[1], r[2]))
  by = {}
  for r in rows: by.setdefault(r[0], []).append(r[1:])
  moments = {}
  for m in MOMENTS:
    d, k, text = m[0], m[1], m[2]
    vs = m[5] if len(m) > 5 else ""
    moments.setdefault(d[5:], []).append([int(d[:4]), k, text, vs])
  ids = sorted({(r[2], r[13]) for r in rows if r[13]}, key=lambda x: x[1])
  stories = {}
  with ThreadPoolExecutor(6) as ex:
    for gid, st in ex.map(lambda x: (x[1], story(x[0], x[1])), ids):
      if st: stories[gid] = st
  print(len(stories), "crosstown box scores", file=sys.stderr)
  out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.json")
  if "--keep-people" in sys.argv and os.path.exists(out):
    old = json.load(open(out)); born, facts = old.get("born", {}), old.get("facts", {})
  else:
    import history_people
    born, facts = history_people.people_data(lambda m: print(m, file=sys.stderr, flush=True))
  return {"built": NOW.strftime("%Y-%m-%d"), "from": {"mlb": 1993, "nhl": 1994},
          "born_cols": ["year", "team", "name", "years with team", "alive", "commons image", "score"], "born": born,
          "facts_cols": ["year", "team", "kind", "text", "commons image"], "facts": facts,
          "cols": ["year", "team", "opp", "oppName", "teamScore", "oppScore", "home", "extra", "round", "game", "series", "clinch", "espnId (crosstown games only)"],
          "story_cols": "v venue, a attendance, s stars [team, player, line]", "stories": stories,
          "days": by, "moments": moments}, len(rows)

MONTHS = "January February March April May June July August September October November December".split()
def needles(n):
  m = re.match(r"(\w+) (\d+)(?:, (\d{4}))?$", n)
  if not m or m.group(1) not in MONTHS: return [n]
  mo, d, y = m.groups(); mi = MONTHS.index(mo) + 1
  out = [f"{mo} {d}", f"{d} {mo}", f"{mo[:3]} {d}", f"{mo}&nbsp;{d}", f"{d}&nbsp;{mo}", f"|{mi}|{d}", f"| {mi} | {d}"]
  return out

def verify():
  bad = 0
  for m in MOMENTS:
    d, k, text, art, needle = m[:5]
    u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({"action": "query", "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1, "titles": art, "format": "json", "formatversion": 2})
    j = {}
    for i in range(5):
      j = get(u, 1)
      if j: break
      time.sleep(5 * (i + 1))
    pages = (j.get("query") or {}).get("pages") or []
    txt = " ".join(((p.get("revisions") or [{}])[0].get("slots") or {}).get("main", {}).get("content", "") for p in pages)
    ok = any(x in txt for x in needles(needle)) and d[:4] in txt
    if not ok: bad += 1
    print("OK  " if ok else "FAIL", d, art, "|", needle, "" if ok else f"(article {len(txt)} chars)", flush=True)
    time.sleep(1.5)
  print(bad, "to check")

if __name__ == "__main__":
  if "--verify" in sys.argv: verify(); sys.exit()
  data, n = build()
  out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "history.json")
  with open(out, "w") as f: json.dump(data, f, separators=(",", ":"), ensure_ascii=False)
  print(n, "games,", len(data["days"]), "days,", os.path.getsize(out), "bytes")
