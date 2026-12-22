import re
import random
import discord
from datetime import datetime
from discord.ext import commands
from discord.ext.commands import Context
from .misc import fancy_join
from contextlib import suppress
import dateutil
import logging
import typing

logger = logging.getLogger(__name__)

class DateConverter(commands.Converter):
    async def convert(self, ctx, argument):
        return dateutil.parser.parse(argument)


class CogConverter(commands.Converter):
    async def convert(self, ctx: Context, argument: str):
        split = argument.split(" ")
        action = ctx.args[2] if not ctx.interaction else ctx.interaction.namespace.action
        if any(cog.lower()  == "all" for cog in split):
            return ctx.bot.coglist if action == "load" else list(ctx.bot.extensions)
        else:
            return [f"pb_bot.cogs.{argument.lower()}" if cog != "jishaku" else "jishaku" for cog in split]


class ReplyConverter(commands.Converter):
    async def convert(self, ctx: Context, argument: typing.Optional[str] = None):
        logging.debug(f"ReplyConverter - Got argument: {argument}")
        if argument is not None:
            return argument
        reference = ctx.message.reference
        logging.debug(f"ReplyConverter - Got reference: {reference}")
        if reference is not None:
            if reference.cached_message:
                logging.debug(f"ReplyConverter - Got cached message content: {reference.cached_message.content}")
                return reference.cached_message.content
            channel = await ctx.bot.fetch_channel(reference.channel_id)
            logging.debug(f"ReplyConverter - Got fetched message content: {(await channel.fetch_message(reference.message_id)).content}")
            return (await channel.fetch_message(reference.message_id)).content
        logging.debug(f"Missing required argument in ReplyConverter")
        raise commands.MissingRequiredArgument(ctx.current_parameter)
