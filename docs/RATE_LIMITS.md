# Request budgets and cache evidence

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

Anonymous sampling on 2026-12-29 used one request at a time, one read per URL and an 11-second pause between reads. Seven successful [Raiding](https://armory.raiding.site/api) responses showed these Cache-Control directives. None supplied a RateLimit header. Cache lifetimes do not establish request quotas.

| GET | Cache-Control | Implication |
| --- | --- | --- |
| Character, stats, achievements | public, max-age=0, s-maxage=60 | Private caches must revalidate for fresh reuse. Shared caches have a 60-second freshness window |
| Gearsets | public, max-age=60 | Fresh for up to one minute |
| Enchants, gems, glyphs | public, max-age=3600, s-maxage=3600 | Reuse for up to one hour |

Use response age and current directives. Data timestamps can be much older than HTTP cache age. The [snapshot example](SAMPLE_RESPONSES.md) illustrates this difference.

The provider documents one refresh POST per character per five minutes and a 429 with Retry-After during cooldown. No POST was sent. Read quotas on all reviewed hosts remain unknown.

## Proposed client policy

Apply [the conservative defaults](LIMITATIONS.md) per origin. A local five-minute budget can suppress a repeat request without presenting expired content as fresh. Honor no-store and revalidation requirements. Use conditional GET only with supplied validators. Deduplicate identical concurrent reads. Stop on denial or challenge, and suspend on throttling. Never retry via another host or protocol. No automatic background refresh or category fan-out.
