# Limits and unresolved questions

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

- The forum root and direct Armory talent page returned HTTP 403 to anonymous reads. No response body schema was established there. A refusal does not establish a login requirement. No bypass or alternative session was attempted after refusal.
- The isolated browser stalled before yielding useful traffic and was stopped. No HAR, interactive XHR sequence, pagination contract or authenticated workflow was verified. Web-reader pages may be stale.
- No numerical read quota was established for Warmane, UwU or Raiding. The [documented update limit](https://armory.raiding.site/api) applies only to snapshot refresh. A wrapper's delay is no guarantee of server permission.
- The sample had no saved sets. Nonempty detail, linked-user records, match details, talent ranks and category forms remain documentation or source findings. No complete official account-link or ownership protocol was established.
- No application or proof of concept was built. Direct sample checks were serial, single reads per URL with pauses between requests. No load testing, bulk collection, login, uploads, refreshes or mutations.

## Controls for any later proof of concept

Cache by origin, method, encoded path and canonical parameters, including category or match ID. Coalesce identical pending reads. Honor Cache-Control and no-store. Use the documented hour for reference dictionaries where permitted. For other public snapshots start with a five-minute local cache, preserve source timestamps and flag stale reads. Keep private responses out of shared caches.

Start with one in-flight read and at least ten seconds between upstream requests per origin. This is a proposed client policy. Stop on access denial or challenge. On 429 suspend the origin for at least Retry-After and avoid automatic retries when the delay is unknown. Never queue a refresh on a cache miss. Validate content type and expected fields before caching. Treat returned HTML as untrusted text.

Remaining verification needs a permitted working browser session for public navigation, provider clarification of read limits and separate explicit authorization before any account review.

## Additional evidence

[Archived fixtures](SAMPLE_RESPONSES.md) support node-rank and match-field checks independently of live access. [Cache headers](RATE_LIMITS.md) were observed on all seven sampled routes. Direct Armory access remains unverified.
