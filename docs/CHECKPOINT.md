# Discovery checkpoint - 2026-12-29

1. Reviewed workspace, scope and [skill](https://github.com/kalil0321/reverse-api-engineer/blob/main/skills/reverse-api-engineer/SKILL.md). Anonymous documentation only.
2. Compared public documentation and upstream parsers across all four references.
3. Followed public Armory and UwU navigation and reviewed Warmane home. Forum root failed in the web reader.
- Documented project coverage and gaps in EXISTING_PROJECTS.md.
- Recorded authentication and ownership evidence in AUTHENTICATION.md.
- Installed reverse-api-engineer 0.20.0 in an approved temporary environment. No prior run there. Headless preflight passed with an SDK credential warning.
- Catalogued page, source and provider evidence in ENDPOINTS.md.
- Direct anonymous checks confirmed Raiding snapshot keys. Stopped on forum and talent-page 403 responses. Browser observation stalled.
- Verified Raiding stats, achievements and gearSets JSON on the documented example.
- Recorded sampled types and parser semantics in DATA_SCHEMA.md.
- Documented limits and future cache policy in LIMITATIONS.md.
- Summarized evidence and outstanding verification in API_DISCOVERY.md.
- Verified seven nonempty Markdown files and local links. Documentation delivered with partial live coverage. No application started.

## Phase 2 - public evidence

- Checked Warmane population, realm statistics and UwU ranking definitions against public pages.
- Created CAPABILITY_MATRIX.md with provider and evidence distinctions.
- Verified 241 archived node ranks across nine tree totals and reviewed archived arena field types.
- Sampled seven anonymous Raiding GETs once each, 11 seconds apart. Recorded cache headers and nested fields.
- Saved public JSON extracts and archived evidence in SAMPLE_RESPONSES.md.
- Documented feasibility and unresolved mappings in DATA_GAPS.md.
- Separated observed cache directives from unknown quotas in RATE_LIMITS.md.
- Created OPENAPI.yaml for the seven sampled GET routes only.
- Outlined the read-only design in ARCHITECTURE.md without implementation.
- Added reproducible checks and stopping conditions in VERIFICATION_PLAN.md.
- Linked new evidence from the discovery, schema, routes and limitations documents.
- Used OpenAPI 3.1 null unions. Checked local links, YAML, route parameters, references and seven projected JSON examples against their schemas. Full response conformance remains unverified.

## Local collector comparison

- Inspected scripts/all_possible_data README and Python source. No saved response dataset present. No execution or credential access.
- Compared both Armory modes and local coverage in DATA_COMPARISON.md. Linked from API_DISCOVERY.md.
- Verified all ten keys against Client.collect via AST and checked local comparison links.

## Unified specification

- Reviewed collector mapping, provider routes and read-only architecture. Kept the observed Raiding wire contract separate from the proposed combined model.
- Wrote UNIFIED_DATA_SPEC.md covering collector outputs, Raiding reads, conditional sources and record merge rules.
- Linked the specification from discovery, architecture and comparison. Verified each collector key and sampled OpenAPI path appears exactly once in the mapping tables. Local links passed.

## Wrapper implementation

- Separated HTML parsing from the original transport for reuse.
- Implemented the Python client and CLI with scoped public reads, unified records, per-origin pacing and response caching.
- Added offline tests for unified records, caching, pacing, origin suspension, filters and HTML parsing.
- Documented CLI, library, handling of failures and scope in README.md.
- Live public checks passed for all seven Raiding GETs, population, news and statistics for four realms. No blocked targets revisited.
- Passed 11 offline tests including rate limiting, cache expiry, denial and challenge handling, partial payloads and scoped HTML selections.

## Repository setup

- Initialized main and added ignores for local credentials, editor settings, captures and Python artifacts.
- Moved research and OpenAPI to docs and offline tests to tests. Preserved CLI path and unittest discovery.
- Added AGENTS.md, the LLM task map, contributor instructions and documentation index. Updated architecture to separate current code from planned extensions.
- Verified 11 offline tests, CLI help and 120 local documentation links. Checked ignored credentials and editor files with a command-scoped Git safe.directory for this sandbox-created repository. No commit, remote or global Git configuration changes.
- Phase 1 added pip packaging, SQLite cache and shared pacing with Retry-After handling. Wheel built and 13 offline tests passed. Git refused .git/index.lock creation, so the initial commit remains blocked.
- Phase 2 added direct UwU character GETs (14 bosses observed), position-based talents, saved Armory HTML talent and guild readers, enhancement analysis and opt-in snapshot and award history. 19 tests passed.
- Phase 3 added FastAPI service, Swagger, health checks, route-template logging and Docker configuration. 22 tests passed outside the sandbox socket stall. Docker executable unavailable.
- Phase 4 added comparison, equipment and talent changes, explicit readiness criteria, a tracked-member dashboard and opt-in WW1 addon. Tested Lua 5.1 with simulated lockouts and checked pip-installed CLI from outside source.
- Final verification passed 23 core and 4 HTTP tests, CLI help and local Markdown links. Verified dist/warmane_wrapper-0.2.0-py3-none-any.whl against source, installed it in a separate venv and checked dist/WarmaneLocks.zip. No Docker runtime or in-game client test. Git metadata remains read-only in this sandbox.

## Python-only release

- Removed container build files and updated active release guidance. Added a Python builder for a self-contained dependency directory and checksum.
- Extracted Windows x64 CPython 3.14 bundle passed 23 wrapper tests in isolation, CLI history and help, and local HTTP 200 checks for health, OpenAPI and docs. Verified checksum and archive exclusions. Prior wheel and addon ZIP moved to build/previous-release.

## Async SDK release 0.3.0

- Extracted shared request policy and response validation. All 23 core tests passed.
- Added WarmaneClient, typed models, API exceptions and single-flight async requests. Eight SDK tests and four REST integration tests passed.
- Added an optional Discord slash command example and checked local registration without connecting to Discord. Documented wheel installation and client lifetime.
- Verified isolated pip install and pip check without FastAPI or Discord. Exercised the optional slash command with mocked interaction and upstream data. Cleaned stale build input and rechecked the rebuilt 0.3.0 wheel against all 35 tests and the ZIP against all eight async SDK tests. No PyPI publication, live Discord connection or live profile test.

## Simplified developer API 0.3.1

- Added a one-call character lookup, optional realm overrides and a loadable discord.py extension. Existing explicit-realm calls remain supported.
- Built 0.3.1 wheel and Windows bundle, verified archives and checksum. All 38 tests passed against the extracted wheel including a mocked Discord command dispatch and unload. No live Discord connection or PyPI publication.

## GitHub preparation

- Confirmed origin scarliere/WarmaneWrapper had no advertised refs. Checked ignore rules, source links, CLI help and 23 core tests. Added GitHub installation examples and line-ending rules.

## Future CLI work

- Recorded the [direct lookup proposal](CLI_PROPOSAL.md) and verified local links. CLI behavior remains unchanged.
