"""Run after installing the discord extra and setting DISCORD_TOKEN."""
import os

import discord
from discord.ext import commands


class ArmoryBot(commands.Bot):
    async def setup_hook(self):
        await self.load_extension("warmane.discord")
        # Only for this dedicated example bot. Existing bots should use their usual sync.
        await self.tree.sync()


if __name__ == "__main__":
    bot = ArmoryBot(command_prefix="!", intents=discord.Intents.none(),
                    allowed_mentions=discord.AllowedMentions.none())
    bot.run(os.environ["DISCORD_TOKEN"])
