# File created by: Liam Newberry

# Library imports
from functools import lru_cache
import heapq
import itertools
from math import cos, hypot, radians, sin
import pygame as pg
from random import randint
import sqlite3 as sql
import time
from typing import Callable
# File imports
from settings import *

class Button:
    def __init__(self, screen:pg.Surface, button_function:tuple[Callable,tuple], 
                 surface:pg.Surface, rect:pg.Rect) -> None:
        self.screen:pg.Surface = screen
        self.button_function:Callable = lambda: button_function[0](*button_function[1])
        self.surface:pg.Surface = surface
        self.rect:pg.Rect = rect

        self.hidden:bool = False

    def draw(self) -> None: 
        if not self.hidden: self.screen.blit(self.surface, self.rect)

    def execute(self) -> None: self.button_function()

    def get_hidden(self) -> bool: return self.hidden

    def hide(self) -> None: self.hidden = True

    def show(self) -> None: self.hidden = False

    def update(self) -> None:
        if not self.hidden and self.rect.collidepoint(pg.mouse.get_pos()): 
            self.execute()

class Collisions:
    class CollisionCheck:
        def __init__(self, dominant_sprites:tuple[list], secondary_sprites:tuple[list]) -> None:
            self.dominant_sprites:tuple[list] = dominant_sprites
            self.secondary_sprites:tuple[list] = secondary_sprites

        def check_sprite_collision(self, sprite1:object, sprite2:object) -> bool:
            return hypot(sprite1.x - sprite2.x, sprite1.y - sprite2.y) < sprite1.radius + sprite2.radius
        
        def execute_sprite_collisions(self) -> None:
            remaining_secondary:list = sum(self.secondary_sprites, []) # so a secondary_sprite.die() is not called twice on the same sprite

            for dominant_sprite in sum(self.dominant_sprites, []):
                for secondary_sprite in list(remaining_secondary): # safe for using remaining_secondary.remove()
                    if self.check_sprite_collision(dominant_sprite, secondary_sprite):
                        dominant_sprite.die()
                        secondary_sprite.die()
                        remaining_secondary.remove(secondary_sprite)
                        break

    def __init__(self, game) -> None:
        self.game = game
        self.collision_checks:list[Collisions.CollisionCheck] = [
            Collisions.CollisionCheck((self.game.asteroids,), (self.game.invader_bullets, self.game.invaders)),
            Collisions.CollisionCheck((self.game.asteroids, self.game.invaders), (self.game.player_bullets,))]
        self.player_check:Collisions.CollisionCheck = Collisions.CollisionCheck(
            (self.game.asteroids, self.game.invaders, self.game.invader_bullets), ([self.game.player],))

    def clear(self) -> None:
        self.collision_checks.clear()
        self.player_check = None

    def update(self) -> None:
        for collision_check in self.collision_checks:
            collision_check.execute_sprite_collisions()

        # the player cannot be hit while respawning, blinking after a respawn, or in hyperspace
        player = self.game.player
        if self.player_check is not None and not (player.hyperspace or player.immunity):
            self.player_check.execute_sprite_collisions()

class FrameClock:
    """Holds the game at a steady frame rate.

    pygame's Clock.tick can oversleep by several milliseconds (about 46 FPS when asked for 60 on some
    machines), and since everything moves a fixed amount per frame the whole game would run slow.
    This sleeps for most of each frame and waits out the last two milliseconds, so it stays on time
    while using almost no CPU.
    """
    SPIN_TIME:float = 0.002

    def __init__(self) -> None:
        self.next_frame:float = time.perf_counter()

    def tick(self, fps:int) -> None:
        step:float = 1 / fps
        self.next_frame += step

        now:float = time.perf_counter()
        if now - self.next_frame > 3 * step: self.next_frame = now # far behind, e.g. after a pause: don't catch up

        sleep_time:float = self.next_frame - now - self.SPIN_TIME
        if sleep_time > 0: time.sleep(sleep_time)
        while time.perf_counter() < self.next_frame: pass

class Music:
    def __init__(self, scheduler) -> None:
        self.scheduler:Scheduler = scheduler
        self.interval:int = MUSIC_INTERVAL_START
        self.current_beat:int = 0
        self.beats:tuple[pg.mixer.Sound,pg.mixer.Sound] = (SND_BEAT1, SND_BEAT2)

        self.scheduler.push(PLAYER_RESPAWN_TIME, self.play)

    def play(self) -> None:
        self.beats[self.current_beat].play()
        if self.interval > MUSIC_INTERVAL_MINIMUM: self.interval -= MUSIC_INTERVAL_DECREASE
        self.current_beat = (self.current_beat + 1) % 2
        self.scheduler.push(self.interval, self.play)

