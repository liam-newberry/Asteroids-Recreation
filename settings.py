# File created by: Liam Newberry
AUDIO_ON:bool = False or True# del
# Library imports
import os
import pygame as pg

# Folder
GAME_FOLDER:str =  os.path.dirname(os.path.abspath(__file__))

FONT_FOLDER:str =  os.path.join(GAME_FOLDER, "fonts")
IMAGE_FOLDER:str = os.path.join(GAME_FOLDER, "images")
SOUND_FOLDER:str = os.path.join(GAME_FOLDER, "sounds")

# Helper functions
def load_image(filename:str, colorkey:tuple[int,int,int] = None) -> pg.Surface:
    image:pg.Surface = pg.image.load(os.path.join(IMAGE_FOLDER, filename)).convert()
    if colorkey is not None: image.set_colorkey(colorkey)
    return image

def load_sound(filename:str, volume:float=1.0) -> pg.mixer.Sound:
    sound:pg.mixer.Sound = pg.mixer.Sound(os.path.join(SOUND_FOLDER, filename))
    sound.set_volume(volume * int(AUDIO_ON))
    return sound

# Colors
BLACK:tuple[int,int,int] = (0,0,0)
GREEN:tuple[int,int,int] = (0,255,0)
WHITE:tuple[int,int,int] = (255,255,255)

# General
TITLE:str = "Asteroids"

