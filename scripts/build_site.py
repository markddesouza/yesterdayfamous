#!/usr/bin/env python3
"""Generate the Yesterday static site from data/days.json into site/.

Stdlib only. Relative links throughout; canonical URLs point at
https://yesterdayfamous.com so the pages.dev -> .com swap needs no rebuild.
No external fonts, no JS frameworks (one tiny inline script for share/copy).
"""
import calendar as cal
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "days.json"
SITE = ROOT / "site"
CANON = "https://yesterdayfamous.com"
BRAND = "Yesterday"
TAGLINE = "The most famous person of the day before."

CSS = """
:root{--ink:#111;--muted:#6b6b6b;--rule:#111;--hair:#ddd;--accent:#b3001b;--paper:#fdfcf9}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);
 font-family:Georgia,'Times New Roman',Times,serif;line-height:1.45}
a{color:inherit}
.wrap{max-width:760px;margin:0 auto;padding:0 20px 64px}
header.top{display:flex;align-items:baseline;justify-content:space-between;
 padding:18px 0 10px;border-bottom:3px double var(--rule)}
.home{font-weight:bold;text-decoration:none;font-size:15px;letter-spacing:.02em}
.home:hover{text-decoration:underline}
.masthead{text-align:center;padding:26px 0 6px}
.masthead .brand{font-size:clamp(44px,11vw,76px);font-weight:bold;letter-spacing:-.01em;line-height:1}
.masthead .tag{color:var(--muted);font-style:italic;margin-top:6px;font-size:16px}
.dateline{text-align:center;text-transform:uppercase;letter-spacing:.18em;
 font-size:12px;color:var(--muted);border-top:1px solid var(--hair);
 border-bottom:1px solid var(--hair);padding:8px 0;margin:18px 0 28px}
.winner{text-align:center}
.winner h1{font-size:clamp(40px,10vw,68px);line-height:1.05;margin:10px 0 6px}
.winner h1 a{text-decoration:none}
.winner h1 a:hover{text-decoration:underline}
.kicker{text-transform:uppercase;letter-spacing:.22em;font-size:12px;color:var(--accent);font-weight:bold}
.hero{width:min(440px,100%);aspect-ratio:4/5;object-fit:cover;object-position:50% 18%;
 display:block;margin:18px auto;border:1px solid var(--hair)}
.stats{font-size:17px}
.stats b{font-variant-numeric:tabular-nums}
.why{font-size:19px;max-width:560px;margin:14px auto}
.why a{font-size:14px;color:var(--muted)}
.desc{color:var(--muted);font-style:italic}
h2.section{font-size:14px;text-transform:uppercase;letter-spacing:.2em;
 border-top:2px solid var(--rule);padding-top:10px;margin:44px 0 14px}
ol.also{list-style:none;margin:0;padding:0}
ol.also li{display:flex;align-items:center;gap:14px;padding:10px 0;border-bottom:1px solid var(--hair)}
.rank{font-size:22px;font-weight:bold;width:28px;text-align:center;color:var(--muted)}
.thumb{width:52px;height:52px;object-fit:cover;object-position:50% 18%;border:1px solid var(--hair);flex:none}
.thumb.initials{display:flex;align-items:center;justify-content:center;background:#eee;
 font-weight:bold;color:var(--muted)}
.also .who{flex:1;min-width:0}
.also .who a{font-size:19px;text-decoration:none}
.also .who a:hover{text-decoration:underline}
.also .meta{color:var(--muted);font-size:14px;font-variant-numeric:tabular-nums}
ul.past{list-style:none;margin:0;padding:0}
ul.past li{display:flex;gap:14px;align-items:baseline;padding:9px 0;border-bottom:1px solid var(--hair)}
ul.past .d{color:var(--muted);font-size:14px;white-space:nowrap;text-decoration:none}
ul.past .d:hover{text-decoration:underline}
ul.past .n{font-size:19px;text-decoration:none}
ul.past .n:hover{text-decoration:underline}
.more{display:inline-block;margin-top:16px;font-size:15px}
.calnav{display:flex;justify-content:space-between;align-items:baseline;margin:10px 0 16px}
.calnav h1{font-size:32px;margin:0}
.calnav a{text-decoration:none;color:var(--muted)}
.calnav a:hover{text-decoration:underline;color:var(--ink)}
table.cal{width:100%;border-collapse:collapse;table-layout:fixed}
table.cal th{font-size:11px;text-transform:uppercase;letter-spacing:.15em;color:var(--muted);
 padding:6px 0;border-bottom:2px solid var(--rule)}
table.cal td{border:1px solid var(--hair);vertical-align:top;height:92px;padding:4px}
table.cal td.empty{background:#f4f2ec}
table.cal td .num{font-size:12px;color:var(--muted)}
table.cal td a.cell{display:block;text-decoration:none}
table.cal td img{width:100%;height:52px;object-fit:cover;object-position:50% 18%;display:block}
table.cal td .nm{font-size:12px;line-height:1.2;display:block;margin-top:3px;
 overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
table.cal td.yest{outline:2px solid var(--accent);outline-offset:-2px}
.person-photo{width:min(360px,100%);aspect-ratio:4/5;object-fit:cover;object-position:50% 18%;
 display:block;margin:18px auto;border:1px solid var(--hair)}
.bio{max-width:600px;margin:0 auto;font-size:17px}
footer{margin-top:56px;border-top:3px double var(--rule);padding-top:14px;
 color:var(--muted);font-size:13px;text-align:center}
.share{margin-top:18px}
.share button{font:inherit;font-size:14px;background:none;border:1px solid var(--ink);
 padding:6px 16px;cursor:pointer;border-radius:999px}
.share button:hover{background:var(--ink);color:var(--paper)}
@media(max-width:560px){table.cal td{height:72px}table.cal td img{height:38px}
 table.cal td .nm{font-size:10px}}
"""


