# Wrapper architecture

## Async client

The [SDK](PYTHON_SDK.md) exposes [WarmaneClient](../warmane_tools/sdk.py). Its asynchronous HTTPX transport and the synchronous requests client share [provider validation and cache policy](../warmane_tools/provider.py). Each SDK instance maintains a single flight per requested URL and serializes network requests per origin. A separate lock guards the shared SQLite connection. Fresh cache hits bypass queued requests. See [models](../warmane_tools/models.py) for result conversion. SQLite and parsing run in worker threads. Cancellation of an individual waiter leaves other subscribers intact. Async calls return typed models or explicit provider data and raise WarmaneError subclasses for provider failures.

## Synchronous request path

[The CLI and Python interface](../warmane/core.py) share a synchronous Warmane client. The CLI opens one client per invocation. A Python caller can reuse one context manager across requests.

1. character, reference or site validates the requested resource and builds the key. Character sections are requested separately in caller order.
2. _read serializes work under a lock and creates a short-lived _Pages adapter. JSON reads use _fetch directly. HTML reads use the same transport before calling the [collector parser](../scripts/all_possible_data/api_client.py).
3. _fetch uses [SQLite state](../warmane_tools/store.py) to check cached bytes and reserve an origin before a GET. A short transaction claims the origin. The network request happens outside that transaction. Release applies cooldown or suspension. A reservation expires after 120 seconds for crash recovery.
4. _read validates the parsed response and writes eligible cache entries. Explicit tracking stores character snapshots and progression separately from expiring cache rows. History uses observed order and retains provider timestamps.
5. [Analysis](../warmane_tools/analysis.py) transforms data without network access. [FastAPI](../warmane_tools/api.py) creates a client per request against the same SQLite file and logs route templates. See [operations](OPERATIONS.md) for commands, retention and response behavior.

Direct UwU profile reads use a distinct origin and spec namespace. The Armory guild reader supports live and saved pages. Full talent-tree parsing accepts saved HTML only. The optional [addon](../addon/WarmaneLocks/) exports text manually and has no network integration.

## Design rules for future extensions

1. Accept a realm and character name. Preserve spelling, encode each segment separately and allow only fixed provider origins. Keep Discord lookups separate from ordinary profile reads.
2. Check the [request budget](RATE_LIMITS.md). Fetch only the requested [public resource](OPENAPI.yaml). Use the cached snapshot for a summary. Request full statistics, raid progress or saved sets only when needed.
3. Validate HTTP status, content type and expected structure. Record provider, lookup key, retrieval time, source timestamp, coverage and evidence type. Distinguish a cache miss, an empty list, a partial response, a denial and a parse failure.
4. Keep specialization identifiers local to each provider. Never join Armory spec 0, Raiding spec1 and UwU specId solely by number. Separate compact snapshot stats from detailed ratings. Preserve independent timestamps for equipment and rank.
5. Display source and freshness alongside each result. Retain usable sections if another fails. Use only the documented snapshot fallback. Never refresh a provider, log in or infer ownership automatically.

## Example decision

If the character GET succeeds and achievements.available is false, display the cached equipment and mark progression unknown. If achievements are available but incomplete, show observed awards with a coverage warning. A 404 from the snapshot says only that Raiding lacks a cached entry.

On that specific 404 the sync and async clients read the public Armory profile through their normal transports. The shared parser checks the active profile path, displayed name and realm. Keep both providers under separate cache keys and retain Armory retrieval time independently of provider update time. See [profile sources](PYTHON_SDK.md#profile-sources).

See the [unified data specification](UNIFIED_DATA_SPEC.md) for record fields, source mappings and rules for combining observations.
