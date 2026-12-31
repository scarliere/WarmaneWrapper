# Public request inventory

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

Evidence codes apply per row. **Page** means public navigation resolved in the web reader, potentially from cache. **Source** means a reference implementation makes this request without a documented account requirement. **Docs** means the provider specifies anonymous JSON. Only [discovery observations](API_DISCOVERY.md) establish local browser results. No write requests were tested.

## Warmane

[Main site](https://www.warmane.com/) GET / serves HTML news and navigation (Page). [Forum](https://forum.warmane.com/) GET / is the forum entry point. No confirmed forum JSON contract.

[Armory](https://armory.warmane.com/) paths below use C = /character/{name}/{realm}. Substitute separately URL-encoded path segments with displayed spelling, e.g. Puredecay and Icecrown. Use the IDs returned by the corresponding page. No pagination defaults assumed.

| Method and path | Parameters and result | Evidence |
| --- | --- | --- |
| GET / | Search and ladder previews, HTML | Page |
| GET /ladder, /pveladder, /leaderboard | PvP, PvE and ranking HTML entry points. Filter serialization unknown | Page |
| GET /api/character/{name}/{realm}/summary | Character JSON, distinct from rendered profile | [Source](https://github.com/joaquinmuzzi/GsChecker/blob/HEAD/src/functions/warmane.py) |
| GET C/profile | Live snapshot fallback for a Raiding 404. Public HTML identity, gear, specialization totals, professions, stats and PvP | [Source](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/parsers.py) |
| GET C/talents | HTML spec containers, trees, ranks and glyphs | Source |
| GET C/mounts-and-companions, C/reputation | HTML collections and standing | [Source](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/lookup.py) |
| GET C/achievements, C/statistics | HTML category indexes and summaries | Source |
| POST C/achievements, C/statistics | Form field category from data-category or data-subcategory. JSON content contains HTML | [Source](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/client.py) |
| GET C/match-history | HTML match rows | Source |
| POST C/match-history | Form field matchinfo = match ID, JSON participant details | Source |
| GET /guild/{guild}/{realm}/summary | Public HTML summary and visible members. One page checked for SNSD on Icecrown. | Live |
| GET /guild/{guildSlug}/{realm}/summary/{name} | Guild context from profile link, HTML | [Source](https://github.com/joaquinmuzzi/GsChecker/blob/HEAD/src/functions/warmane.py) |

## [UwU Logs](https://uwu-logs.xyz/)

Public GET pages include /, /logs_list (fight, player and author controls), /character, /pve_stats and /ladder. Input labels do not establish query keys. [GsChecker](https://github.com/joaquinmuzzi/GsChecker/blob/HEAD/src/functions/uwu.py) reads GET /character/{server}/{name}/{spec_i} as a performance profile. Server comes first. Its spec index is provider-specific. No upload was attempted.

## [Raiding](https://armory.raiding.site/api)

Docs throughout. All paths relative to https://armory.raiding.site. R = /api/character/{name}/{realm}. Anonymous JSON. See [schema](DATA_SCHEMA.md) for interpretation.

| Method and path | Result |
| --- | --- |
| GET R | Cached snapshot, contributions by specialization, achievement summary and best cached UwU rank. 404 on cache miss |
| GET R/stats | Per-spec totals, ratings and scoped hit bonuses |
| GET R/achievements | Raid and size groups, availability and completeness |
| GET R/gearsets | Array or collection of public set summaries. Use returned IDs |
| GET R/gearsets/{id} | Frozen equipment, active build, glyphs and capture summary |
| GET /api/users/{discordUsername}/characters | Public verified character links and saved sets. Unknown username returns 404 |
| GET /api/enchants, /api/gems, /api/glyphs | ID-keyed dictionaries with one-hour public caching |
| POST /api/requestupdate/{name}/{realm} | Queues work, 202. Once per character per five minutes. 429 includes Retry-After. Excluded from testing |

Other method-specific quotas and required AJAX headers remain unconfirmed. See [limits](LIMITATIONS.md).

## Additional observations

GET [Warmane statistics](https://www.warmane.com/information) returned realm uptime and latency in HTML. The seven Raiding GET routes in [OPENAPI.yaml](OPENAPI.yaml) returned 200 JSON. The saved-set list used an object with a gearSets array. [Examples](SAMPLE_RESPONSES.md) show nested types.