def esc(s):
    return html.escape(str(s or ""), quote=True)


def slug(name):
    import unicodedata
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def fmt_date(iso):
    return date.fromisoformat(iso).strftime("%A, %B %-d, %Y")


def page(title, canonical_path, body, depth=0, description=TAGLINE, og_image=""):
    prefix = "../" * depth
    og = f'<meta property="og:image" content="{esc(og_image)}">' if og_image else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — {BRAND}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{CANON}{canonical_path}">
<meta property="og:title" content="{esc(title)} — {BRAND}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{CANON}{canonical_path}">{og}
<style>{CSS}</style></head><body><div class="wrap">
<header class="top"><a class="home" href="{prefix}index.html">&larr; Yesterday</a>
<a class="home" href="{prefix}archive/index.html">Archive</a></header>
{body}
<footer>{BRAND} — {TAGLINE}<br>
Ranked by Wikipedia attention above each person's usual day, cross-checked with news volume.</footer>
</div></body></html>
"""


def thumb(person, depth):
    photo = person.get("photo_original") or person.get("photo", "")
    if photo:
        return f'<img class="thumb" src="{esc(photo)}" alt="{esc(person["name"])}" loading="lazy">'
    initials = "".join(w[0] for w in person["name"].split()[:2]).upper()
    return f'<span class="thumb initials">{esc(initials)}</span>'


def also_that_day(day, depth):
    prefix = "../" * depth
    rows = []
    for i, p in enumerate(day.get("top5", []), 1):
        rows.append(
            f'<li><span class="rank">{i}</span>{thumb(p, depth)}'
            f'<span class="who"><a href="{prefix}person/{slug(p["name"])}.html">{esc(p["name"])}</a>'
            f'<div class="meta">{p["views"]:,} views · {p["spike"]:g}&times; usual</div></span></li>')
    return f'<h2 class="section">Also that day</h2><ol class="also">{"".join(rows)}</ol>'


def day_body(day, days, depth, hero=True):
    prefix = "../" * depth
    photo = day.get("photo", "")
    img = (f'<img class="hero" src="{esc(photo)}" alt="{esc(day["winner"])}">'
           if photo else "")
    why = ""
    if day.get("why"):
        src = (f' <a href="{esc(day["why_source"])}">source</a>'
               if day.get("why_source") else "")
        why = f'<p class="why">{esc(day["why"])}{src}</p>'
    past = [d for d in days if d["date"] < day["date"]][-5:][::-1]
    past_html = ""
    if past:
        items = "".join(
            f'<li><a class="d" href="{prefix}archive/{d["date"][:7]}.html#{d["date"]}">'
            f'{date.fromisoformat(d["date"]).strftime("%b %-d")}</a>'
            f'<a class="n" href="{prefix}person/{slug(d["winner"])}.html">{esc(d["winner"])}</a></li>'
            for d in past)
        past_html = (f'<h2 class="section">Past five days</h2><ul class="past">{items}</ul>'
                     f'<a class="more" href="{prefix}archive/index.html">See more &rarr;</a>')
    share_text = f'{day["winner"]} was the most famous person on {fmt_date(day["date"])}.'
    return f"""
