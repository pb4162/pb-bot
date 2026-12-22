from discord.ext import commands
from ..utils.ui import Gamepad


class DiscordPlays(commands.Cog):
    """
    Discord Plays.. um... a game!
    """
    async def cog_check(self, ctx):
        return await ctx.bot.is_owner(ctx.author)

    @commands.hybrid_group()
    async def dplay(self, ctx):
        """
        Commands related to the discord plays session
        """

    @dplay.command()
    async def start(self, ctx, *, title="Citra"):
        """
        Resets and starts a new discord plays session
        """
        await Gamepad(title=title).start(ctx)
        
    @dplay.command()
    async def stop(self, ctx):
        """
        Stops a discord plays session.
        """
        if hasattr(ctx.bot, "dplays_gamepad") and ctx.bot.dplays_gamepad:
            ctx.bot.dplays_gamepad.stop()
            return await ctx.message.add_reaction("✅")
        await ctx.send("No session to stop!")

async def setup(bot):
    await bot.add_cog(DiscordPlays())
