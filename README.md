# Fame Archive

**The most famous person of the day before.** A daily broadsheet: one name,
face-cropped photo, Wikipedia views + spike over their usual day, a one-line
sourced "why", the top 5, a calendar archive, and a page per person.

Brand: **Fame Archive**. Future domain: `famearchive.io` (canonical URLs
already point there). Launch free on `markddesouza.github.io/famearchive`, swap the
domain later with no rebuild.

## How it works

- `scripts/compute_day.py [YYYY-MM-DD]` — computes one day (default:
  yesterday UTC) from free sources: English Wikipedia top pageviews, people
  detection via Wikidata, ranked by extra views above each person's
  prior-30-day median, top 5 + photo/bio, optional GDELT news cross-check.
  Wikipedia-only fallback, never a blank day, never an invented source.
  Merges idempotently into `data/days.json`. The `why` line is left blank
  for a human/Instinct to fill with a source — the script never makes one up.
- `scripts/build_site.py` — stdlib-only static generator: `data/days.json`
  → `site/` (index, `/archive/YYYY-MM.html`, `/day/YYYY-MM-DD.html`,
  `/person/<slug>.html`, sitemap, robots). Relative links, system serif
  fonts, no external requests except Wikipedia photos.
- `.github/workflows/daily.yml` — runs daily 14:30 UTC (plus a manual
  button), computes yesterday, rebuilds, commits. Cloudflare Pages deploys
  on push.

Seed data in `data/days.json` is real, fetched live from the Wikipedia
pageviews API (Dec 18–23, 2026). No demo/fabricated entries. Full-2026
backfill (winner/top-5/why/photo per day) is being crunched separately and
drops into the same JSON format.

## Deploy (free, ~15 minutes)

1. Create a GitHub repo (e.g. `famearchive`) and push this folder to it.
2. In the repo: **Settings → Actions → General → Workflow permissions →
   Read and write** (lets the daily job commit).
3. Create a free Cloudflare account → **Workers & Pages → Create → Pages →
   Connect to Git** → pick the repo.
4. Pages build settings: **Build command: (leave empty)**,
   **Build output directory: `site`**. Deploy.
5. Your site is live at **https://markddesouza.github.io/famearchive**
   (if that subdomain is taken, Cloudflare offers a variant — rename the
   Pages project to `famearchive` to claim it).
6. Optional test: repo **Actions tab → Daily Fame Archive → Run workflow** to
   compute a day on demand.

## Later: the .com (~$10/year, the only cost)

1. Cloudflare dashboard → **Domain Registration → Register** →
   `famearchive.io` (wholesale price, no upsells).
2. Pages project → **Custom domains → Set up a domain** →
   `famearchive.io` (and `www`). SSL is automatic.
3. Add a redirect from `markddesouza.github.io/famearchive` to the .com
   (Pages project settings / a Bulk Redirect rule) so old links keep working.
4. Done — canonical URLs already say `https://famearchive.io`, so
   search engines need no re-indexing and nothing is rebuilt.

## Local use

```sh
python3 scripts/compute_day.py 2026-12-23   # or no arg for yesterday
python3 scripts/build_site.py
python3 -m http.server -d site 8000         # preview at localhost:8000
```

## Categories, stats, RSS

Each day in `data/days.json` has `category` (Death, Sports, Politics,
Entertainment, Crime & courts, Event, Business, Science, Other) and
`sentiment` (positive/negative/neutral/mixed). `compute_day.py` fills them
with a transparent keyword/description heuristic (Other/neutral when unsure);
edit them by hand in days.json any time — recomputing a day preserves
hand-edited category/sentiment/why. The site shows category chips, an archive
category filter, a /stats/ page (category + sentiment breakdowns, repeat
winners, streaks, records), and an RSS feed at feed.xml. The front page has a
countdown to the next 14:30 UTC verdict; tapping it shows the provisional
on-track leader from Wikimedia pageviews (never the final verdict).