<div class="masthead"><div class="brand">{BRAND}</div><div class="tag">{TAGLINE}</div></div>
<div class="dateline">{fmt_date(day["date"])}</div>
<div class="winner"><div class="kicker">Most famous person</div>
<h1><a href="{prefix}person/{slug(day["winner"])}.html">{esc(day["winner"])}</a></h1>
{f'<div class="desc">{esc(day["description"])}</div>' if day.get("description") else ""}
{img}
<p class="stats"><b>{day["views"]:,}</b> Wikipedia views · <b>{day["spike"]:g}&times;</b> their usual day</p>
{why}
<div class="share"><button onclick="navigator.clipboard&&navigator.clipboard.writeText({json.dumps(share_text + ' ' + CANON + '/day/' + day['date'] + '.html')});this.textContent='Copied'">Share</button></div>
</div>
{also_that_day(day, depth)}
{past_html}
"""


def calendar_page(year, month, by_date, months, latest):
    prefix = "../"
    ym = f"{year:04d}-{month:02d}"
    idx = months.index(ym)
    prev_link = (f'<a href="{months[idx-1]}.html">&larr; {months[idx-1]}</a>'
                 if idx > 0 else "<span></span>")
    next_link = (f'<a href="{months[idx+1]}.html">{months[idx+1]} &rarr;</a>'
                 if idx < len(months) - 1 else "<span></span>")
    weeks = cal.Calendar(firstweekday=6).monthdayscalendar(year, month)
    rows = []
    for week in weeks:
        cells = []
        for dnum in week:
            if dnum == 0:
                cells.append('<td class="empty"></td>')
                continue
            iso = f"{ym}-{dnum:02d}"
            day = by_date.get(iso)
            cls = ' class="yest"' if iso == latest else ""
            if day:
                img = (f'<img src="{esc(day["photo"])}" alt="" loading="lazy">'
                       if day.get("photo") else "")
                cells.append(
                    f'<td{cls} id="{iso}"><span class="num">{dnum}</span>'
                    f'<a class="cell" href="{prefix}day/{iso}.html">{img}'
                    f'<span class="nm" title="{esc(day["winner"])}">{esc(day["winner"])}</span></a></td>')
            else:
                cells.append(f'<td{cls}><span class="num">{dnum}</span></td>')
        rows.append(f"<tr>{''.join(cells)}</tr>")
    body = f"""
