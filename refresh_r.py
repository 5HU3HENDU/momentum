#!/usr/bin/env python3
"""Daily refresh of the Co-Trend page (r.html) from NSE bhavcopy.

What it does
  1. Finds the last 7 trading sessions that have a published NSE bhavcopy
     (weekends skipped, holiday files that duplicate the previous session dropped).
  2. Recomputes the co-trend score for every NSE EQ stock traded in all 7 sessions.
  3. Rewrites r-data.json and re-inlines that data into r.html, keeping the page
     template that already lives in r.html.

Exit codes: 0 = page up to date (changed or not), 1 = could not build.

No third-party packages. Works on a GitHub runner, in a codespace, or locally.
"""

import csv
import datetime
import hashlib
import json
import math
import os
import sys
import tempfile
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(tempfile.gettempdir(), "bhavcopy-cache")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
WINDOW = 7
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
HOSTS = ["https://nsearchives.nseindia.com", "https://archives.nseindia.com"]
EQUITY_L = "/content/equities/EQUITY_L.csv"


def log(*a):
    print(*a, flush=True)


def summary(text):
    """Write to the GitHub Actions run summary when running there."""
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


THROTTLED = {"hit": False}


def fetch(url, tries=3):
    """Return bytes, or None when the file is not there / not usable."""
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": UA,
                "Accept": "text/csv,*/*",
                "Accept-Language": "en-US,en;q=0.9",
            })
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            log("  http %s on %s (try %d)" % (e.code, url, i + 1))
            if e.code in (403, 429):
                # NSE throttles a runner that asks too often; back off properly
                THROTTLED["hit"] = True
                time.sleep(20 * (i + 1))
                continue
        except Exception as e:
            log("  %s on %s (try %d)" % (e, url, i + 1))
        time.sleep(2 + 2 * i)
    return None


def bhavcopy(day):
    """Raw bytes of sec_bhavdata_full for one date, cached in /tmp."""
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, day.strftime("%d%m%Y") + ".csv")
    if os.path.exists(fn) and os.path.getsize(fn) > 50000:
        return open(fn, "rb").read()
    for host in HOSTS:
        data = fetch("%s/products/content/sec_bhavdata_full_%s.csv"
                     % (host, day.strftime("%d%m%Y")))
        if data and len(data) > 50000 and data[:6] == b"SYMBOL":
            open(fn, "wb").write(data)
            log("  fetched bhavcopy %s (%d bytes, %s)" % (day, len(data), host.split("//")[1]))
            return data
    return None


def wait_for_today(minutes):
    """Wait for the day's bhavcopy when NSE publishes late.

    NSE's publication time moves around (18:25 one day, past 20:00 another), so the
    scheduled run waits for the day's own file instead of publishing yesterday's again.
    """
    if minutes <= 0:
        return
    today = datetime.datetime.now(IST).date()
    if today.weekday() > 4:
        return
    deadline = time.time() + minutes * 60
    while True:
        if bhavcopy(today):
            log("  today's bhavcopy (%s) is published" % today)
            return
        if THROTTLED["hit"]:
            log("  NSE is refusing our requests (403/429), not withholding the file; "
                "stopping the wait and building with what is already available")
            return
        left = int((deadline - time.time()) / 60)
        if left <= 0:
            log("  gave up waiting for today's bhavcopy after %d minutes" % minutes)
            return
        log("  today's bhavcopy not published yet; waiting 3 min (up to %d min more)" % left)
        time.sleep(180)


def session_date(data):
    """The trading date the file itself declares (DATE1), not the file name.

    NSE republishes the previous session's file under a holiday's date, so the file
    name cannot be trusted; DATE1 always names the session its rows belong to.
    """
    try:
        row = data.decode("utf-8", "ignore").split("\n", 2)[1]
        return datetime.datetime.strptime(row.split(",")[2].strip(), "%d-%b-%Y").date()
    except (IndexError, ValueError):
        return None


