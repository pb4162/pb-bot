import discord
import typing
from discord.ext import commands
from ..utils.context import Context
from ..utils.ui import Confirm
import datetime
from ..utils.converters import CogConverter
from ..utils.ui import CogSelectMenu


class Admin(commands.Cog):
    """
    Admin/debug commands
    """
    async def cog_check(self, ctx: Context):
        return await ctx.bot.is_owner(ctx.author)

    @commands.hybrid_group(aliases=["dev"])
    async def admin(self, ctx: Context):
        """
        Admin/debug commands
        """

    @admin.command()
    async def sync(self, ctx: Context, action: str.lower = None):
        """
        Syncs slash commands.

        `sync` - Syncs slash commands to test server only
        `sync copy` - Copies global slash commands to test server
        `sync global` - Syncs slash commands globally
        `sync code` - Runs `git pull` and prompts to restart the bot
        """
        if not action:
            synced = await ctx.bot.tree.sync(guild=discord.Object(ctx.bot.CONFIG["dev_server_id"]))
            await ctx.send(f"Synced {len(synced)} command(s) to test server!")
        elif action == "copy":
            ctx.bot.tree.copy_global_to(guild=discord.Object(ctx.bot.CONFIG["dev_server_id"]))
            await ctx.send(f"Copied commands to test server!")
        elif action == "global":
            confirm = await Confirm(f"Sync {len(ctx.bot.tree.get_commands())} command(s) globally?").prompt(ctx)
            if confirm:
                synced = await ctx.bot.tree.sync()
                await ctx.send(f"Synced {len(synced)} command(s) globally!")
        else:
            await ctx.send(f"Invalid action `{action}`.")

    @admin.command()
    async def shutdown(self, ctx: Context):
        """
        Shuts down the bot.
        """
        confirm_msg = Confirm(
            ctx.bot.Embed(title="Confirm shutdown?"),
            delete_message_after=False,
            clear_buttons_after=True,
        )
        confirm = await confirm_msg.prompt(ctx)
        if confirm:
            await confirm_msg.message.edit(
                embed=ctx.bot.Embed(
                    title="Logging out now...",
                    timestamp=datetime.datetime.utcnow()
                )
            )
            return await ctx.bot.close()
        await confirm_msg.message.delete()

    @admin.command()
    async def cog(self, ctx: Context, action: str, cogs: typing.Optional[CogConverter] = None):
        """
        Manages cogs.

        `action` - One of `load`/`unload`/`reload`
        """
        actions_map = {
            "load": ctx.bot.load_extension,
            "unload": ctx.bot.unload_extension,
            "reload": ctx.bot.reload_extension
        }
        action_func = actions_map.get(action.lower(), None)
        if action_func is None:
            return await ctx.send(f"Invalid action `{action}`. Use the help command for more info.")

        if cogs is None:
            cogs = await CogSelectMenu("You didn't select any cogs.").start(ctx)

        if action == "unload":
            try:
                cogs.remove("pb_bot.cogs.admin")  # :^)
            except ValueError:
                pass

        finished = []

        for cog in cogs:
            try:
                await action_func(cog)
                finished.append(f"✅ `{cog}`")
            except Exception as e:
                finished.append(f"❌ `{cog}` - {e}")

        finished = "\n".join(finished)
        await ctx.send(finished or "No cogs were selected, therefore no action was taken.")


async def setup(bot):
    await bot.add_cog(Admin())
