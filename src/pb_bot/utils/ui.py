import discord
import time
from discord import ui
from .context import Context
import subprocess
from pb_bot.core.games import RockPaperScissors, SnakeGame, GameOver, TicTacToe
from .context import Context
import asyncio
import typing
import logging
import random

logger = logging.getLogger(__name__)

class ViewMenu(ui.View):
    def __init__(self, to_send, *, delete_message_after=False, clear_buttons_after=False, timeout=300):
        super().__init__(timeout=timeout)
        self.ctx: Context
        self.message: discord.Message
        self.to_send = to_send
        self.delete_message_after = delete_message_after
        self.clear_buttons_after = clear_buttons_after

    async def interaction_check(self, interaction):
        return interaction.user.id in [self.ctx.author.id] or await self.ctx.bot.is_owner(interaction.user)

    async def start(self, ctx, channel=None, wait=False):
        self.ctx = ctx
        channel = channel or ctx.channel
        
        if isinstance(self.to_send, discord.Embed):
            self.message = await channel.send(embed=self.to_send, view=self)
        else:
            self.message = await channel.send(self.to_send, view=self)

        if wait:
            await self.wait()

    async def stop(self):
        if self.delete_message_after:
            await self.message.delete()
        elif self.clear_buttons_after:
            await self.message.edit(view=None)
        super().stop()


class Confirm(ViewMenu):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("delete_message_after", True)
        self.confirmer = kwargs.pop("confirmer")
        super().__init__(*args, **kwargs)
        self.result = None

    async def interaction_check(self, interaction):
        return interaction.user.id == self.confirmer.id or await self.ctx.bot.is_owner(interaction.user)

    @ui.button(label="confirm", style=discord.ButtonStyle.green)
    async def confirm(self, interaction, button):
        self.result = True
        await self.stop()

    @ui.button(label="deny", style=discord.ButtonStyle.red)
    async def deny(self, interaction, button):
        self.result = False
        await self.stop()

    async def prompt(self, ctx):
        await self.start(ctx, wait=True)
        return self.result


# written with help from https://github.com/Rapptz/discord-ext-menus
class Paginator(ViewMenu):
    def __init__(self, data: list, **kwargs):
        kwargs.setdefault("clear_buttons_after", True)
        super().__init__(None, **kwargs)
        self.data = data
        self.per_page = kwargs.get("per_page", 5)
        self.current_page = 0

    @property
    def needs_pagination(self):
        return len(self.data) > self.per_page

    @property
    def max_pages(self):
        full_pages, leftover = divmod(len(self.data), self.per_page)
        if leftover:
            full_pages += 1
        return full_pages

    @property
    def max_page_index(self):
        return self.max_pages - 1

    @property
    def current_page_friendly(self):
        return self.current_page + 1

    def get_current_page_data(self):
        first_entry = self.current_page * self.per_page
        return self.data[first_entry:first_entry + self.per_page]

    def normalize_page(self):
        logging.debug(f"Normalizing with: {self.current_page=} {self.max_pages=}")
        self.current_page = max(0, min(self.current_page, self.max_page_index))

    def render_page(self):
        return "\n".join(str(x) for x in self.get_current_page_data())

    async def update_page(self, interaction):
        logger.debug(f"Before normalization: {self.current_page}")
        self.normalize_page()
        logger.debug(f"After normalization: {self.current_page}")
        self.display_page_number.label = self.page_counter
        to_send = self.render_page()
        if isinstance(to_send, discord.Embed):
            await interaction.response.edit_message(embed=to_send, view=self)
        else:
            await interaction.response.edit_message(content=to_send, view=self)

    @property
    def page_counter(self):
        return f"{self.current_page_friendly}/{self.max_pages}"

    @ui.button(label="⏪")
    async def goto_first_page(self, interaction, button):
        self.current_page = 0
        await self.update_page(interaction)

    @ui.button(label="⬅️", style=discord.ButtonStyle.blurple)
    async def goto_previous_page(self, interaction, button):
        self.current_page -= 1
        await self.update_page(interaction)

    @ui.button(disabled=True)
    async def display_page_number(self, interaction, button):
        pass

    @ui.button(label="➡️", style=discord.ButtonStyle.blurple)
    async def goto_next_page(self, interaction, button):
        self.current_page += 1
        await self.update_page(interaction)

    @ui.button(label="⏩")
    async def goto_last_page(self, interaction, button):
        self.current_page = self.max_page_index
        await self.update_page(interaction)

    @ui.button(label="⏹️", style=discord.ButtonStyle.red, row=1)
    async def exit(self, interaction, button):
        await self.stop()

    async def start(self, ctx, channel=None, wait=False):
        self.to_send = self.render_page()
        self.display_page_number.label = self.page_counter
        if not self.needs_pagination:
            self.clear_items()
        return await super().start(ctx, channel, wait)


