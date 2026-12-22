import re
from discord.ext import commands


class Context(commands.Context):
    @property
    def clean_prefix(self):
        prefix = re.sub(f"<@!?{self.bot.user.id}>", "@PB Bot", self.prefix)
        if prefix.endswith("  "):
            prefix = f"{prefix.strip()} "
        return prefix

    @property
    def full_invoked_with(self):
        cmd_parents = ' '.join(self.invoked_parents)
        if not cmd_parents:
            return self.invoked_with
        return f"{cmd_parents} {self.invoked_with}"

    async def send(self, content=None, **kwargs):
        kwargs.setdefault("reference", self.message)
        kwargs.setdefault("mention_author", False)
        return await super().send(content, **kwargs)
