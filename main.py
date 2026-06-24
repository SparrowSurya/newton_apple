"""Newton's Apple game.

A single and duel player snake game made in Python using Pygame.
"""

from collections import deque
from enum import Enum, auto
import random
from pathlib import Path
from typing import Union
import pygame

# Screen and grid configuration
BIT: int = 32
ROWS: int = 16
COLS: int = 20
OFFSET_X: int = 60
OFFSET_Y: int = 60
WIDTH: int = OFFSET_X * 2 + BIT * COLS
HEIGHT: int = OFFSET_Y * 2 + BIT * ROWS
FPS: int = 30

# Colors
BLACK: tuple[int, int, int] = (0, 0, 0)
GREY: tuple[int, int, int] = (128, 128, 128)
WHITE: tuple[int, int, int] = (255, 255, 255)
RED: tuple[int, int, int] = (255, 0, 0)
GREEN: tuple[int, int, int] = (0, 255, 0)
BLUE: tuple[int, int, int] = (0, 0, 255)
YELLOW: tuple[int, int, int] = (255, 255, 0)
CYAN: tuple[int, int, int] = (0, 255, 255)
PURPLE: tuple[int, int, int] = (255, 0, 255)

GREEN1: tuple[int, int, int] = (175, 215, 70)
GREEN2: tuple[int, int, int] = (167, 209, 61)
GREEN3: tuple[int, int, int] = (74, 117, 44)
GREEN4: tuple[int, int, int] = (87, 138, 52)

# Movement directions
UP: str = "up"
DOWN: str = "down"
LEFT: str = "left"
RIGHT: str = "right"


class GameState(Enum):
    """Represents the possible screens/states of the game."""

    PLAY = auto()
    MAIN_MENU = auto()
    END_SCREEN = auto()
    SETTINGS = auto()
    TUTORIAL = auto()


class AssetLoader:
    """Handles path-independent loading of images and sounds."""

    def __init__(self, base_dir: Path) -> None:
        self.graphics_dir = base_dir / "graphics"
        self.sound_dir = base_dir / "sound"

    def load_graphic(self, filename: str, parent: str = ".") -> pygame.Surface:
        path = self.graphics_dir / parent / filename
        return pygame.image.load(str(path)).convert_alpha()

    def load_sound(self, filename: str) -> pygame.mixer.Sound:
        path = self.sound_dir / filename
        return pygame.mixer.Sound(str(path))


