# File created by: Liam Newberry

# Library imports
from abc import ABC, abstractmethod
from bisect import bisect_right
from math import atan2, degrees
import pygame as pg
from random import choice, randint, uniform
# File imports
from helpers import *
from settings import *

class Sprite(ABC):
    def __init__(self, game, image:pg.Surface, radius:float, coords:tuple[int,int]=(0,0), 
                 args:tuple=()) -> None:
        self.make_instance_variables(game, image, radius, coords, args)

    def check_bounds(self, distance_boost:int=0):
        if self.x - distance_boost > WIDTH: self.x = -distance_boost
        elif self.x + distance_boost < 0: self.x = WIDTH + distance_boost
        if self.y - distance_boost > HEIGHT: self.y = -distance_boost
        elif self.y + distance_boost < 0: self.y = HEIGHT + distance_boost

    @abstractmethod
    def die(self) -> None: pass

    def draw(self) -> None:
        draw_image(self.game.screen, self.image, (self.x, self.y), align="center")

    def make_instance_variables(self, game, image:pg.Surface, radius:int, coords:tuple[int,int], 
                                _:None=None) -> None:
        self.game = game

        self.image:pg.Surface = image.copy()

        self.x:float = coords[0]
        self.y:float = coords[1]
        self.x_vel:float = 0
        self.y_vel:float = 0
        self.radius:float = radius

    def rotate_image(self, degrees:int, original_image:pg.Surface) -> None:
        self.angle = (self.angle + degrees) % 360
        self.image = pg.transform.rotate(original_image.copy(), self.angle)

    def update(self) -> None:
        self.x += self.x_vel
        self.y += self.y_vel

        self.check_bounds()

class Asteroid(Sprite): # sizes: large:0, medium:1, small:2
    def __init__(self, game, size:int, coords:tuple[int,int]=(0,0)) -> None:
        super().__init__(game, choice(ASTEROID_IMAGES[size]), 
                         ASTEROID_RADIUSES[size], coords, args=(size,))

    def check_bounds(self) -> None:
        super().check_bounds(ASTEROID_BOUND_BOOSTS[self.size])

    def die(self) -> None:
        safe_remove(self, self.game.asteroids)

        if self.size != 2:
            for _ in range(2): 
                self.game.asteroids.append(Asteroid(self.game, self.size + 1, (self.x, self.y)))
        else:
            if not self.game.asteroids: self.game.next_wave()

        self.game.add_score(ASTEROID_POINT_REWARDS[self.size])
        ASTEROID_SOUNDS[self.size].play()

    def make_instance_variables(self, game, image:pg.Surface, radius:float, 
                                coords:tuple[int,int], args:tuple[int]) -> None:
        super().make_instance_variables(game, image, radius, coords)

        self.size:int = args[0]

        while not (self.x_vel and self.y_vel):
            self.x_vel, self.y_vel = polar_to_cartesian(random_angle(),
                                                        uniform(*ASTEROID_SPEED_RANGES[self.size]))

        if self.size == 0: self.random_spawn()

    def random_spawn(self) -> None:
        side:int = randint(1,4)
        if side <= 2: # top or bottom
            self.x = uniform(-self.radius, WIDTH + self.radius)
            self.y = -self.radius if side == 1 else HEIGHT + self.radius
        else: # left or right
            self.x = -self.radius if side == 3 else WIDTH + self.radius
            self.y = uniform(-self.radius, HEIGHT + self.radius)

