# Response shapes and interpretation

## Observed JSON

Four anonymous HTTP 200 reads of [the documented example](https://armory.raiding.site/api/character/Puredecay/Icecrown). Shapes below omit values and uninspected nested fields. A single example cannot establish required fields or nullability.

| Resource | Keys and sampled types |
| --- | --- |
| Snapshot | updatedAt, character, items, professions, talents, achievements, uwuLogs, stats |
| [Stats](https://armory.raiding.site/api/character/Puredecay/Icecrown/stats) | updatedAt string, character object with name and realm strings, stats object with spec1 and spec2. Each sampled spec includes loadout integer, name string, available boolean and level integer |
| [Achievements](https://armory.raiding.site/api/character/Puredecay/Icecrown/achievements) | updatedAt string, character, available and complete booleans, earnedCount and cachedCategoryCount integers, groups array. Each sampled group has key and title strings and raidSizes array containing raidSize integer and achievements array |
| [Saved sets](https://armory.raiding.site/api/character/Puredecay/Icecrown/gearsets) | character object and gearSets array. Empty in this sample. No set detail inferred |

[Provider semantics](https://armory.raiding.site/api) define updatedAt as ISO 8601. Rating percentages are percentage points. Add only the applicable talentHitPercent scope to ratings.{type}_hit_rating.percent. Reference dictionaries map enchant IDs to names, gem item IDs to enchant and spell metadata, and glyph item IDs to aura, learn spell and glyph property IDs. Preserve ID namespaces.

## Source-derived Armory fields

These describe [parser output](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/parsers.py), not guaranteed JSON keys on Warmane.

| Area | Fields and checks |
| --- | --- |
| Identity | Realm and name together identify a lookup. Preserve source and observation time. Level, faction, race, class, guild, achievement points, honorable kills and online status may be missing. Names can change |
| Talents | Read each spec container separately. Selected data-spec is evidence for active spec. For each tree retain tier, column, spell ID, points and maximum from talent links. Sum ranks against displayed tree total. Preserve zero ranks separately from missing nodes. Glyphs have kind, name and spell ID. Two spec keys alone do not demonstrate two usable builds |
| Equipment | Slot, item ID, enchant code and gem codes. Distinguish both rings, both trinkets and weapon slots. A displayed loadout cannot establish the gear used in a past raid |
| Achievements | Category, achievement ID, label, earned state and displayed date. Deduplicate overlapping categories by ID while retaining category membership. Statistics are separate counters. Keep raid, size and explicit difficulty separate. Incomplete coverage leaves unobserved kills unknown |
| PvP | Profile summary and match history. Match ID, team, outcome, displayed personal rating and start time. Detail parser also handles participant team and matchmaking rating. Preserve signed changes and raw timestamps |
| Activity | Recent achievement links, match rows and recorded fights have different coverage. Keep event time separate from snapshot time. No reliable last-login timestamp established |

## Combat logs

For a public report retain report identifier or URL, server, encounter, actor, specialization if displayed, metric and time window. These are suggested comparison fields. [UwU](https://uwu-logs.xyz/) advertises damage, healing, damage taken and action timelines. A best cached rank cannot reconstruct a fight. Missing reports cannot establish inactivity.

## Additional nested fields

See [sample extracts](SAMPLE_RESPONSES.md) and [partial schemas](OPENAPI.yaml) for talentString, item enhancements, professions, UwU rank, raid awards and dictionary entries. Character fields also included level, gender, race, class, guild, gearScore and averageItemLevel.
