# Reproducible verification

## Offline checks first

1. Parse [OPENAPI.yaml](OPENAPI.yaml). Confirm seven GET paths, matching required path parameters, resolving local references and JSON 200 responses. Validate the seven [JSON extracts](SAMPLE_RESPONSES.md) in file order against snapshot, stats, achievements, gearsets, gems, glyphs and enchants. The extracts exercise only projected fields.
2. For both sampled talent strings retain zeros, count digits and sum individual ranks. Expect 81 digits and 71 points for each sample only.
3. Use the two linked archived HTML files. Within each spec and tree, split each displayed rank into current and maximum. Require current between zero and maximum and compare the sum to the tree heading. Expect 241 nodes and nine matching headings overall. Keep a missing selected marker unknown.
4. Confirm the archived arena rows are an array. Check the first row's numeric-looking values as strings and handle rich text as untrusted markup.

## Future public checks

Use [provider examples](https://armory.raiding.site/api) and [request budgets](RATE_LIMITS.md). Record status, MIME type, cache headers and field shapes without credentials. Do not replay a blocked request or queue an update.

| Open question | Evidence that would resolve it |
| --- | --- |
| Spec ordering | A permitted same-character comparison at matching times with known spell IDs, including a zero-rank node and a single-spec case |
| Saved set detail | A publicly documented nonempty list and a detail ID from that list. Compare frozen and current timestamps |
| Raid gaps | A naturally incomplete example. Confirm unsupported categories stay unknown |
| Socket IDs | Compare a known socketed item with its displayed enhancement and dictionary keys. Stop if mapping is ambiguous |
| Cross-realm variation | Published samples for the same resource from multiple realms. Record missing fields separately from nulls |
| UwU performance | Public encounter and player views for the same raid size, mode and phase. Compare best-player and raid-relative rankings separately |

Login, ownership challenges and private account screens require separate explicit approval. No authenticated test is part of this plan.
