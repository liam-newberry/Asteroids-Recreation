# File created by: Liam Newberry

# Library imports
import pygame as pg
# File imports
from helpers import *
from settings import *
from sprites import *

class Game:
    def __init__(self, screen:pg.Surface) -> None:
        self.make_instance_variables(screen)

    def add_score(self, points:int) -> None:
        new_score:int = self.score + points
        if (self.score // EXTRA_LIFE_POINT_THRESHOLD != new_score // EXTRA_LIFE_POINT_THRESHOLD and 
            self.player.lives < PLAYER_STARTING_LIVES): # extra life
            self.player.lives += 1
            SND_EXTRA_LIFE.play()

        self.score = new_score

    def draw(self) -> None:
        self.screen.fill(BLACK)

        for sprite_list in self.all_sprites:
            for sprite in list(sprite_list): sprite.draw()

        for i in range(0, self.player.lives): draw_image(self.screen, IMG_PLAYER_LIFE, (20 + i * 50, 80))

        draw_text(self.screen, str(self.score), 60, (20,5), font=FONT_BOLD)

        if self.over: draw_text(self.screen, *GAME_OVER_TEXT_ARGS, FONT_BOLD)

    def events(self) -> None:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.quit = True
                self.playing = False
                return
            elif event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
                self.pause()

    def game_over(self) -> None:
        self.over = True
        self.player.hyperspace = True
        self.collisions.clear()
        self.scheduler.push(GAME_OVER_DELAY, setattr, (self, "playing", False))

    def make_instance_variables(self, screen:pg.Surface) -> None:
        self.playing:bool = False
        self.quit:bool = False # the window was closed
        self.over:bool = False
        self.screen:pg.Surface = screen
        self.clock:FrameClock = FrameClock()
        self.scheduler:Scheduler = Scheduler()

        self.player:Player = Player(self)
        self.asteroids:list[Asteroid] = []
        self.invaders:list[Invader] = []
        self.player_bullets:list[Bullet] = []
        self.invader_bullets:list[Bullet] = []
        self.particles:list[Particle] = []
        self.all_sprites:list[list[Sprite]] = [[self.player], self.asteroids, self.invaders, 
                                               self.player_bullets, self.invader_bullets, self.particles]

        self.collisions:Collisions = Collisions(self)
        self.music:Music = Music(self.scheduler)
        self.score:int = 0
        self.current_wave:int = 0

    def next_wave(self) -> None: # is called from Asteroid.die()
        for _ in range(min(self.current_wave + ASTEROID_IN_FIRST_WAVE, ASTEROID_IN_WAVE_MAX)):
            self.asteroids.append(Asteroid(self, 0))

        self.current_wave += 1

    def pause(self, initial_escape:bool=True) -> None:
        overlay:pg.Surface = pg.Surface(GAME_SIZE, pg.SRCALPHA)
        overlay.fill(PAUSE_OVERLAY_RGBA)
        self.screen.blit(overlay, (0, 0))
        draw_text(self.screen, *PAUSE_HEADER_TEXT_ARGS)
        draw_text(self.screen, *PAUSE_SUBHEADER_TEXT_ARGS)
        pg.display.flip()

        pg.mixer.pause()

        pause_time:int = pg.time.get_ticks()

        while True:
            self.clock.tick(PAUSE_FPS)
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    self.quit = True
                    self.playing = False
                    return
                if event.type == pg.KEYUP and event.key == pg.K_ESCAPE:
                    if not initial_escape:
                        resume_time:int = self.resume()
                        if self.quit: return

                        self.scheduler.unpause(resume_time - pause_time)
                        pg.mixer.unpause()
                        return

                    initial_escape = False

    def resume(self) -> int:
        resume_helper:Resume = Resume(self)
        while resume_helper.running:
            self.clock.tick(FPS)
            resume_helper.events()
            resume_helper.update()
            resume_helper.draw()

        return resume_helper.resume_time

    def start(self) -> None: # runs until the game ends; self.quit says whether the window was closed
        self.player.spawn()
        self.scheduler.push(randint(*INVADER_DIFFICULTY_TABLE[0][1:3]),
                            lambda: self.invaders.append(Invader(self)))
        self.scheduler.push(PLAYER_RESPAWN_TIME, self.next_wave)

        self.playing = True
        while self.playing:
            self.clock.tick(FPS)
            self.events()
            self.update()
            self.draw()
            pg.display.flip() # not in self.draw() to help implement self.pause()

        pg.mixer.stop() # otherwise the invader's looping sound keeps playing after the game ends
        if not self.quit and self.score > 0: self.quit = not enter_name(self.screen, self.score)

    def update(self) -> None:
        for sprite_list in self.all_sprites:
            for sprite in list(sprite_list): sprite.update() # a copy, because sprites remove themselves from the list

        self.collisions.update()

        while self.scheduler.next_task_ready(): self.scheduler.pop()

