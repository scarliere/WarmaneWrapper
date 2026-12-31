"""Offline discord.py extension test. No token or Discord connection required."""
import unittest
from unittest.mock import AsyncMock, patch

import discord
import httpx
from discord.ext import commands

from tests.sdk_integration import SNAPSHOT
from warmane import CacheMiss, RateLimited


class DiscordTests(unittest.IsolatedAsyncioTestCase):
    async def test_load_invoke_and_unload(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        async with bot:
            with patch.dict("os.environ", WARMANE_DB=":memory:"), patch.object(bot.tree, "sync") as sync:
                await bot.load_extension("warmane.discord")
                command = bot.tree.get_command("character")
                self.assertEqual([p.required for p in command.parameters], [True, False])
                client = bot.get_cog("Armory").client
                interaction = AsyncMock()
                with patch.object(client._http, "get", return_value=httpx.Response(200, json=SNAPSHOT)):
                    await command.callback(command.binding, interaction, "Example")
                interaction.response.defer.assert_awaited_once()
                embed = interaction.followup.send.await_args.kwargs["embed"]
                self.assertIn("Icecrown", embed.title)
                with patch.object(client, "get_character", side_effect=RateLimited("Retry in 47 seconds.")):
                    await command.callback(command.binding, interaction, "Example")
                interaction.followup.send.assert_awaited_with("[NOZDORMU] Retry in 47 seconds.")
                with patch.object(client, "get_character", side_effect=CacheMiss("@everyone")):
                    await command.callback(command.binding, interaction, "Example")
                message = interaction.followup.send.await_args.args[0]
                self.assertIn("[MAIEV]", message)
                self.assertNotIn("@everyone", message)
                await bot.unload_extension("warmane.discord")
                self.assertIsNone(bot.tree.get_command("character"))
                self.assertTrue(client._http.is_closed)
                sync.assert_not_awaited()
