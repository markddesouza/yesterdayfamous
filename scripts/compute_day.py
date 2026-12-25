#!/usr/bin/env python3
"""Compute the most famous person of a given day from free sources.

Method (Wikipedia-only core, never a blank day, never a faked source):
  1. English Wikipedia top pageviews for the date.
  2. Candidates = top articles that are people (Wikidata instance-of human,
     checked in batches via the Wikipedia API; description fallback).
  3. Rank by extra views above each person's prior-30-day median baseline
     (spike), so a death/scandal/win beats a permanently-popular celebrity.
  4. Winner + top 5, photo URL + short bio from Wikipedia page summary.
  5. Optional GDELT news-volume cross-check recorded per candidate when it
     answers; silently omitted when it doesn't (never invented).

Merges idempotently into data/days.json (keyed by date).

Usage: python3 scripts/compute_day.py [YYYY-MM-DD]   (default: yesterday UTC)
Stdlib only. Polite User-Agent, small request count, sleeps between batches.
"""
import json, statistics, sys, time, urllib.parse, urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "days.json"
import base64 as _b64, gzip as _gz, glob as _glob
_parts=sorted(_glob.glob(str(ROOT/"data"/"days.json.gz.b64.part*")))
if _parts:
    # Only decode when days.json is not already the full archive. The daily
    # workflow commits data/days.json + site/ but not the part deletions, so
    # the parts stay in the repo; without this guard the next run would
    # re-decode them and overwrite days added since the archive was pushed.
    _need=True
    try:
        import json as _json
        _existing=_json.loads((ROOT/"data"/"days.json").read_text())
        if isinstance(_existing,list) and len(_existing)>=4000:
            _need=False
    except Exception:
        pass
    if _need:
        _raw=b"".join(open(x,"rb").read() for x in _parts)
        (ROOT/"data"/"days.json").write_bytes(_gz.decompress(_b64.b64decode(_raw)))
        for x in _parts: __import__("os").remove(x)

UA = "YesterdayFamous/0.1 (https://yesterdayfamous.com; daily fame archive)"
SKIP_PREFIXES = ("Special:", "Wikipedia:", "Portal:", "File:", "Category:",
                 "Help:", "Template:", "Talk:", "User:", "Main_Page")
SKIP_SUFFIXES = ("_filmography", "_discography", "_videography", "_bibliography")


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def top_articles(d):
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/"
           f"en.wikipedia/all-access/{d:%Y/%m/%d}")
    items = get_json(url)["items"][0]["articles"]
    return [a for a in items
            if not a["article"].startswith(SKIP_PREFIXES)
            and not a["article"].endswith(SKIP_SUFFIXES)
            and ":" not in a["article"]][:60]


def people_filter(titles):
    """Return {title: wikidata_id} for titles that are humans (P31=Q5)."""
    out = {}
    for i in range(0, len(titles), 40):
        batch = titles[i:i + 40]
        q = urllib.parse.urlencode({
            "action": "query", "format": "json", "prop": "pageprops",
            "ppprop": "wikibase_item", "titles": "|".join(batch), "redirects": 1})
        data = get_json(f"https://en.wikipedia.org/w/api.php?{q}")
        id_by_title = {}
        for page in data.get("query", {}).get("pages", {}).values():
            qid = page.get("pageprops", {}).get("wikibase_item")
            if qid:
                id_by_title[page["title"].replace(" ", "_")] = qid
        if id_by_title:
            q = urllib.parse.urlencode({
                "action": "wbgetentities", "format": "json", "props": "claims",
                "ids": "|".join(sorted(set(id_by_title.values())))})
            ents = get_json(f"https://www.wikidata.org/w/api.php?{q}").get("entities", {})
            humans = set()
            for qid, ent in ents.items():
                for claim in ent.get("claims", {}).get("P31", []):
                    if claim.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id") == "Q5":
                        humans.add(qid)
            for title, qid in id_by_title.items():
                if qid in humans:
                    out[title] = qid
        time.sleep(0.5)
    return out


def baseline_median(title, d):
    """Median daily views over the 30 days before d."""
    start, end = d - timedelta(days=30), d - timedelta(days=1)
    t = urllib.parse.quote(title, safe="")
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
           f"en.wikipedia/all-access/all-agents/{t}/daily/{start:%Y%m%d}/{end:%Y%m%d}")
    try:
        views = [i["views"] for i in get_json(url)["items"]]
    except Exception:
        return None
    return statistics.median(views) if views else None


def summary(title):
    t = urllib.parse.quote(title, safe="")
    try:
        s = get_json(f"https://en.wikipedia.org/api/rest_v1/page/summary/{t}")
    except Exception:
        return {}
    return {
        "description": s.get("description", ""),
        "extract": (s.get("extract", "") or "")[:400],
        "photo": (s.get("thumbnail") or {}).get("source", ""),
        "photo_original": (s.get("originalimage") or {}).get("source", ""),
    }


def gdelt_mentions(name, d):
    """Optional cross-check: GDELT news volume that day. None if it fails."""
    q = urllib.parse.urlencode({
        "query": f'"{name}"', "mode": "timelinevolraw", "format": "json",
        "startdatetime": f"{d:%Y%m%d}000000", "enddatetime": f"{d:%Y%m%d}235959"})
    try:
        data = get_json(f"https://api.gdeltproject.org/api/v2/doc/doc?{q}", timeout=20)
        series = data["timeline"][0]["data"]
        return int(sum(p.get("value", 0) for p in series))
    except Exception:
        return None


