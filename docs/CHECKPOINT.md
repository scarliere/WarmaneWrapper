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

## Graphify

- Built local HTML, JSON and report in graphify-out/. Verified 25 document coverage entries and exported endpoint integrity. Graph has 445 nodes, 1,015 edges and 18 communities. Raw extraction flagged external imports and repeated endpoints. Token usage unavailable.

## 2026-12-30 SDK 0.4.0

- Separated provider queues and SQLite access, retained cooldowns and shared reads, and allowed cache hits during busy periods. Added queue and HTTP limits, cache_info(), bulk lookup and Discord cog settings. Moved typed results into models.py and updated SDK and architecture guides.
- Passed 23 unit and 18 SDK, Discord and API integration tests offline plus CLI help. Built the wheel and CPython 3.14 Windows x64 bundle. Checked both archives, ZIP SHA-256 and isolated bundle CLI and API startup checks.
- No live provider, real Discord or load tests. Optional Discord dependencies remain separate.

## 2026-12-30 Phase 5

- Added opt-in structured SDK read logs, closed SQLite on initialization failure and mapped deeply nested provider input to InvalidResponse. Added offline burst, shutdown, outage, corruption, contention, expiry and recovery coverage. All 22 integration tests passed.
- A tracemalloc simulation of 110 batches of 100 concurrent calls for one mocked character ended with zero inflight tasks and one HTTP call. Traced allocations after GC rose from 66,127 bytes at 1,000 calls to 79,821 at 11,000, with a 466,520-byte peak. This short check does not establish long-term memory stability.

## 2026-12-30 Phase 6 and combined 0.6.0 release build

- Added readable lookup by name, realm or validated Armory URL, gear, talents, full JSON, population alias and version output. Preserved explicit commands. Updated CLI, diagnostics, installation and SemVer 2.0.0 guidance. Package, SDK, CLI, API and client identifiers use one version.
- Passed 27 offline unit and 22 integration tests, CLI help and git diff checks. Clean CPython 3.14 Windows x64 wheel install with api, discord and test extras passed pip check. Confirmed metadata, both CLI entry points, SDK and API report 0.6.0. Verified both archives and ZIP SHA-256. Bundle CLI and API startup checks passed.
- Extended Phase 5 tracemalloc run to 12,000 batches of 100 calls for one mocked profile. One network mock, 11,999 cache hits, 1,188,000 coalesced calls and zero outstanding tasks. Traced peak 466,584 bytes and final 85,530 bytes after GC. No live provider or Discord load tests, cross-platform checks or publication.

## 2026-12-30 Phase 7A local preparation, 0.7.0

- Added the all runtime extra, Python 3.10 test dependency marker, package links and SDK type annotations. Added SemVer tag and changelog checks, source distribution builds, per-file checksums, CI, tag preparation, manual publication gates, Dependabot, contributor templates and security reporting guidance.
- Added seven examples and installation, migration, troubleshooting and release instructions. All seven ran with mocked HTTP or local data. SchemaStore validation passed for CI, release, publish and Dependabot YAML.
- Windows Python 3.10 and 3.14 each passed 28 unit and 22 integration tests. Fixed two clock-dependent history fixtures exposed by Windows 3.10. Starlette warned about legacy httpx on 3.10. CLI help, Ruff, mypy, Twine strict checks, clean wheel installation with all extras, pip check, archive checksums and bundle smoke checks passed. pip-audit found no known vulnerabilities in the resolved Windows 3.14 runtime set.
- No live provider calls, hosted runs, push, tagging or publication. Python 3.11 through 3.13 and Linux/macOS execution remain unverified. License selection, release approvals, environment protections and trusted publisher setup remain for the owner.

## 2026-12-30 Phase 7B preflight

- Verified the public scarliere/WarmaneWrapper default branch matched local base 1defb4d. No remote release/0.7.0 branch, v0.7.0 tag or deployment environments were listed. Both index JSON endpoints returned 404 for warmane-wrapper, which does not reserve the name. Documented the two pending publisher configurations and GitHub settings links. No publication or remote configuration change during preflight.