class CogSelectMenu(ViewMenu):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("delete_message_after", True)
        super().__init__(*args, **kwargs)

    @ui.select(placeholder="Please select cogs...")
    async def select_cogs(self, interaction, button):
        await self.stop()

    @ui.button(label="exit", style=discord.ButtonStyle.red)
    async def exit(self, interaction, button):
        await self.stop()

    async def start(self, ctx, channel=None, wait=True):
        action = ctx.args[2] if not ctx.interaction else ctx.interaction.namespace.action
        logger.debug(f"CogSelectMenu - Got action: {action}")
        logger.debug(f"args: {ctx.args}\ninteraction: {ctx.interaction}")
        cogs = ctx.bot.coglist if action == "load" else ctx.bot.extensions
        for cog in cogs:
            self.select_cogs.add_option(label=str(cog), value=cog)
        self.select_cogs.max_values = len(self.select_cogs.options)
        await super().start(ctx, channel=channel, wait=wait)
        return self.select_cogs.values


class CookieButton(ui.Button):
    def __init__(self) -> None:
        self.view: CookieView
        super().__init__()
        self.label = random.choices(["🍪", "🥠"], weights=[0.9, 0.1], k=1)[0]

    async def callback(self, interaction):
        cookie_eater = {
            "user": interaction.user,
            "time": time.perf_counter()
        }
        logging.debug(f"CookieButton - Player ID: {interaction.user.id}\nCurrent Players: {[user["user"].id for user in self.view.cookie_eaters]}")
        logging.debug(f"CookieButton - Is New Player: {interaction.user.id in [user["user"].id for user in self.view.cookie_eaters]}")
        if interaction.user.id in [int(u["user"].id) for u in self.view.cookie_eaters]:
            return await interaction.response.send_message("You're already on the leaderboard!", delete_after=5, ephemeral=True)
        self.view.cookie_eaters.append(cookie_eater)
        await self.view.refresh_leaderboard()
        await interaction.response.defer()
        if len(self.view.cookie_eaters) >= 3:
            await self.view.stop()


class CookieView(ViewMenu):
    leaderboard_emojis = {
        0: "🥇",
        1: "🥈",
        2: "🥉"
    }

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("timeout", 60)
        kwargs.setdefault("clear_buttons_after", True)
        super().__init__(*args, **kwargs)
        self.cookie_eaters = []
        self.is_game_start = asyncio.Event()

    async def starting_loop(self):
        await self.is_game_start.wait()
        await asyncio.sleep(4)
        for i, count in enumerate(reversed(range(1, 4))):
            await self.message.edit(content=f"{count}{'.'*i}")
            await asyncio.sleep(1)
        await asyncio.sleep(random.randint(0, 3))  # for extra challenge :)
        self.add_item(CookieButton())
        await self.message.edit(content="GO!", view=self)
        self.start_time = time.perf_counter()
        return

    async def refresh_leaderboard(self):
        lb_lines = []
        if len(self.cookie_eaters) >= 3:
            lb_lines.extend(["Game Over!", ""])
        for i, cookie_eater in enumerate(self.cookie_eaters):
            time_taken = cookie_eater["time"] - self.start_time
            line = f"{CookieView.leaderboard_emojis[i]} {cookie_eater['user'].mention} - Took {time_taken:.3f} seconds"
            lb_lines.append(line)
        message = "\n".join(lb_lines)
        await self.message.edit(content=message)
            
    async def start(self, ctx, channel=None, wait=False):
        self.task = ctx.bot.loop.create_task(self.starting_loop())
        start = await super().start(ctx, channel, wait)
        self.is_game_start.set()
        return start

    async def on_timeout(self):
        if len(self.cookie_eaters) == 0:
            await self.message.edit(content="No one ate the cookie in time...")
        return await self.stop()

    async def interaction_check(self, interaction):
        return (
            interaction.guild_id == self.ctx.guild.id and
            interaction.channel_id == self.ctx.channel.id
        )


