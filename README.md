# Warmane Wrapper

[![PyPI](https://img.shields.io/pypi/v/warmane-wrapper?color=2563eb&cacheSeconds=300)](https://pypi.org/project/warmane-wrapper/)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab)
[![License: MIT](https://img.shields.io/badge/License-MIT-16803c)](https://github.com/scarliere/WarmaneWrapper/blob/main/LICENSE)

Look up public Warmane characters, gear, talents and raid progression from your terminal, Python app or Discord bot. No Warmane login required.

## Quick start

```sh
python -m pip install warmane-wrapper
warmane Cylarin
```

To upgrade and bypass pip’s cache, run

```sh
python -m pip install -U --no-cache-dir warmane-wrapper
warmane --version
```

**Icecrown** is the default realm. Pass another realm after the character name to switch.

| Try it | What you get |
| --- | --- |
| `warmane Cylarin Lordaeron` | Profile on another realm |
| `warmane Cylarin --gear --talents` | Gear with enchant and gem bonuses, plus talent builds |
| `warmane Cylarin --json` | Full records for scripts |
| `warmane roster SNSD` | Public guild summary and members |
| `warmane population` | Realm populations |

If your shell can't find `warmane`, use `python -m warmane` with the same arguments.

[View all commands and options](https://github.com/scarliere/WarmaneWrapper/blob/main/commands.md) | [Error codes](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/ERRORS.md)

## Python

```python
import asyncio
from warmane import get_character

player = asyncio.run(get_character("Cylarin"))
print(player.name, player.gearscore, player.guild, player.source)
```

Inside an async function, use `await get_character("Cylarin")`. For repeated lookups, reuse a [WarmaneClient](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/PYTHON_SDK.md). If Raiding has no cached snapshot, the wrapper checks the public Armory. See [profile sources](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/PYTHON_SDK.md#profile-sources) for field availability.

## Discord

```sh
python -m pip install "warmane-wrapper[discord]"
```

Load the extension in your bot's `setup_hook` before syncing commands.

```python
await self.load_extension("warmane.discord")
```

Use `/character name:Cylarin` in Discord. [View the complete bot example](https://github.com/scarliere/WarmaneWrapper/blob/main/examples/discord_bot.py).

---

[Gear data by WoWSims](https://github.com/wowsims/wotlk) and [Raiding](https://armory.raiding.site/api)

[Python examples](https://github.com/scarliere/WarmaneWrapper/tree/main/examples) | [Local API & tracking](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/OPERATIONS.md) | [Documentation](https://github.com/scarliere/WarmaneWrapper/tree/main/docs) | [Roadmap](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/ROADMAP.md) | [Contributing](https://github.com/scarliere/WarmaneWrapper/blob/main/docs/CONTRIBUTING.md)
