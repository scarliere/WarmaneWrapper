# Warmane public data assessment

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

[Local collector comparison](DATA_COMPARISON.md) maps all ten output keys, Armory filter coverage and character data gaps.

Reviewed 29 December 2026. Partial live verification. No application implemented.

## Findings

| Question | Best available evidence |
| --- | --- |
| Can individual talents and dual specs be read? | The [Armory parser](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/parsers.py) extracts node ranks, tree totals, selected spec and glyphs. Raiding returned two spec records for one character. Direct talent HTML was blocked |
| Is gear historical? | Armory profile gives a displayed set. Raiding documents frozen saved sets. The example returned an empty list |
| Can progression be assessed? | Raiding returned raid-size groups and coverage flags. Armory category forms and statistics supplement them. [UwU](https://uwu-logs.xyz/) supplies encounter evidence for recorded fights |
| What about PvP and activity? | [Armory](https://armory.warmane.com/) exposes ladder navigation. Upstream parsers cover matches and recent achievements. No exhaustive character timeline established |
| Can ownership be verified? | [Raiding](https://armory.raiding.site/api) documents public Discord associations. No first-party proof of current account control was established |

## Evidence log

Used the [reverse-api-engineer skill](https://github.com/kalil0321/reverse-api-engineer/blob/main/skills/reverse-api-engineer/SKILL.md) for installation check, run lookup and isolated headless preflight with version 0.20.0. The configured agent combines capture and client generation. Discovery used separate anonymous navigation and read-only checks. The local browser attempt stalled and was terminated without usable capture.

- [Warmane home](https://www.warmane.com/) and Armory navigation resolved in the web reader. Followed PvP, PvE and leaderboard links. A direct GET of /character/Puredecay/Icecrown/talents returned 403.
- [Forum](https://forum.warmane.com/) failed in the reader and returned 403 directly. No API availability conclusion.
- UwU navigation resolved log list, character, statistics and ladder pages. No confirmed event JSON contract.
- Four [Raiding example](https://armory.raiding.site/api/character/Puredecay/Icecrown) reads returned 200 JSON for the snapshot, stats, achievements and gearsets. No refresh requested.

## Reading guide

[Routes and parameters](ENDPOINTS.md) distinguish page links, code references and published contracts. [Response schemas](DATA_SCHEMA.md) separate observed keys from parser fields. See [project comparison](EXISTING_PROJECTS.md), [ownership boundaries](AUTHENTICATION.md), [limits and cache policy](LIMITATIONS.md) and [checkpoint](CHECKPOINT.md).

## Phase 2 results

[Provider coverage](CAPABILITY_MATRIX.md) and [remaining gaps](DATA_GAPS.md) summarize the decisions. [Sample extracts](SAMPLE_RESPONSES.md) extend the first four reads to seven and check archived talent and PvP fixtures. See the [partial OpenAPI contract](OPENAPI.yaml), [verification plan](VERIFICATION_PLAN.md), [cache evidence](RATE_LIMITS.md) and [proposed design](ARCHITECTURE.md).

See the [unified data specification](UNIFIED_DATA_SPEC.md) for record fields, source mappings and rules for combining observations.
