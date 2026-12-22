"""Fun facts for the History tab, used by history.py.

- FACTS: milestones, trades, signings, debuts and honours for Yankees, Mets, Rangers and
  Islanders players. Each is checked at build time: the date must appear in the player's
  Wikipedia article within a few hundred characters of a keyword. Facts that fail are dropped
  (the build prints them).
- Birthdays: every player on Wikipedia's all-time team rosters, with years on the team, birth
  date, photo and whether they are alive (from Wikidata). Longtime players rank first."""
import json, re, time, urllib.request, urllib.parse
from datetime import datetime

UA = {"User-Agent": "GameDayApp/1.0 (family sports page)"}
TEAMWORD = {"nyy": "Yankees", "nym": "Mets", "nyr": "Rangers", "nyi": "Islanders"}

# date, team, kind, text, Wikipedia article, date as written there, keyword near it (default: team name)
FACTS = [
  ("1991-10-04", "nyr", "Trade", "The Rangers traded for Mark Messier, who would captain them to the 1994 Stanley Cup.", "Mark Messier", "October 4, 1991", ""),
  ("1996-07-21", "nyr", "Signing", "Wayne Gretzky signed with the Rangers, reuniting with Mark Messier.", "Wayne Gretzky", "July 21, 1996", ""),
  ("1999-04-18", "nyr", "Farewell", "Wayne Gretzky played the last game of his career, at Madison Square Garden.", "Wayne Gretzky", "April 18, 1999", "final"),
  ("2000-07-13", "nyr", "Signing", "Mark Messier came home, signing again with the Rangers.", "Mark Messier", "July 13, 2000", ""),
  ("2004-01-23", "nyr", "Trade", "The Rangers traded for Jaromír Jágr.", "Jaromír Jágr", "January 23, 2004", ""),
  ("2004-02-04", "nyr", "Honor", "The Rangers retired Mike Richter's number 35.", "Mike Richter", "February 4, 2004", "retire"),
  ("2008-01-24", "nyr", "Honor", "The Rangers retired Brian Leetch's number 2.", "Brian Leetch", "January 24, 2008", "retire"),
  ("2019-07-01", "nyr", "Signing", "Artemi Panarin signed with the Rangers.", "Artemi Panarin", "July 1, 2019", ""),
  ("2020-03-05", "nyr", "Milestone", "Mika Zibanejad scored five goals in one game, including the overtime winner.", "Mika Zibanejad", "March 5, 2020", "five"),
  ("2022-01-28", "nyr", "Honor", "The Rangers retired Henrik Lundqvist's number 30.", "Henrik Lundqvist", "January 28, 2022", "retire"),
  ("2005-10-08", "nyr", "Debut", "Henrik Lundqvist played his first NHL game.", "Henrik Lundqvist", "October 8, 2005", ""),
  ("1973-05-15", "nyi", "Draft", "The Islanders drafted Denis Potvin first overall.", "1973 NHL amateur draft", "May 15, 1973", "Potvin"),
  ("1979-11-28", "nyi", "Milestone", "Billy Smith became the first NHL goalie credited with scoring a goal.", "Billy Smith (ice hockey)", "November 28, 1979", "goal"),
  ("1980-03-10", "nyi", "Trade", "The Islanders traded for Butch Goring, the missing piece of their dynasty.", "Butch Goring", "March 10, 1980", ""),
  ("1986-01-02", "nyi", "Milestone", "Mike Bossy scored his 500th goal.", "Mike Bossy", "January 2, 1986", "500"),
  ("1990-02-13", "nyi", "Milestone", "Bryan Trottier scored his 500th goal.", "Bryan Trottier", "February 13, 1990", "500"),
  ("1992-03-03", "nyi", "Honor", "The Islanders retired Mike Bossy's number 22.", "Mike Bossy", "March 3, 1992", "retire"),
  ("2007-11-03", "nyi", "Milestone", "Al Arbour came back to coach his 1,500th game for the Islanders, at age 75.", "Al Arbour", "November 3, 2007", "1,500"),
  ("2009-06-26", "nyi", "Draft", "The Islanders drafted John Tavares first overall.", "2009 NHL entry draft", "June 26", "Tavares"),
  ("2016-04-24", "nyi", "Milestone", "John Tavares scored in double overtime to win the Islanders' first playoff series since 1993.", "John Tavares (ice hockey)", "April 24, 2016", "overtime"),
  ("2018-06-20", "nyi", "Honor", "Mathew Barzal won the Calder Trophy as the NHL's best rookie.", "Mathew Barzal", "June 20, 2018", "Calder"),
  ("1925-06-01", "nyy", "Milestone", "Lou Gehrig's streak of 2,130 straight games began.", "Lou Gehrig", "June 1, 1925", ""),
  ("1934-07-13", "nyy", "Milestone", "Babe Ruth hit his 700th home run.", "Babe Ruth", "July 13, 1934", "700"),
  ("1936-05-03", "nyy", "Debut", "Joe DiMaggio played his first game for the Yankees.", "Joe DiMaggio", "May 3, 1936", ""),
  ("1939-05-02", "nyy", "Milestone", "Lou Gehrig's streak of 2,130 straight games ended when he took himself out of the lineup.", "Lou Gehrig", "May 2, 1939", ""),
  ("1951-04-17", "nyy", "Debut", "Mickey Mantle played his first game for the Yankees.", "Mickey Mantle", "April 17, 1951", ""),
  ("1967-05-14", "nyy", "Milestone", "Mickey Mantle hit his 500th home run.", "Mickey Mantle", "May 14, 1967", "500"),
  ("1969-06-08", "nyy", "Honor", "The Yankees retired Mickey Mantle's number 7.", "Mickey Mantle", "June 8, 1969", "retire"),
  ("1976-11-29", "nyy", "Signing", "Reggie Jackson signed with the Yankees.", "Reggie Jackson", "November 29, 1976", ""),
  ("1987-07-18", "nyy", "Record", "Don Mattingly homered for the 8th straight game, tying the major league record.", "Don Mattingly", "July 18, 1987", ""),
  ("1993-09-04", "nyy", "Milestone", "Jim Abbott, born without a right hand, threw a no-hitter for the Yankees.", "Jim Abbott", "September 4, 1993", "no-hitter"),
  ("1995-05-29", "nyy", "Debut", "Derek Jeter played his first game for the Yankees.", "Derek Jeter", "May 29, 1995", ""),
  ("1996-05-14", "nyy", "Milestone", "Dwight Gooden threw a no-hitter for the Yankees.", "Dwight Gooden", "May 14, 1996", "no-hitter"),
  ("2003-06-03", "nyy", "Honor", "Derek Jeter was named Yankees captain.", "Derek Jeter", "June 3, 2003", "captain"),
  ("2003-06-13", "nyy", "Milestone", "Roger Clemens won his 300th game and struck out his 4,000th batter in the same game.", "Roger Clemens", "June 13, 2003", "300"),
  ("2004-02-16", "nyy", "Trade", "The Yankees traded for Alex Rodriguez.", "Alex Rodriguez", "February 16, 2004", ""),
  ("2007-08-04", "nyy", "Milestone", "Alex Rodriguez hit his 500th home run.", "Alex Rodriguez", "August 4, 2007", "500"),
  ("2009-06-28", "nyy", "Milestone", "Mariano Rivera earned his 500th save, against the Mets at Citi Field.", "Mariano Rivera", "June 28, 2009", "500"),
  ("2009-09-11", "nyy", "Record", "Derek Jeter passed Lou Gehrig for the most hits in Yankees history.", "Derek Jeter", "September 11, 2009", "Gehrig"),
  ("2010-08-04", "nyy", "Milestone", "Alex Rodriguez hit his 600th home run.", "Alex Rodriguez", "August 4, 2010", "600"),
  ("2013-09-26", "nyy", "Farewell", "Mariano Rivera pitched his last game at Yankee Stadium.", "Mariano Rivera", "September 26, 2013", ""),
  ("2016-08-13", "nyy", "Debut", "Aaron Judge homered in his first major league at-bat.", "Aaron Judge", "August 13, 2016", ""),
  ("2017-12-11", "nyy", "Trade", "The Yankees traded for Giancarlo Stanton.", "Giancarlo Stanton", "December 11, 2017", ""),
  ("2019-12-18", "nyy", "Signing", "Gerrit Cole signed with the Yankees.", "Gerrit Cole", "December 18, 2019", ""),
  ("2022-12-21", "nyy", "Honor", "Aaron Judge was named Yankees captain.", "Aaron Judge", "December 21, 2022", "captain"),
  ("2023-12-06", "nyy", "Trade", "The Yankees traded for Juan Soto.", "Juan Soto", "December 6, 2023", ""),
  ("1967-04-13", "nym", "Debut", "Tom Seaver pitched his first game for the Mets.", "Tom Seaver", "April 13, 1967", ""),
  ("1970-04-22", "nym", "Record", "Tom Seaver struck out 19 Padres, including the last 10 in a row.", "Tom Seaver", "April 22, 1970", ""),
  ("1972-05-11", "nym", "Trade", "Willie Mays came home to New York in a trade to the Mets.", "Willie Mays", "May 11, 1972", ""),
  ("1983-05-06", "nym", "Debut", "Darryl Strawberry played his first game for the Mets.", "Darryl Strawberry", "May 6, 1983", ""),
  ("1983-06-15", "nym", "Trade", "The Mets traded for Keith Hernandez.", "Keith Hernandez", "June 15, 1983", ""),
  ("1984-04-07", "nym", "Debut", "Dwight Gooden pitched his first game for the Mets.", "Dwight Gooden", "April 7, 1984", ""),
  ("1984-12-10", "nym", "Trade", "The Mets traded for Gary Carter.", "Gary Carter", "December 10, 1984", ""),
  ("1988-07-24", "nym", "Honor", "The Mets retired Tom Seaver's number 41.", "Tom Seaver", "July 24, 1988", "retire"),
  ("1998-05-22", "nym", "Trade", "The Mets traded for Mike Piazza.", "Mike Piazza", "May 22, 1998", ""),
  ("2004-07-21", "nym", "Debut", "David Wright played his first game for the Mets.", "David Wright", "July 21, 2004", ""),
  ("2008-02-02", "nym", "Trade", "The Mets traded for Johan Santana.", "Johan Santana", "February 2, 2008", ""),
  ("2013-03-05", "nym", "Honor", "David Wright was named Mets captain.", "David Wright", "March 5, 2013", "captain"),
  ("2016-05-07", "nym", "Milestone", "Bartolo Colón, age 42, hit the first home run of his career.", "Bartolo Colón", "May 7, 2016", "home run"),
  ("2016-07-30", "nym", "Honor", "The Mets retired Mike Piazza's number 31.", "Mike Piazza", "July 30, 2016", "retire"),
  ("2018-11-14", "nym", "Honor", "Jacob deGrom won the Cy Young Award.", "Jacob deGrom", "November 14, 2018", "Cy Young"),
  ("2019-09-28", "nym", "Record", "Pete Alonso hit his 53rd home run, the most ever by a rookie.", "Pete Alonso", "September 28, 2019", "53"),
  ("2021-01-07", "nym", "Trade", "The Mets traded for Francisco Lindor.", "Francisco Lindor", "January 7, 2021", ""),
  ("2021-03-31", "nym", "Signing", "Francisco Lindor signed a 10-year deal with the Mets.", "Francisco Lindor", "March 31, 2021", ""),
  ("2024-12-11", "nym", "Signing", "Juan Soto signed with the Mets.", "Juan Soto", "December 11, 2024", ""),
]