class Snake:
    """Represents a snake in the game with movement and rendering logic."""

    max_time: int = 6

    def __init__(self, name: str, target_dir: str, asset_loader: AssetLoader) -> None:
        self.name: str = name
        self.active: bool = False

        # Initialize to placeholder values (set() will override)
        self.length: int = 2
        self.face: str = RIGHT
        self.direct: str = RIGHT
        self.head_ix: int = 0
        self.head_iy: int = 0
        self.pop: bool = True
        self.counter: int = 0
        self.alive: bool = True
        self.body: deque[tuple[int, int]] = deque(maxlen=ROWS * COLS)
        self.old_tail: tuple[int, int] = (0, 0)
        self.was_popped: bool = True

        # Assets loading
        self.head_up = asset_loader.load_graphic("head_up.png", target_dir)
        self.head_down = asset_loader.load_graphic("head_down.png", target_dir)
        self.head_left = asset_loader.load_graphic("head_left.png", target_dir)
        self.head_right = asset_loader.load_graphic("head_right.png", target_dir)

        self.body_horizontal = asset_loader.load_graphic(
            "body_horizontal.png", target_dir
        )
        self.body_vertical = asset_loader.load_graphic("body_vertical.png", target_dir)

        self.body_bl = asset_loader.load_graphic("body_bl.png", target_dir)
        self.body_tl = asset_loader.load_graphic("body_tl.png", target_dir)
        self.body_br = asset_loader.load_graphic("body_br.png", target_dir)
        self.body_tr = asset_loader.load_graphic("body_tr.png", target_dir)

        self.tail_up = asset_loader.load_graphic("tail_up.png", target_dir)
        self.tail_down = asset_loader.load_graphic("tail_down.png", target_dir)
        self.tail_left = asset_loader.load_graphic("tail_left.png", target_dir)
        self.tail_right = asset_loader.load_graphic("tail_right.png", target_dir)

        self.turn_sound = asset_loader.load_sound("turn.wav")
        self.eat_sound = asset_loader.load_sound("apple-crunch.wav")

    def reset(self, hx: int, hy: int, tx: int, ty: int, face: str, maxlen: int) -> None:
        """Resets snake parameters for a new round."""
        self.length = 2
        self.face = face
        self.direct = face
        self.head_ix = hx
        self.head_iy = hy
        self.pop = True
        self.counter = 0
        self.alive = True
        self.body = deque(((tx, ty),), maxlen=maxlen)
        self.old_tail = (tx, ty)
        self.was_popped = True

    def run_and_draw(self, surface: pygame.Surface, sound_enabled: bool) -> None:
        """Updates physics/movement ticks and draws the snake."""
        if self.counter // self.max_time:
            self._run(sound_enabled)
        self.counter += 1
        self.draw(surface)

    def draw(self, surface: pygame.Surface) -> None:
        """Renders the snake segments (head, body curves, tail) with smooth interpolation and corner filling."""
        t = self.counter / self.max_time
        body_list = list(self.body)

        # Get head direction vectors
        dx, dy = 0, 0
        if self.face == UP:
            dx, dy = 0, -1
        elif self.face == DOWN:
            dx, dy = 0, 1
        elif self.face == LEFT:
            dx, dy = -1, 0
        elif self.face == RIGHT:
            dx, dy = 1, 0

        # Interpolated head position
        head_rx = self.head_ix - (1.0 - t) * dx
        head_ry = self.head_iy - (1.0 - t) * dy

        # Grid coordinates for sprite shape calculations
        grid_x0, grid_y0 = self.head_ix, self.head_iy

        # Draw middle body segments
        for i, ((x1, y1), (x2, y2)) in enumerate(
            zip(body_list[: self.length - 1], body_list[1 : self.length])
        ):
            # Sprite shape calculation uses grid coordinates
            ends = {
                self.get_dir(x1, y1, grid_x0, grid_y0),
                self.get_dir(x1, y1, x2, y2),
            }
            grid_x0, grid_y0 = x1, y1

            # Interpolate position for rendering segment i
            end_x, end_y = x1, y1
            if i + 1 < len(body_list):
                start_x, start_y = body_list[i + 1]
            else:
                start_x, start_y = self.old_tail if self.was_popped else (end_x, end_y)

            rx = start_x + (end_x - start_x) * t
            ry = start_y + (end_y - start_y) * t

            if ends == {UP, DOWN}:
                surf2 = self.body_vertical
            elif ends == {UP, LEFT}:
                surf2 = self.body_tl
            elif ends == {UP, RIGHT}:
                surf2 = self.body_tr
            elif ends == {DOWN, LEFT}:
                surf2 = self.body_bl
            elif ends == {DOWN, RIGHT}:
                surf2 = self.body_br
            elif ends == {LEFT, RIGHT}:
                surf2 = self.body_horizontal
            else:
                raise RuntimeError(
                    f"Invalid Option to choose the image for snake body\n"
                    f"ends: {ends} | before: {grid_x0, grid_y0} | mid: {x1, y1} | after: {x2, y2}"
                )

            # Determine sliding segment sprite based on its movement direction
            dx_seg = end_x - start_x
            dy_seg = end_y - start_y
            if dx_seg != 0 and dy_seg == 0:
                slide_surf = self.body_horizontal
            elif dy_seg != 0 and dx_seg == 0:
                slide_surf = self.body_vertical
            else:
                slide_surf = surf2

            # If it's a corner, we blit a stationary filler corner at its target position
            # to fill the gap during the turning transition.
            if ends != {UP, DOWN} and ends != {LEFT, RIGHT}:
                surface.blit(surf2, surf2.get_rect(topleft=(x1 * BIT, y1 * BIT)))

            # Draw the sliding segment
            surface.blit(
                slide_surf, slide_surf.get_rect(topleft=(int(rx * BIT), int(ry * BIT)))
            )

        # Determine tail orientation and position
        if len(self.body) >= 2:
            tail_x, tail_y = body_list[-1]
            prev_x, prev_y = body_list[-2]
            f3 = self.get_dir(prev_x, prev_y, tail_x, tail_y)
        else:
            tail_x, tail_y = body_list[0]
            f3 = self.get_dir(grid_x0, grid_y0, tail_x, tail_y)

        if f3 == UP:
            surf3 = self.tail_up
        elif f3 == DOWN:
            surf3 = self.tail_down
        elif f3 == LEFT:
            surf3 = self.tail_left
        elif f3 == RIGHT:
            surf3 = self.tail_right
        else:
            raise RuntimeError(f"Invalid Tail Face Option: {f3}")

        # Interpolate tail position
        end_tail_x, end_tail_y = tail_x, tail_y
        start_tail_x, start_tail_y = (
            self.old_tail if self.was_popped else (end_tail_x, end_tail_y)
        )

        tail_rx = start_tail_x + (end_tail_x - start_tail_x) * t
        tail_ry = start_tail_y + (end_tail_y - start_tail_y) * t

        surface.blit(
            surf3, surf3.get_rect(topleft=(int(tail_rx * BIT), int(tail_ry * BIT)))
        )

        # Draw head segment
        if self.face == UP:
            surf1 = self.head_up
        elif self.face == DOWN:
            surf1 = self.head_down
        elif self.face == LEFT:
            surf1 = self.head_left
        elif self.face == RIGHT:
            surf1 = self.head_right
        else:
            raise RuntimeError(f"Invalid Head Face Option: {self.face}")
        surface.blit(
            surf1, surf1.get_rect(topleft=(int(head_rx * BIT), int(head_ry * BIT)))
        )

    @staticmethod
    def get_dir(xi: int, yi: int, xf: int, yf: int) -> str:
        """Determines orientation direction between two adjacent grid coordinates."""
        dx, dy = xf - xi, yf - yi
        if dx == 1 and dy == 0:
            return RIGHT
        elif dx == -1 and dy == 0:
            return LEFT
        elif dx == 0 and dy == -1:
            return UP
        elif dx == 0 and dy == 1:
            return DOWN
        else:
            raise RuntimeError(
                f"Invalid coordinates for snake body: ({xi},{yi}) to ({xf},{yf})"
            )

    def _run(self, sound_enabled: bool) -> None:
        self.counter %= self.max_time
        if self.face != self.direct:
            if sound_enabled:
                self.turn_sound.play()
        self.face = self.direct

        dx, dy = 0, 0
        if self.face == UP:
            dx, dy = 0, -1
        elif self.face == DOWN:
            dx, dy = 0, 1
        elif self.face == LEFT:
            dx, dy = -1, 0
        elif self.face == RIGHT:
            dx, dy = 1, 0

        self.body.appendleft((self.head_ix, self.head_iy))
        self.head_ix += dx
        self.head_iy += dy

        if self.pop:
            self.old_tail = self.body.pop()
            self.was_popped = True
        else:
            self.length += 1
            self.pop = True
            self.was_popped = False

    def eat(self, sound_enabled: bool) -> None:
        """Triggers growth and food crunch sound."""
        if self.active:
            self.pop = False
            if sound_enabled:
                self.eat_sound.play()

    def eat_self(self) -> bool:
        """Checks if snake's head has collided with its own body."""
        return self.onbody(self.head_ix, self.head_iy, check_head=False)

    def faceto(self, to: str) -> None:
        """Updates direct input ensuring 180-degree immediate turns are forbidden."""
        if (
            (self.face == UP and to != DOWN)
            or (self.face == DOWN and to != UP)
            or (self.face == LEFT and to != RIGHT)
            or (self.face == RIGHT and to != LEFT)
        ):
            self.direct = to

    def onbody(self, ix: int, iy: int, check_head: bool = True) -> bool:
        """Checks if a point overlaps with the snake body/head."""
        if check_head and ix == self.head_ix and iy == self.head_iy:
            return True
        return (ix, iy) in self.body

    def all(self) -> set[tuple[int, int]]:
        """Returns union of all coordinates occupied by the snake."""
        return set(self.body) | {(self.head_ix, self.head_iy)}

    def __repr__(self) -> str:
        return self.name


