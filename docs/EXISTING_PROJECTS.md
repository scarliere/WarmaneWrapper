# Existing projects

Reviewed default branches on 2026-12-29. Links track upstream changes. These are source and documentation findings, not runtime certifications.

| Reference | Coverage and implications |
| --- | --- |
| [scarliere/WarmaneAPI](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/lookup.py) | Current character lookup combines profile, talent builds, collections, reputation, achievements, statistics and match history. Category expansion is optional. [Parser](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/parsers.py) already resolves node ranks and checks tree totals. Do not confuse this with the archived guild release. |
| [GsChecker](https://github.com/joaquinmuzzi/GsChecker/blob/HEAD/src/functions/warmane.py) | Combines JSON summary, HTML gear and talents, guild context and category requests. [UwU integration](https://github.com/joaquinmuzzi/GsChecker/blob/HEAD/src/functions/uwu.py) uses spec-indexed profiles. The bot caches per-spec GearScore. Its retry and concurrency choices are local policies. |
| [WarmaneProfileParser](https://github.com/Ridepad/WarmaneProfileParser) | Desktop inspection of equipment, sockets, enchants and previous gear. [Achievement reader](https://github.com/Ridepad/WarmaneProfileParser/blob/HEAD/achi_parser.py) supports targeted progression checks. Older source uses HTTP. Keep any future reads on HTTPS. |
| [Raiding API](https://armory.raiding.site/api) | Cached snapshots, calculated stats, best cached UwU rank, raid coverage flags, verified links, saved sets and reference dictionaries. A frozen set may differ from current equipment. |

## Coverage gaps

Individual talents are already implemented upstream. The strongest additions to scarliere's character lookup would be Raiding's public saved loadouts and verification provenance, plus encounter-level UwU evidence. The [UwU feature list](https://uwu-logs.xyz/) advertises action timelines, buffs, consumables and deaths. None of the reviewed character summaries documents a complete event timeline. This is a gap in the reviewed interfaces, with no confirmed public JSON export for those events.