def sessions(count=WINDOW):
    """The last `count` trading sessions, oldest first, keyed by the date inside each file."""
    today = datetime.datetime.now(IST).date()
    found = {}
    misses = 0
    for back in range(0, 40):
        day = today - datetime.timedelta(days=back)
        if day.weekday() > 4:
            continue
        data = bhavcopy(day)
        if not data:
            misses += 1
            log("  no bhavcopy published for %s (%d weekday in a row)" % (day, misses))
            if misses >= 3:
                raise SystemExit("three weekdays in a row with no usable file - stopping "
                                 "rather than hammering NSE; nothing was published")
            continue
        misses = 0
        time.sleep(1.5)   # space the requests out; NSE throttles bursts
        real = session_date(data)
        if not real:
            log("  %s: file has no readable DATE1 - skipped" % day)
            continue
        if real != day:
            log("  %s: file carries the %s session (holiday republish) - filed under %s"
                % (day, real, real))
        found.setdefault(real, data)
        if len(found) == count:
            break
    if len(found) < count:
        raise SystemExit("only found %d of %d sessions" % (len(found), count))
    return sorted(found.items())[-count:]


def company_names():
    data = fetch(HOSTS[0] + EQUITY_L) or fetch(HOSTS[1] + EQUITY_L)
    names = {}
    if not data:
        log("  EQUITY_L.csv unavailable - falling back to existing names")
        return names
    for row in csv.DictReader(data.decode("utf-8", "ignore").splitlines()):
        sym = (row.get("SYMBOL") or "").strip()
        if sym:
            names[sym] = (row.get("NAME OF COMPANY") or sym).strip()
    log("  company names: %d" % len(names))
    return names


def corr(x, y):
    mx = sum(x) / len(x)
    my = sum(y) / len(y)
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / den if den else 0


def build(sess, names, mylist):
    dates = [d for d, _ in sess]
    series = {}
    for day, data in sess:
        for row in csv.DictReader(data.decode("utf-8", "ignore").splitlines()):
            row = {k.strip(): (v.strip() if isinstance(v, str) else v)
                   for k, v in row.items() if k}
            if row.get("SERIES") != "EQ":
                continue
            try:
                close = float(row["CLOSE_PRICE"])
                vol = float(row["TTL_TRD_QNTY"])
            except (KeyError, ValueError):
                continue
            if close <= 0:
                continue
            series.setdefault(row["SYMBOL"], {})[day.isoformat()] = (close, vol)

    stocks = []
    for sym, m in series.items():
        if len(m) < WINDOW:
            continue
        p = [m[d.isoformat()][0] for d in dates]
        v = [m[d.isoformat()][1] for d in dates]
        if len(set(p)) < 2 or len(set(v)) < 2:
            continue
        best = max((min(corr(p[-n:], list(range(n))), corr(v[-n:], list(range(n)))), n)
                   for n in range(3, 8))
        n = best[1]
        rp = corr(p[-n:], list(range(n)))
        rv = corr(v[-n:], list(range(n)))
        chg = (p[-1] / p[-n] - 1) * 100
        score = best[0] * chg if best[0] > 0 else -abs(best[0] * chg)
        stocks.append({
            "s": sym,
            "name": names.get(sym, sym),
            "r": round(best[0], 3),
            "win": n,
            "pw": round(chg, 2),
            "score": round(score, 2),
            "rp": round(rp, 3),
            "rv": round(rv, 3),
            "p": p,
            "p7": round((p[-1] / p[0] - 1) * 100, 2),
            "turn": round(sum(a * b for a, b in zip(p, v)) / WINDOW / 1e7, 2),
            "v": [int(x) for x in v],
        })
    stocks.sort(key=lambda x: -x["score"])
    now = datetime.datetime.now(IST)
    return {
        "mylist": mylist,
        "dates": [d.isoformat() for d in dates],
        "through": dates[-1].strftime("%-d %b %Y"),
        "built": now.strftime("%-d %b %Y, %H:%M") + " IST",
        "stocks": stocks,
    }


