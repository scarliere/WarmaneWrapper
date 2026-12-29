# Decisions supported by the evidence

> Historical discovery record. See [current operations](OPERATIONS.md) for implemented features including verified UwU profile JSON, persistent pacing, tracking and offline imports.

| Feature | What can be reported | Remaining evidence needed |
| --- | --- | --- |
| Talent comparisons | Compare named builds and raw strings. Archived Armory HTML supports individual ranks | Same-class, same-snapshot correspondence between string positions and spell IDs. Never infer active spec from spec1 |
| GearScore and average item level | Snapshot character includes gearScore and averageItemLevel | Independent calculation needs slot rules, item metadata and rounding. Compare against [GsChecker tests](https://github.com/joaquinmuzzi/GsChecker/blob/7ba5b517dee7b1a88e6a50e6cf866aaedda4530e/tests/test_gearscore.py) |
| Enhancement audit | Display observed IDs and nulls | Confirm socket capacity, eligibility and whether gemId values use enchant IDs. A missing third gem is inconclusive. The [reference sample](SAMPLE_RESPONSES.md) includes a non-gem |
| Best in slot | Compare against a named guide for a matching realm, phase and spec | Establish slot mapping and guide version. [GsChecker guides](https://github.com/joaquinmuzzi/GsChecker/tree/7ba5b517dee7b1a88e6a50e6cf866aaedda4530e/static/bis) are reference choices |
| Raid readiness | Display earned achievements by raid, size and difficulty alongside coverage | No universal threshold. A wing achievement does not establish every boss kill or current readiness |
| History | Show dated evidence, cached ranks and publicly saved sets if present | No continuous equipment, login or performance history established. Nonempty sets unverified |
| Guild progress | Membership and public ladder context | Need roster dates and guild-attributed kills. Aggregating current members' past achievements misattributes progress |
| Ownership | Attribute a public verified link to Raiding | No observed account-control challenge, expiry or transfer semantics |
| Realm differences | Four realm labels, archived Blackrock talents, one live Icecrown cache sample | No matched cross-realm JSON comparison, queue API or forum contract established |

[Sample responses](SAMPLE_RESPONSES.md) and [verification plan](VERIFICATION_PLAN.md) distinguish observed values from unresolved mappings.