class Fruit:
    """Represents the collectible apple fruit with scale animations."""

    def __init__(self, asset_loader: AssetLoader) -> None:
        self.img = asset_loader.load_graphic("apple.png")
        self.loop: list[pygame.Surface] = [
            pygame.transform.rotozoom(self.img, 0.0, 0.75),
            pygame.transform.rotozoom(self.img, 0.0, 0.80),
            pygame.transform.rotozoom(self.img, 0.0, 0.85),
            pygame.transform.rotozoom(self.img, 0.0, 0.90),
            pygame.transform.rotozoom(self.img, 0.0, 0.95),
            self.img,
            pygame.transform.rotozoom(self.img, 0.0, 0.95),
            pygame.transform.rotozoom(self.img, 0.0, 0.90),
            pygame.transform.rotozoom(self.img, 0.0, 0.85),
            pygame.transform.rotozoom(self.img, 0.0, 0.80),
            pygame.transform.rotozoom(self.img, 0.0, 0.75),
        ]
        self.counter: float = 0.0
        self.ix: int = 0
        self.iy: int = 0

    def draw(self, surface: pygame.Surface) -> None:
        """Renders the fruit with scaling micro-animations."""
        self.counter = (self.counter + 0.2) % len(self.loop)
        n = int(self.counter)
        rect = self.loop[n].get_rect(
            center=(int(self.ix * BIT + BIT / 2), int(self.iy * BIT + BIT / 2))
        )
        surface.blit(self.loop[n], rect)

    def spawn(self, ix: int, iy: int) -> None:
        """Sets the fruit coordinate position."""
        self.ix = ix
        self.iy = iy