class GamepadButton(ui.Button):
    def __init__(self, key, *args, **kwargs):
        kwargs.setdefault("style", discord.ButtonStyle.primary)
        super().__init__(*args, **kwargs)
        self.key = key

    def press(self):
        subprocess.run(f"ydotool type {self.key}", shell=True)

    async def callback(self, interaction):
        print(f"Pressing Key: {self.key} | Done By: {interaction.user.name} ({interaction.user.id})")
        await interaction.response.send_message(f"Pressing `{self.label}`!", ephemeral=True, delete_after=2)
        await self.view.ctx.bot.loop.run_in_executor(None, self.press)


class TTTButton(ui.Button):
    def __init__(self, game, spot, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.game = game
        self.view: TTTView
        self.spot = spot
    
    async def callback(self, interaction):
        current_player = self.view.game_to_player[self.game.current_turn]
        if current_player.id != interaction.user.id:
            return await interaction.response.send_message(
                "It's not your turn yet!",
                ephemeral=True,
                delete_after=5
            )
        self.game.play_move(self.game.current_turn, self.spot)
        game_player = self.view.player_to_game[current_player]
        x_o = TicTacToe.PLAYER_TO_ICON_MAPPING[game_player]
        self.label = x_o
        self.view.to_send = self.view.build_game_message()
        await interaction.response.edit_message(content=self.view.to_send, view=self.view)
        if self.game.is_winner(game_player) or self.game.is_stalemate:
            await self.view.stop()


class TTTView(ViewMenu):
    def __init__(self, p1: discord.Member, p2: discord.Member, **kwargs):
        kwargs.setdefault("timeout", 60)
        kwargs.setdefault("clear_buttons_after", False)
        super().__init__(None, **kwargs)
        self.game = TicTacToe()
        self.player_to_game = {
            p1: self.game.p1,
            p2: self.game.p2
        }
        self.game_to_player = {v: k for k, v in self.player_to_game.items()}

    async def interaction_check(self, interaction):
        player_ids = [player.id for player in self.player_to_game.keys()]
        return interaction.user.id in player_ids

    def build_game_message(self):
        msg_lines = ["# Tic-Tac-Toe\n", "\n"]
        for p, v in self.player_to_game.items():
            msg = f"`{p.name}` is {TicTacToe.PLAYER_TO_ICON_MAPPING[v]}"
            msg_lines.append(msg)
        msg_lines.append("")
        if self.game.is_winner(self.game.current_turn):
            msg_lines.append(f"{self.game_to_player[self.game.current_turn].mention} won!")
        elif self.game.is_stalemate:
            msg_lines.append(f"It's a tie!")
        else:
            msg_lines.append(f"Current Turn: `{self.game_to_player[self.game.current_turn]}`")
        return "\n".join(msg_lines)

    async def start(self, ctx, channel=None, wait=False):
        self.to_send = self.build_game_message()
        for i, move in enumerate(TicTacToe.MOVES):
            self.add_item(
                TTTButton(
                    self.game,
                    label="\u200b",
                    spot=move,
                    row=i // 3
                )
            )
        return await super().start(ctx, channel, wait)


class RPSButton(ui.Button):
    def __init__(self, game, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.game = game
        self.view: RPSView
    
    async def callback(self, interaction):
        game_player = self.view.player_to_game[interaction.user]
        player_move = self.game.moves[game_player]
        if player_move is not None:
            return await interaction.response.send_message(
                "You've already played!",
                ephemeral=True,
                delete_after=5
            )
        self.game.make_move(game_player, self.label)
        self.view.to_send = self.view.build_game_message()
        await interaction.response.edit_message(content=self.view.to_send, view=self.view)
        if all(m is not None for m in self.game.moves.values()):
            await self.view.stop()


class RPSView(ViewMenu):
    def __init__(self, p1: discord.Member, p2: discord.Member, **kwargs):
        kwargs.setdefault("timeout", 60)
        kwargs.setdefault("clear_buttons_after", True)
        super().__init__(None, **kwargs)
        self.game = RockPaperScissors()
        self.player_to_game = {
            p: v for p, v in zip([p1, p2], self.game.moves.keys())
        }
        self.game_to_player = {v: k for k, v in self.player_to_game.items()}

    async def interaction_check(self, interaction):
        player_ids = [player.id for player in self.player_to_game.keys()]
        return interaction.user.id in player_ids

    def build_game_message(self):
        msg_lines = ["# Rock-Paper-Scissors\n", "\n"]
        for p, v in self.player_to_game.items():
            move = self.game.moves[v]
            move_msg = (
                f"`{p.name}` has yet to make a move"
                if move is None else
                f"`{p.name}` is ready and waiting!"
            )
            msg_lines.append(move_msg)
        msg_lines.append("")
        if all(m is not None for m in self.game.moves.values()):
            winner = self.game.get_winner()
            winning_player = self.game_to_player.get(winner, None)
            if winning_player is None:
                msg_lines.append(f"It's a tie! ({self.game.moves[True]} vs {self.game.moves[False]})")
            else:
                msg_lines.append(f"{winning_player.mention} won! ({self.game.moves[True]} vs {self.game.moves[False]})")
        return "\n".join(msg_lines)

    async def start(self, ctx, channel=None, wait=False):
        self.to_send = self.build_game_message()
        for move, value in RockPaperScissors.MOVES_MAPPING.items():
            self.add_item(
                RPSButton(
                    self.game,
                    label=move
                )
            )
        return await super().start(ctx, channel, wait)



class ArrowButton(GamepadButton):
    def press(self):
        if isinstance(self.key, str):
            subprocess.Popen(f"ydotool key {self.key}:1 {self.key}:0 --key-delay={self.view.gamepad.cpad_hold_duration}", shell=True)
        elif isinstance(self.key, list):
            subprocess.Popen(f"ydotool key {self.key[0]}:1 {self.key[0]}:0 --key-delay={self.view.gamepad.cpad_hold_duration}", shell=True)
            subprocess.Popen(f"ydotool key {self.key[1]}:1 {self.key[1]}:0 --key-delay={self.view.gamepad.cpad_hold_duration}", shell=True)

    async def callback(self, interaction):
        print(f"Pressing Arrow Key(s): {self.key} For {self.view.gamepad.cpad_hold_duration / 1000} second(s) | Done By: {interaction.user.name} ({interaction.user.id})")
        await interaction.response.send_message(f"Pressing `{self.label}` for `{self.view.gamepad.cpad_hold_duration / 1000}` second(s)!", ephemeral=True, delete_after=2)
        await self.view.ctx.bot.loop.run_in_executor(None, self.press)


class Spacer(ui.Button):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label", "\u200b")
        kwargs.setdefault("disabled", True)
        super().__init__(*args, **kwargs)


class Exit(ui.Button):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label", "Exit")
        kwargs.setdefault("style", discord.ButtonStyle.danger)
        super().__init__(*args, **kwargs)

    async def callback(self, interaction):
        await interaction.response.send_message(f"{interaction.user.mention} ended the session!")
        self.view.gamepad.stop()


class Gamepad:
    def __init__(self, *, title=None):
        self.ctx = None
        self.title = title or "No title set"
        self.button_pad = GamepadView(self)
        self.circle_pad = CirclePadView(self)
        self.cpad_duration_msg = None
        self.cpad_hold_duration = 100

    async def start(self, ctx):
        self.ctx = ctx

        if hasattr(ctx.bot, "dplays") and ctx.bot.dplays:
            ctx.bot.dplays.stop()
        ctx.bot.dplays = self

        # Button pad
        self.button_pad.add_item(
            ui.Container(
                ui.ActionRow(
                    Spacer(),
                    GamepadButton("t", label="Up"),
                    Spacer(),
                    GamepadButton("1", label="ZL"),
                    GamepadButton("q", label="L")
                ),
                ui.ActionRow(
                    GamepadButton("f", label="Left"),
                    Spacer(label="D-Pad"),
                    GamepadButton("h", label="Right"),
                    Spacer(),
                    Spacer()
                ),
                ui.ActionRow(
                    Spacer(),
                    GamepadButton("g", label="Down"),
                    Spacer(),
                    GamepadButton("m", label="Start"),
                    GamepadButton("n", label="Select")
                ),
            ),
        )
        self.button_pad.add_item(
            ui.Container(
                ui.ActionRow(
                    Spacer(),
                    GamepadButton("z", label="X"),
                    Spacer(),
                    GamepadButton("2", label="ZR"),
                    GamepadButton("w", label="R")
                ),
                ui.ActionRow(
                    GamepadButton("x", label="Y"),
                    Spacer(),
                    GamepadButton("a", label="A"),
                    Spacer(),
                    Spacer()
                ),
                ui.ActionRow(
                    Spacer(),
                    GamepadButton("s", label="B"),
                    Spacer(),
                    Spacer(),
                    Exit()
                ),
            )
        )

        # Circle pad
        self.circle_pad.add_item(
            ui.Container(
                # ui.Label(text=f"{title}. Click below to interact with the game!"),
                ui.ActionRow(
                    ArrowButton(["103", "105"], label="↖️"),
                    ArrowButton("103", label="⬆️"),
                     ArrowButton(["103", "106"], label="↗️"),
                ),
                ui.ActionRow(
                    ArrowButton("105", label="⬅️"),
                    Spacer(label="C-Pad"),
                    ArrowButton("106", label="➡️"),
                ),
                ui.ActionRow(
                    
                    ArrowButton(["108", "105"], label="↙️"),
                    ArrowButton("108", label="⬇️"),
                    ArrowButton(["108", "106"], label="↘️"),
                ),
                ui.ActionRow(
                    CirclePadSelect()
                )
            )
        )

        await self.button_pad.start(ctx)
        await self.circle_pad.start(ctx)
        self.cpad_duration_msg = await ctx.send(f"Current C-Pad Hold Duration: {self.cpad_hold_duration / 1000} second(s)", reference=None)

    def stop(self):
        self.ctx.bot.dplays = None
        self.button_pad.stop()
        self.circle_pad.stop()


class GamepadView(ui.LayoutView):
    def __init__(self, gamepad, **kwargs):
        kwargs.setdefault("timeout", None)
        super().__init__(**kwargs)
        self.gamepad = gamepad

    async def interaction_check(self, interaction: discord.Interaction):
        # TODO: limit to users in voice call?
        return True
        # return interaction.user.id in [interaction.channel.id] or await self.ctx.bot.is_owner(interaction.user)

    async def start(self, ctx: Context, *, title=None, channel=None, wait=False):
        self.ctx = ctx
        await ctx.send(view=self)


class CirclePadView(GamepadView):
    async def start(self, ctx: Context, *, title=None, channel=None, wait=False):
        self.ctx = ctx
        await ctx.send(view=self, reference=None)

class CirclePadSelect(ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label=f"{i / 1000} second(s)", value=str(i))
            for i in [100, 200, 500, 1000, 2000, 3000, 5000, 10000]
        ]
        super().__init__(placeholder="Select circle pad hold duration...", options=options)

    async def callback(self, interaction):
        selection = int(self.values[0])
        print(f"C-Pad Hold Duration set to: {selection / 1000}s | Done By: {interaction.user.name} ({interaction.user.id})")
        self.view.gamepad.cpad_hold_duration = selection
        await interaction.response.send_message(f"Set C-Pad hold duration to `{selection / 1000}` second(s)!", ephemeral=True, delete_after=2)
        await self.view.gamepad.cpad_duration_msg.edit(content=f"Current C-Pad Hold Duration: {self.view.gamepad.cpad_hold_duration / 1000} second(s)")


class SnakeView(ViewMenu):
    def __init__(self, ctx, *, players: dict, **kwargs):
        kwargs.setdefault("clear_buttons_after", True)
        kwargs.setdefault("timeout", 300)
        super().__init__(None, **kwargs)
        self.game = SnakeGame(players.keys())
        self.ctx = ctx
        self.colour_to_player = players
        self.player_id_to_colour = {v.id: k for k, v in players.items()}
        self.task = None
        self.is_game_start = asyncio.Event()

    async def start(self, channel=None, wait=False):
        self.refresh_embed()
        self.task = self.ctx.bot.loop.create_task(self.loop())
        return await super().start(self.ctx, channel, wait)

    def refresh_embed(self):
        self.to_send = self.ctx.bot.Embed(title=f"Snake Game", description=self.game.show_grid())
        for k, v in self.colour_to_player.items():
            snake = self.game.snakes[k]
            self.to_send.add_field(
                name=k.title(),
                value=f"{v.mention} is going `{snake.direction if snake.direction is not None else 'nowhere'}` (Score: {self.game.snakes[k].score}{' 🪦' if snake.dead else ''})",
                inline=False
            )

    async def loop(self):
        await self.is_game_start.wait()
        while True:
            await asyncio.sleep(2)
            self.game.tick()
            self.refresh_embed()
            if not self.game.game_over:
                await self.message.edit(embed=self.to_send, view=self)
            else:
                self.to_send.add_field(name="Game Over", value="All snakes are ded")
                await self.message.edit(embed=self.to_send, view=None)
                await self.stop()
                break

    async def on_timeout(self):
        self.to_send.add_field(name="Game Over", value=f"No inputs for 5 minutes")
        await self.message.edit(embed=self.to_send, view=None)
        await self.stop()

    async def interaction_check(self, interaction):
        return interaction.user.id in [p.id for p in self.colour_to_player.values()] or await super().interaction_check(interaction)

    @ui.button(label="⬆️", style=discord.ButtonStyle.blurple)
    async def up(self, interaction, button):
        colour = self.player_id_to_colour[interaction.user.id]
        self.game.snakes[colour].direction = "up"
        self.is_game_start.set()
        await interaction.response.defer()

    @ui.button(label="⬇️", style=discord.ButtonStyle.blurple)
    async def down(self, interaction, button):
        colour = self.player_id_to_colour[interaction.user.id]
        self.game.snakes[colour].direction = "down"
        self.is_game_start.set()
        await interaction.response.defer()

    @ui.button(label="⬅️", style=discord.ButtonStyle.blurple)
    async def left(self, interaction, button):
        colour = self.player_id_to_colour[interaction.user.id]
        self.game.snakes[colour].direction = "left"
        self.is_game_start.set()
        await interaction.response.defer()

    @ui.button(label="➡️", style=discord.ButtonStyle.blurple)
    async def right(self, interaction, button):
        colour = self.player_id_to_colour[interaction.user.id]
        self.game.snakes[colour].direction = "right"
        self.is_game_start.set()
        await interaction.response.defer()

    @ui.button(label="⏹️", style=discord.ButtonStyle.red)
    async def on_stop(self, interaction, button):
        self.to_send.add_field(name="Game Over", value=f"Ended by {interaction.user.mention}")
        await self.message.edit(embed=self.to_send, view=None)
        await self.stop()

    async def stop(self):
        self.task.cancel()
        await super().stop()
