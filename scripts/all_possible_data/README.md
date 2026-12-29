# Warmane public data client

Run from this directory with Python 3.10 or later. The installed dependencies are pinned in requirements.txt. To reproduce the environment elsewhere, run `python -m pip install -r requirements.txt` and copy .env.example to .env. The public pages require no credentials.

```powershell
python api_client.py
python api_client.py --extended
```

Standard output is one JSON object. Progress and diagnostics go to standard error. Check the exit code before using the result. A transport or parsing failure can stop the run before output. A recoverable record or filter mismatch produces partial JSON with an errors array and a nonzero exit code.

## Coverage

The client reads English server-rendered HTML and inline chart data with a requests session. There is no separate JSON API or login required for these views. Values change while the client reads successive pages.

- **population and statistics** use the homepage statistics table and /information. The total is checked against the sum of realm counts. Graph IDs join each realm to statdata. History pairs categories with Alliance and Horde percentages in source order. Time labels have no calendar date. Rate is null where the realm heading omits a multiplier.
- **news and devlog** contain title, displayed date, text, links and images from each article on / and /devlog. Recurring announcements can share titles or wording. No older-page control was visible.
- **changelog** reads /changelog and follows every expansion and date option using expansion and id. Each entry has the visible date, section headings and individual changes, plus the full text and references. The client repairs malformed list endings in older entries. Two expansions showed no published dates. Month-only dates retain their original precision.
- **streams** reads visible stream rows on /stream. The page reported no live streams during testing. The active layout remains unverified.
- **forum** reads the public directory at https://forum.warmane.com/ in page order. It includes category, forum and subforum IDs, names and clean links. Descriptions come from forumdescription when present. Thread contents and private areas are excluded.
- **policies** reads /policies/terms and /policies/privacy. The refund link returned a not-found page. The bug tracker redirected to the homepage.
- **armory** reads https://armory.warmane.com/ and its /ladder, /leaderboard, /prestige and /pveladder views. Each view carries its URL, available choices, selected values and all source table rows, including rows on later browser pages. The default reads all listed Prestige seasons and realm firsts, three leaderboard categories for four active realms, all brackets at the default level for numeric battlegroups and each PvE realm's initial encounter. Rankings are the published top lists. The site does not expose a complete census through them.
- **Extended mode** also requests the legacy Frostwolf leaderboard, listed PvP levels and available raid and encounter paths, using the site's default PvE criteria. The PvP selector script only navigates numeric battlegroups. Extended mode can take several minutes. Its full set of combinations has not been verified. A filter that returns another selection is flagged.

Armory table keys follow the column headers. Image alt text supplies faction, race, class and team member names. Composition retains class icon URLs. PvE date_sort preserves the source data-sort alongside its visible date, which can be relative. Empty guild or name cells stay empty and missing links are omitted. Nine names in the second season's achievement ranking were blank in the source. Empty rankings remain empty arrays. The client does not follow individual character, guild, team or encounter detail links, enumerate searches, or read private account data.

## Permission and limits

- **Permission** reads public web pages via HTTPS GET. Ownership or written permission is to confirm before you run it.
- **Terms and robots.txt** checked 2026-12-29. The main and Armory robots files led to not-found pages. The forum file was empty. No path rules or crawl delay were available. Review https://www.warmane.com/policies/terms before use. Separate forum terms were not reviewed.
- **Pace** waits at least 1.1 seconds between requests, with a maximum of 500 per run. Change DELAY and LIMIT in api_client.py or increase WARMANE_DELAY in .env. File values take priority.
- **When it stops** exits on 401, 403 or 429. It reports Retry-After if present and makes no retry or automatic wait.
- **How it presents itself** sends User-Agent `api-client/1.0`.
- **What it changes** it only reads.
- **Personal data** includes public player, team, guild and author aliases, associated game results and public links. Retention is to be decided by the user.
