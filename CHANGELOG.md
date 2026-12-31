# Changelog

## [0.11.0]

- Automatically read the public Armory profile on a Raiding snapshot cache miss. Character and equipment results identify their source. Missing scores, timestamps and talent ranks remain unknown.
- Added named error codes, Python exception `code` fields, a public `ErrorCode` catalog and offline `warmane errors [NAME]` help. CLI and record issues carry a bracketed code. Use `warmane lookup Errors` for a character named Errors.
- Explain missing Raiding snapshots and distinguish them from missing characters. Hide the duplicate internal traceback for expected cache misses.
- Explain local request reservations and HTTP 429 cooldowns in SDK, CLI and Discord errors. Expose the remaining wait in seconds as `RateLimited.retry_after` when known.

## [0.10.0]

- Added public Armory guild summaries and member tables with `warmane roster` and `warmane guild --roster`.
- Added SDK methods `get_guild` and `get_guild_roster`, plus typed Guild and GuildMember results.
- Expanded saved guild HTML parsing and flagged incomplete public rosters. Local guild tracking still works offline.

## [0.9.0]

- Added offline item, enchant, gem and transmog labels to SDK equipment and equipment analysis.
- Display known enchant and gem bonuses by default with `--gear`. SDK callers can opt in with `include_stats=True`.
- Show names alongside IDs in the gear view and add labels to gear JSON and exports.

## [0.8.0]

- Added character shortcuts for stats, achievements, PvP, UwU logs, history, tracking, comparisons and JSON exports.
- Added online counts, realm listings, response cache management and local API startup.

## [0.7.0]

- Licensed the wrapper under MIT.
- Added the all extra for API and Discord integrations together.
- Added compatibility checks, release validation, source archives and checksums.
- Added runnable SDK examples and release instructions.

## [0.6.0]

- Added readable CLI profiles, Armory URL input and shared version reporting.
- Improved SDK diagnostics, database failure handling and concurrency tests.

## [0.4.0]

- Added per-provider queues, bulk lookups, HTTP timeouts and cache statistics.
