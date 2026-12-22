import random

SNAKE_COLOURS = {
    "red": ("🔴", "🟥"),
    "yellow": ("🟡", "🟨"),
    "green": ("🟢", "🟩"),
    "blue": ("🔵", "🟦")
}
DIRECTION_MAPPING = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0)
}
BORDER_COLOUR = "🟪"
EMPTY_COLOUR = "⬛"
APPLE_COLOUR = "🍎"

class GameOver(Exception):
    pass


class Snake:
    def __init__(self, game, colour, x, y):
        self.colour = colour
        self.head = SNAKE_COLOURS[colour][0]
        self.body = SNAKE_COLOURS[colour][1]
        self.segments = []
        self.score = 0
        self.segments.append((x, y))
        self.direction = None
        self.game = game
        self.dead = False

    def move(self):
        if self.direction is None:
            return
        x, y = DIRECTION_MAPPING[self.direction.lower()]
        head = self.segments[0]
        new_head_x = head[0]+x
        new_head_y = head[1]+y
        new_head_x = 9 if new_head_x < 0 else (0 if new_head_x > 9 else new_head_x)
        new_head_y = 9 if new_head_y < 0 else (0 if new_head_y > 9 else new_head_y)
        new_head = (new_head_x, new_head_y)
        self.segments = [new_head] + self.segments
        grow = (
            True if self.game.apple_x == new_head[0] 
            and self.game.apple_y == new_head[1]
            else False
        )
        if grow:
            self.score += 1
            self.game.spawn_apple()
        else:
            self.segments.pop()

    def is_colliding_with_snake(self):
        for snake in self.game.snakes.values():
            if self == snake or snake.dead:
                continue
            if self.segments[0] in snake.segments:
                return True
        return False


class SnakeGame:
    def __init__(self, colours):
        self.apple = APPLE_COLOUR
        self.empty = EMPTY_COLOUR
        self.border = BORDER_COLOUR
        self.game_over = False

        points = [(a, b) for a in range(10) for b in range(10)]
        starting_points = random.sample(points, k=len(colours))
        
        self.snakes = {c: Snake(self, c, p[0], p[1]) for c, p in zip(colours, starting_points)}
        self.spawn_apple()
        
    def show_grid(self):
        grid = [[self.empty for i in range(10)] for j in range(10)]
        grid[self.apple_y][self.apple_x] = self.apple
        sorted_snakes = sorted(self.snakes.values(), key=lambda s: s.dead, reverse=True)
        for snake in sorted_snakes:
            for x, y in snake.segments[1:]:
                grid[y][x] = snake.body
            x = snake.segments[0][0]
            y = snake.segments[0][1]
            grid[y][x] = snake.head
        
        return "\n".join(["".join([x for x in row]) for row in grid])

    def spawn_apple(self):
        points = [(a, b) for a in range(10) for b in range(10)]
        for snake in self.snakes.values():
            for segment in snake.segments:
                points.remove(segment)

        new_x, new_y = random.choice(points)
        self.apple_x = new_x
        self.apple_y = new_y

    def update_snake_direction(self, colour, direction):
        self.snakes[colour].direction = direction

    def tick(self):
        if self.game_over:
            raise GameOver()
        for snake in self.snakes.values():
            if not snake.dead:
                snake.move()
        for snake in self.snakes.values():
            if snake.is_colliding_with_snake():
                snake.dead = True
        if all(snake.dead for snake in self.snakes.values()):
            self.game_over = True


class TicTacToe:
    PLAYER_TO_ICON_MAPPING = {
        True: "🇽",
        False: "🅾️",
        None: "⬜"
    }
    MOVES = ['↖️', '⬆️', '↗️', '⬅️', '⏺️', '➡️', '↙️', '⬇️', '↘️']
    MOVE_TO_POINT_MAPPING = {
        icon: divmod(i, 3)
        for i, icon in enumerate(MOVES)
    }

    def __init__(self) -> None:
        self.p1 = True
        self.p2 = False
        self.turn = 0
        self.board = [[None for _ in range(3)] for _ in range(3)]

    def render_board(self):
        return "\n".join("".join(TicTacToe.PLAYER_TO_ICON_MAPPING[spot] for spot in row) for row in self.board)

    def is_winner(self, player):
        diagonal_win_conditions = (
        ((0, 0), (1, 1), (2, 2)),
        ((0, 2), (1, 1), (2, 0))
        )
        return (
            # rows
            any(all(spot is player for spot in row) for row in self.board)
            or
            # columns
            any(all(spot is player for spot in row) for row in [list(row) for row in zip(*self.board)])
            or
            # diagonals
            any([all(self.board[y][x] is player for y, x in wc) for wc in diagonal_win_conditions])
        )

    @property
    def is_stalemate(self):
        return all(all(point is not None for point in row) for row in self.board)

    def play_move(self, player, move):
        y, x = TicTacToe.MOVE_TO_POINT_MAPPING[move]
        self.board[y][x] = player
        if not self.is_winner(player):
            self.turn += 1

    @property
    def current_turn(self):
        return not self.turn % 2


class RockPaperScissors:
    MOVES_MAPPING = {
        "🪨": 0,
        "📄": 1,
        "✂️": 2
    }

    def __init__(self):
        self.moves = {
            True: None,
            False: None
        }

    def make_move(self, player, move):
        assert move in RockPaperScissors.MOVES_MAPPING.keys()
        self.moves[player] = move

    def get_winner(self):
        p1_win_conditions = (
            (None, True, False),
            (False, None, True),
            (True, False, None)
        )
        p1_move = RockPaperScissors.MOVES_MAPPING[self.moves[True]]
        p2_move = RockPaperScissors.MOVES_MAPPING[self.moves[False]]
        return p1_win_conditions[p2_move][p1_move]
