# Warmane Wrapper

[MIT license](LICENSE) for the wrapper. Bundled dependencies retain their respective licenses.

An async Python SDK for Discord bots and other Python applications, with a synchronous client, CLI and optional FastAPI service. Python 3.10+. No Warmane credentials or local server required.

[SDK guide](docs/PYTHON_SDK.md) | [Discord example](examples/discord_bot.py) | [Operations](docs/OPERATIONS.md) | [Documentation](docs/README.md) | [Contributing](docs/CONTRIBUTING.md) | [Agent instructions](AGENTS.md)

## Installation options

From a checkout, use `python -m pip install .` for the SDK and CLI. The same package supports `".[discord]"` for the Discord extension, `".[api]"` for the local service or `".[all]"` for both. Installing an extra also installs the base package. See the [examples](examples/) and [release guide](docs/RELEASE.md). PyPI publication is pending.

## Quick lookup

Install from a local checkout with `python -m pip install .` or install the release wheel with `python -m pip install ./warmane_wrapper-0.7.0-py3-none-any.whl`. Then run any of these commands.

```shell
warmane Cylarin
warmane Cylarin Icecrown
warmane Cylarin --gear --talents
warmane Cylarin --json
warmane --version
```

Icecrown is the default. Use `python -m warmane` with the same arguments if the console script is outside PATH. [CLI guide](docs/CLI_PROPOSAL.md) covers profile URLs, output and errors.

## Python SDK

Install from GitHub with Python 3.10+ and Git.

```shell
python -m pip install "git+https://github.com/scarliere/WarmaneWrapper.git@main"
```

From a local checkout run `python -m pip install .`. In an async function, a single lookup needs only a character name. The default realm is Icecrown.

```python
from warmane import get_character

player = await get_character("Puredecay")
print(player.name, player.gearscore, player.guild)
```

For rosters, use `await client.get_characters(["Example", "Second"])`. Each name maps to a character or a lookup error. Use `client.cache_info()` to inspect queue and cache activity.

For repeated lookups, reuse `WarmaneClient(realm="Lordaeron")`. A realm passed to a method overrides that default for just that call. See [the SDK guide](docs/PYTHON_SDK.md) for a runnable script.

## Discord bots

Install with the Discord extra from GitHub or run `python -m pip install ".[discord]"` from source.

```shell
python -m pip install "warmane-wrapper[discord] @ git+https://github.com/scarliere/WarmaneWrapper.git@main"
```

In a discord.py commands.Bot setup_hook, add one line before your usual command sync.

```python
await self.load_extension("warmane.discord")
```

This adds `/character name:Puredecay` with an optional realm. The extension manages the SDK client, deferred response, embed and errors. It leaves command syncing to the bot. See [the example](examples/discord_bot.py).

## Bundled release

Build the Windows x64 ZIP with `python scripts/build_release.py` on 64-bit CPython 3.14 and extract it from `dist/`. Open the extracted folder containing `__main__.py`. The CLI and API dependencies are included. No setup or package download is required after extraction.

```powershell
python -I -S . --help
python -I -S . character Puredecay Icecrown
python -I -S . serve
```

Open [Swagger](http://127.0.0.1:8000/docs) while serving. Use Ctrl+C to stop. Public lookups require network access. For a different Python version or operating system use the source installation or [build a matching ZIP](docs/CONTRIBUTING.md).

## Source quick start

```powershell
python -m pip install .
python warmane.py character Puredecay Icecrown
```

The default lookup makes one request. It returns a character snapshot and, when present, a separate cached UwU performance summary. Check sourceUpdatedAt before relying on either. Raiding can return an old snapshot even after a successful lookup.

```powershell
python warmane.py character Puredecay Icecrown --sections snapshot stats progression gearsets
python warmane.py reference glyphs
python warmane.py site population
python warmane.py site statistics
python warmane.py site leaderboard guild Icecrown
```

The explicit character command and quick lookup with `--json` print a JSON array on stdout. Exit code 0 means every record succeeded, 1 means at least one record has issues and 2 means invalid arguments. Preserve successful records even on exit 1. Use [the unified model](docs/UNIFIED_DATA_SPEC.md) for field meanings. The evidence field is null on failures without data. Collector diagnostics appear in each record's issues.

## Python

```python
from warmane import Warmane

with Warmane() as client:
    records = client.character("Puredecay", "Icecrown", sections=["snapshot", "progression"])
    for record in records:
        print(record["resource"], record["status"], record["sourceUpdatedAt"])
    realms = client.site("statistics")
    gems = client.reference("gems")
```

| Method | Supported arguments |
| --- | --- |
| character(name, realm, sections) | snapshot, stats, progression, gearsets. Each distinct section costs one read on a cache miss |
| reference(kind) | gems, glyphs, enchants |
| site(page) | population, statistics, news, devlog, streams, changelog, terms, privacy, forum |
| site(board, *filters) | Omit filters for the default view. For ladder supply bracket, battlegroup, leveltype. For leaderboard supply type, realm. For prestige supply season. For pveladder supply realm and optionally instance then encounter |

Use the returned choices and selected values for filters. The wrapper reads one selection at a time, including the current changelog entry. It does not invoke the collector's bulk modes. No server process is required.

## Tracking and analysis

```powershell
warmane character Puredecay Icecrown --sections snapshot progression --track
warmane history Puredecay Icecrown
warmane analyze Puredecay Icecrown
warmane uwu Puredecay Icecrown 3
warmane readiness Puredecay Icecrown --minimum-gs 5000
```

History, comparisons, readiness, guild summaries and equipment analysis emit JSON objects on success. Tracked profiles are stored locally until removed. Only --track or track=True records history. Public reads also use a shared response cache.

For the local service, install with `python -m pip install ".[api]"` and run `python -m uvicorn warmane_tools.api:app --no-access-log`. Open [Swagger](http://127.0.0.1:8000/docs). See [operations](docs/OPERATIONS.md) for the Python release, the guild dashboard, local Armory HTML imports and the optional raid lockout addon.

## Limits and validation

SQLite stores up to 128 validated responses and shares a ten-second per-origin cooldown between processes using the same database. Set WARMANE_DB to change the default ~/.warmane-wrapper/state.sqlite3 path. Cache-Control can require fresh reads. A full four-section lookup can take more than 30 seconds. Concurrent requests to a busy origin can return throttled.

HTTP 401, 403 or a detected challenge suspends the origin for the current client and records a 24-hour pause. HTTP 429 records Retry-After or a one-hour fallback. Do not retry blocked requests. No automatic refreshes, redirects, account access or background tracking. The original standalone collector has separate settings.

Run the offline suite with `python -B -m unittest -v`. See [discovery](docs/API_DISCOVERY.md), [sample responses](docs/SAMPLE_RESPONSES.md) and [remaining gaps](docs/DATA_GAPS.md).
