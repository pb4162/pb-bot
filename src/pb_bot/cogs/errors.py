import re
import difflib
import discord
import datetime
import humanize
from discord.ext import commands
from ..utils.context import Context


class Errors(commands.Cog):
    """
    Global error handling.
    """

    @commands.Cog.listener()
    async def on_command_error(self, ctx: Context, error):
        error = getattr(error, "original", error)

        if isinstance(error, commands.CommandNotFound):
            failed_command = re.match(rf"^({ctx.prefix})\s*(.*)", ctx.message.content, flags=re.IGNORECASE).group(2)
            matches = difflib.get_close_matches(failed_command, ctx.bot.command_list)
            if matches:
                await ctx.send(f"Command '{failed_command}' is not found. Did you mean `{matches[0]}`?")

        elif isinstance(error, commands.CommandOnCooldown):
            tdelta = datetime.timedelta(seconds=error.retry_after)
            await ctx.send(f"`{ctx.full_invoked_with}` is on cooldown, please try again in `{humanize.precisedelta(tdelta)}`")

        elif isinstance(error, commands.NotOwner):
            await ctx.send("Sorry, only my owner can use that. Maybe he'll give permission if you ask nicely? /s")

        elif isinstance(error, commands.NoPrivateMessage):
            await ctx.send(f"`{ctx.full_invoked_with}` can only be used in a server.")

        elif isinstance(error, commands.MissingPermissions):
            perms = "\n".join(error.missing_permissions).replace("guild", "server").replace("_", " ")
            await ctx.send(f"The following permissions are needed to use this command:\n{perms}")

        elif isinstance(error, commands.BotMissingPermissions):
            perms = "\n".join(error.missing_permissions).replace("guild", "server").replace("_", " ")
            await ctx.send(f"I need the following permissions to use this command:\n{perms}")

        elif isinstance(error, discord.HTTPException):
            await ctx.send(f"HTTP error {error.status}: {error.text or '(No error message)'}")

        elif isinstance(error, commands.MissingRequiredArgument):
            embed = ctx.bot.Embed(
                description=f"You forgot to supply `{str(error.param).split(':')[0]}` when using `{ctx.full_invoked_with}`"
            ).set_footer(text=f'For more information on {ctx.full_invoked_with}, use "{ctx.clean_prefix}help {ctx.full_invoked_with}"')
            await ctx.send(embed=embed)

        elif isinstance(error, commands.UserInputError):
            await ctx.send(f"{error.__class__.__name__}: {error}")

        elif isinstance(error, commands.MaxConcurrencyReached):
            await ctx.send(f"`{ctx.full_invoked_with}` is limited to `{error.number}` use(s) per `{error.per.name}` at a time.")

        elif isinstance(error, commands.CheckFailure):
            pass

        else:
            raise error


async def setup(bot):
    await bot.add_cog(Errors())
