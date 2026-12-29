# Discovery compared with scripts/all_possible_data

The [local client](../scripts/all_possible_data/api_client.py) collects site content, realm metrics and public rankings. The discovery work adds individual character records, combat evidence and third-party snapshots. No saved response dataset was present, so this compares coverage and field meanings. It does not establish that two values agree at a given time.

## Local output compared with prior discovery

All ten top-level keys from Client.collect appear below. **Overlap** indicates a previously identified surface with additional local fields. **Added** indicates a distinct output absent from the previous inventory. Fields are parser expectations, not fresh observations.

| Local key | Coverage | Additional local data and limitations |
| --- | --- | --- |
| population | Overlap | Home total plus realms with realm, online and icon. Checks the sum against total. No queue length |
| statistics | Overlap | /information adds realm id, expansion, optional rate and history of time, alliance_pct and horde_pct alongside uptime and latency_ms. Chart labels lack a date. Percentages cannot establish historical player counts |
| news | Overlap | Home article title, date, text, links and images. Titles can repeat |
| devlog | Added | /devlog uses the news shape. Only displayed articles |
| changelog | Added | /changelog?expansion={expansionId}&id={dateId} groups entries by expansion with id, displayed date, section headings, individual changes and full content. Preserve month-only precision |
| streams | Added | /stream row text, links and images. The [README](../scripts/all_possible_data/README.md) reports no live streams during testing, so active rows remain unverified |
| forum | Overlap | Root directory yields id, name, kind, url and optional forum description. forumdisplay.php?f={id} links are constructed, not fetched. No thread bodies. Our earlier direct root request returned 403 |
| policies | Added | /policies/terms and /policies/privacy content, links and images. Refund excluded |
| armory | Overlap | Public board rows, filters, seasons and realm firsts. See below |
| errors | Diagnostic | Partial record, population mismatch and filter errors. Fatal HTTP failures can stop collection before JSON output |

## Armory detail added by the local client

Each board records url, choices and selected filters. Tables depend on page headers. The parser can retain cell links, sort values, race, class, faction and composition. A filter mismatch is flagged. A message in place of a table is not a zero ranking.

| Local path | Default | Extended additions |
| --- | --- | --- |
| /prestige and /prestige/season/{season} | All listed seasons, tabbed rankings and realm_firsts with id, title, description, date, winner and icons | Same |
| /leaderboard/{kind}/{realm} | Starts with guild/Icecrown and iterates offered types and realms except Frostwolf. Fields can include members, guild points, honorable kills and achievement points | Includes Frostwolf if listed |
| / and /ladder/{bracket}/{group}/{level} | Numeric battlegroups, listed brackets and default level. Rank, wins, losses, rating and composition where present | Listed level types |
| /pveladder/{realm}/{instance}/{encounter} | Starts at /pveladder and reads the initial selection per realm. Tables can include role counts and points | Iterates offered instances and encounters with URL-encoded segments |

The [local coverage notes](../scripts/all_possible_data/README.md) mark extended combinations as incompletely verified. A guild member count is not a roster. A realm-first winner is not a character achievement history. A ladder result cannot establish an individual match or raid timeline.

## Discovery data absent from the collector

| Capability | Evidence from discovery | Why board data falls short |
| --- | --- | --- |
| Character profile and gear | [Raiding samples](SAMPLE_RESPONSES.md) and [Armory parser fields](DATA_SCHEMA.md) cover items, enchants, gems, professions, GearScore and average item level | Profile links are retained without reading profiles |
| Dual builds and individual ranks | Two sampled talent strings, nine archived tree totals and source-derived glyph parsing | Team composition identifies characters and class icons only |
| Raid progression | Sampled earned dates, raid sizes, difficulty and coverage flags | Board placement and realm firsts omit most awards |
| PvP and activity | Archived participant damage, healing, deaths and rating changes. Source-derived recent achievements and match history | Aggregate wins and losses lack match events |
| Combat performance | [UwU views](CAPABILITY_MATRIX.md) and sampled cached rank | No UwU requests or encounter metrics |
| Collections, reputation and guild context | [Source-derived routes](ENDPOINTS.md) | No character collections, standings or guild detail fetch |
| Saved sets and account linking | Empty sampled gearSets list and [documented public associations](AUTHENTICATION.md) | No Raiding requests or ownership verification |
| Reference data | Sampled enchant, glyph and gem dictionaries | Icons alone cannot resolve enhancement IDs |

## Implications

Keep realm metrics and ranking snapshots separate from character snapshots. Match only explicit realm and character pairs, preserving source timestamps, season, bracket and encounter. Never treat absence from a top list as evidence of inactivity. Both inventories leave queue length and first-party proof of account control unresolved.

The local client reads HTML and inline chart data. Its JSON is generated locally. The seven [OpenAPI reads](OPENAPI.yaml) describe Raiding JSON and have no direct route overlap. The local minimum delay of 1.1 seconds and 500-request ceiling are client settings. It has no response cache. Its forum fetch precedes Armory collection, so a forum 403 could prevent all board output. See [proposed request controls](RATE_LIMITS.md) before any future integration.

See the [unified data specification](UNIFIED_DATA_SPEC.md) for record fields, source mappings and rules for combining observations.
