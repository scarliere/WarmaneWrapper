# Warmane Wrapper roadmap

The next priority is making Armory profiles more useful when Raiding has no snapshot. The versions below are proposed targets. Scope and timing depend on what public sources expose and what we can verify. See the [changelog](../CHANGELOG.md) for implemented features and [commands](../commands.md) for usage.

## Proposed milestones

| Target | Priority | Work and verification |
| --- | --- | --- |
| 0.12.0 | High | Read both public Armory talent builds and individual ranks. Verify tree totals and preserve unknown ranks when only summaries are visible. |
| 0.13.0 | High | Calculate GearScore and average item level offline. Check weapon and slot rules against known examples and distinguish calculated values from provider values. |
| 0.14.0 | High | Verify large guild pagination, handle duplicate members and filter rosters by level, class or rank. Report incomplete coverage. |
| 0.15.0 | Medium | Add profession, mount and companion lookups beyond the existing Armory summary. Distinguish hidden data from empty collections. |
| 0.16.0 | Medium | Expand raid progression and boss kill statistics. Show which encounters and difficulties each source covers. |
| 0.17.0 | Medium | Extend opt-in local tracking to guild roster and character changes. Show observation dates without inferring exact join or leave dates. |
| 0.18.0 | Medium | Expand Discord commands for gear, rosters and progression using the existing SDK and shared request limits. |
| 0.19.0 | Low | Research supported character ownership verification and account linking. Require consent and a verifiable proof before linking accounts. |
| 1.0.0 | Milestone | Stabilize the public API, document compatibility and migration rules, and verify packaging and recovery from provider failures. |

## Engineering improvements

- [ ] Expand realm coverage with sanitized fixtures and document differences in public data.
- [ ] Improve bulk lookup scheduling while respecting per-provider pacing, cache rules and queue limits.
- [ ] Add provider availability diagnostics that distinguish local contention, timeouts, access denial and missing profiles.
- [ ] Automate equipment catalog updates with pinned sources, license checks and coverage comparisons.
- [ ] Align SDK models across providers while preserving source, freshness and unknown values.
- [ ] Benchmark cold and cached lookups, concurrent requests and recovery from failures with offline fixtures.

Use the [verification plan](VERIFICATION_PLAN.md) when checking new sources. Authenticated research requires separate approval for the owner's account.
