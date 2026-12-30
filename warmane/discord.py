"""Optional discord.py extension. Load with await bot.load_extension("warmane.discord")."""
import discord
from discord import app_commands
from discord.ext import commands

from warmane import CacheMiss, RateLimited, WarmaneClient, WarmaneError


class Armory(commands.Cog):
    def __init__(self, *, realm: str = "Icecrown", max_queue: int = 8, timeout: float = 25):
        self.client = WarmaneClient(realm=realm, max_queue=max_queue, timeout=timeout)

    async def cog_unload(self):
        await self.client.aclose()

    @app_commands.command(description="Look up a public cached Warmane profile")
    async def character(self, interaction: discord.Interaction, name: str, realm: str | None = None):
        await interaction.response.defer()
        try:
            player = await self.client.get_character(name, realm)
        except ValueError:
            await interaction.followup.send("Check the character and realm names.")
        except CacheMiss:
            await interaction.followup.send("No cached profile is available for this character.")
        except RateLimited:
            await interaction.followup.send("The armory is busy. Try again later.")
        except WarmaneError:
            await interaction.followup.send("The character lookup is unavailable right now.")
        else:
            embed = discord.Embed(title=f"{player.name} · {player.realm}", color=discord.Color.blue())
            for label, value in (("Class", player.character_class), ("Level", player.level),
                                 ("Guild", player.guild), ("GearScore", player.gearscore),
                                 ("Item level", player.average_item_level)):
                embed.add_field(name=label, value=str(value) if value is not None else "Unknown")
            embed.set_footer(text=f"Cached profile · {player.updated_at or 'Update time unknown'}")
            await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    cog = Armory()
    try:
        await bot.add_cog(cog)
    except Exception:
        await cog.client.aclose()
        raise