- Added the selected MIT license for Warmane Wrapper contributors and SPDX package metadata. Rebuilt the 0.7.0 wheel, source archive and Windows ZIP and verified the embedded license and each SHA-256 digest. All 28 unit tests, release notes validation and staged whitespace checks passed. The owner selected main for CI. Publication stays gated separately.

- Pushed b225c0d to main. GitHub recognized MIT. In [hosted CI run 52661872217](https://github.com/scarliere/WarmaneWrapper/actions/runs/52661872217), quality and all ten Linux and Windows jobs passed across Python 3.10 through 3.14. The five macOS jobs were still awaiting hosted runners at this checkpoint. No release tag or uploads. Deployment protection and both index publisher registrations remain unverified.
- Configured and verified both GitHub environments for solo operation. Each requires scarliere approval, allows self-review, disables administrator bypass and permits only v* tags. ENABLE_PUBLISHING remains unset. Both index registrations remain unverified. CI had 12 successes and four queued jobs at verification.
- Owner confirmed pending publisher setup for both indexes. The public index endpoints still returned 404 before first publication. OIDC exchange remains untested. Owner authorized tagging b225c0d after 16 passing jobs, then dispatching publish.yml up to the TestPyPI approval gate. No upload authorized.
- Owner authorized automatic TestPyPI upload and a stop at production approval. Removed the reviewer rule only for testpypi. Verified both environments retain the v* tag policy and disallow administrator bypass. Production still requires scarliere approval.
- Paused release on hosted ARM64 capacity. CI run 52661872217 had 13 successful jobs, macOS 3.10 and 3.11 cancelled before runner assignment, and macOS 3.14 still queued after an hour. GitHub refused the rerun while the original run was active. No retry started. Owner requested ARM64 only, one retry of cancelled jobs and a pause if still blocked. No tag, dispatch or upload.
- Attempt 1 finished with 13 successes and three cancellations. Submitted the authorized single retry. GitHub confirmed attempt 2 queued macOS ARM64 Python 3.10, 3.11 and 3.14 while retaining all 13 successes. No further automatic retry configured. Release remains paused.
- Attempt 2 finished with 15 successes. GitHub cancelled macOS 3.10 before runner assignment due to ARM64 capacity. The authorized retry is exhausted. Release remains paused without a tag or upload.

## Automatic CI retries

- Added a privileged workflow limited to CI and Prepare release, running default-branch code with no triggering PR checkout. Retries confirmed transient failures after five minutes, up to three retries. Excludes publishing and checks for stale attempts.
- Passed 33 unit tests, 22 integration tests, CLI help, Ruff, workflow schema validation and a read-only replay of the previous ARM64 failure with the retry POST mocked. Hosted retry execution remains unverified. Owner authorized pushing to main for a fresh CI run only. The 0.7.0 release remains paused.
- Verified [CI run 52673976007](https://github.com/scarliere/WarmaneWrapper/actions/runs/52673976007) on a572fb9. All 16 checks passed on attempt 5 triggered by scarliere. GitHub Actions triggered attempts 2 through 4 and stopped at the configured cap. No v0.7.0 tag at verification. Release remains paused.

## Phase 7B resumed

- Verified a572fb9 was main with all 16 CI jobs passing. Pushed annotated tag v0.7.0 and verified the peeled commit. Confirmed tag-only environments, automatic TestPyPI and required production reviewer scarliere. Dispatched [publish run 52689139712](https://github.com/scarliere/WarmaneWrapper/actions/runs/52689139712), then removed ENABLE_PUBLISHING and verified zero repository variables. Tag validation passed. Production approval remains with the owner.

- Publishing run 52689139712 passed 21 jobs, including all checks, all three platform bundles and automatic [TestPyPI publication](https://test.pypi.org/project/warmane-wrapper/0.7.0/). Compared all packaged Python sources to the tag. TestPyPI downloads matched the workflow SHA-256 values for the wheel (fbaa09cffda9d86840cdb09ce05af7cf17a3b71ecf79c0192be7948549ce7d10) and source archive (0b3b7f78b30e7579c73d775c57ca04de7eeecc847aa662c9d3ee472168838a14).
- Clean install of the identical wheel with all runtime extras passed pip check, SDK/API metadata, Discord import, console and module help/version checks. Confirmed pypi is the only pending deployment, the owner can approve, and the repository publishing switch is unset. Stopped before production approval and GitHub Release creation.

## README refresh

- Verified PyPI 0.7.0 metadata hashes match both release artifacts. Simplified the README around pip installation, CLI, Python and Discord. Verified eight repository links, mocked CLI and Python examples, CLI help, 33 unit tests and 22 integration tests. No live provider requests.

## CLI reference and shortcuts

- Added commands.md and linked it from the end of Quick start. Checked the 0.7.0 inventory against the parser, including optional filters and explicit forms.

- Implemented all 15 proposed shortcuts for 0.8.0 and documented the new flags and commands. Public Armory PvP summaries validate the active profile link. Verified the two PvP labels and profile selectors on three archived WarmaneAPI fixtures. Used no live Warmane or UwU requests. Online is a realm-wide population total. Cache clear retains recorded history and pacing. Export uses exclusive file creation.
- Passed 41 unit and 22 integration tests on Windows, CLI help, Ruff, mypy, SemVer changelog validation, Twine strict, reference link and flag coverage checks. Built and verified the wheel, source archive and Windows CPython 3.14 bundle with SHA-256 sidecars. Checked the installed wheel and a local serve OpenAPI response. No remote push or publication of 0.8.0.

## Consolidated macOS CI

- Moved all five Python versions into isolated environments on one ARM64 runner per CI invocation. Release preparation builds and uploads the macOS bundle on that same runner. Windows and Linux remain parallel. Updated the release guide. All workflow schemas, 41 unit tests, 22 integration tests, CLI help and whitespace checks passed. The 0.8.0 release candidate remains pinned to 148d3a5.

- Pushed fdf25fb. [Hosted CI](https://github.com/scarliere/WarmaneWrapper/actions/runs/52698827532) passed all 12 jobs with all five Python versions on a single ARM64 Mac. Confirmed changes from 148d3a5 were confined to two workflows and two docs. Owner selected the new tested commit for release.

## 0.8.0 release

- Pushed annotated v0.8.0 and verified it resolves to fdf25fb. Verified production requires scarliere, started [publish run 52700452156](https://github.com/scarliere/WarmaneWrapper/actions/runs/52700452156) and removed the temporary publishing variable. Production requires separate owner approval.

- All 16 pre-production jobs passed in 52700452156, including five Python versions and the bundle on one ARM64 Mac. Verified the wheel's Python files against the tag. Both [TestPyPI](https://test.pypi.org/project/warmane-wrapper/0.8.0/) downloads matched the GitHub artifact SHA-256 digests. Clean installation with all extras passed pip check, API, Discord and SDK imports, version and CLI shortcut checks. Confirmed only pypi is awaiting approval. Stopped before production publication and GitHub Release creation.

## Equipment labels 0.9.0

- Added a lazy offline catalog generated from WoWSims WotLK and two public Raiding dictionary reads. Verified 20,491 item names, 2,653 enchant labels and 767 gem codes including 188 effect IDs. Excluded three non-gem items. Added upstream license and packaging inputs.
- Updated CLI, gear exports, analysis results, SDK properties and documentation. Retained IDs, raw snapshots and missing gem positions. Offline CLI and analysis tests passed.
- Passed 43 unit and 23 integration tests, Ruff, mypy, CLI help, release notes and Twine strict checks. Verified both licenses and gear catalog packaging by checking WoWSims notices, existing distribution metadata and the data files. Verified all three checksums and resolved sample names from the installed wheel. No live character tests, push or publication.

## 0.9.0 equipment bonuses

Added offline gem and enchant descriptions to CLI gear, exports and analysis. SDK callers opt in with `include_stats=True`. Updated the example and guides. All 44 unit and 24 integration tests passed, including shared requests with different preferences. CLI help, mypy and targeted Ruff checks passed. No live character checks or activation calculations.
Rebuilt the local wheel, source archive and Windows bundle. Verified checksums, strict Twine checks, bundle smoke tests and bonus lookup from a temporary wheel install. No publication.

## README upgrade instructions

Added a cache-free pip upgrade and version check. Changed the dynamic PyPI badge URL to request a five-minute cache. Both badge URLs returned v0.9.0 directly. GitHub rendering remains unverified.

## Public guild extraction check

The existing guild_profile parser extracted 54 unique characters from SNSD on Icecrown, matching the 54 members listed on its public Armory summary. One page covered all ranks. No individual profiles or private accounts were queried. Larger guilds and pagination remain unverified.

## 0.10.0 public guild rosters

Added roster and guild --roster, sync Warmane.roster, async get_guild and get_guild_roster, typed results and expanded saved HTML parsing. Documented commands and SDK usage. The CLI and SDK read all 54 visible SNSD members on Icecrown with matching counts. Only one summary page is read. Larger guild pagination, other realms and custom leader titles remain unverified.

Passed 46 offline unit and 26 integration tests, CLI help, mypy, targeted Ruff, release notes, package builds, bundle smoke checks, artifact checksums, strict Twine checks and temporary wheel imports and roster help. No push or publication.

## 0.10.1 retry messages

Confirmed a shared SQLite reservation in the installed 0.10.0 SDK and a successful character lookup after natural expiry. Added local reservation and HTTP 429 timing to shared errors, SDK retry_after and Discord replies. Kept pacing and suspensions intact. No automatic retries. Passed 46 offline unit tests, 28 integration tests, CLI help, targeted Ruff and mypy. HTTP 429 was tested with mocked responses only. No publication or global install.

## 0.10.1 character cache misses

Verified a public Icecrown Armory profile while Raiding returned HTTP 404 for the same character. Updated CLI, SDK and Discord guidance. Kept CacheMiss for snapshots and DataUnavailable for other 404s. Confirmed the new message live and passed 46 unit tests, 29 integration tests, CLI help, mypy, targeted Ruff and release notes checks. No fallback or automatic retries.

## 0.11.0 named errors

Folded the unreleased 0.10.1 changes into a minor version for the public ErrorCode catalog and errors command. Added 34 WoW character names and recovery guidance for handled failures and partial results. Kept SDK exception handling, retry timing, record statuses and HTTP statuses. Added the error reference, updated examples and verified every entry against offline CLI output.

Passed 49 unit and 30 SDK, API and Discord integration tests, CLI help, release notes, mypy, targeted Ruff, distribution builds, checksums and strict Twine. Confirmed all 34 codes and CLI lookup from a temporary wheel install. Provider failures and Discord interactions were mocked. No push, publication or global installation.

## 0.11.0 automatic Armory fallback

Added an identity-checked Armory profile read after a Raiding snapshot 404. The sync and async clients use their existing request policies. The CLI, JSON, SDK, history and Discord identify the source. Unavailable values stay unknown. Verified the original public Sukidayo lookup on Icecrown, including 18 items and two specialization summaries. Only the snapshot falls back. Detailed progression, stats, gear set and talent rank coverage remains limited.

Passed 55 unit and 34 integration tests, CLI help, release notes, mypy and targeted Ruff. Rebuilt the wheel, sdist and Windows bundle. Verified artifact checksums, strict Twine checks, bundle smoke tests and a mocked profile fallback in a temporary wheel install. Other realms and future Armory layouts remain unverified. No push, publication or user installation.

## Roadmap and 0.11.0 release preparation

Recorded proposed 0.12.0 through 1.0.0 milestones and six engineering improvements in [the roadmap](ROADMAP.md). Linked it from both README files. Verified that neither package index listed 0.11.0 before release. Hosted checks and publication remain pending at this commit.
