# Python SDK for bots

Use Python 3.10 or newer. From a source checkout run `python -m pip install .`. From a release download the wheel and run the appropriate command for your project.

```text
python -m pip install ./warmane_wrapper-0.3.1-py3-none-any.whl
python -m pip install "./warmane_wrapper-0.3.1-py3-none-any.whl[discord]"
```

The second command adds discord.py. Pip installs dependencies into your Python environment. No API server, web login or Warmane credentials are needed. The standalone ZIP is for running the CLI and service. The package has not been published to PyPI.

## One lookup

```python
import asyncio
from warmane import get_character

player = asyncio.run(get_character("Puredecay"))
print(player.name, player.gearscore)
```

Inside an async function use `player = await get_character("Puredecay")`. This helper closes its own client. Icecrown is the default realm. Pass a second argument for another realm.

## Reusing a client

```python
import asyncio
from warmane import WarmaneClient, CacheMiss, RateLimited, WarmaneError

async def main():
    async with WarmaneClient(realm="Icecrown") as client:
        try:
            player = await client.get_character("Puredecay")
        except CacheMiss:
            print("No cached profile")
        except RateLimited:
            print("Provider busy")
        except WarmaneError as error:
            print(error)
        else:
            print(player.name, player.realm, player.gearscore, player.updated_at)
            for key, build in (player.talents or {}).items():
                print(key, build.name, build.points)

asyncio.run(main())
```

In an existing bot, await methods directly. Create one client per bot event loop, reuse it across commands and call `await client.aclose()` on shutdown. Avoid calling asyncio.run inside a command. HTTP requests use async HTTPX. SQLite operations and parsing run off the event loop. Reads are serialized per client. Concurrent calls for the same resource share a request, including calls for equipment and talents that use the same snapshot. Cancelling one waiter does not cancel that shared read. Closing waits for pending reads.

## Methods

All methods below are awaited. Use name then optional realm, preserving spelling. All realm arguments default to the client realm. Use spec=2 to specify a UwU spec without passing a realm. For an example of the returned fields, see [the typed models](../warmane_tools/sdk.py).

| Method | Result |
| --- | --- |
| get_character(name, realm) | Character with name, realm, level, character_class, race, guild, gearscore, average_item_level, equipment, talents, updated_at, issues and raw snapshot |
| get_equipment(name, realm) | Tuple of Equipment with array index, item_id, enchant_id, gem_ids and transmog_id. The index is provider order |
| get_talents(name, realm) | Mapping of spec IDs to TalentBuild with name, talent_string, ranks and points. Ranks retain zero positions |
| get_progression(name, realm) | Progression with available, complete, achievements, updated_at and issues. Use this for coverage-sensitive decisions |
| get_achievements(name, realm) | Tuple of deduplicated Achievement records, including unearned rows when supplied. Filter on earned is True |
| get_stats(name, realm) | Provider stats dictionary by spec |
| get_gearsets(name, realm) | Saved set summaries |
| get_uwu_logs(name, realm, spec=None) | Direct UwU profile and bosses. Supply 1, 2 or 3 for one direct request. Omitting spec first looks up the best cached UwU spec and fails if unknown |
| get_population() | Dictionary containing total, realms and issues |
| compare_characters(name1, name2, realm, other_realm=None) | Dictionary with left and right Character objects plus differences measured from left to right |

Use player.equipment and player.talents when you already have a profile. A missing section is None. A known empty section is an empty collection. The shortcut methods raise DataUnavailable for absent sections. Provider caches can be old. updated_at reflects the source time. Never infer active specialization, character ownership or login time from these fields.

## Error handling and pacing

- Invalid path inputs and explicit spec IDs raise ValueError. Reusing a closed client raises RuntimeError.
- CacheMiss indicates a missing cached snapshot. It does not establish whether the character exists.
- DataUnavailable covers missing sections, transport failures and unavailable upstream resources. InvalidResponse covers invalid provider data.
- RateLimited and AccessDenied signal suspended or busy origins. Stop requesting that origin and respect Retry-After. A refused origin stays suspended on the same client. Do not spin up replacement clients to evade throttling.
- All provider and storage exceptions above inherit WarmaneError. Do not echo upstream errors or tokens into public chat.

The default database is shared with the CLI. Override it with `WarmaneClient(database="bot.sqlite3")` or WARMANE_DB. Cache directives can require a new request even for a recently viewed profile. Allow at least ten seconds between uncached reads per origin. Defer Discord interactions before doing a lookup.

## Discord

Install the discord extra. For an existing discord.py commands.Bot, load this extension in setup_hook before your normal command sync.

```python
await self.load_extension("warmane.discord")
```

The extension registers /character with a required name and optional realm. For a custom default, use the following **instead** of loading the extension.

```python
from warmane.discord import Armory

await self.add_cog(Armory(realm="Lordaeron"))
```

The cog owns the reusable client, defers each interaction and sends an embed or a short error message. Removing the cog or closing the bot releases the client. The extension never syncs commands automatically. If your bot already has a /character command, use the SDK in its handler.

For a new bot, [the runnable example](../examples/discord_bot.py) uses a dedicated application and syncs its global command list on startup. Supply DISCORD_TOKEN through your environment and run `python examples/discord_bot.py` after installing the discord extra. Never commit a bot token.
