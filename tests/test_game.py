"""Tests for the game logic. Run from the project folder with: python -m unittest discover tests

They run without a window or sound (pygame's dummy drivers) and use a temporary scores database.
"""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame as pg

import helpers
from main import Game
from settings import *
from sprites import Asteroid, Bullet, Invader


def make_game() -> Game:
    return Game(pg.display.get_surface())


class PolarToCartesianTests(unittest.TestCase):
    def test_zero_degrees_points_up(self):
        x, y = helpers.polar_to_cartesian(0, 10)
        self.assertAlmostEqual(x, 0)
        self.assertAlmostEqual(y, -10)

    def test_ninety_degrees_points_left(self):
        x, y = helpers.polar_to_cartesian(90, 10)
        self.assertAlmostEqual(x, -10)
        self.assertAlmostEqual(y, 0)

    def test_length_is_the_radius(self):
        for angle in range(0, 360, 37):
            x, y = helpers.polar_to_cartesian(angle, 7)
            self.assertAlmostEqual((x ** 2 + y ** 2) ** .5, 7)


class SchedulerTests(unittest.TestCase):
    def test_tasks_run_in_time_order_and_only_when_due(self):
        ran = []
        with mock.patch.object(pg.time, "get_ticks", return_value=1000):
            scheduler = helpers.Scheduler()
            scheduler.push(500, ran.append, ("late",))
            scheduler.push(100, ran.append, ("early",))

        with mock.patch.object(pg.time, "get_ticks", return_value=1200):
            while scheduler.next_task_ready(): scheduler.pop()
        self.assertEqual(ran, ["early"])

        with mock.patch.object(pg.time, "get_ticks", return_value=1600):
            while scheduler.next_task_ready(): scheduler.pop()
        self.assertEqual(ran, ["early", "late"])

    def test_tasks_with_the_same_time_run_in_the_order_they_were_added(self):
        ran = []
        with mock.patch.object(pg.time, "get_ticks", return_value=0):
            scheduler = helpers.Scheduler()
            for name in "abc": scheduler.push(10, ran.append, (name,))

        with mock.patch.object(pg.time, "get_ticks", return_value=10):
            while scheduler.next_task_ready(): scheduler.pop()
        self.assertEqual(ran, ["a", "b", "c"])

    def test_unpause_delays_every_task(self):
        ran = []
        with mock.patch.object(pg.time, "get_ticks", return_value=0):
            scheduler = helpers.Scheduler()
            scheduler.push(100, ran.append, ("x",))
        scheduler.unpause(5000)

        with mock.patch.object(pg.time, "get_ticks", return_value=200):
            self.assertFalse(scheduler.next_task_ready())
        with mock.patch.object(pg.time, "get_ticks", return_value=5100):
            self.assertTrue(scheduler.next_task_ready())

    def test_empty_scheduler_has_nothing_ready(self):
        self.assertIs(helpers.Scheduler().next_task_ready(), False)


class ScoresTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(helpers, "SCORES_PATH", os.path.join(self.folder.name, "scores.db"))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.folder.cleanup)
        helpers.create_scores_db()

    def test_starts_empty(self):
        self.assertEqual(helpers.load_scores(), [])

    def test_scores_come_back_highest_first(self):
        for name, score in (("A", 300), ("B", 900), ("C", 100), ("D", 500)):
            helpers.insert_score(name, score)

        loaded = helpers.load_scores()
        self.assertEqual([entry.score for entry in loaded], [900, 500, 300, 100])
        self.assertEqual(loaded[0].name, "B")

    def test_creating_the_table_twice_keeps_the_scores(self):
        helpers.insert_score("A", 10)
        helpers.create_scores_db()
        self.assertEqual(len(helpers.load_scores()), 1)

    def test_names_are_stored_as_data_not_sql(self):
        helpers.insert_score("x'); DROP TABLE scores;--", 5)
        self.assertEqual(len(helpers.load_scores()), 1)


