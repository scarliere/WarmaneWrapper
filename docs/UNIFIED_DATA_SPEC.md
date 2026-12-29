# Unified Warmane data specification

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

This is a proposed read-only model for combining the [local collector](DATA_COMPARISON.md) with [character discovery](API_DISCOVERY.md). It defines how to interpret records from different sources. It does not add routes or change the collector's JSON. [OpenAPI](OPENAPI.yaml) remains the upstream contract for the seven sampled Raiding reads.

## Record format

Return a list of independently sourced records. A request may return just one record. Split mixed sources, observations and board selections into separate records so each retains its own timestamp and status. The proposed names below are local conventions.

| Field | Type | Meaning |
| --- | --- | --- |
| resource | string | Name from the mapping tables below |
| key | object | Lookup dimensions for the record. Use an empty object for a global resource |
| source | string | warmane, armory, forum, raiding, uwu or collector. Use the provider that actually supplied the data |
| evidence | string | live, archived, parser, page or documented. Only live describes a successfully read current response. Its underlying data may still be old |
| observedAt | ISO 8601 timestamp or null | UTC time of retrieval. Null for imported records without that information |
| sourceUpdatedAt | ISO 8601 timestamp or null | Provider snapshot time if supplied. Never substitute the retrieval time |
| status | string | ok, partial, cache_miss, denied, throttled, unavailable or invalid |
| data | object, array or null | Payload described below. Preserve provider keys unless explicitly mapped |
| issues | array of strings | Sanitized reasons for missing or inconsistent data. Empty when none |

Use **ok** for a valid response, including a known empty list. Use **partial** when some fields or categories are missing but others are usable. For other statuses return null data and explain the reason. A resource outside the requested scope is omitted. A missing field means unobserved. Preserve explicit null, zero and false. Never manufacture a record from a parser or documentation alone.

## Site and realm records

The left column lists every top-level key returned by [Client.collect](../scripts/all_possible_data/api_client.py). These shapes come from source inspection. No local result file was available. Preserve the collector's field names and order within lists. Content means text plus arrays of links and images.

| Collector key | Resource and key | Payload and interpretation |
| --- | --- | --- |
| population | realm.population, global | total integer and realms array of realm, online integer and icon. On sum mismatch preserve counts and mark partial |
| statistics | realm.statistics, realm | id, realm, optional rate, expansion, uptime text, latency_ms integer and history rows of time, alliance_pct, horde_pct. Time labels have no calendar date |
| news | site.news, global | Article array with title, date and content. Preserve repeated titles |
| devlog | site.devlog, global | Same shape as news, separate source page |
| changelog | site.changelog, expansion and entry id | id, date, sections of heading and changes, plus full content. Preserve month-only dates |
| streams | site.streams, global | Content rows. Active stream fields remain unverified |
| forum | forum.directory, global | Ordered id, name, kind, url and optional description. Directory links provide no evidence of thread contents |
| policies | site.policy, policy name | One content object per terms or privacy page |
| armory | armory.board, board path and selected filters | One object per selection as specified below |
| errors | collector.diagnostics, collection run | Original sanitized error strings. Attach an issue to another record only when its target is identifiable |

The collector may stop before producing JSON. An aborted run does not imply ten empty results. Preserve prior successful observations with their original times.

### Board selections

Keep url, choices, selected, tables and any message or realm_firsts. Use the actual selected values for identity. If requested and returned selections differ, flag the mismatch and never attribute rows to the requested combination. Keep table names and source columns, including sort values, links, class and race labels. Parse integer columns only when unambiguous.

| Board | Selection dimensions | Scope |
| --- | --- | --- |
| Prestige | season, table tab | Ranked rows and realm firsts with id, title, description, date, winner and icons |
| Leaderboard | realm, type | Guild or player ranks, member counts and points when supplied. Extended mode includes listed Frostwolf options |
| PvP | battlegroup, bracket, leveltype | Rank, composition, wins, losses and rating. Extended mode includes additional levels |
| PvE | realm, instance, encounter | Role counts and points where present. Extended mode iterates additional raids and encounters |

An absent top-list entry says nothing about account existence or activity. Do not turn team composition into talent builds, member counts into rosters or realm firsts into personal progression.

## Sampled Raiding JSON

Paths are relative to the server in [OPENAPI.yaml](OPENAPI.yaml). Character records use realm and name as distinct strings. The reference dictionaries use a global key and preserve string entry IDs. See [sample responses](SAMPLE_RESPONSES.md) for exact wire examples.

