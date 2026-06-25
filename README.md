# Orbital Swarm

Orbital Swarm is a keyboard-controlled space arcade game built with Python, OpenCV, and NumPy. The player controls a glowing ship inside a space arena, collects targets, avoids hazards, builds combos, and uses power-ups to survive.

This project started as an AirDrawAI experiment and evolved into a standalone arcade game with no webcam requirement.

## Features

- Animated space background with stars and nebula-style colors
- Main menu with difficulty selection
- Smooth keyboard movement with acceleration and drag
- Four difficulty modes: Easy, Normal, Hard, Insane
- Targets, bonus orbs, hazards, and power-ups
- Power-ups: shield, slow motion, double score, magnet
- Score, combo, shield, level, timer, and high-score HUD
- Saved high score using `high_score.json`
- Controls screen inside the game

## Requirements

- Python 3
- OpenCV
- NumPy

Install dependencies:

```powershell
pip install opencv-python numpy
```

## Run

```powershell
python main.py
```

## Controls

### Menu

- `W/S` or arrow keys: move selection
- `Enter` or `Space`: select
- `E`: Easy
- `N`: Normal
- `H`: Hard
- `I`: Insane
- `Q` or `Esc`: quit

### Gameplay

- `WASD` or arrow keys: move ship
- `P`: pause
- `R`: restart
- `Q` or `Esc`: quit

## Game Objects

- Blue/orange targets: collect for score
- Yellow bonus orbs: collect for extra points
- Red hazard orbs: avoid them
- `+`: shield restore
- `S`: slow motion
- `2x`: double score
- `M`: magnet power-up

## Project Notes

The current version is fully keyboard-controlled and does not require a webcam. The old `hand_landmarker.task` file may still exist in the folder from the earlier prototype, but it is not used by the current game.

## Future Improvements

- Add sound effects and music
- Add screen shake and floating score text
- Add countdown before gameplay starts
- Add boss waves or survival mode
- Package as a standalone executable