class Bullet(Sprite):
    def __init__(self, owner:Sprite) -> None:
        super().__init__(owner.game, IMG_BULLET, BULLET_RADIUS, args=(owner,))

        SND_GUNFIRE.play()
        self.game.scheduler.push(BULLET_LIFETIME, self.die)

    def check_bounds(self) -> None:
        super().check_bounds(BULLET_BOUND_BOOST)

    def die(self) -> None:
        safe_remove(self, self.game.player_bullets if self.owner_type == Player else self.game.invader_bullets)

    def make_instance_variables(self, game, image:pg.Surface, radius:int, 
                                coords:tuple[int,int], args:tuple[type]) -> None:
        super().make_instance_variables(game, image, radius, coords)

        self.owner:Sprite = args[0]
        self.owner_type:type = type(self.owner)

        angle:int
        x_boost:float
        y_boost:float

        if self.owner_type == Player: # player
            angle = self.owner.angle
            x_boost, y_boost = polar_to_cartesian(self.owner.angle, PLAYER_BULLET_POSITION_BOOST)
        else: # invader
            if not self.owner.size: # large invader
                angle = random_angle()
            else: # small invader
                angle = int((degrees(atan2(self.game.player.y - self.owner.y, 
                                           self.owner.x - self.game.player.x)) + 90) % 360) # angle to the player
                accuracy_decrease:int = INVADER_SMALL_INACCURACY(self.game.current_wave)
                angle += randint(-accuracy_decrease, accuracy_decrease)

            x_boost, y_boost = polar_to_cartesian(angle, INVADER_BULLET_POSITION_BOOST[self.owner.size])

        self.x, self.y = self.owner.x + x_boost, self.owner.y + y_boost
        self.x_vel, self.y_vel = polar_to_cartesian(angle, BULLET_SPEED)

class Invader(Sprite): # sizes: large:0, small:1
    def __init__(self, game) -> None:
        difficulty_settings:tuple[float] = INVADER_DIFFICULTY_TABLE[
            bisect_right(tuple(threshold[0] for threshold in INVADER_DIFFICULTY_TABLE), game.score) - 1]
        size:int = int(uniform(0,1) >= difficulty_settings[3])

        super().__init__(game, INVADER_IMAGES[size], INVADER_RADIUSES[size], args=(size, difficulty_settings))

        self.game.scheduler.push(INVADER_FIRE_COOLDOWN, self.fire)
        self.game.scheduler.push(randint(*INVADER_UPDATE_Y_VEL_TIMES), self.update_y_velocity)

    def check_bounds(self) -> None:
        if not (INVADER_Y_RANGE[0] <= self.y <= INVADER_Y_RANGE[1]): self.y_vel = 0
        if not (-self.radius <= self.x <= WIDTH + self.radius): self.die(True)

    def die(self, despawn:bool=False) -> None:
        if self.alive:
            safe_remove(self, self.game.invaders)
            if self.sound_channel is not None: self.sound_channel.stop()
            self.game.scheduler.push(randint(*self.difficulty_settings[1:3]),
                                     lambda: self.game.invaders.append(Invader(self.game)))

        if not despawn: self.game.add_score(INVADER_POINT_REWARDS[self.size])

        self.alive = False

    def fire(self) -> None:
        if self.alive:
            if self.game.player.hyperspace:
                self.game.scheduler.push(
                    PLAYER_HYPERSPACE_COOLDOWN if self.game.player.hyperspace_cooldown else PLAYER_RESPAWN_TIME, self.fire) # hyperspace travel vs player dead
            else:
                self.game.invader_bullets.append(Bullet(self))
                self.game.scheduler.push(INVADER_FIRE_COOLDOWN, self.fire)
            

    def make_instance_variables(self, game, image:pg.Surface, radius:int, 
                                coords:tuple[int,int], args:tuple[int,tuple[float]]) -> None:
        super().make_instance_variables(game, image, radius, coords)

        self.size:int = args[0]
        self.difficulty_settings:tuple[float] = args[1]

        self.x_vel = random_sign() * INVADER_SPEEDS[self.size]
        self.x = -self.radius if self.x_vel > 0 else WIDTH + self.radius
        self.y = uniform(*INVADER_Y_RANGE)

        self.sound_channel:pg.mixer.Channel = INVADER_SOUNDS[self.size].play(-1)
        self.alive:bool = True

    def update_y_velocity(self) -> None:
        if not self.alive: return # otherwise every dead invader keeps a task running forever

        if self.y_vel == 0: self.y_vel = INVADER_SPEEDS[self.size] * (1 if self.y < GAME_CENTER[1] else -1)
        else: self.y_vel = 0

        self.game.scheduler.push(randint(*INVADER_UPDATE_Y_VEL_TIMES), self.update_y_velocity)

