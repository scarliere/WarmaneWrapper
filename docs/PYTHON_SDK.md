# Python SDK for bots

Use Python 3.10 or newer. From a source checkout run `python -m pip install .`. From a release download the wheel and run the appropriate command for your project.

```text
python -m pip install ./warmane_wrapper-0.11.0-py3-none-any.whl
python -m pip install "./warmane_wrapper-0.11.0-py3-none-any.whl[discord]"
```

The second command adds discord.py. Pip installs dependencies into your Python environment. No API server, web login or Warmane credentials are needed. The standalone ZIP is for running the CLI and service. For unreleased changes install from the repository root.

## One lookup

```python
import asyncio
from warmane import get_character

player = asyncio.run(get_character("Puredecay"))
print(player.name, player.gearscore)
```

Inside an async function use `player = await get_character("Puredecay")`. This helper closes its own client. Icecrown is the default realm. Pass a second argument for another realm.

## Profile sources

In 0.11.0, `get_character`, `get_characters` and equipment lookups automatically check the public Armory if the Raiding snapshot returns HTTP 404. The same behavior applies to the CLI, synchronous client, HTTP service and Discord character command. No new flags or credentials are needed.

```python
player = await client.get_character("Sukidayo", include_stats=True)
print(player.source, player.name, player.level, player.character_class)
if player.source == "armory":
    print(player.raw.get("specializations"))
    print(player.raw.get("professions"))
```

- `source` on `Character` and `Equipment` is `"raiding"` or `"armory"`. The synchronous record and CLI JSON carry the same source. Armory equipment indices follow the display order including empty positions.
- Armory returns the displayed identity, guild when visible and equipment when readable. Its normalized `raw` includes `character.achievementPoints`, `specializations`, `professions`, `armoryStats` and `pvp`. These summaries retain the page labels and text. The wrapper does not infer individual talent ranks from tree totals.
- Armory GearScore, average item level, full talents and provider update time are `None`. An unavailable section stays unknown. Dedicated methods like `get_talents` still raise `DataUnavailable` if the section is missing.
- Only a snapshot cache miss triggers the second provider. Section requests for stats, achievements or saved gear sets remain independent. Timeouts, malformed responses, denials and rate limits never trigger fallback. Both origins follow the same caching and pacing rules. A cached Armory page can be reused after another Raiding miss.

## Reusing a client

```python
import asyncio
from warmane import WarmaneClient, CacheMiss, RateLimited, WarmaneError

async def main():
    async with WarmaneClient(realm="Icecrown") as client:
        try:
            player = await client.get_character("Puredecay")
        except CacheMiss as error:
            print(error)
        except RateLimited as error:
            print(error)
        except WarmaneError as error:
            print(error)
        else:
            print(player.name, player.realm, player.gearscore, player.updated_at)
            for key, build in (player.talents or {}).items():
                print(key, build.name, build.points)

asyncio.run(main())
```

In an existing bot, await methods directly. Create one client per bot event loop, reuse it across commands and call `await client.aclose()` on shutdown. Avoid calling asyncio.run inside a command. HTTP requests use async HTTPX. SQLite operations and parsing run off the event loop. Different providers can run concurrently. Each origin retains its ten-second cooldown. Concurrent calls for the same resource share a request, including calls for equipment and talents that use the same snapshot. Cancelling one waiter does not cancel that shared read. Closing waits for pending reads.

### Bot queues and rosters

Inside an async function, with a client shared across commands, handle failures per name.

```python
from warmane import WarmaneError

results = await client.get_characters(["Example", "Second"])
for name, result in results.items():
    if isinstance(result, WarmaneError):
        print(name, type(result).__name__)
    else:
        print(name, result.gearscore)
print(client.cache_info())
```

Both `WarmaneClient(max_queue=8, timeout=25)` and the Discord `Armory` cog accept these defaults. Each provider allows one active request plus eight waiting requests. Set max_queue to zero to reject additional uncached requests immediately. Fresh cache hits and callers sharing a request bypass this limit. QueueFull inherits RateLimited and indicates local capacity. RequestTimeout inherits DataUnavailable. The timeout covers HTTP in seconds, excluding queue time and cooldown. Connection setup has an eight-second cap or the configured timeout if shorter.