STAMP_HTML = ('<footer><span id="stamp" style="display:block;margin-bottom:6px;color:#1c2430;font-weight:600">'
              '</span>Each graph: blue line')
STAMP_ANCHOR = "document.getElementById('dates').textContent=DATA.dates[0]+' to '+DATA.dates[6];"
STAMP_JS_OLD = (STAMP_ANCHOR + "\n"
                "document.getElementById('stamp').textContent='Data through '+DATA.dates[6]"
                "+' · page rebuilt '+DATA.built+' · source: NSE bhavcopy';")
STAMP_JS = (STAMP_ANCHOR + "\n"
            "document.getElementById('stamp').textContent='Data through '+DATA.through"
            "+' · page rebuilt '+DATA.built+' · source: NSE bhavcopy';")


def split_page(html):
    """Split r.html into (head, tail) around the inlined data line."""
    lines = html.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("const DATA="):
            return lines[:i], lines[i + 1:]
    raise SystemExit("r.html has no 'const DATA=' line - cannot rebuild")


def patch_template(head, tail):
    """Add the freshness stamp to the page once; later runs find it already there."""
    head = "\n".join(head)
    tail = "\n".join(tail)
    if 'id="stamp"' not in head:
        if "<footer>Each graph: blue line" not in head:
            raise SystemExit("footer anchor missing in r.html")
        head = head.replace("<footer>Each graph: blue line", STAMP_HTML, 1)
    if STAMP_JS not in tail:
        if STAMP_JS_OLD in tail:
            tail = tail.replace(STAMP_JS_OLD, STAMP_JS, 1)
        elif STAMP_ANCHOR in tail:
            tail = tail.replace(STAMP_ANCHOR, STAMP_JS, 1)
        else:
            raise SystemExit("dates anchor missing in r.html")
    return head, tail


def main():
    force = "--force" in sys.argv
    page_path = os.path.join(BASE, "r.html")
    data_path = os.path.join(BASE, "r-data.json")
    html = open(page_path, encoding="utf-8").read()
    old = json.load(open(data_path, encoding="utf-8")) if os.path.exists(data_path) else {}
    mylist = old.get("mylist") or []

    wait_for_today(int(os.environ.get("WAIT_MINUTES") or 0))
    log("sessions:")
    sess = sessions()
    log("  window %s -> %s" % (sess[0][0], sess[-1][0]))

    names = company_names()
    if not names:
        names = {s["s"]: s.get("name", s["s"]) for s in old.get("stocks", [])}

    data = build(sess, names, mylist)
    log("  %d stocks traded all %d sessions" % (len(data["stocks"]), WINDOW))
    if data["stocks"]:
        log("  top: %s %s" % (data["stocks"][0]["s"], data["stocks"][0]["score"]))

    same = old.get("dates") == data["dates"] and old.get("stocks") == data["stocks"]
    if same and not force:
        log("no new session since the last build (%s) - nothing to publish" % data["dates"][-1])
        summary("- window: %s to %s\n- %d stocks traded all 7 sessions\n"
                "- no new session since the last build; page left as it is"
                % (data["dates"][0], data["dates"][-1], len(data["stocks"])))
        return 0
    if same:
        log("no new session, but --force given: rebuilding the page anyway")

    head, tail = split_page(html)
    head, tail = patch_template(head, tail)
    out = head + "\nconst DATA=" + json.dumps(data, separators=(",", ":")) + ";\n" + tail
    open(data_path, "w", encoding="utf-8").write(json.dumps(data, separators=(",", ":")))
    open(page_path, "w", encoding="utf-8").write(out)
    log("wrote r-data.json (%d bytes) and r.html (%d bytes)"
        % (os.path.getsize(data_path), os.path.getsize(page_path)))
    summary("- window: %s to %s\n- %d stocks traded all 7 sessions\n- top: %s (%s)\n"
            "- published: r.html rebuilt for data through %s"
            % (data["dates"][0], data["dates"][-1], len(data["stocks"]),
               data["stocks"][0]["s"], data["stocks"][0]["score"], data["through"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
