# LLM context map

Read [AGENTS.md](../AGENTS.md) first. Use this map to find the smallest relevant set of files. The [checkpoint](CHECKPOINT.md) is a chronological log. Earlier entries describe earlier versions.

| Task | Implementation | Evidence or tests |
| --- | --- | --- |
| Async models and methods | [SDK](../warmane_tools/sdk.py), [models](../warmane_tools/models.py) and [exports](../warmane/__init__.py) | [SDK integration tests](../tests/sdk_integration.py) |
| Named errors | [Catalog](../warmane_tools/errors.py), provider, SDK and CLI | [Reference](ERRORS.md) and [CLI tests](../tests/test_cli.py) |
| Public guild roster | [Parser](../warmane_tools/analysis.py), [CLI](../warmane/core.py) and [SDK](../warmane_tools/sdk.py) | [Commands](../commands.md#guilds) and [fixtures](../tests/test_analysis.py). Keep local guild tracking separate. |
| Release preparation | [Runbook](RELEASE.md), [builder](../scripts/build_release.py), [workflows](../.github/workflows/) | [Version checks](../tests/test_release.py) |
| CLI shortcuts and package version | [CLI](../warmane/core.py), [version](../warmane_tools/__init__.py) | [CLI tests](../tests/test_cli.py), [command reference](../commands.md) |
| Add a character section | SECTIONS, Warmane.character and main in [core.py](../warmane/core.py) | [Upstream schemas](OPENAPI.yaml), [sample projections](SAMPLE_RESPONSES.md) |
| Equipment labels | [Offline catalog](../warmane_tools/gear.py), [generator](../scripts/build_gear_catalog.py) | [Refresh instructions](CONTRIBUTING.md#gear-catalog) |
| Change lookup dictionaries | REFERENCES and Warmane.reference | [Data gaps](DATA_GAPS.md) for ambiguous gem IDs |
| Change a board or page | PAGES, BOARDS, Warmane.site, _Pages and [Collector](../scripts/all_possible_data/api_client.py) | [Collector comparison](DATA_COMPARISON.md) |
| Change errors or caching | Failure, Warmane._fetch and Warmane._read | [Offline tests](../tests/test_warmane.py) and [cache evidence](RATE_LIMITS.md) |
| Evaluate a new provider | Start with [the matrix](CAPABILITY_MATRIX.md) | [Routes](ENDPOINTS.md), [auth boundaries](AUTHENTICATION.md) and [gaps](DATA_GAPS.md) |

## Facts that affect implementation

- The provider path takes name before realm. Keep both in the lookup key. Only a Raiding snapshot 404 triggers [Armory fallback](PYTHON_SDK.md#profile-sources). Keep source and unknown fields explicit.
- A successful snapshot can emit a separate performance.summary. This comes from Raiding's cached UwU data. Its timestamp can differ from the character timestamp.
- Preserve talentString leading zeros. The observed strings are class-specific examples. An Armory spec index, a loadout number and a performance spec ID cannot be joined by their numeric values.
- HTML boards are filtered rankings. Do not infer a roster, raid history or character ownership from them. Archived fixtures provide parser evidence only.
- The wrapper reads one selection at a time. The original collector can traverse many selections. Its separate delay and request limit do not govern wrapper requests.

## Example offline handoff

For a report of a board mismatch, inspect the requested and selected filters in a synthetic HTML fixture. Check that the result is partial, that the returned selection is preserved and that no unrelated pages were requested. Run the full offline suite before recording the result.

## Runtime additions

- [Storage](../warmane_tools/store.py) owns the SQLite cache, per-origin reservations and opt-in history. Tests use isolated databases.
- [Analysis](../warmane_tools/analysis.py) contains rank decoding, saved HTML readers, comparisons, readiness and lockout parsing.
- [HTTP routes](../warmane_tools/api.py) expose public lookups and local history. The CLI is the only history writer besides the Python library. Direct UwU summaries use a separate GET from the cached Raiding rank.
- [Operations](OPERATIONS.md) documents the optional addon and Python release. Keep imported files local.
