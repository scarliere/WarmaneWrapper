# Warmane commands

[Profiles](#profiles) | [Character data](#character-data) | [Analysis](#analysis) | [Realms](#realms) | [Rankings](#rankings) | [Local tools](#local-tools) | [Discord](#discord)

**Version 0.8.0** | New shortcuts are marked **0.8**. For these before publication, run `python -m pip install .` in the repository root. The published 0.7.0 package supports the other commands.

Install the published version with `python -m pip install warmane-wrapper`. Use `python -m warmane` if the shell can't find `warmane`. Run `warmane --version` to check the installed version.

## Profiles

```sh
warmane Cylarin
warmane Cylarin Lordaeron
warmane Cylarin --gear --talents
warmane https://armory.warmane.com/character/Cylarin/Icecrown/profile
```

Quick lookups default to **Icecrown**. A profile URL supplies its own realm. For a name that matches a command, use `warmane lookup NAME [REALM]`. In syntax examples, replace uppercase words and omit the brackets around optional arguments.

| Add to `warmane NAME [REALM]` | Result |
| --- | --- |
| `--gear` | Equipment, enchant and gem IDs |
| `--talents` | Build names, points and talent strings |
| `--json` | Full records for scripts, including any separate performance summary |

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
| `warmane guild "Guild Name" REALM` | Summarize locally tracked characters in the guild |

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
| `warmane inspect guild guild.html` | Parse saved guild HTML |
| `warmane inspect lockouts lockouts.txt` | Read a WW1 addon export |
| `warmane -h` or `warmane --help` | Show top-level help |
| `warmane COMMAND --help` | Show arguments for a subcommand |

Use `warmane lookup --help` for all character flags. Set `WARMANE_DB` to select the local database. For `serve`, install `python -m pip install ".[api]"` from source or the matching wheel with the API extra. Open [API docs](http://127.0.0.1:8000/docs) and stop with Ctrl+C.

## Discord

Install the [Discord extension](examples/discord_bot.py) and sync your bot's commands. Use `/character name:Cylarin` or `/character name:Cylarin realm:Icecrown`.

## Output and limits

Exit codes are **0** for success, **1** for partial results or errors and **2** for invalid arguments. Check individual records for status, issues and timestamps. Cached profiles can be old. Uncached reads on the same provider are spaced at least ten seconds apart. Stop on denial or throttling.

[Quick start](README.md) | [Python SDK](docs/PYTHON_SDK.md) | [Operations](docs/OPERATIONS.md)
