import typing
from textwrap import dedent
import discord
from discord.ext import commands, tasks
from ..utils.context import Context
from ..utils.converters import DateConverter
from ..utils.ui import Confirm, Paginator
import logging
import datetime
from zoneinfo import ZoneInfo
import yaml

logger = logging.getLogger(__name__)

class Birthday(commands.Cog):
    """
    Happy birthday to you!
    """
    def __init__(self, bot, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.bot = bot
        timezone = ZoneInfo(self.bot.CONFIG["timezone"])
        birthday_wish_time = datetime.time(hour=12, tzinfo=timezone)
        self.birthday_wish_task.change_interval(time=birthday_wish_time)
        self.birthday_wish_task.start()

    async def cog_unload(self):
        self.birthday_wish_task.cancel()
        await super().cog_unload()

    @tasks.loop()
    async def birthday_wish_task(self):
        logger.debug("Running birthday wish task")
        current_year = datetime.datetime.today().year
        todays_birthdays = await self.bot.db.get_todays_birthdays()
        if not todays_birthdays:
            logger.debug("No birthdays today, exiting")
            return

        message_lines = ["🎉 Happy birthday to the following people! 🎉", ""]
        for bd in todays_birthdays:
            age = (
                current_year - bd["year"]
                if bd["year"] is not None
                else None
            )
            user_text = (
                self.bot.get_user(bd["user_id"]).mention
                if bd["user_id"] is not None
                else f"`{bd["name"]}`"
            )
            msg = (
                f"{user_text}{' (Not on Discord)' if bd["user_id"] is None else ''}"
                f"{f' - Now {age} years old' if age is not None else ''}"
            )
            message_lines.append(msg)
        
        message = "\n".join(message_lines)
        channel = self.bot.get_channel(self.bot.CONFIG["birthday_channel"])
        await channel.send(message)


    @commands.hybrid_group(aliases=["bday"])
    async def birthday(self, ctx: Context):
        """
        Can be used alone or with a subcommand. When used alone it lists the users whose birthday is today.
        """
        current_year = datetime.datetime.today().year
        todays_birthdays = await ctx.bot.db.get_todays_birthdays()
        if not todays_birthdays:
            return await ctx.send(f"There aren't any birthdays today. Add a birthday with `{ctx.clean_prefix}birthday add`")
        
        message_lines = ["Today's birthdays:", ""]
        for bd in todays_birthdays:
            age = (
                current_year - bd["year"]
                if bd["year"] is not None
                else None
            )
            user_text = f"`{bd["name"]}`"
            msg = (
                f"{user_text}{' (Not on Discord)' if bd["user_id"] is None else ''}"
                f"{f' - Now {age} years old' if age is not None else ''}"
            )
            message_lines.append(msg)

        message = "\n".join(message_lines)
        await ctx.send(message)

    @birthday.command()
    async def add(self, ctx: Context, user_str: str, *, date: DateConverter):
        """
        Registers a user's birthday.

        `user` - The user. Does not strictly have to be a Discord user.
        `date` - The birthday (e.g Jan 1, Jan 1 2005)
        """
        birth_day = date.day
        birth_month = date.month
        current_year = datetime.datetime.now().year

        if current_year == date.year:
            use_current_year = await Confirm(f"Use current year? ({current_year})").prompt(ctx)
            if use_current_year:
                birth_year = current_year
            else:
                birth_year = None
        else:
            birth_year = date.year
        birthday_formatted = date.strftime("%B %e") if birth_year is None else date.strftime("%B %e %Y")

        try:
            user = await commands.UserConverter().convert(ctx, user_str)
            user_id = user.id
            user_name = user.name
        except commands.UserNotFound:
            user_id = None
            user_name = user_str

        logger.debug(f"Adding user {birth_day=} {birth_month=} {birth_year=} {user_id=} {user_name=}")

        existing_birthdays = await ctx.bot.db.get_birthday(name=user_name, user_id=user_id)
        if existing_birthdays:
            return await ctx.send(f"User `{user_name}` is already in the database.")

        confirm = await Confirm(
            (
                "Does this look correct?\n"
                f"User{' (Not on Discord)' if user_id is None else ""}: `{user_name}`\n"
                f"Birthday: `{birthday_formatted}`"
            )
        ).prompt(ctx)
        if confirm:
            await ctx.bot.db.add_birthday(
                birth_day,
                birth_month,
                year=birth_year,
                user_id=user_id,
                name=user_name
            )
            await ctx.message.add_reaction("✅")

    @birthday.command()
    async def remove(self, ctx: Context, user_str: str):
        """
        Unregisters a user's birthday.

        `user` - The user. Does not strictly have to be a Discord user.
        """
        try:
            user = await commands.UserConverter().convert(ctx, user_str)
            user_id = user.id
            user_name = user.name
        except commands.UserNotFound:
            user_id = None
            user_name = user_str

        existing_birthdays = await ctx.bot.db.get_birthday(name=user_name, user_id=user_id)
        if not existing_birthdays:
            return await ctx.send(f"User `{user_name}` is not in the database.")

        confirm = await Confirm(
            (
                "Confirm deletion?\n"
                f"User{' (Not on Discord)' if user_id is None else ""}: `{user_name}`"
            )
        ).prompt(ctx)
        if confirm:
            await ctx.bot.db.remove_birthday(
                user_id=user_id,
                name=user_name
            )
            await ctx.message.add_reaction("✅")

    @birthday.command()
    async def list(self, ctx: Context):
        birthday_data = await ctx.bot.db.get_all_birthdays()
        birthdays = []
        for bd in birthday_data:
            bd_date = datetime.datetime(bd["year"] or 1, bd["month"], bd["day"])
            birthday_formatted = bd_date.strftime("%B %e") if bd["year"] is None else bd_date.strftime("%B %e %Y")
            bd_string = f"`{bd["name"]}`{' (Not on Discord)' if bd["user_id"] is None else ''} -> {birthday_formatted}"
            birthdays.append(bd_string)
        view = Paginator(birthdays)
        await view.start(ctx, wait=True)


async def setup(bot):
    await bot.add_cog(Birthday(bot))