Bulk lookup validates names before sending requests and processes up to max_queue + 1 distinct names per batch. Concurrent bot traffic can still fill the queue. The synchronous cache_info() returns cumulative hits, misses (network attempts), coalesced callers, rejected requests and timeouts for this client. The active and queued counts are current totals across providers, including cooldown waits.

## Methods

All methods below are awaited. Use name then optional realm, preserving spelling. All realm arguments default to the client realm. Use spec=2 to specify a UwU spec without passing a realm. For an example of the returned fields, see [the typed models](../warmane_tools/models.py).

| Method | Result |
| --- | --- |
| get_guild(name, realm) | [Guild summary and visible members](#guilds) |
| get_guild_roster(name, realm) | Tuple of GuildMember objects when counts match |
| get_characters(names, realm) | Ordered dictionary of distinct names, each mapped to Character or WarmaneError |
| get_character(name, realm) | Character with source, name, realm, level, character_class, race, guild, gearscore, average_item_level, equipment, talents, updated_at, issues and raw snapshot |
| get_equipment(name, realm) | Tuple of Equipment with provider index, original IDs and offline names. See [equipment names](#equipment-names) |
| get_talents(name, realm) | Mapping of spec IDs to TalentBuild with name, talent_string, ranks and points. Ranks retain zero positions |
| get_progression(name, realm) | Progression with available, complete, achievements, updated_at and issues. Use this for coverage-sensitive decisions |
| get_achievements(name, realm) | Tuple of deduplicated Achievement records, including unearned rows when supplied. Filter on earned is True |
| get_stats(name, realm) | Provider stats dictionary by spec |
| get_gearsets(name, realm) | Saved set summaries |
| get_uwu_logs(name, realm, spec=None) | Direct UwU profile and bosses. Supply 1, 2 or 3 for one direct request. Omitting spec first looks up the best cached UwU spec and fails if unknown |
| get_population() | Dictionary containing total, realms and issues |
| compare_characters(name1, name2, realm, other_realm=None) | Dictionary with left and right Character objects plus differences measured from left to right |

Use player.equipment and player.talents when you already have a profile. A missing section is None. A known empty section is an empty collection. The shortcut methods raise DataUnavailable for absent sections. Provider caches can be old. updated_at reflects the source time. Never infer active specialization, character ownership or login time from these fields.

## Guilds

Pass the guild name and optionally the realm. The client defaults to Icecrown.

```python
import asyncio
from warmane import WarmaneClient

async def main():
    async with WarmaneClient() as client:
        guild = await client.get_guild("SNSD")
        print(guild.name, guild.realm, guild.faction, guild.pve_points)
        print(guild.guild_master, guild.rank_counts)
        if not guild.complete:
            print("Visible members", len(guild.members), "of", guild.member_count)
        for member in guild.members:
            print(member.name, member.character_class, member.level, member.rank)

asyncio.run(main())
```

For members alone use `members = await client.get_guild_roster("SNSD")`. It raises `DataUnavailable` if the visible count differs from the listed total. Both methods use the same cached public summary. No individual character requests are made.

Each `GuildMember` also has `realm`, `race`, `faction`, `achievement_points` and `professions`. Missing fields are `None`. A blank professions cell gives an empty tuple. Rank counts describe visible characters. The Guild Master field uses the displayed Guild Master rank.

For synchronous JSON-ready records use `client.roster("SNSD")` inside `with Warmane() as client:`. The existing `client.guild(name, realm)` reads local tracking history.

## Error handling and pacing

Use `error.code` for program logic, `str(error)` for contextual text and `ErrorCode[error.code].value` for the general explanation. Import `ErrorCode` from `warmane`. See the [full code list and example](ERRORS.md).

- Invalid path inputs and explicit spec IDs raise `InvalidInput` (a `ValueError`). Reusing a closed client raises `ClientClosed` (a `RuntimeError`).
- `CacheMiss` means both the Raiding snapshot and Armory profile returned HTTP 404. Check spelling and realm. A double miss does not prove a character is absent. Armory denials, throttling and invalid profiles raise their own errors.
- DataUnavailable covers missing sections, transport failures and unavailable upstream resources. InvalidResponse covers invalid provider data.
- RateLimited and AccessDenied signal suspended or busy origins. Stop requesting that origin and respect Retry-After. A refused origin stays suspended on the same client. Do not spin up replacement clients to evade throttling.
- All provider and storage exceptions above inherit WarmaneError. Do not echo upstream errors or tokens into public chat.

The default database is shared with the CLI. Override it with `WarmaneClient(database="bot.sqlite3")` or WARMANE_DB. Cache directives can require a new request even for a recently viewed profile. Allow at least ten seconds between uncached reads per origin. Defer Discord interactions before doing a lookup.

### Retry timing

In 0.11.0, catch `RateLimited` and display `str(error)` directly. For a bot countdown use `error.retry_after`, the remaining seconds rounded up at the time of failure.

- A local lookup reserved the provider. No HTTP request was sent by this call. The estimate is the remaining reservation time. The other lookup may finish earlier, and an interrupted lookup releases its slot on expiry.
- HTTP 429 means the provider throttled requests. Respect the reported minimum wait. The current client stays suspended for that provider even after the timer expires.
- `None` means no countdown is available, including a full local queue or a client still suspended after its cooldown. Do not automatically retry.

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

## Opt-in diagnostics

Configure just the SDK logger in your application's logging setup. Each completed shared read emits one DEBUG record. The provider is a fixed base URL. Logs omit character names, request paths, response bodies and exception messages. Other libraries can log URLs independently.

```python
import logging

logger = logging.getLogger("warmane.sdk")
handler = logging.StreamHandler()
handler.setFormatter(logging.Formatter("%(message)s %(provider)s %(outcome)s %(elapsed_ms)dms queued=%(queued)d"))
logger.addHandler(handler)
logger.setLevel(logging.DEBUG)
```

Elapsed time includes queueing and pacing. The outcome is ok, cancelled or an exception class. A corrupt SQLite database raises WarmaneError. Preserve the original file for recovery because it may also contain tracked history. A busy database can block storage operations up to ten seconds independently of the HTTP timeout.

## Equipment names

From 0.9.0, both `player.equipment` and `await client.get_equipment(name)` expose these read-only properties. The original IDs are preserved. See [profile sources](#profile-sources) for the Armory representation.

| ID | Display label |
| --- | --- |
| `item_id` | `item_name` |
| `enchant_id` | `enchant_name` (may be an effect description) |
| `gem_ids` | `gem_names` in the same order, including missing positions |
| `transmog_id` | `transmog_name` |

```python
for item in await client.get_equipment("Cylarin", include_stats=True):
    print(item.item_name or item.item_id)
    if item.enchant_id:
        print(item.enchant_name or item.enchant_id, item.enchant_stats or "")
    for gem_id, name, bonus in zip(item.gem_ids, item.gem_names, item.gem_stats or ()):
        if gem_id:
            print(name or gem_id, bonus or "")
```

The English Wrath catalog loads once on first use without a network call. Unknown labels return None. Pass `include_stats=True` to `get_equipment`, `get_character` or `get_characters` for `enchant_stats` and socket-aligned `gem_stats`. Both default to `None`. Missing or unknown bonuses stay `None`. Descriptions explain conditional effects without checking activation. `dataclasses.asdict` includes the two stat fields and omits computed names.

The synchronous `Warmane.character()` keeps provider data. Use `Warmane.analyze(name, realm, include_stats=True)` for labeled equipment. Labels are reference matches, not confirmation of socket eligibility or a custom server item's identity. See [catalog sources](CONTRIBUTING.md#gear-catalog).
