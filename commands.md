# Warmane commands

[Profiles](#profiles) | [Guilds](#guilds) | [Character data](#character-data) | [Analysis](#analysis) | [Realms](#realms) | [Rankings](#rankings) | [Local tools](#local-tools) | [Errors](#errors) | [Discord](#discord)

**Version 0.11.0** | For the latest changes before publication, run `python -m pip install .` in the repository root.

Install the published version with `python -m pip install warmane-wrapper`. Use `python -m warmane` if the shell can't find `warmane`. Run `warmane --version` to check the installed version.

## Profiles

```sh
warmane Cylarin
warmane Cylarin Lordaeron
warmane Cylarin --gear --talents
warmane https://armory.warmane.com/character/Cylarin/Icecrown/profile
```

From 0.11.0, the same lookup tries the public Armory if Raiding returns a snapshot 404. Try `warmane Sukidayo --gear`. Check `Source` in the terminal or `source` on each JSON record. Armory shows specialization totals when visible. Full talent ranks and GearScore remain unknown. If explicitly requested data is missing, the command keeps the profile and reports a partial result.

Quick lookups default to **Icecrown**. A profile URL supplies its own realm. For a name that matches a command, use `warmane lookup NAME [REALM]`. In syntax examples, replace uppercase words and omit the brackets around optional arguments.

| Add to `warmane NAME [REALM]` | Result |
| --- | --- |
| `--gear` | Item, enchant and gem names with IDs and known bonuses. Unrecognized IDs stay visible |
| `--talents` | Build names, points and talent strings |
| `--json` | Full records for scripts, including any separate performance summary |

Starting in 0.9, `--gear` looks up English names offline. Add `--json` or `--export FILE` to include `itemName`, `enchantName`, `gemNames`, `transmogName`, `enchantStats` and `gemStats` alongside the original IDs. `--all` includes them too. A null label means the ID is absent or unresolved. Bonuses describe effects, including conditional ones. The CLI does not check meta gem activation or calculate totals. Plain `--json` keeps the Raiding fields or the normalized Armory data.

### Character shortcuts

| New in 0.8 | Result |
| --- | --- |
| `--stats` | Character statistics |
| `--achievements` or `--progression` | Achievement records and raid coverage |
| `--logs [SPEC]` | UwU encounters. Omit the index to use the reported spec, or choose 1, 2 or 3 |
| `--pvp` | Public Armory PvP summary, including kills when displayed |
| `--all` | Snapshot, stats, progression, gear sets, Armory PvP and UwU encounters |
| `--track` | Save the snapshot locally, plus progression when requested |
| `--history` | Show previously tracked changes without a network request |
| `--compare OTHER` | Compare with another character on the same realm |
| `--export FILE` | Write full JSON to a new file without overwriting an existing one |

```sh
warmane Cylarin --all --export profile.json
warmane Cylarin --logs 2
warmane Cylarin --progression --track
warmane Cylarin --history
warmane Cylarin --compare OtherPlayer
```

Combine data flags to request several sections. Advanced results print JSON. The default profile, gear and talents stay readable unless you add `--json`. Use history or comparison separately from profile flags. Both accept `--export` and `--json`.

An uncached `--all` can take over 30 seconds. It never enables tracking. If the profile has no UwU spec, use `--logs 2` or another known index. Partial results keep the successful records. The [Armory profile parser reference](https://github.com/scarliere/WarmaneAPI/blob/HEAD/warmane_api/parsers.py) covers the public PvP summary. Match history is outside this command.

## Guilds

Public rosters require 0.10.0 or later. Icecrown is the default realm. Quote names with spaces.

| Command | Result |
| --- | --- |
| `warmane roster SNSD` | Public guild summary, rank counts and member table |
| `warmane roster "Guild Name" Lordaeron` | Look up another realm |
| `warmane roster SNSD --json` | Full records with timestamps, status and issues |
| `warmane guild SNSD --roster` | Same public lookup, also accepts a realm and `--json` |
| `warmane guild SNSD Icecrown` | Locally tracked characters only, no network request |
| `warmane inspect guild guild.html` | Read a saved public guild page offline |

The heading shows faction, visible and listed member counts, PvE points and the Guild Master when identified by rank. Rows include character name, level, race, class, rank, faction, achievement points and professions. The realm applies to the table and is included per member in JSON.

The wrapper reads one summary page. If the counts differ, it prints visible members, warns and exits with code 1. Check `data.complete` on the first JSON record before using the list as a full roster.

## Character data

The explicit commands below require a realm. They return JSON.

```sh
warmane character Cylarin Icecrown --sections snapshot stats progression gearsets
warmane character Cylarin Icecrown --sections snapshot progression --track
warmane uwu Cylarin Icecrown 2
```

| Command | Purpose |
| --- | --- |
| `warmane character NAME REALM` | Snapshot by default. Add `--sections` with one or more of the four names above |
| `warmane uwu NAME REALM SPEC` | UwU encounter summaries for provider index 1, 2 or 3 |
| `warmane reference gems` | Gem dictionary |
| `warmane reference enchants` | Enchantment dictionary |
| `warmane reference glyphs` | Glyph dictionary |

## Analysis

| Command | Purpose |
| --- | --- |
| `warmane compare NAME REALM OTHER OTHER_REALM` | Compare two profiles, including across realms |
| `warmane analyze NAME REALM [--resolve]` | Inspect equipment and talent ranks. Resolve fetches gem and enchant dictionaries |
| `warmane readiness NAME REALM` | Evaluate the criteria you supply |
| `warmane history NAME REALM` | Read recorded snapshots and achievement changes |

```sh
warmane readiness Cylarin Icecrown --minimum-gs 5000 --minimum-ilvl 240 --required 4608 4609
```

Each readiness flag is optional. `--required` accepts one or more achievement IDs. Only `--track` records snapshots and progression. History starts with your first saved observation.

## Realms

| Command | Result |
| --- | --- |
| `warmane online` **0.8** | Total number of players online across realms |
| `warmane realms` **0.8** | Realm names, online counts and icons |
| `warmane population` or `warmane site population` | Online total and realm counts |
| `warmane site statistics` | Realm statistics |
| `warmane site news` | News |
| `warmane site devlog` | Development updates |
| `warmane site streams` | Listed streams |
| `warmane site forum` | Forum directory |
| `warmane site changelog` | Selected changelog entry |
| `warmane site privacy` or `warmane site terms` | Public policy pages |

## Rankings

Run a board without filters first to see the default selection. Supply filters in the order shown.

| Board | Optional filters |
| --- | --- |
| `warmane site ladder` | `BRACKET BATTLEGROUP LEVELTYPE` |
| `warmane site leaderboard` | `TYPE REALM`, for example `guild Icecrown` |
| `warmane site prestige` | `SEASON` |
| `warmane site pveladder` | `REALM [INSTANCE [ENCOUNTER]]` |

## Local tools

| Command | Purpose |
| --- | --- |
| `warmane cache info` **0.8** | Cached response count, fresh and expired entries, body bytes |
| `warmane cache clear` **0.8** | Delete cached responses only. Keeps history, cooldowns and blocks |
| `warmane serve` **0.8** | Start the optional API on 127.0.0.1 port 8000 |
| `warmane inspect talents talents.html` | Parse saved Armory talent HTML |
| `warmane inspect lockouts lockouts.txt` | Read a WW1 addon export |
| `warmane -h` or `warmane --help` | Show top-level help |
| `warmane COMMAND --help` | Show arguments for a subcommand |

Use `warmane lookup --help` for all character flags. Set `WARMANE_DB` to select the local database. For `serve`, install `python -m pip install ".[api]"` from source or the matching wheel with the API extra. Open [API docs](http://127.0.0.1:8000/docs) and stop with Ctrl+C.

## Discord

Install the [Discord extension](examples/discord_bot.py) and sync your bot's commands. Use `/character name:Cylarin` or `/character name:Cylarin realm:Icecrown`.

## Errors

| Command | Result |
| --- | --- |
| `warmane errors` | List all error codes and recovery steps offline |
| `warmane errors maiev` | Explain one code, ignoring case |
| `warmane lookup Errors` | Look up a character named Errors |

See the [error reference](docs/ERRORS.md). The CLI and JSON issues include codes in brackets. For example, `[MAIEV]` indicates a Raiding cache miss that Armory could not resolve.

## Output and limits

Exit codes are **0** for success, **1** for partial results or errors and **2** for invalid arguments. Check individual records for status, issues and timestamps. Cached profiles can be old. Uncached reads on the same provider are spaced at least ten seconds apart. A local reservation message shows when to retry and means this lookup sent no request. For HTTP 429, respect the minimum wait shown. Stop on access denial.

[Quick start](README.md) | [Python SDK](docs/PYTHON_SDK.md) | [Operations](docs/OPERATIONS.md)