ROSTERS = {"nyy": "New York Yankees all-time roster", "nym": "New York Mets all-time roster",
           "nyr": "List of New York Rangers players", "nyi": "List of New York Islanders players"}

def wapi(params):
  params = {**params, "format": "json", "formatversion": 2}
  u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
  for i in range(6):
    try:
      with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
        return json.load(r)
    except Exception:
      time.sleep(5 * (i + 1))
  return {}

def wikitext(title):
  j = wapi({"action": "query", "titles": title, "prop": "revisions", "rvprop": "content", "rvslots": "main", "redirects": 1})
  try: return j["query"]["pages"][0]["revisions"][0]["slots"]["main"]["content"]
  except Exception: return ""

def check_facts(log=print):
  ok, cache = [], {}
  for f in FACTS:
    d, k, kind, text, art, needle, kw = f
    if art not in cache:
      cache[art] = wikitext(art); time.sleep(1.2)
    t = cache[art].replace("&nbsp;", " ")
    kw = kw or TEAMWORD[k]
    m = re.match(r"(\w+) (\d+)(?:, (\d{4}))?$", needle)
    forms = [needle]
    if m:
      mo, dd, yy = m.groups()
      forms += [f"{dd} {mo} {yy}" if yy else f"{dd} {mo}", f"{mo} {dd}"]
    hit = False
    for fm in forms:
      for mt in re.finditer(re.escape(fm), t):
        win = t[max(0, mt.start() - 500): mt.end() + 500]
        if kw.lower() in win.lower() and d[:4] in win:
          hit = True; break
      if hit: break
    log(("OK   " if hit else "DROP ") + d + " " + art + " | " + needle + " ~ " + kw)
    if hit: ok.append({"d": d, "k": k, "kind": kind, "t": text, "a": art})
  return ok