WIDTH:int =                  1000
HEIGHT:int =                 800
GAME_SIZE:tuple[int,int] =   (WIDTH, HEIGHT)
GAME_CENTER:tuple[int,int] = (WIDTH // 2, HEIGHT // 2)

FPS:int = 60

# Font
FONT_REGULAR:str = os.path.join(FONT_FOLDER, "hyperspace.ttf")
FONT_BOLD:str =    os.path.join(FONT_FOLDER, "hyperspace_bold.ttf")

# Images
pg.init()
pg.display.set_mode(GAME_SIZE)

IMG_ARROW_LEFT:pg.Surface =       load_image("arrow_left.png")
IMG_ARROW_LEFT = pg.transform.scale(IMG_ARROW_LEFT, (50, 50)) # del later
IMG_ARROW_RIGHT:pg.Surface =      pg.transform.flip(IMG_ARROW_LEFT, True, False)
IMG_ASTEROID_LARGE1:pg.Surface =  load_image("asteroid_large1.png", BLACK)
IMG_ASTEROID_LARGE2:pg.Surface =  load_image("asteroid_large2.png", BLACK)
IMG_ASTEROID_LARGE3:pg.Surface =  load_image("asteroid_large3.png", BLACK)
IMG_ASTEROID_LARGE4:pg.Surface =  load_image("asteroid_large4.png", BLACK)
IMG_ASTEROID_MEDIUM1:pg.Surface = load_image("asteroid_medium1.png", BLACK)
IMG_ASTEROID_MEDIUM2:pg.Surface = load_image("asteroid_medium2.png", BLACK)
IMG_ASTEROID_MEDIUM3:pg.Surface = load_image("asteroid_medium3.png", BLACK)
IMG_ASTEROID_MEDIUM4:pg.Surface = load_image("asteroid_medium4.png", BLACK)
IMG_ASTEROID_SMALL1:pg.Surface =  load_image("asteroid_small1.png", BLACK)
IMG_ASTEROID_SMALL2:pg.Surface =  load_image("asteroid_small2.png", BLACK)
IMG_ASTEROID_SMALL3:pg.Surface =  load_image("asteroid_small3.png", BLACK)
IMG_ASTEROID_SMALL4:pg.Surface =  load_image("asteroid_small4.png", BLACK)
IMG_BULLET:pg.Surface =           load_image("bullet.png")
IMG_ICON:pg.Surface =             load_image("icon.png", GREEN)
IMG_INVADER_LARGE:pg.Surface =    load_image("invader_large.png", BLACK)
IMG_INVADER_SMALL:pg.Surface =    load_image("invader_small.png", BLACK)
IMG_PARTICLE_LARGE:pg.Surface =   load_image("particle_large.png")
IMG_PARTICLE_SMALL:pg.Surface =   IMG_BULLET
IMG_PLAYER:pg.Surface =           load_image("player.png", BLACK)
IMG_PLAYER_LIFE:pg.Surface =      load_image("player_life.png", BLACK)
IMG_THRUSTING:pg.Surface =        load_image("thrusting.png", BLACK)
IMG_TITLE:pg.Surface =            load_image("title.png", BLACK)

# Sounds
SND_CHANNELS:int = 32

SND_BANG_LARGE:pg.mixer.Sound =    load_sound("bang_large.wav")
SND_BANG_MEDIUM:pg.mixer.Sound =   load_sound("bang_medium.wav")
SND_BANG_SMALL:pg.mixer.Sound =    load_sound("bang_small.wav")
SND_BEAT1:pg.mixer.Sound =         load_sound("beat1.wav")
SND_BEAT2:pg.mixer.Sound =         load_sound("beat2.wav")
SND_EXTRA_LIFE:pg.mixer.Sound =    load_sound("extra_life.wav")
SND_GUNFIRE:pg.mixer.Sound =       load_sound("gunfire.wav",       .4)
SND_INVADER_LARGE:pg.mixer.Sound = load_sound("invader_large.wav", .2)
SND_INVADER_SMALL:pg.mixer.Sound = load_sound("invader_small.wav", .2)
SND_THRUST:pg.mixer.Sound =        load_sound("thrust.wav",        .8)

# Game
EXTRA_LIFE_POINT_THRESHOLD:int = 10000

PAUSE_FPS:int =                             10
PAUSE_OVERLAY_COLOR:int =                   0
PAUSE_OVERLAY_ALPHA:int =                   120
PAUSE_OVERLAY_RGBA:tuple[int,int,int,int] = (PAUSE_OVERLAY_COLOR,) * 3 + (PAUSE_OVERLAY_ALPHA,)
PAUSE_HEADER_TEXT_ARGS:tuple =              ("PAUSED", 120, GAME_CENTER, "midbottom")
PAUSE_SUBHEADER_TEXT_ARGS:tuple =           ("PRESS ESC TO RESUME", 40, GAME_CENTER, "midtop")
PAUSE_COUNTDOWN_INTERVAL:int =              1000
PAUSE_COUNTDOWN_TEXT_ARGS:tuple =           (120, GAME_CENTER, "center")

MUSIC_INTERVAL_START:int =    1000
MUSIC_INTERVAL_DECREASE:int = 5
MUSIC_INTERVAL_MINIMUM:int =  200

# Scores
SCORES_PER_PAGE:int = 10

SCORES_PATH:str =                "scores.db"
SCORES_FILE_CREATE_COMMAND:str = "CREATE TABLE IF NOT EXISTS scores (name TEXT, score INTEGER NOT NULL)"
SCORES_LOAD_COMMAND:str =        "SELECT name, score FROM scores"
SCORES_DELETE_COMMAND:str =      "DELETE FROM scores"
SCORES_INSERT_COMMAND:str =      "INSERT INTO scores (name, score) VALUES (?, ?)"

# Title
TITLE_FPS:int =                            FPS
TITLE_ASTEROID_COUNTS:tuple[int,int,int] = (2, 2, 2)

# Asteroids; sizes: large:0, medium:1, small:2
ASTEROID_IN_FIRST_WAVE:int = 3
ASTEROID_IN_WAVE_MAX:int =   9

ASTEROID_IMAGES:tuple[tuple[pg.Surface]] =        ((IMG_ASTEROID_LARGE1, IMG_ASTEROID_LARGE2, IMG_ASTEROID_LARGE3, IMG_ASTEROID_LARGE4),
                                                   (IMG_ASTEROID_MEDIUM1, IMG_ASTEROID_MEDIUM2, IMG_ASTEROID_MEDIUM3, IMG_ASTEROID_MEDIUM4),
                                                   (IMG_ASTEROID_SMALL1, IMG_ASTEROID_SMALL2, IMG_ASTEROID_SMALL3, IMG_ASTEROID_SMALL4))
ASTEROID_SOUNDS:tuple[pg.mixer.Sound] =           (SND_BANG_LARGE, SND_BANG_MEDIUM, SND_BANG_SMALL)
ASTEROID_RADIUSES:tuple[float] =                  (65, 46, 26.5)
ASTEROID_DIAMETERS:tuple[float] =                 tuple(radius * 2 for radius in ASTEROID_RADIUSES)
ASTEROID_BOUND_BOOSTS:tuple[int] =                ASTEROID_RADIUSES
ASTEROID_SPEED_RANGES:tuple[tuple[float]] =       ((2,3), (3,4), (4,5))
ASTEROID_POINT_REWARDS:tuple[int] =               (20, 50, 100)

# Bullet
BULLET_RADIUS:float =      3.5
BULLET_DIAMETER:int =      BULLET_RADIUS * 2
BULLET_BOUND_BOOST:int =   BULLET_RADIUS
BULLET_SPEED:float =       15.0
BULLET_LIFETIME:int =      750

# Invader; sizes: large:0, small:1
INVADER_IMAGES:tuple[pg.Surface] =         (IMG_INVADER_LARGE, IMG_INVADER_SMALL)
INVADER_SOUNDS:tuple[pg.mixer.Sound] =     (SND_INVADER_LARGE, SND_INVADER_SMALL)
INVADER_RADIUSES:tuple[int] =              (37, 27)
INVADER_Y_RANGE:tuple[float] =             (HEIGHT * .2, HEIGHT * .8)
INVADER_BULLET_POSITION_BOOST:tuple[int] = (20, 20)
INVADER_SPEEDS:tuple[float] =              (2.5, 3.5)
INVADER_POINT_REWARDS:tuple[int] =         (200, 1000)
INVADER_FIRE_COOLDOWN:int =                1250
INVADER_UPDATE_Y_VEL_TIMES:tuple[int] =    (200, 1500)
INVADER_DIFFICULTY_TABLE:tuple[tuple] =    ((0,     20000, 25000, 1), # format is score threshold, spawn interval thresholds (lower, upper), odds of large invader (otherwise small)
                                            (10000, 18000, 22000, .7),
                                            (20000, 15000, 20000, .5),
                                            (35000, 12000, 16000, .3),
                                            (60000, 10000, 14000, .15))
INVADER_SMALL_INACCURACY:int =             lambda wave: max(10, 40 - 2 * wave)

# Particle; sizes: large:0, small:1
PARTICLE_SIZES:tuple[int] =                (0, 1)
PARTICLE_IMAGES:tuple[pg.Surface] =        (IMG_PARTICLE_LARGE, IMG_PARTICLE_SMALL)
PARTICLE_SPEED_RANGE:tuple[int] =          (2, 3)
PARTICLE_MINIMUM_LIFETIME:int =            900
PARTICLE_LIFETIME_INCREMENT:int =          100
PARTICLE_PLAYER_DEATH_AMOUNTS:tuple[int] = (4, 5)

# Player
PLAYER_RADIUS:int =                25
PLAYER_DIAMETER:int =              PLAYER_RADIUS * 2
PLAYER_BOUND_BOOST:int =           PLAYER_RADIUS
PLAYER_MAX_SPEED:float =           12.5
PLAYER_ACCELERATION:float =        .2
PLAYER_FRICTION:float =            -.015
PLAYER_ROTATION_SPEED:int =        5
PLAYER_BULLET_POSITION_BOOST:int = PLAYER_DIAMETER

PLAYER_STARTING_LIVES:int =        3
PLAYER_RESPAWN_TIME:int =          2000
PLAYER_IMMUNITY_TIME:int =         1500
PLAYER_IMMUNITY_BLINK_TIME:int =   100
PLAYER_IMMUNITY_BLINKS:int =       int(PLAYER_IMMUNITY_TIME / PLAYER_IMMUNITY_BLINK_TIME)
PLAYER_FIRE_COOLDOWN:int =         200
PLAYER_HYPERSPACE_TIME:int =       500
PLAYER_HYPERSPACE_COOLDOWN:int =   500
PLAYER_DEATH_PARTICLES_LARGE:int = 4
PLAYER_DEATH_PARTICLES_SMALL:int = 5