def enter_name(screen:pg.Surface, score:int) -> bool: # returns False if the window was closed
    clock:FrameClock = FrameClock()
    name:str = ""

    while True:
        clock.tick(FPS)

        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False
            elif event.type == pg.KEYDOWN:
                if event.key == pg.K_ESCAPE:
                    return True
                elif event.key in (pg.K_RETURN, pg.K_KP_ENTER):
                    insert_score(name.strip() or SCORES_DEFAULT_NAME, score)
                    return True
                elif event.key == pg.K_BACKSPACE:
                    name = name[:-1]
                elif (len(name) < SCORES_NAME_MAX_LENGTH and event.unicode.isascii() and
                      (event.unicode.isalnum() or event.unicode == " ")):
                    name += event.unicode.upper()

        cursor:str = "_" if pg.time.get_ticks() // 500 % 2 == 0 else " "

        screen.fill(BLACK)
        draw_text(screen, "GAME OVER", 100, (GAME_CENTER[0], 180), "midtop", FONT_BOLD)
        draw_text(screen, f"YOUR SCORE  {score}", 50, (GAME_CENTER[0], 330), "midtop")
        draw_text(screen, "ENTER YOUR NAME", 40, (GAME_CENTER[0], 420), "midtop")
        draw_text(screen, name + cursor, 60, (GAME_CENTER[0], 480), "midtop", FONT_BOLD)
        draw_text(screen, "ENTER TO SAVE     ESC TO SKIP", 30, (GAME_CENTER[0], HEIGHT - 80), "midtop")
        pg.display.flip()

class Scores:
    def __init__(self, screen:pg.Surface) -> None:
        self.make_instance_variables(screen)

    def draw(self) -> None:
        self.screen.fill(BLACK)

        if not self.scores: draw_text(self.screen, "NO SCORES YET", 40, (GAME_CENTER[0], 300), "midtop")

        for i, entry in enumerate(self.current_scores):
            height:int = 200 + i * 50

            draw_text(self.screen, str(self.current_index + i + 1), 30, (200, height), "topright")
            draw_text(self.screen, str(entry.score), 30, (GAME_CENTER[0]- 10, height), "topright")
            draw_text(self.screen, entry.name, 30, (GAME_CENTER[0] + 10, height))

        for button in self.buttons.values(): button.draw()

        pg.display.flip()

    def events(self) -> None:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                self.quit = True
                self.running = False
                break

            elif event.type == pg.MOUSEBUTTONUP:
                for button in self.buttons.values(): button.update()

            elif event.type == pg.KEYUP:
                if event.key == pg.K_ESCAPE:
                    self.running = False
                    break
                elif event.key in (pg.K_LEFT, pg.K_a) and not self.buttons["previous"].get_hidden():
                    self.buttons["previous"].execute()
                elif event.key in (pg.K_RIGHT, pg.K_d) and not self.buttons["next"].get_hidden():
                    self.buttons["next"].execute()

        return self.running

    def make_instance_variables(self, screen:pg.Surface) -> None:
        self.screen:pg.Surface = screen
        self.running:bool = True
        self.quit:bool = False

        self.scores:list[ScoreEntry] = load_scores()
        self.scores_length:int = len(self.scores)
        self.current_index:int = 0
        self.current_scores:tuple[ScoreEntry] = tuple(self.scores[self.current_index:self.current_index + SCORES_PER_PAGE])

        self.buttons:dict[str,Button] = {"previous":Button(self.screen, (self.previous_page,()),
                                                           *get_image(IMG_ARROW_LEFT, (200,700))),
                                         "next":Button(self.screen, (self.next_page, ()),
                                                       *get_image(IMG_ARROW_RIGHT, (800,700), "topright")),
                                         "back":Button(self.screen, (setattr, (self, "running", False)),
                                                       *get_text("BACK", 50, (40,20), font=FONT_BOLD))}

    def next_page(self) -> None:
        if self.current_index == 0: self.buttons["previous"].show()
        self.current_index += SCORES_PER_PAGE
        self.current_scores = tuple(self.scores[self.current_index:self.current_index + SCORES_PER_PAGE])
        if self.scores_length - self.current_index <= SCORES_PER_PAGE: self.buttons["next"].hide()

    def previous_page(self) -> None:
        if self.scores_length - self.current_index <= SCORES_PER_PAGE: self.buttons["next"].show()
        self.current_index -= SCORES_PER_PAGE
        self.current_scores = tuple(self.scores[self.current_index:self.current_index + SCORES_PER_PAGE])
        if self.current_index == 0: self.buttons["previous"].hide()

    def start(self) -> bool:
        if self.scores_length <= SCORES_PER_PAGE: self.buttons["next"].hide()
        self.buttons["previous"].hide()

        clock:FrameClock = FrameClock()
        while self.events():
            clock.tick(FPS) # without this the screen redraws as fast as the computer can and uses a full core
            self.draw()

        return not self.quit