def _years(s):
  s = re.sub(r"<br\s*/?>", ", ", s)
  out = []
  for a, b in re.findall(r"(\d{4})\s*(?:[–—-]\s*(\d{4}|[Pp]resent))?", s):
    a = int(a); b = datetime.now().year if b and b.lower() == "present" else int(b) if b else a
    out.append((a, b))
  return out

def roster(team):
  txt = wikitext(ROSTERS[team])
  people = {}
  for line in txt.split("\n"):
    if not (line.startswith("*") or line.startswith("|")): continue
    m = re.search(r"\{\{sortname\|([^}]*)\}\}", line)
    if m:
      ps = [x.strip() for x in m.group(1).split("|")]
      pos = [x for x in ps if "=" not in x]
      named = dict(x.split("=", 1) for x in ps if "=" in x)
      if "nolink" in named or len(pos) < 2: continue
      title = pos[2] if len(pos) > 2 and pos[2] else f"{pos[0]} {pos[1]}"
      if named.get("dab"): title += f" ({named['dab'].strip()})"
    else:
      m = re.search(r"\[\[([^\]|#]+)(?:\|[^\]]*)?\]\]", line)
      if not m: continue
      title = m.group(1).strip()
    rest = line[m.end():]
    ys = None
    for part in re.split(r"\|\||,(?![^{]*\})", rest):
      p = re.sub(r"\{\{sort\|[^|]*\|([^}]*)\}\}", r"\1", part)
      if re.search(r"\b(18|19|20)\d{2}\b", p) and not re.search(r"flag", p):
        ys = _years(p if team in ("nyr", "nyi") else rest); break
    if not ys: continue
    if team in ("nyr", "nyi"):
      seasons = sum(max(1, b - a) for a, b in ys)
    else:
      seasons = sum(b - a + 1 for a, b in ys)
    span = ", ".join(f"{a}" if a == b else f"{a}–{b}" for a, b in ys)
    if title not in people or people[title]["s"] < seasons:
      people[title] = {"team": team, "s": seasons, "span": span}
  return people