class Button:
    """Interactive GUI button."""

    def __init__(self, image: pygame.Surface, center: tuple[int, int]) -> None:
        self.img = image
        self.center = center

    def draw(self, surface: pygame.Surface) -> None:
        """Draws the button centered on its coordinates."""
        surface.blit(self.img, self.img.get_rect(center=self.center))

    def on_button(self, dx: float = 0.0, dy: float = 0.0) -> bool:
        """Checks if the mouse is hovering over the button."""
        cx, cy = self.center
        rect = self.img.get_rect(center=(int(cx + dx), int(cy + dy)))
        return bool(rect.collidepoint(pygame.mouse.get_pos()))

    def draw_zoom(self, surface: pygame.Surface, scale: float) -> None:
        """Draws the button scaled (for hover effect)."""
        new_img = pygame.transform.rotozoom(self.img, 0.0, scale)
        surface.blit(new_img, new_img.get_rect(center=self.center))


class Num:
    """Renders score values using modular PNG digit graphics."""

    width: int = 40
    height: int = 60

    def __init__(self, asset_loader: AssetLoader) -> None:
        self.val: int = 0
        self.digit_surfaces: list[pygame.Surface] = [
            asset_loader.load_graphic(f"{digit}.png", "num") for digit in range(10)
        ]

    def draw(self, surface: pygame.Surface, tx: float, ty: float) -> None:
        """Renders score numeric string by blitting cached digit surfaces side-by-side."""
        digits = str(abs(self.val))
        for i, char in enumerate(digits):
            digit_val = int(char)
            surf = self.digit_surfaces[digit_val]
            surface.blit(
                surf, surf.get_rect(topleft=(int(tx + self.width * i), int(ty)))
            )

    def increment(self) -> None:
        """Increments the numerical score value."""
        self.val += 1

    def reset(self) -> None:
        """Resets the numerical score value to zero."""
        self.val = 0