class Particle(Sprite): # sizes: large:0, small:1
    def __init__(self, game, size:int, lifetime:int) -> None:
        super().__init__(game, PARTICLE_IMAGES[size], 0, args=(size,))
        self.game.scheduler.push(lifetime, self.die)

    def check_bounds(self) -> None: pass

    def die(self) -> None:
        safe_remove(self, self.game.particles)

    def make_instance_variables(self, game, image:pg.Surface, radius:float, 
                                coords:tuple[int,int], args:tuple[int]) -> None:
        super().make_instance_variables(game, image, radius, coords)

        self.size:int = args[0]

        if self.size == 0: # large
            self.angle:int = random_angle()
            self.rotate_image(0, PARTICLE_IMAGES[self.size])

        self.x, self.y = self.game.player.x, self.game.player.y
        self.x_vel, self.y_vel = polar_to_cartesian(random_angle(), uniform(*PARTICLE_SPEED_RANGE))

class Player(Sprite):
    def __init__(self, game) -> None:
        super().__init__(game, IMG_PLAYER, PLAYER_RADIUS, coords=GAME_CENTER)

    def check_bounds(self):
        super().check_bounds(PLAYER_BOUND_BOOST)

    def die(self) -> None:
        self.stop_thrusting()

        for size in PARTICLE_SIZES:
            for i in range(PARTICLE_PLAYER_DEATH_AMOUNTS[size]):
                self.game.particles.append(
                    Particle(self.game, size, PARTICLE_MINIMUM_LIFETIME + (i * PARTICLE_LIFETIME_INCREMENT)))

        self.lives -= 1

        if not self.lives: 
            self.game.game_over() 
        else:
            self.x, self.y = GAME_CENTER[0], GAME_CENTER[1]
            self.x_vel, self.y_vel = 0, 0
            self.x_acc, self.y_acc = 0, 0
            self.angle = 0
    
            self.image = IMG_PLAYER.copy()

            self.can_fire = True
            self.hyperspace = True
            self.hyperspace_cooldown = False
            
            self.spawn()

    def draw(self) -> None:
        if not (self.hyperspace or self.immunity_blink): super().draw()

    def fire(self) -> None:
        self.can_fire = False
        self.game.scheduler.push(PLAYER_FIRE_COOLDOWN, setattr, (self, "can_fire", True))
        self.game.player_bullets.append(Bullet(self))

    def make_instance_variables(self, game, image:pg.Surface, radius:int, coords:tuple[int,int], 
                                _:None=None) -> None:
        super().make_instance_variables(game, image, radius, coords)

        self.x_acc:float = 0
        self.y_acc:float = 0
        self.angle:int = 0
        self.thrust_sound_channel:pg.mixer.Channel = None
        self.is_thrusting:bool = False
        self.thrust_visibility_counter:int = 0
        self.lives:int = PLAYER_STARTING_LIVES
        self.immunity:bool = False
        self.immunity_blink:bool = False
        self.can_fire:bool = True
        self.hyperspace:bool = True
        self.hyperspace_cooldown:bool = False

    def spawn(self) -> None:
        def do_spawn() -> None:
            self.immunity = True
            self.immunity_blink = False
            self.hyperspace = False

            self.game.scheduler.push(PLAYER_IMMUNITY_TIME, setattr, (self, "immunity", False))
            self.game.scheduler.push(PLAYER_IMMUNITY_TIME, setattr, (self, "immunity_blink", False))

            for i in range(1, PLAYER_IMMUNITY_BLINKS):
                self.game.scheduler.push(PLAYER_IMMUNITY_BLINK_TIME * i, setattr, 
                                        (self, "immunity_blink", i % 2 == 0))

        self.game.scheduler.push(PLAYER_RESPAWN_TIME, do_spawn)

    def update(self) -> None:
        if self.hyperspace: return

        keys_state:tuple[bool] = pg.key.get_pressed()
        key_hyperspace:bool =    keys_state[pg.K_LSHIFT] or keys_state[pg.K_RSHIFT]
        key_thrust:bool =        keys_state[pg.K_w]      or keys_state[pg.K_UP]
        key_rotate_left:bool =   keys_state[pg.K_a]      or keys_state[pg.K_LEFT]
        key_rotate_right:bool =  keys_state[pg.K_d]      or keys_state[pg.K_RIGHT]
        key_fire:bool =          keys_state[pg.K_SPACE]

        if (key_hyperspace and not self.hyperspace_cooldown):
            self.stop_thrusting()
            self.hyperspace = True
            self.hyperspace_cooldown = True
            self.x_vel, self.y_vel = 0, 0
            self.x_acc, self.y_acc = 0, 0
            self.x = uniform(self.radius, WIDTH-self.radius)
            self.y = uniform(self.radius, HEIGHT-self.radius)

            self.game.scheduler.push(PLAYER_HYPERSPACE_TIME, setattr, (self, "hyperspace", False))
            self.game.scheduler.push(PLAYER_HYPERSPACE_TIME + PLAYER_HYPERSPACE_COOLDOWN, 
                                     setattr, (self, "hyperspace_cooldown", False))

            return

        if key_thrust:
            if not self.is_thrusting: 
                self.thrust_sound_channel = SND_THRUST.play(-1)
                self.is_thrusting = True

            self.update_acceleration()

            self.thrust_visibility_counter = (self.thrust_visibility_counter + 1) % 6
            if not (key_rotate_left or key_rotate_right):
                if self.thrust_visibility_counter == 0: 
                    self.rotate_image(0, IMG_THRUSTING)
                elif self.thrust_visibility_counter == 3:
                    self.rotate_image(0, IMG_PLAYER)                

        else: # not key_thrust
            if self.is_thrusting:
                self.stop_thrusting()
                self.rotate_image(0, IMG_PLAYER)

            self.x_acc = self.x_vel * PLAYER_FRICTION
            self.y_acc = self.y_vel * PLAYER_FRICTION

        # image argument not factored out because it is only necessary if key_rotate_left or key_rotate_right
        if key_rotate_left: self.rotate_image(
            PLAYER_ROTATION_SPEED, (IMG_THRUSTING if key_thrust and self.thrust_visibility_counter <= 2 
                                    else IMG_PLAYER))
        if key_rotate_right: self.rotate_image(
            -PLAYER_ROTATION_SPEED, (IMG_THRUSTING if key_thrust and self.thrust_visibility_counter <= 2 
                                     else IMG_PLAYER))

        if key_fire and self.can_fire: self.fire()

        super().update()
        self.x_vel += self.x_acc
        self.y_vel += self.y_acc

    def stop_thrusting(self) -> None:
        if self.thrust_sound_channel is not None: self.thrust_sound_channel.stop()
        self.thrust_sound_channel = None
        self.thrust_visibility_counter = 0
        self.is_thrusting = False

    def update_acceleration(self) -> None:
        target_x_vel, target_y_vel = polar_to_cartesian(self.angle, PLAYER_MAX_SPEED)
        
        def axis_acceleration(current_vel:float, target_vel:float) -> float:
            if (current_vel >= 0) == (target_vel >= 0) and abs(current_vel) >= PLAYER_MAX_SPEED:
                return 0
            return PLAYER_ACCELERATION * target_vel / PLAYER_MAX_SPEED
    
        self.x_acc = axis_acceleration(self.x_vel, target_x_vel)
        self.y_acc = axis_acceleration(self.y_vel, target_y_vel)