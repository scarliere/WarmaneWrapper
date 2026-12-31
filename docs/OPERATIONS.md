# Running the wrapper

For Python applications, use [the async SDK](PYTHON_SDK.md) and the release wheel. The following instructions cover the standalone CLI and optional service.

## Python release

Extract the ZIP matching your Python version and operating system. Inside its top-level directory run `python -I -S . --help` or `python -I -S . serve`. No pip installation is needed. The flags isolate the bundled packages from locally installed ones. The server listens on 127.0.0.1:8000. Stop it with Ctrl+C. The Python interpreter is a prerequisite. The Windows x64 CPython 3.14 bundle includes native dependency modules for that platform.

For examples below replace the installed `warmane` command with `python -I -S .` when using the ZIP. The optional game addon stays in the source repository.

## Source installation

Install from the repository root in a Python 3.10+ virtual environment. Use `python -m pip install .` for the CLI and library, or `python -m pip install ".[api,test]"` for the service and integration tests. The console entry point is `warmane`. Running `python warmane.py` from the root works with the same arguments.

## Public reads

See [all commands](../commands.md) for 0.8.0 shortcuts, response cache management and the local `warmane serve` command.

Run `warmane Cylarin` for a readable Icecrown profile. Supply a second argument for another realm. Add `--gear` and/or `--talents` for details from the same snapshot. Use `--json` for the complete records or `--version` for the installed version. In the extracted bundle use `python -I -S . Cylarin`.

```powershell
warmane character Puredecay Icecrown --sections snapshot stats progression gearsets
warmane analyze Puredecay Icecrown --resolve
warmane uwu Puredecay Icecrown 3
warmane compare First Icecrown Second Icecrown
warmane readiness First Icecrown --minimum-gs 5000 --minimum-ilvl 240 --required 4628
```

Substitute actual public names. Analysis decodes every digit into a one-based rank position and reports the point sum. A position does not establish a spell ID. Equipment indexes follow the response array. With --resolve the client also fetches enchant and gem dictionaries. Candidate gem IDs are drawn from both item and enchant namespaces. They do not prove socket compatibility. Null fields alone do not imply a missing enhancement.

Direct UwU reads use GET /character/{server}/{name}/{spec} for provider indices 1 to 3. The sampled profile contained 14 boss entries with fields such as dps_max, rank_players, rank_raids and raids. These are encounter summaries. Raw combat events and unlogged attempts are outside coverage. Keep raw points on each provider's scale.

Comparison reports right minus left, including multiset item changes. Enhancement changes require a unique item ID on both sides. Build differences are comparisons of provider entries. Readiness is a check against supplied requirements, not a universal recommendation. Missing criteria return unknown unless another criterion demonstrably fails. Only an explicit unearned result fails the achievement check.

## Local history and guild dashboard

```powershell
$env:WARMANE_DB = "$PWD\build\personal.sqlite3"
warmane character First Icecrown --sections snapshot progression --track
warmane history First Icecrown
warmane guild "Example Guild" Icecrown
```

Repeat tracking when a new observation is wanted. There is no scheduler or historical backfill. A cache hit retains its retrieval time. First-observed achievements may have been earned much earlier. Gear changes reflect the observed profiles and can include normal loadout switches. The local guild view selects the latest tracked snapshot per character. Membership can be stale and the view is incomplete. Personal awards can predate membership.

The default file is ~/.warmane-wrapper/state.sqlite3. All clients using the same local file share request limits and cached responses. Use Warmane(":memory:") for isolated tests only. Up to 128 validated responses are cached. Expired entries are pruned on subsequent cache writes. Private and no-store responses are excluded from history. Opt-in observations remain until removed. For a clean history, stop clients, back up the database and delete only the observations rows using SQLite. Keep limits intact. Do not publish the database or player exports.

## Local REST service

```powershell
python -m uvicorn warmane_tools.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Use the same WARMANE_DB as the CLI. Open [Swagger](http://127.0.0.1:8000/docs), [OpenAPI](http://127.0.0.1:8000/openapi.json) or [health](http://127.0.0.1:8000/health). Health tests local database access without contacting providers. Structured request logs include the route pattern, method, duration and HTTP status. Keep this unauthenticated service on a trusted local interface. There is no account access or remote history-writing endpoint.

| GET example | Purpose |
| --- | --- |
| /characters/Icecrown/Puredecay?section=snapshot&section=stats | Repeat section to combine results |
| /characters/Icecrown/Puredecay/analysis?resolve=true | Talents and enhancements |
| /characters/Icecrown/Puredecay/readiness?minimum_gs=5000&required=4628 | Repeat required for more IDs |
| /characters/Icecrown/Puredecay/history | Local observations |
| /guilds/Icecrown/Example%20Guild | Latest tracked profiles |
| /guilds/Icecrown/Example%20Guild/dashboard | HTML dashboard |
| /compare/Icecrown/First/Icecrown/Second | Compare profiles |
| /uwu/Icecrown/Puredecay/3 | UwU profile |
| /references/glyphs | Reference dictionary |
| /site/leaderboard?filters=guild&filters=Icecrown | Ordered board selection |

A missing Raiding snapshot triggers a public [Armory profile lookup](PYTHON_SDK.md#profile-sources). Inspect source and individual record statuses even on HTTP 200. Total failures use HTTP 403, 404, 429, 502 or 503. Invalid inputs use 422. Derived operations return JSON objects on success and source records when the required data cannot be retrieved.

## Optional offline imports and addon

```powershell
warmane inspect talents saved-talents.html
warmane inspect guild saved-guild.html
warmane inspect lockouts lockouts.txt
```

Use already available permitted public pages only. Talent HTML supplies spell IDs, tiers, columns, rank limits and build totals. The guild reader parses the summary, rank counts and visible member fields. Use [roster](../commands.md#guilds) for a public lookup. Neither operation contacts Armory.

For Wrath 3.3.5, copy [WarmaneLocks](../addon/WarmaneLocks/) into Interface/AddOns and enable it. Run /wwlocks in game, copy the selected text into a UTF-8 lockouts.txt file and run the local import. The addon uses [GetSavedInstanceInfo](https://warcraft.wiki.gg/wiki/GetSavedInstanceInfo) after the instance update event. It exports only active raid name, mode, size and reset time. No account credentials, player name or instance lock IDs are exported. The WW1 tab-separated format stays local. The reset epoch depends on the game client's clock. In-game testing remains outstanding.
