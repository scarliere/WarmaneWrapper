# Public data coverage

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

**Page** means visible in public HTML, **sample** means a JSON response was inspected, **source** means a reference parser implements it and **docs** means a provider describes it. A dash means no evidence in this review. No private feature was used. Forum access remains unresolved across all rows.

| Question | Warmane site or Armory | Raiding | UwU Logs |
| --- | --- | --- | --- |
| Population and queue | Page, total online. Queue unknown | — | — |
| Realm health | Page, uptime and latency | — | — |
| Guild membership | Source, profile and guild context | Sample, see character fields | — |
| Current gear | Source, slots and enhancements | Sample, cached items | Page, gear cache may be absent |
| Previous loadouts | — | Docs, explicitly saved sets | — |
| Builds | Source, ranks, glyphs and selected spec | Sample, per-spec stats | Page, performance specialization |
| Progression | Source, achievements and statistics | Sample, raid sizes and coverage flags | Page, recorded kills |
| Arena | Source, match history and participant ratings | — | — |
| Recent activity | Source, recent achievements | Sample, snapshot time only for freshness | Page, fight dates |
| Performance | Page, ladders | Docs, cached overall rank | Page, encounter results |
| Ownership | No official grant established | Docs, verified public associations | No proof from participation |

## Reading the displays

[Warmane home](https://www.warmane.com/) displays a total online count. The [statistics page](https://www.warmane.com/information) showed uptime and latency for Onyxia, Lordaeron, Icecrown and Blackrock. These observations do not establish a machine-readable queue feed or a player's network latency.

[UwU character view](https://uwu-logs.xyz/character) distinguishes a comparison with the highest DPS, a comparison across players' best results and a ranking across logged raids. Its points explanation refers to 25-player heroic encounters in the server's latest phase. Store the ranking type, encounter, mode and observation date with the value. A rank can move without a new kill by that player.

See [source comparison](EXISTING_PROJECTS.md), [provider contract](https://armory.raiding.site/api) and [sample extracts](SAMPLE_RESPONSES.md).