class GameEngine:
    """Manages global state, game loop, window setup, events, and sub-screen rendering."""

    def __init__(self) -> None:
        pygame.mixer.init()
        pygame.init()

        self.win: pygame.Surface = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Newton's Apple")
        self.screen: pygame.Surface = pygame.Surface((COLS * BIT, ROWS * BIT))
        self.clock: pygame.time.Clock = pygame.time.Clock()

        base_dir = Path(__file__).resolve().parent
        self.asset_loader = AssetLoader(base_dir)

        # Instantiate entities
        self.snake1: Snake = Snake("Blue", "snake-blue", self.asset_loader)
        self.snake2: Snake = Snake("Pink", "snake-pink", self.asset_loader)
        self.fruit: Fruit = Fruit(self.asset_loader)
        self.score: Num = Num(self.asset_loader)

        # Global properties
        self.game_state: GameState = GameState.MAIN_MENU
        self.sound_enabled: bool = False
        self.hover_state: str | None = None
        self.result_img: pygame.Surface | None = None

        # Sounds
        self.hover_sound = self.asset_loader.load_sound("hover.wav")
        self.click_sound = self.asset_loader.load_sound("click.wav")
        self.game_over_sound = self.asset_loader.load_sound("game-over.mp3")

        # Graphics
        self.title_img = self.asset_loader.load_graphic("title.png")
        self.blue_won_img = self.asset_loader.load_graphic("blue-won.png")
        self.pink_won_img = self.asset_loader.load_graphic("pink-won.png")
        self.draw_img = self.asset_loader.load_graphic("draw.png")
        self.game_over_img = self.asset_loader.load_graphic("game_over.png")
        self.settings_img = self.asset_loader.load_graphic("settings.png")
        self.score_img = self.asset_loader.load_graphic("score.png")

        # Buttons
        screen_mid_x = (BIT * COLS) // 2
        self.play_btn = Button(
            self.asset_loader.load_graphic("play.png"), (screen_mid_x, 240)
        )
        self.duel_btn = Button(
            self.asset_loader.load_graphic("duel.png"), (screen_mid_x, 310)
        )
        self.setting_btn = Button(
            self.asset_loader.load_graphic("settings.png"), (screen_mid_x, 380)
        )

        self.sound_enable_btn = Button(
            self.asset_loader.load_graphic("sound-enable.png"), (screen_mid_x, 180)
        )
        self.sound_disable_btn = Button(
            self.asset_loader.load_graphic("sound-disable.png"), (screen_mid_x, 180)
        )
        self.back_btn = Button(
            self.asset_loader.load_graphic("back.png"), (screen_mid_x, 450)
        )

        self.play_again_btn = Button(
            self.asset_loader.load_graphic("play_again.png"), (screen_mid_x, 320)
        )
        self.main_menu_btn = Button(
            self.asset_loader.load_graphic("main_menu.png"), (screen_mid_x, 400)
        )

        # Fonts
        self.font1 = pygame.font.SysFont("consolas", 25)
        self.font2 = pygame.font.SysFont("cambria", 48, bold=True)

    def play(self, duel: bool = False) -> None:
        """Starts a new game in either single or duel player mode."""
        self.snake1.reset(hx=2, hy=1, tx=1, ty=1, face=RIGHT, maxlen=ROWS * COLS)
        self.snake2.reset(
            hx=COLS - 3,
            hy=ROWS - 2,
            tx=COLS - 2,
            ty=ROWS - 2,
            face=LEFT,
            maxlen=ROWS * COLS,
        )
        self.score.reset()
        self.snake1.active = True
        self.snake2.active = duel
        self.fruit.spawn(*self.spawn())
        self.game_state = GameState.PLAY
        self.click()

    def on_snake(self, x: int, y: int) -> bool:
        """Checks if position coordinates are currently occupied by any active snake."""
        return self.snake1.onbody(x, y) or (
            self.snake2.onbody(x, y) if self.snake2.active else False
        )

    def spawn(self) -> tuple[int, int]:
        """Returns safe random coordinate indices to spawn a new fruit."""
        total = ROWS * COLS
        occupied = self.snake1.length + (
            self.snake2.length if self.snake2.active else 0
        )
        x, y = self.snake1.head_ix, self.snake1.head_iy
        if occupied < total // 2:
            while self.on_snake(x, y):
                x = random.randint(0, COLS - 1)
                y = random.randint(0, ROWS - 1)
        else:
            comb = {(ix, iy) for ix in range(COLS) for iy in range(ROWS)}
            occupied_set = self.snake1.all()
            if self.snake2.active:
                occupied_set = occupied_set | self.snake2.all()
            comb.difference_update(occupied_set)
            if comb:
                x, y = random.choice(list(comb))
            else:
                x, y = 0, 0
        return x, y

    def result(self) -> Union[Snake, bool, None]:
        """Determines if a game over condition or a winner in duel mode has been reached."""
        if self.snake2.active:
            head_collision = (
                self.snake1.head_ix == self.snake2.head_ix
                and self.snake1.head_iy == self.snake2.head_iy
            )
            neck_collision = (
                self.snake1.head_ix,
                self.snake1.head_iy,
            ) == self.snake2.body[0] and (
                self.snake2.head_ix,
                self.snake2.head_iy,
            ) == self.snake1.body[0]
            both_out_of_bounds = (
                self.snake1.head_ix not in range(COLS)
                or self.snake1.head_iy not in range(ROWS)
            ) and (
                self.snake2.head_ix not in range(COLS)
                or self.snake2.head_iy not in range(ROWS)
            )

            if head_collision or neck_collision or both_out_of_bounds:
                if self.snake1.length == self.snake2.length:
                    return False  # Draw
                return (
                    self.snake1
                    if self.snake1.length > self.snake2.length
                    else self.snake2
                )

            s2_lost = (
                self.snake2.eat_self()
                or self.snake1.onbody(
                    self.snake2.head_ix, self.snake2.head_iy, check_head=False
                )
                or self.snake2.head_ix not in range(COLS)
                or self.snake2.head_iy not in range(ROWS)
            )
            if s2_lost:
                return self.snake1

            s1_lost = (
                self.snake1.eat_self()
                or self.snake2.onbody(
                    self.snake1.head_ix, self.snake1.head_iy, check_head=False
                )
                or self.snake1.head_ix not in range(COLS)
                or self.snake1.head_iy not in range(ROWS)
            )
            if s1_lost:
                return self.snake2

            return None
        else:
            s1_lost = (
                self.snake1.onbody(
                    self.snake1.head_ix, self.snake1.head_iy, check_head=False
                )
                or self.snake1.head_ix not in range(COLS)
                or self.snake1.head_iy not in range(ROWS)
            )
            return True if s1_lost else None

    def is_game_over(self) -> None:
        """Transitions game state to END_SCREEN if result conditions are met."""
        res = self.result()
        if self.snake2.active:
            if isinstance(res, Snake):
                if res.name.lower() == "blue":
                    self.result_img = self.blue_won_img
                elif res.name.lower() == "pink":
                    self.result_img = self.pink_won_img
                else:
                    raise RuntimeError(
                        "[Winner is snake object but doesn't match any snake present]"
                    )
            elif res is False:
                self.result_img = self.draw_img
            else:
                return
        else:
            if res is True:
                self.result_img = self.game_over_img
            else:
                return

        if self.sound_enabled:
            self.game_over_sound.play()
        self.game_state = GameState.END_SCREEN

    def hover_in(self, by: str) -> None:
        """Plays transition button sound when mouse hover triggers."""
        if self.hover_state is None and self.sound_enabled:
            self.hover_sound.play()
            self.hover_state = by

    def hover_out(self, by: str) -> None:
        """Resets hover tracker when cursor moves away."""
        if self.hover_state == by:
            self.hover_state = None

    def click(self) -> None:
        """Plays immediate action button click sound."""
        if self.sound_enabled:
            self.click_sound.play()
        self.hover_state = None

    def draw_bg(self) -> None:
        """Fills grid using green checkered tiling pattern."""
        for r in range(ROWS):
            for c in range(COLS):
                color = GREEN1 if (r + c) % 2 else GREEN2
                pygame.draw.rect(self.screen, color, (c * BIT, r * BIT, BIT, BIT))

    def draw_layout(self) -> None:
        """Blits main gameplay grid board screen inside window margins."""
        pygame.draw.rect(
            self.win,
            GREEN3,
            (OFFSET_X - 5, OFFSET_Y - 5, COLS * BIT + 10, ROWS * BIT + 10),
        )
        self.win.blit(self.screen, self.screen.get_rect(topleft=(OFFSET_X, OFFSET_Y)))

    def draw_main_menu(self) -> None:
        """Renders Title screen and all main action menu buttons."""
        self.screen.fill(GREEN2)
        self.screen.blit(
            self.title_img, self.title_img.get_rect(midtop=((BIT * COLS) // 2, 30))
        )

        # Play Button
        if self.play_btn.on_button(OFFSET_X, OFFSET_Y):
            self.play_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("play_btn")
        else:
            self.play_btn.draw(self.screen)
            self.hover_out("play_btn")

        # Duel Button
        if self.duel_btn.on_button(OFFSET_X, OFFSET_Y):
            self.duel_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("duel_btn")
        else:
            self.duel_btn.draw(self.screen)
            self.hover_out("duel_btn")

        # Settings Button
        if self.setting_btn.on_button(OFFSET_X, OFFSET_Y):
            self.setting_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("setting_btn")
        else:
            self.setting_btn.draw(self.screen)
            self.hover_out("setting_btn")

    def draw_game_screen(self) -> None:
        """Renders fruit and snake sprites."""
        self.fruit.draw(self.screen)
        self.snake1.run_and_draw(self.screen, self.sound_enabled)
        if self.snake2.active:
            self.snake2.run_and_draw(self.screen, self.sound_enabled)

    def draw_end_screen(self) -> None:
        """Renders game-over score screen and replay triggers."""
        self.screen.fill(GREEN2)
        if self.result_img:
            self.screen.blit(
                self.result_img,
                self.result_img.get_rect(midtop=((BIT * COLS) // 2, 30)),
            )

        if not self.snake2.active:
            total_width = (
                self.score_img.get_width() + len(str(self.score.val)) * self.score.width
            )
            start_x = (COLS * BIT - total_width) / 2
            self.screen.blit(self.score_img, (int(start_x), 150))
            self.score.draw(self.screen, start_x + self.score_img.get_width(), 150)

        if self.play_again_btn.on_button(OFFSET_X, OFFSET_Y):
            self.play_again_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("play_again_btn")
        else:
            self.play_again_btn.draw(self.screen)
            self.hover_out("play_again_btn")

        if self.main_menu_btn.on_button(OFFSET_X, OFFSET_Y):
            self.main_menu_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("main_menu_btn")
        else:
            self.main_menu_btn.draw(self.screen)
            self.hover_out("main_menu_btn")

    def draw_settings(self) -> None:
        """Renders settings config panel (audio mute toggling)."""
        self.screen.fill(GREEN2)
        self.screen.blit(
            self.settings_img,
            self.settings_img.get_rect(center=((COLS * BIT) // 2, 40)),
        )

        sound_btn = (
            self.sound_enable_btn if self.sound_enabled else self.sound_disable_btn
        )
        if sound_btn.on_button(OFFSET_X, OFFSET_Y):
            sound_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("sound_btn")
        else:
            sound_btn.draw(self.screen)
            self.hover_out("sound_btn")

        if self.back_btn.on_button(OFFSET_X, OFFSET_Y):
            self.back_btn.draw_zoom(self.screen, 1.2)
            self.hover_in("back_btn")
        else:
            self.back_btn.draw(self.screen)
            self.hover_out("back_btn")

    def draw_tutorial(self) -> None:
        """Placeholder for rendering tutorial guidelines."""
        pass

    def run(self) -> None:
        """Main game runtime loop capturing state changes and keyboard events."""
        running = True
        while running:
            self.clock.tick(FPS)

            if self.game_state == GameState.PLAY:
                self.is_game_over()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_w:
                        self.snake1.faceto(UP)
                    elif event.key == pygame.K_s:
                        self.snake1.faceto(DOWN)
                    elif event.key == pygame.K_a:
                        self.snake1.faceto(LEFT)
                    elif event.key == pygame.K_d:
                        self.snake1.faceto(RIGHT)

                    if self.snake2.active:
                        if event.key == pygame.K_UP:
                            self.snake2.faceto(UP)
                        elif event.key == pygame.K_DOWN:
                            self.snake2.faceto(DOWN)
                        elif event.key == pygame.K_LEFT:
                            self.snake2.faceto(LEFT)
                        elif event.key == pygame.K_RIGHT:
                            self.snake2.faceto(RIGHT)

                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.game_state == GameState.END_SCREEN:
                        if self.play_again_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.play(self.snake2.active)
                        elif self.main_menu_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.game_state = GameState.MAIN_MENU
                            self.click()

                    elif self.game_state == GameState.MAIN_MENU:
                        if self.play_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.play()
                        elif self.duel_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.play(duel=True)
                        elif self.setting_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.click()
                            self.game_state = GameState.SETTINGS

                    elif self.game_state == GameState.SETTINGS:
                        sound_btn = (
                            self.sound_enable_btn
                            if self.sound_enabled
                            else self.sound_disable_btn
                        )
                        if sound_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.click()
                            self.sound_enabled = not self.sound_enabled
                        elif self.back_btn.on_button(OFFSET_X, OFFSET_Y):
                            self.click()
                            self.game_state = GameState.MAIN_MENU

            # Handle screen frame update and rendering
            self.win.fill(GREEN4)
            if self.game_state == GameState.PLAY:
                if (
                    self.snake1.head_ix == self.fruit.ix
                    and self.snake1.head_iy == self.fruit.iy
                ):
                    self.snake1.eat(self.sound_enabled)
                    self.score.increment()
                    self.fruit.spawn(*self.spawn())
                if (
                    self.snake2.active
                    and self.snake2.head_ix == self.fruit.ix
                    and self.snake2.head_iy == self.fruit.iy
                ):
                    self.snake2.eat(self.sound_enabled)
                    self.fruit.spawn(*self.spawn())
                self.draw_bg()
                self.draw_game_screen()
            elif self.game_state == GameState.MAIN_MENU:
                self.draw_main_menu()
            elif self.game_state == GameState.END_SCREEN:
                self.draw_end_screen()
            elif self.game_state == GameState.SETTINGS:
                self.draw_settings()
            elif self.game_state == GameState.TUTORIAL:
                self.draw_tutorial()

            self.draw_layout()
            pygame.display.update()

        pygame.quit()


def main() -> None:
    """Launches the Newton's Apple game engine."""
    engine = GameEngine()
    engine.run()


if __name__ == "__main__":
    main()
