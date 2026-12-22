import discord
from discord.ext import commands
import random
import asyncio
import time
from pb_bot.utils.converters import ReplyConverter
from ..utils.ui import CookieView, RPSView, SnakeView, TTTView, Confirm
from ..utils.misc import owoify
import typing
import string
import logging

logger = logging.getLogger(__name__)

class SnakeFlags(commands.FlagConverter):
    red: typing.Optional[discord.Member | discord.User]
    yellow: typing.Optional[discord.Member | discord.User]
    green: typing.Optional[discord.Member | discord.User]
    blue: typing.Optional[discord.Member | discord.User]


class Fun(commands.Cog):
    """
    Fun commands.
    """
    @commands.hybrid_command()
    async def coinflip(self, ctx):
        """
        Returns heads, tails or ???.
        """
        result = random.choices(population=["heads", "tails", "side"], weights=[0.45, 0.45, 0.01], k=1)[0]
        if result == "side":
            return await ctx.send("You flipped a coin and it landed on it's `side`!")
        await ctx.send(f"You flipped a coin and got `{result}`!")

    @commands.hybrid_command(aliases=["ttt"])
    async def tictactoe(self, ctx, *, player2: discord.Member):
        """
        Challenge someone to a game of tic-tac-toe!

        **How to Play**
        Each button corresponds to a place on the board:
        ↖️⬆️↗️
        ⬅️⏺️➡️
        ↙️⬇️↘️

        Simply click on a button to make your move.

        `player2` - The user to challenge.
        """
        if player2 == ctx.author:
            return await ctx.send(f"You can't challenge yourself {ctx.author.mention}.")
        if player2.bot:
            return await ctx.send(f"You can't challenge bots {ctx.author.mention}.")
        confirm = await Confirm(f"{player2.mention} do you accept the challenge?", confirmer=player2).prompt(ctx)
        if confirm:
            return await TTTView(ctx.author, player2).start(ctx)
        return await ctx.send(f"{player2.name} has declined your challenge {ctx.author.mention}.")

    @commands.hybrid_command()
    @commands.max_concurrency(1, per=commands.BucketType.channel)
    async def snake(self, ctx, *, flags: SnakeFlags):
        """
        Play a game of snake by yourself or with others.

        **How to Play**
        Click on the reactions to control the game:

        ⬆️ - Changes the snakes direction to `up`.
        ⬇️ - Changes the snakes direction to `down`.
        ⬅️ - Changes the snakes direction to `left`.
        ➡️ - Changes the snakes direction to `right`.
        ⏹️ - Ends the game.

        `flags` - The users who can control the game.
        """
        players = {}
        COLOURS = ["red", "yellow", "green", "blue"]
        for c in COLOURS:
            p = getattr(flags, c)
            if p is not None:
                players[c] = p

        view = SnakeView(ctx, players=players)
        await view.start(wait=True)

    @commands.hybrid_command(aliases=["rps"])
    async def rockpaperscissors(self, ctx, *, player2: discord.Member):
        """
        Challenge someone to a game of rock-paper-scissors!

        **How to Play**
        Simply click the button that corresponds to the throw you want to make.

        `player2` - The user to challenge.
        """
        if player2 == ctx.author:
            return await ctx.send(f"You can't challenge yourself {ctx.author.mention}.")
        if player2.bot:
            return await ctx.send(f"You can't challenge bots {ctx.author.mention}.")
        confirm = await Confirm(f"{player2.mention} do you accept the challenge?", confirmer=player2).prompt(ctx)
        if confirm:
            return await RPSView(ctx.author, player2).start(ctx)
        return await ctx.send(f"{player2.name} has declined your challenge {ctx.author.mention}.")

    @commands.hybrid_command(aliases=["owo"])
    async def owoify(self, ctx, *, text: str):
        """
        Owoifies text. Mentions are escaped.

        `text` - The text to owoify.
        """
        await ctx.send(discord.utils.escape_mentions(owoify(text)))

    @commands.hybrid_command(aliases=["c"])
    @commands.max_concurrency(1, per=commands.BucketType.channel)
    async def cookie(self, ctx):
        """
        Yum yum.
        """
        return await CookieView("First one to eat the cookie wins!").start(ctx)

    @commands.hybrid_command()
    async def mock(self, ctx, *, text: typing.Optional[str] = None):
        if text is None:
            to_mock = await ReplyConverter().convert(ctx, text)
        else:
            to_mock = text
        response = []
        ascii_counter = 0
        for char in to_mock.lower():
            logging.debug(f"{char=}")
            new_char = char.upper() if ascii_counter % 2 == 0 else char.lower()
            if char in string.ascii_uppercase or char in string.ascii_lowercase:
                ascii_counter += 1
            response.append(new_char)
        return await ctx.send("".join(response))


async def setup(bot):
    await bot.add_cog(Fun())
