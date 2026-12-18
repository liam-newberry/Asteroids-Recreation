# Asteroids Recreation

[![Tests](https://github.com/liam-newberry/Asteroids-Recreation/actions/workflows/tests.yml/badge.svg)](https://github.com/liam-newberry/Asteroids-Recreation/actions/workflows/tests.yml) ![Status: Beta](https://img.shields.io/badge/status-beta-orange)

> **Beta.** The game is fully playable and has automated tests, but it is still being polished and has only been tried on macOS. Expect some rough edges.

A recreation of the classic arcade game Asteroids, written in Python with Pygame. Fly a ship around the screen, shoot asteroids and invaders, and try to get on the high-score table.

## Features

- Asteroids that break into smaller ones, with a new and larger wave each time you clear the screen
- Large and small invaders that shoot at you; the small ones get more accurate as the waves go on
- Hyperspace to escape danger
- Three lives, with an extra life every 10,000 points if you have lost one
- Enter your name after a game to save your score to a high-score table in a local SQLite database, shown across several pages
- Sound effects and a vector-style font

## Controls

| Action | Keys |
|---|---|
| Thrust | W or Up |
| Rotate | A / D or Left / Right |
| Fire | Space |
| Hyperspace | Shift |
| Back or pause | Esc |

On the high-score screen, use A / D or Left / Right to change pages.

## Run it

You need Python 3 and Pygame.

```sh
git clone https://github.com/liam-newberry/Asteroids-Recreation.git
cd Asteroids-Recreation
pip install -r requirements.txt
python main.py
```

On macOS you may need `pip3` and `python3`. The first run creates a `scores.db` file in the project folder.

## Tests

```sh
python -m unittest discover tests
```

35 tests cover scoring and extra lives, asteroid splitting and waves, collisions (including hyperspace and respawn immunity), invader behaviour, the task scheduler, the SQLite high-score table and the frame limiter. They run without a window or sound.

## How it is built

- `main.py`: the game loop and the high-score screen
- `sprites.py`: the ship, asteroids, invaders, bullets and particles, built on an abstract `Sprite` base class
- `helpers.py`: drawing helpers, a frame-rate limiter, a task scheduler, collision checks, and the SQLite code that saves and loads scores
- `settings.py`: sizes, speeds, point values, and the loaded images and sounds

## Sources

- Sounds: http://www.classicgaming.cc/classics/asteroids/sounds
- Font: Hyperspace
