# Working on Warmane Wrapper

This file is the starting point for coding agents and LLMs. Work from the repository root. Use [README](README.md) for user-facing commands and [the documentation index](docs/README.md) for research.

## What runs today

- Python 3.10+ [async SDK](warmane_tools/sdk.py), [sync client and CLI](warmane/core.py). Public imports live in [warmane](warmane/__init__.py). The public interface is the Warmane context manager with character, reference and site methods. Raw reads return lists of records. Derived operations return objects on success. [Operations](docs/OPERATIONS.md) covers the optional FastAPI service, SQLite cache, tracking and addon.
- [Collector](scripts/all_possible_data/api_client.py) supplies HTML parsing. The wrapper's _Pages adapter replaces the collector transport and skips its .env initialization. Changes to shared parsing can affect both entry points.
- [Offline tests](tests/) use unittest with mocked HTTP and sleep. No live calls or secrets are needed for tests.
- [Architecture](docs/ARCHITECTURE.md) explains the running code. [Unified specification](docs/UNIFIED_DATA_SPEC.md) also includes possible future resources. [OpenAPI](docs/OPENAPI.yaml) describes sampled upstream Raiding JSON. Check the implementation before claiming a feature exists.

## Change workflow

1. Read the relevant code, tests and [task map](docs/LLM_CONTEXT.md). Check callers and preserve unrelated local edits.
2. Keep upstream requests in Warmane._fetch or WarmaneClient._load and use the shared Request policy. Use fixed origins, encoded path segments, bounded timeouts and existing pacing, cache and suspension behavior. Never use production data for automatic tests.
3. Preserve the record envelope, successful sibling records and independent source timestamps. Add a small offline regression test when changing behavior.
4. Run `python -B -m unittest -v`, `python -B -m unittest tests.sdk_integration tests.discord_integration tests.api_integration -v` with the api, test and discord extras, and `python -B warmane.py --help`. Both commands work offline. See [contributing](docs/CONTRIBUTING.md) for setup.
5. Update affected documentation and append completed tasks and validation results to [the checkpoint](docs/CHECKPOINT.md). State what remains unverified.

## Boundaries

- Public reads only. Do not run bulk collector modes as smoke tests. Stop on access denial, challenges or rate limits. Authenticated review requires the user's separate explicit approval for their own account.
- Never read or commit local .env contents, session cookies, HAR captures or personal credentials. Preserve local editor settings. Avoid logging player information in test fixtures.
- Use [evidence labels](docs/CAPABILITY_MATRIX.md) consistently. Preserve unknown, empty and incomplete states. No inferred ownership, login times or guild membership history.