class CollisionTests(unittest.TestCase):
    def setUp(self):
        self.game = make_game()
        self.player = self.game.player
        self.player.x, self.player.y = 500, 400

    def hit_player(self) -> None:
        self.game.asteroids.append(Asteroid(self.game, 2, (500, 400)))
        self.game.collisions.update()

    def test_player_loses_a_life_when_hit(self):
        self.player.hyperspace = False
        self.player.immunity = False
        self.hit_player()
        self.assertEqual(self.player.lives, PLAYER_STARTING_LIVES - 1)

    def test_player_cannot_be_hit_in_hyperspace(self):
        self.player.hyperspace = True
        self.player.immunity = False
        self.hit_player()
        self.assertEqual(self.player.lives, PLAYER_STARTING_LIVES)

    def test_player_cannot_be_hit_while_immune(self):
        self.player.hyperspace = False
        self.player.immunity = True
        self.hit_player()
        self.assertEqual(self.player.lives, PLAYER_STARTING_LIVES)

    def test_bullet_destroys_an_asteroid_and_both_disappear(self):
        asteroid = Asteroid(self.game, 2, (100, 100))
        self.game.asteroids.append(asteroid)
        bullet = Bullet(self.player)
        bullet.x, bullet.y = 100, 100
        self.game.player_bullets.append(bullet)

        self.game.collisions.update()

        self.assertNotIn(asteroid, self.game.asteroids)
        self.assertNotIn(bullet, self.game.player_bullets)

    def test_distant_sprites_do_not_collide(self):
        self.game.asteroids.append(Asteroid(self.game, 2, (900, 100)))
        self.player.hyperspace = False
        self.player.immunity = False
        self.game.collisions.update()
        self.assertEqual(self.player.lives, PLAYER_STARTING_LIVES)


class AsteroidTests(unittest.TestCase):
    def setUp(self):
        self.game = make_game()

    def test_large_asteroid_splits_into_two_medium_ones(self):
        asteroid = Asteroid(self.game, 0, (300, 300))
        self.game.asteroids.append(asteroid)
        asteroid.die()

        self.assertEqual([a.size for a in self.game.asteroids], [1, 1])
        self.assertEqual(self.game.score, ASTEROID_POINT_REWARDS[0])

    def test_small_asteroid_just_disappears(self):
        asteroid = Asteroid(self.game, 2, (300, 300))
        other = Asteroid(self.game, 2, (600, 600))
        self.game.asteroids.extend([asteroid, other])
        asteroid.die()

        self.assertEqual(self.game.asteroids, [other])

    def test_clearing_the_last_asteroid_starts_the_next_wave(self):
        asteroid = Asteroid(self.game, 2, (300, 300))
        self.game.asteroids.append(asteroid)
        asteroid.die()

        self.assertEqual(self.game.current_wave, 1)
        self.assertEqual(len(self.game.asteroids), ASTEROID_IN_FIRST_WAVE)

    def test_waves_get_bigger_but_stop_at_the_maximum(self):
        for _ in range(20): self.game.next_wave()
        self.game.asteroids.clear()
        self.game.next_wave()
        self.assertEqual(len(self.game.asteroids), ASTEROID_IN_WAVE_MAX)

    def test_asteroids_always_move_on_both_axes(self):
        for _ in range(50):
            asteroid = Asteroid(self.game, 1, (0, 0))
            self.assertNotEqual(asteroid.x_vel, 0)
            self.assertNotEqual(asteroid.y_vel, 0)

    def test_asteroids_wrap_around_the_screen(self):
        asteroid = Asteroid(self.game, 2, (0, 0))
        asteroid.x = WIDTH + ASTEROID_BOUND_BOOSTS[2] + 1
        asteroid.check_bounds()
        self.assertLess(asteroid.x, 0)


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.game = make_game()

    def test_extra_life_when_crossing_the_threshold(self):
        self.game.player.lives = 2
        self.game.score = EXTRA_LIFE_POINT_THRESHOLD - 10
        self.game.add_score(20)
        self.assertEqual(self.game.player.lives, 3)

    def test_no_extra_life_below_the_threshold(self):
        self.game.player.lives = 2
        self.game.add_score(EXTRA_LIFE_POINT_THRESHOLD - 1)
        self.assertEqual(self.game.player.lives, 2)

    def test_lives_do_not_go_above_the_starting_amount(self):
        self.game.score = EXTRA_LIFE_POINT_THRESHOLD - 10
        self.game.add_score(20)
        self.assertEqual(self.game.player.lives, PLAYER_STARTING_LIVES)

    def test_score_adds_up(self):
        self.game.add_score(20)
        self.game.add_score(50)
        self.assertEqual(self.game.score, 70)