class Title:
    def __init__(self, screen:pg.Surface) -> None:
        self.make_instance_variables(screen)

    def draw(self) -> None:
        self.screen.fill(BLACK)

        for asteroid in self.asteroids: asteroid.draw()

        draw_image(self.screen, IMG_TITLE, GAME_CENTER, align="midbottom")
        for button in self.buttons: button.draw()
        draw_text(self.screen, "Made by Liam Newberry — inspired by Atari's Asteroids (1979)", 25, (GAME_CENTER[0], HEIGHT - 25), "midbottom", FONT_BOLD)

        pg.display.flip()

    def events(self) -> bool:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                self.running = False
            elif event.type == pg.MOUSEBUTTONUP:
                for button in self.buttons: button.update()

        return self.running

    def make_instance_variables(self, screen:pg.Surface) -> None:
        self.screen:pg.Surface = screen
        self.clock:FrameClock = FrameClock()
        self.running:bool = True
        self.asteroids:list[Asteroid] = []

        def play() -> None:
            game:Game = Game(self.screen)
            game.start()
            if game.quit: self.running = False # otherwise go back to the title screen

        def view_scores() -> None:
            self.running = Scores(self.screen).start()

        self.buttons:tuple[Button] = (Button(self.screen, (play,()), 
                                             *get_text("Play", 60, (GAME_CENTER[0], 450), "center")),
                                      Button(self.screen, (view_scores,()), 
                                             *get_text("View Scores", 60, (GAME_CENTER[0], 520), "center")))

    def spawn_asteroids(self) -> None:
        for size, count in enumerate(TITLE_ASTEROID_COUNTS):
            for _ in range(count):
                asteroid:Asteroid = Asteroid(self, size)
                asteroid.random_spawn()
                self.asteroids.append(asteroid)

    def start(self) -> None:
        self.spawn_asteroids()

        while self.events():
            self.clock.tick(TITLE_FPS)
            self.update()
            self.draw()

    def update(self) -> None:
        for asteroid in self.asteroids: asteroid.update()

def main() -> None:
    pg.init()
    pg.mixer.init()
    pg.mixer.set_num_channels(SND_CHANNELS)
    pg.display.set_caption(TITLE)
    pg.display.set_icon(IMG_ICON)

    create_scores_db()

    try: Title(pg.display.set_mode(GAME_SIZE)).start()
    except KeyboardInterrupt: print("\nRun terminated: KeyboardInterrupt")

    pg.quit()
    pg.mixer.quit()

if __name__ == "__main__": 
    main()