class Resume:
    def __init__(self, game):
        self.game = game
        self.running:bool = True
        self.scheduler:Scheduler = Scheduler()                
        self.current_number:int = 3
        self.resume_time:int = -1

        def decrement_current_number() -> None: self.current_number -= 1
        self.scheduler.push(1 * PAUSE_COUNTDOWN_INTERVAL, decrement_current_number)
        self.scheduler.push(2 * PAUSE_COUNTDOWN_INTERVAL, decrement_current_number)

        self.scheduler.push(3 * PAUSE_COUNTDOWN_INTERVAL, self.stop_running)

    def draw(self) -> None:
        self.game.draw()
        draw_text(self.game.screen, str(self.current_number), *PAUSE_COUNTDOWN_TEXT_ARGS)
        pg.display.flip()

    def events(self) -> bool:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.game.quit = True
                self.game.playing = False
                self.running = False
                break

            elif event.type == pg.KEYUP and event.key == pg.K_ESCAPE: 
                self.stop_running()
                self.game.draw()
                self.game.pause(initial_escape=False)
                break

        return self.running

    def stop_running(self) -> None:
        self.running = False
        self.resume_time = pg.time.get_ticks()

    def update(self) -> None:
        while self.scheduler.next_task_ready(): self.scheduler.pop()

class Scheduler:
    def __init__(self) -> None:
        self.heap:list[list] = []
        self.counter:itertools.count[int] = itertools.count()

    def next_task_ready(self) -> bool:
        return bool(self.heap) and self.heap[0][0] <= pg.time.get_ticks()

    def pop(self) -> None:
        _, _, function, args = heapq.heappop(self.heap)
        function(*args)

    def push(self, time:int, function:Callable, args:tuple=()) -> None:
        heapq.heappush(self.heap, [time + pg.time.get_ticks(), next(self.counter), function, args])       

    def unpause(self, pause_duration:int) -> None:
        self.heap = [[entry[0] + pause_duration, *entry[1:]] for entry in self.heap]  

class ScoreEntry:
    def __init__(self, name:str, score:int):
        self.name:str = name
        self.score:int = score

def create_scores_db() -> None:
    connection:sql.Connection = sql.connect(SCORES_PATH)
    cursor:sql.Cursor = connection.cursor()

    cursor.execute(SCORES_FILE_CREATE_COMMAND)

    connection.commit()
    connection.close()

def draw_image(screen:pg.Surface, image:pg.Surface, coords:tuple[int], align:str="topleft") -> None:
    screen.blit(*get_image(image, coords, align))

def draw_text(screen:pg.Surface, text:str, size:int, coords:tuple[int], 
              align:str="topleft", font:str=FONT_REGULAR) -> None:
    screen.blit(*get_text(text, size, coords, align, font))

def get_image(image:pg.Surface, coords:tuple[int], align:str="topleft") -> tuple[pg.Surface,pg.Rect]:
    rect:pg.Rect = image.get_rect()
    setattr(rect, align, coords)

    return image, rect

@lru_cache(maxsize=None)
def get_font(font:str, size:int) -> pg.font.Font:
    return pg.font.Font(font, size) # loading a font reads the file, so each one is only loaded once

@lru_cache(maxsize=256)
def render_text(text:str, size:int, font:str) -> pg.Surface:
    return get_font(font, size).render(text, True, WHITE) # the score text only changes when points are scored

def get_text(text:str, size:int, coords:tuple[int], align:str="topleft",
             font:str=FONT_REGULAR) -> tuple[pg.Surface,pg.Rect]:
    text_surface:pg.Surface = render_text(text, size, font)
    rect:pg.Rect = text_surface.get_rect()
    setattr(rect, align, coords)

    return text_surface, rect

def insert_score(name:str, score:int) -> None:
    connection:sql.Connection = sql.connect(SCORES_PATH)
    connection.execute(SCORES_INSERT_COMMAND, (name, score))
    connection.commit()
    connection.close()

def load_scores() -> list[ScoreEntry]:
    connection:sql.Connection = sql.connect(SCORES_PATH)
    cursor:sql.Cursor = connection.cursor()

    cursor.execute(SCORES_LOAD_COMMAND)

    rows:list[str,int] = cursor.fetchall()
    connection.close()

    return [ScoreEntry(*row) for row in rows]

def polar_to_cartesian(angle:float, radius:float) -> tuple[float, float]:
    angle_radians:float = radians(angle - 90)
    return -cos(angle_radians) * radius, sin(angle_radians) * radius

def random_angle() -> int: return randint(0,359)

def random_sign() -> int: return -1 if randint(0,1) else 1

def safe_remove(item:object, item_list:list) -> None:
    if item in item_list: item_list.remove(item)