<div class="calnav">{prev_link}<h1>{cal.month_name[month]} {year}</h1>{next_link}</div>
<table class="cal"><tr>{''.join(f'<th>{d}</th>' for d in ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'])}</tr>
{''.join(rows)}</table>
<p style="color:var(--muted);font-size:14px">Each day's most famous person. Tap a day for the full ranking.</p>
"""
    return page(f"{cal.month_name[month]} {year}", f"/archive/{ym}.html", body, depth=1)


def person_page(name, days):
    prefix = "../"
    wins = [d for d in days if d["winner"] == name]
    top5_days = [(d, i + 1) for d in days
                 for i, p in enumerate(d.get("top5", [])) if p["name"] == name]
    ref = wins[-1] if wins else top5_days[-1][0]
    person = next((p for p in ref.get("top5", []) if p["name"] == name), {})
    photo = person.get("photo_original") or person.get("photo") or ref.get("photo", "")
    img = (f'<img class="person-photo" src="{esc(photo)}" alt="{esc(name)}">'
           if photo else "")
    biggest = max(wins, key=lambda d: d["views"]) if wins else None
    owned = "".join(
        f'<li><a class="d" href="{prefix}day/{d["date"]}.html">'
        f'{date.fromisoformat(d["date"]).strftime("%b %-d, %Y")}</a>'
        f'<span>{d["views"]:,} views · {d["spike"]:g}&times; usual'
        f'{" — " + esc(d["why"]) if d.get("why") else ""}</span></li>'
        for d in reversed(wins))
    top5_html = "".join(
        f'<li><a class="d" href="{prefix}day/{d["date"]}.html">'
        f'{date.fromisoformat(d["date"]).strftime("%b %-d, %Y")}</a>'
        f'<span>#{rank} that day</span></li>'
        for d, rank in reversed(top5_days))
    body = f"""
<div class="winner"><h1>{esc(name)}</h1>
{f'<div class="desc">{esc(person.get("description",""))}</div>' if person.get("description") else ""}
{img}</div>
{f'<p class="bio">{esc(person["extract"])}</p>' if person.get("extract") else ""}
<p class="stats" style="text-align:center;margin-top:22px">
<b>{len(wins)}</b> day{"s" if len(wins) != 1 else ""} owned
{f' · biggest: <b>{biggest["views"]:,}</b> views on {fmt_date(biggest["date"])}' if biggest else ""}
</p>
{f'<h2 class="section">Days they owned</h2><ul class="past">{owned}</ul>' if wins else ""}
{f'<h2 class="section">Top-five days</h2><ul class="past">{top5_html}</ul>' if top5_days else ""}
"""
    return page(name, f"/person/{slug(name)}.html", body, depth=1,
                description=person.get("description") or TAGLINE, og_image=photo)


def main():
    days = sorted(json.loads(DATA.read_text()), key=lambda d: d["date"])
    if not days:
        raise SystemExit("data/days.json is empty — run scripts/compute_day.py first")
    by_date = {d["date"]: d for d in days}
    latest = days[-1]
    if SITE.exists():
        shutil.rmtree(SITE)
    (SITE / "archive").mkdir(parents=True)
    (SITE / "day").mkdir()
    (SITE / "person").mkdir()

    (SITE / "index.html").write_text(page(
        f'{latest["winner"]}, {fmt_date(latest["date"])}', "/",
        day_body(latest, days, depth=0),
        description=f'{latest["winner"]} was the most famous person on {fmt_date(latest["date"])}.',
        og_image=latest.get("photo", "")))

    for d in days:
        (SITE / "day" / f'{d["date"]}.html').write_text(page(
            f'{d["winner"]}, {fmt_date(d["date"])}', f'/day/{d["date"]}.html',
            day_body(d, days, depth=1), depth=1,
            description=f'{d["winner"]} was the most famous person on {fmt_date(d["date"])}.',
            og_image=d.get("photo", "")))

    months = sorted({d["date"][:7] for d in days})
    for ym in months:
        y, m = int(ym[:4]), int(ym[5:7])
        (SITE / "archive" / f"{ym}.html").write_text(
            calendar_page(y, m, by_date, months, latest["date"]))
    month_links = "".join(
        f'<li><a class="n" href="{ym}.html">'
        f'{cal.month_name[int(ym[5:7])]} {ym[:4]}</a></li>' for ym in reversed(months))
    (SITE / "archive" / "index.html").write_text(page(
        "Archive", "/archive/",
        f'<div class="masthead"><div class="brand">Archive</div>'
        f'<div class="tag">Every day, one name.</div></div>'
        f'<ul class="past">{month_links}</ul>', depth=1))

    people = {p["name"] for d in days for p in d.get("top5", [])}
    people |= {d["winner"] for d in days}
    for name in people:
        (SITE / "person" / f"{slug(name)}.html").write_text(person_page(name, days))

    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {CANON}/sitemap.xml\n")
    urls = ["/", "/archive/"] + [f"/archive/{ym}.html" for ym in months] \
        + [f'/day/{d["date"]}.html' for d in days] \
        + [f"/person/{slug(n)}.html" for n in sorted(people)]
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        + "".join(f"<url><loc>{CANON}{u}</loc></url>" for u in urls) + "</urlset>\n")
    print(f"Built {len(days)} days, {len(people)} people, {len(months)} month(s) -> site/")


if __name__ == "__main__":
    main()
