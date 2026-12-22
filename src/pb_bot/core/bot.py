import discord
import datetime
import glob
import aiohttp
from discord.ext import commands, tasks
from ..utils.context import Context
from .db import Database
import yaml
import os
import pathlib
import logging


async def get_prefix(bot, message: discord.Message):
    return commands.when_mentioned_or(bot.CONFIG["default_prefix"])(bot, message)


class PB_Bot(commands.Bot):
    def __init__(self):
        CONFIG_DIR = os.getenv("CONFIG_PATH", "./config")
        DATA_DIR = os.getenv("DATA_PATH", "./data")
        CONFIG_PATH = pathlib.Path(CONFIG_DIR, "config.yaml")
        with open(CONFIG_PATH, "rb") as f:
            self.CONFIG = yaml.safe_load(f)

        self.log_level = self.CONFIG.get("log_level", "WARNING")
        logging.basicConfig(
            format="%(asctime)s - %(levelname)s - %(message)s",
            level=logging.getLevelNamesMapping()[self.log_level]
        )
        self.logger = logging.getLogger(__name__)

        self.coglist = [
            f"pb_bot.cogs.{item[:-3]}" for item in glob.glob("*.py", root_dir="src/pb_bot/cogs")
        ] + ["jishaku"]
        self.logger.debug(f"Got cog list: {self.coglist}")

        self.db = Database(path=pathlib.Path(DATA_DIR, "db.sqlite"))

        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        super().__init__(
            command_prefix=get_prefix,
            strip_after_prefix=True,
            case_insensitive=True,
            intents=intents,
            description="An easy-to-use multipurpose discord bot :D"
        )

    async def setup_hook(self):
        self.logger.debug("Running setup_hook...")
        self.session = aiohttp.ClientSession()
        self.start_time = datetime.datetime.now()
        await self.db.open()

        for cog in self.coglist:
            self.logger.debug(f"Loading cog: {cog}")
            await self.load_extension(cog)

        self.refresh_command_list()
        self.presence_update.start()

    async def get_context(self, message, *, cls=None):
            return await super().get_context(message, cls=cls or Context)

    async def is_owner(self, user):
        if user.id in self.CONFIG["admin_ids"]:
            return True
        return await super().is_owner(user)

    @tasks.loop(minutes=30)
    async def presence_update(self):
        await self.change_presence(
            status=discord.Status.idle,
            activity=discord.Activity(
                type=discord.ActivityType.watching,
                name=f"{len(self.guilds)} server{'s' if len(self.guilds) > 1 else ''} and {len(self.users)} user"
                     f"{'s' if len(self.users) > 1 else ''}"
            )
        )

    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if after.author.id == self.owner_id and after.content != before.content:
            await self.process_commands(after)

    @presence_update.before_loop
    async def before_presence(self):
        await self.wait_until_ready()

    def Embed(self, **kwargs):
        kwargs.setdefault("colour", discord.Colour(int(self.CONFIG["embed_colour"], base=16)))
        return discord.Embed(**kwargs)

    def get_all_subcommands(self, command):
        subcommands = []
        for cmd in command.commands:
            subcommands.append(str(cmd))
            subcommands.extend([f"{command} {alias}" for alias in cmd.aliases])
            if isinstance(cmd, commands.Group):
                subcommands.extend(self.get_all_subcommands(cmd))
        return subcommands

    def refresh_command_list(self):
        self.command_list = []
        for command in self.commands:
            self.command_list.append(str(command))
            self.command_list.extend([alias for alias in command.aliases])
            if isinstance(command, commands.Group):
                self.command_list.extend(self.get_all_subcommands(command))

    def run(self, **kwargs):
        super().run(self.CONFIG["bot_token"], **kwargs)

    async def close(self, *args, **kwargs):
        await self.session.close()
        await self.db.close()
        self.presence_update.cancel()
        await super().close(*args, **kwargs)
