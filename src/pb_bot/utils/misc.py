import textwrap
from discord.ext import commands


def fancy_join(li: list):
    if not li:
        return ""
    if len(li) == 1:
        return str(li[0])
    return f"{', '.join(str(item) for item in li[:-1])} and {li[-1]}"

def owoify(text: str):
    """
    Owofies text.
    """
    return text.replace("l", "w").replace("L", "W").replace("r", "w").replace("R", "W")

def padding(d: dict, *, separator: str):
    return "\n".join(f"{k.rjust(len(max(d.keys(), key=len)))}{separator}{v}" for k, v in d.items())

def truncate_str(string: str, limit: int):
    """
    Truncates a string.
    """
    if len(string) <= limit:
        return string
    return string[:limit - 3] + "..."

def command_tree(cmds):
    lines = []

    for num, command in enumerate(cmds, start=1):
        prefix = "└── " if num == len(cmds) else "├── "
        lines.append(f"{prefix}{command.name}")

        if isinstance(command, commands.Group):
            indent = "\t" if num == len(cmds) else "|\t"
            subcommands = textwrap.indent(command_tree(command.commands), prefix=indent)
            lines.append(subcommands)

    return "\n".join(lines)


def bar(*, fill_char: str, middle_char: str, empty_char: str, fill: int, total: int):
    start = fill_char * fill
    if fill == total:
        start = start[:-1]
    end = empty_char * (total - fill - 1)
    return f"{start}{middle_char}{end}"


class PrettyTable:
    """
    Class representing a pretty table.
    """
    def __init__(self, headers, **kwargs):
        self.headers = [str(x) for x in headers]
        self.rows = []

        self.top_left_corner = kwargs.pop("top_left_corner")
        self.top_right_corner = kwargs.pop("top_right_corner")
        self.bottom_left_corner = kwargs.pop("bottom_left_corner")
        self.bottom_right_corner = kwargs.pop("bottom_right_corner")
        self.horizontal_line = kwargs.pop("horizontal_line")
        self.vertical_line = kwargs.pop("vertical_line")
        self.double_vertical_and_right = kwargs.pop("double_vertical_and_right")
        self.double_vertical_and_left = kwargs.pop("double_vertical_and_left")
        self.double_up_and_horizontal = kwargs.pop("double_up_and_horizontal")
        self.double_down_and_horizontal = kwargs.pop("double_down_and_horizontal")
        self.double_vertical_and_horizontal = kwargs.pop("double_vertical_and_horizontal")

    @classmethod
    def default(cls, headers):
        attrs = {
            "top_left_corner":                  "+",
            "top_right_corner":                 "+",
            "bottom_left_corner":               "+",
            "bottom_right_corner":              "+",
            "horizontal_line":                  "-",
            "vertical_line":                    "|",
            "double_vertical_and_right":        "+",
            "double_vertical_and_left":         "+",
            "double_up_and_horizontal":         "+",
            "double_down_and_horizontal":       "+",
            "double_vertical_and_horizontal":   "+"
        }
        return cls(headers, **attrs)

    @classmethod
    def fancy(cls, headers):
        attrs = {
            "top_left_corner":                  "╔",
            "top_right_corner":                 "╗",
            "bottom_left_corner":               "╚",
            "bottom_right_corner":              "╝",
            "horizontal_line":                  "═",
            "vertical_line":                    "║",
            "double_vertical_and_right":        "╠",
            "double_vertical_and_left":         "╣",
            "double_up_and_horizontal":         "╩",
            "double_down_and_horizontal":       "╦",
            "double_vertical_and_horizontal":   "╬"
        }
        return cls(headers, **attrs)

    def add_row(self, items):
        self.rows.append([str(x) for x in items])

    def build_table(self, *, autoscale=False, padding: int = 2):
        table = []

        if autoscale:
            entries = [
                (self.headers[i], len(max([row[i] for row in self.rows] + [self.headers[i]], key=len)))
                for i in range(len(self.headers))
            ]
        else:
            entries = [(header, len(header)) for header in self.headers]

        center_lines = [self.horizontal_line * (header[1] + padding) for header in entries]

        top = (
            f"{self.top_left_corner}"
            f"{self.double_down_and_horizontal.join(center_lines)}"
            f"{self.top_right_corner}"
        )
        headers = (
            f"{self.vertical_line}"
            f"{self.vertical_line.join(header.center(size + padding) for header, size in entries)}"
            f"{self.vertical_line}"
        )
        header_separator = (
            f"{self.double_vertical_and_right}"
            f"{self.double_vertical_and_horizontal.join(self.horizontal_line * (size + padding) for _, size in entries)}"
            f"{self.double_vertical_and_left}"
        )
        rows = [
            f"{self.vertical_line}"
            f"{self.vertical_line.join(entry.center(header_info[1] + padding) for entry, header_info in zip(row, entries))}"
            f"{self.vertical_line}"
            for row in self.rows
        ]
        bottom = (
            f"{self.bottom_left_corner}"
            f"{self.double_up_and_horizontal.join(center_lines)}"
            f"{self.bottom_right_corner}"
        )

        table.append(top)
        table.append(headers)
        table.append(header_separator)
        for row in rows:
            table.append(row)
        table.append(bottom)

        return "\n".join(table)