| GET path | Resource | Data to preserve |
| --- | --- | --- |
| /character/{name}/{realm} | character.snapshot | character including level, class, guild, gearScore and averageItemLevel, items, professions, talents, compact stats and achievement summary. Keep uwuLogs as a separate performance.summary when present |
| /character/{name}/{realm}/stats | character.stats | Per-spec loadout, name, available, level, primary attributes, power, ratings and scoped hit bonuses. Rating percentages use percentage points |
| /character/{name}/{realm}/achievements | character.progression | available, complete, earnedCount, cachedCategoryCount and groups with raidSizes and achievements. Retain id, raid, section, difficulty, earned and raw earnedDate |
| /character/{name}/{realm}/gearsets | character.gearsets | gearSets array. Only an empty list was observed. A saved set represents its capture time |
| /enchants | reference.enchants | Enchant ID to display name |
| /gems | reference.gems | Item ID to metadata including enchant and spell identifiers. Membership alone does not establish socket eligibility |
| /glyphs | reference.glyphs | Item ID to glyph, spell, learn-spell, class and type metadata |

Map updatedAt to sourceUpdatedAt. For performance.summary use uwuLogs.updatedAt and retain overallRank, overallPoints, specId and specName. The supplying source is raiding. A direct UwU observation is separate. Preserve talentString as text with leading zeros. Do not infer a universal length, an active build, slot order or a gem ID namespace from one sample.

## Additional public evidence

These records are conditional on receiving suitable data. [Routes](ENDPOINTS.md) and [schema notes](DATA_SCHEMA.md) identify their origins. Archived examples support interpretation without confirming live availability.

| Resource | Key beyond realm and character name | Evidence and fields |
| --- | --- | --- |
| character.profile | none | Armory parser. Identity, status, professions, equipment by slot, item, enchant and gem codes, PvP summary and recent achievement links |
| character.build | provider spec identifier | Archived Armory trees and parser. Selected marker if present, tree totals, tier, column, spell ID, invested and maximum ranks, glyphs. Check each tree sum |
| character.collections | collection type | Armory parser. Mount and companion entries |
| character.reputation | faction | Armory parser. Standing and displayed progress when present |
| character.achievements | category and achievement ID | Armory parser. Preserve category membership when deduplicating awards |
| character.statistics | category | Armory parser. Named counters, separate from realm statistics and combat ratings |
| character.match | match ID | Armory history and archived detail. Team, outcome, start time, rating, participant damage, healing, deaths, killing blows and rating changes. Strip markup and preserve ambiguous numeric text |
| guild.context | guild slug | Armory parser. Linked guild context at observation time. No assumption of historical membership |
| performance.encounter | report, encounter, mode, spec and ranking type when known | UwU pages. Keep boss, duration, date, kills, best DPS, rank and points when displayed. No confirmed event API |
| character.gearset | saved set ID | Raiding documentation. Frozen items, talents, glyphs and summary. Detail response unverified |
| identity.publicLinks | Discord username replaces character key | Raiding documentation. Public associations and saved sets. Only for a separately requested lookup. No proof of the visitor's identity |

## Combining records

1. Join on explicit realm and character name only for a point-in-time comparison. Preserve spelling and provider IDs. Do not infer continuity after renames or transfers.
2. Keep differing snapshots side by side. Show source and age. A newer retrieval can contain an older snapshot. Do not override a known field with a missing value.
3. Keep Armory spec indices, Raiding loadouts and UwU specialization IDs separate. Compare builds only with supported class and talent mappings. Never assign displayed gear to a historical encounter without evidence.
4. An unavailable achievement cache means unknown progression. Incomplete coverage means partial. Complete coverage describes supported categories only. Do not count the same award twice across overlapping categories.
5. Apply [cache and pacing rules](RATE_LIMITS.md) per origin. A Raiding snapshot 404 is a cache_miss. Stop on access denial or throttling. Do not queue updates or switch providers automatically. Keep [account boundaries](AUTHENTICATION.md) intact.

### Worked example

The [sample snapshot](SAMPLE_RESPONSES.md) produces a character.snapshot dated 2026-11-13T16:00:23Z and a performance.summary dated 2026-11-13T16:00:34Z. Both are supplied by Raiding. The separate gearsets read produces an ok character.gearsets record with an empty gearSets array. None of these observations establishes when the character last logged in.