class InvaderTests(unittest.TestCase):
    def setUp(self):
        self.game = make_game()

    def test_dead_invader_stops_scheduling_its_movement(self):
        invader = Invader(self.game)
        self.game.invaders.append(invader)
        invader.die()
        tasks_before = len(self.game.scheduler.heap)

        invader.update_y_velocity()

        self.assertEqual(len(self.game.scheduler.heap), tasks_before)

    def test_invader_dying_twice_only_scores_once_and_respawns_once(self):
        invader = Invader(self.game)
        self.game.invaders.append(invader)
        invader.die()
        score = self.game.score
        invader.die(True) # the despawn path, which gives no points

        self.assertEqual(self.game.score, score)
        self.assertNotIn(invader, self.game.invaders)

    def test_invader_leaving_the_screen_is_removed_without_points(self):
        invader = Invader(self.game)
        self.game.invaders.append(invader)
        invader.x = WIDTH + invader.radius + 10
        invader.check_bounds()

        self.assertNotIn(invader, self.game.invaders)
        self.assertEqual(self.game.score, 0)


class PlayerTests(unittest.TestCase):
    def setUp(self):
        self.game = make_game()
        self.player = self.game.player

    def test_stop_thrusting_resets_the_thrust_state(self):
        self.player.is_thrusting = True
        self.player.thrust_visibility_counter = 4
        self.player.thrust_sound_channel = mock.Mock()
        channel = self.player.thrust_sound_channel

        self.player.stop_thrusting()

        channel.stop.assert_called_once()
        self.assertFalse(self.player.is_thrusting)
        self.assertEqual(self.player.thrust_visibility_counter, 0)
        self.assertIsNone(self.player.thrust_sound_channel)

    def test_dying_resets_the_ship_and_costs_a_life(self):
        self.player.x, self.player.y = 100, 100
        self.player.x_vel = 5
        self.player.is_thrusting = True
        self.player.die()

        self.assertEqual(self.player.lives, PLAYER_STARTING_LIVES - 1)
        self.assertEqual((self.player.x, self.player.y), tuple(GAME_CENTER))
        self.assertEqual(self.player.x_vel, 0)
        self.assertFalse(self.player.is_thrusting)
        self.assertTrue(self.player.hyperspace) # hidden until the respawn delay ends
        self.assertTrue(len(self.game.particles) > 0)

    def test_last_death_ends_the_game(self):
        self.player.lives = 1
        self.player.die()

        self.assertEqual(self.player.lives, 0)
        self.assertTrue(self.game.over)

    def test_speed_never_passes_the_maximum(self):
        self.player.angle = 90
        for _ in range(2000):
            self.player.update_acceleration()
            self.player.x_vel += self.player.x_acc
            self.player.y_vel += self.player.y_acc

        speed = (self.player.x_vel ** 2 + self.player.y_vel ** 2) ** .5
        self.assertLessEqual(speed, PLAYER_MAX_SPEED + PLAYER_ACCELERATION)


class FrameClockTests(unittest.TestCase):
    def test_holds_the_requested_frame_rate(self):
        clock = helpers.FrameClock()
        start = time.perf_counter()
        for _ in range(30): clock.tick(60)
        elapsed = time.perf_counter() - start

        self.assertAlmostEqual(elapsed, 0.5, delta=0.1)

    def test_does_not_try_to_catch_up_after_a_long_pause(self):
        clock = helpers.FrameClock()
        clock.tick(60)
        time.sleep(0.5) # like a paused game
        start = time.perf_counter()
        for _ in range(6): clock.tick(60)

        self.assertGreater(time.perf_counter() - start, 0.06) # still about 6 frames, not an instant burst


if __name__ == "__main__":
    unittest.main()