# Category/sentiment: transparent heuristic, editable in data/days.json.
# Why-line keywords first, then winner description/extract. Unsure -> Other/neutral.
CATEGORY_RULES = [
    ("Death", "negative", r"\b(died|dies|death|dead|obituary|passed away)\b"),
    ("Crime & courts", "negative", r"\b(arrested|charged|convicted|sentenced|trial|court|murder|killed|shooting|indicted|guilty|prison)\b"),
    ("Sports", "neutral", r"\b(football|quarterback|player|athlete|olympic|champion|coach|golfer|tennis|boxer|racing driver|ice hockey|basketball|baseball|soccer)\b"),
    ("Politics", "neutral", r"\b(politician|president|senator|governor|minister|mayor|congress|election)\b"),
    ("Business", "neutral", r"\b(businessman|businesswoman|entrepreneur|ceo|founder|investor|billionaire)\b"),
    ("Science", "neutral", r"\b(scientist|physicist|chemist|biologist|astronaut|mathematician|inventor)\b"),
    ("Entertainment", "neutral", r"\b(actor|actress|singer|musician|comedian|rapper|filmmaker|songwriter|television|presenter)\b"),
]
POSITIVE = r"\b(won|wins|win|beat|defeated|award|champion|title|gold|scored|hat trick|record|semifinal|quarterfinal|selected|draft|contract|signed|elected|sworn in|released|launched|honou?red|birthday)\b"
NEGATIVE = r"\b(loss|lost|fell|crashed|scandal|controversy|fired|dismissal|resigned|injured|hospital|accused|alleged|arrested|eliminated)\b"


def classify(record):
    import re
    text = " ".join([record.get("why",""), record.get("description",""),
                     record.get("extract","")]).lower()
    # Death only when the person themselves recently died: description year
    # range ending in the record year, or why-line says died.
    desc = record.get("description","")
    if record.get("why") and re.search(r"\b(died|passed away)\b", record["why"].lower()):
        return "Death", "negative"
    if desc.rstrip(")").endswith(record["date"][:4]) and "–" in desc:
        return "Death", "negative"
    for cat, sent, pat in CATEGORY_RULES[1:]:
        if re.search(pat, text):
            if sent == "neutral":
                why = record.get("why","").lower()
                if not why: sent = "unknown"  # reason unknown, not neutral
                elif "honored the late" in why or "anniversary of the deaths" in why: sent = "mixed"
                elif re.search(NEGATIVE, why): sent = "negative"
                elif re.search(POSITIVE, why): sent = "positive"
                else: sent = "unknown"
            return cat, sent
    return "Other", "unknown" if not record.get("why") else "mixed"


def compute(d):
    articles = top_articles(d)
    humans = people_filter([a["article"] for a in articles])
    candidates = []
    for a in articles:
        if a["article"] not in humans:
            continue
        base = baseline_median(a["article"], d)
        if base is None or base <= 0:
            continue
        candidates.append({
            "title": a["article"],
            "name": __import__("re").sub(r"\s*\(.*\)$", "", a["article"].replace("_", " ")),
            "views": a["views"],
            "baseline": round(base),
            "spike": round(a["views"] / base, 1),
            "extra_views": a["views"] - round(base),
        })
        time.sleep(0.3)
        if len(candidates) >= 12:
            break
    if not candidates:
        raise RuntimeError(f"no people candidates for {d} (Wikipedia returned none)")
    candidates.sort(key=lambda c: c["extra_views"], reverse=True)
    top5 = candidates[:5]
    for c in top5:
        c.update(summary(c["title"]))
        mentions = gdelt_mentions(c["name"], d)
        if mentions is not None:
            c["gdelt_mentions"] = mentions
        time.sleep(0.3)
    winner = top5[0]
    record = {
        "date": d.isoformat(),
        "winner": winner["name"],
        "title": winner["title"],
        "views": winner["views"],
        "baseline": winner["baseline"],
        "spike": winner["spike"],
        "why": "",          # filled by hand / Instinct backfill; never invented here
        "why_source": "",
        "photo": winner.get("photo_original") or winner.get("photo", ""),
        "description": winner.get("description", ""),
        "extract": winner.get("extract", ""),
        "top5": top5,
        "sources": ["wikipedia-pageviews"] + (["gdelt"] if "gdelt_mentions" in winner else []),
        "seed": False,
    }
    record["category"], record["sentiment"] = classify(record)
    return record


def main():
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 \
        else date.today() - timedelta(days=1)  # yesterday (runner is UTC)
    DATA.parent.mkdir(parents=True, exist_ok=True)
    days = json.loads(DATA.read_text()) if DATA.exists() else []
    record = compute(d)
    existing = {x["date"]: x for x in days}
    if d.isoformat() in existing:  # keep any hand-written why
        for k in ("why", "why_source", "category", "sentiment"):
            record[k] = existing[d.isoformat()].get(k, "") or record[k]
    existing[d.isoformat()] = record
    DATA.write_text(json.dumps(sorted(existing.values(), key=lambda x: x["date"]),
                               indent=1, ensure_ascii=False) + "\n")
    print(f"{record['date']}: {record['winner']} — {record['views']:,} views, "
          f"{record['spike']}x usual")


if __name__ == "__main__":
    main()