def qids(titles):
  out = {}
  tl = list(titles)
  for i in range(0, len(tl), 50):
    j = wapi({"action": "query", "titles": "|".join(tl[i:i + 50]), "prop": "pageprops", "ppprop": "wikibase_item", "redirects": 1})
    q = j.get("query", {})
    back = {}
    for r in q.get("normalized", []) + q.get("redirects", []):
      back[r["to"]] = back.get(r["from"], r["from"])
    for p in q.get("pages", []):
      qid = (p.get("pageprops") or {}).get("wikibase_item")
      if qid:
        src = p["title"]
        while src in back and src not in titles: src = back[src]
        out[src if src in titles else p["title"]] = qid
    time.sleep(0.3)
  return out

def sparql(q, log=print):
  data = urllib.parse.urlencode({"query": q, "format": "json"}).encode()
  for i in range(8):
    try:
      req = urllib.request.Request("https://query.wikidata.org/sparql", data=data, headers={**UA, "Accept": "application/sparql-results+json", "Content-Type": "application/x-www-form-urlencoded"})
      with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["results"]["bindings"]
    except Exception as e:
      log(f"  wikidata busy ({e}); waiting a minute"); time.sleep(65)
  return []

def people_data(log=print):
  facts = check_facts(log)
  players = {}
  for k in ROSTERS:
    r = roster(k); log(f"{k}: {len(r)} players on the roster page")
    for t, v in r.items():
      if t not in players or players[t]["s"] < v["s"]: players[t] = v
    time.sleep(1)
  arts = set(players) | {f["a"] for f in facts}
  q = qids(arts); log(f"{len(q)} Wikidata ids")
  info = {}
  ids = sorted(set(q.values()))
  for i in range(0, len(ids), 2500):
    vals = " ".join("wd:" + x for x in ids[i:i + 2500])
    rows = sparql(f"""SELECT ?p ?born ?prec ?dead ?img ?links WHERE {{ VALUES ?p {{ {vals} }}
      OPTIONAL {{ ?p p:P569/psv:P569 ?bv. ?bv wikibase:timeValue ?born; wikibase:timePrecision ?prec. }}
      OPTIONAL {{ ?p wdt:P570 ?dead }} OPTIONAL {{ ?p wdt:P18 ?img }} OPTIONAL {{ ?p wikibase:sitelinks ?links }} }}""", log)
    for b in rows:
      qid = b["p"]["value"].rsplit("/", 1)[1]
      cur = info.setdefault(qid, {})
      if "born" in b and b.get("prec", {}).get("value") == "11" and not b["born"]["value"].startswith("-"): cur["born"] = b["born"]["value"][:10]
      if "dead" in b: cur["dead"] = 1
      if "img" in b and "img" not in cur: cur["img"] = urllib.parse.unquote(b["img"]["value"].rsplit("/", 1)[1])
      if "links" in b: cur["links"] = int(b["links"]["value"])
    if i + 2500 < len(ids): time.sleep(65)
  born = {}
  for t, v in players.items():
    x = info.get(q.get(t, ""), {})
    if not x.get("born"): continue
    score = v["s"] * 3 + min(x.get("links", 0), 60) / 4 + (2 if x.get("img") else 0)
    if v["s"] < 2 and x.get("links", 0) < 12: continue
    name = re.sub(r"\s*\((?:baseball|ice hockey|pitcher|catcher|infielder|outfielder|[^)]*player)\)$", "", t)
    born.setdefault(x["born"][5:], []).append([int(x["born"][:4]), v["team"], name, v["span"], 0 if x.get("dead") else 1, x.get("img", ""), round(score, 1)])
  for md in born:
    born[md] = sorted(born[md], key=lambda r: -r[6])[:4]
  fx = {}
  for f in facts:
    x = info.get(q.get(f["a"], ""), {})
    fx.setdefault(f["d"][5:], []).append([int(f["d"][:4]), f["k"], f["kind"], f["t"], x.get("img", "")])
  return born, fx
