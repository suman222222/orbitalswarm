import random
import time
from dataclasses import dataclass
from pathlib import Path
import ctypes
import json

import cv2
import numpy as np


HIGH_SCORE_PATH = Path("high_score.json")
GAME_SECONDS = 60
PLAYER_RADIUS = 18
HIT_MIN_SPEED = 9.0
ARENA_TOP = 112
WINDOW_WIDTH = 960
WINDOW_HEIGHT = 640
PLAYER_ACCELERATION = 2200.0
PLAYER_MAX_SPEED = 430.0
PLAYER_DRAG = 0.82
KEYBOARD_MODE = True

KEY_LEFT = 2424832
KEY_UP = 2490368
KEY_RIGHT = 2555904
KEY_DOWN = 2621440
VK_LEFT = 0x25
VK_UP = 0x26
VK_RIGHT = 0x27
VK_DOWN = 0x28
VK_A = 0x41
VK_D = 0x44
VK_S = 0x53
VK_W = 0x57
MENU_ITEMS = ("Start Game", "Difficulty", "Controls", "Quit")

DIFFICULTIES = {
    "e": {
        "name": "Easy",
        "seconds": 75,
        "shield": 5,
        "spawn_base": 1.25,
        "spawn_floor": 0.55,
        "spawn_scale": 0.04,
        "speed": 0.82,
        "hazard": 0.08,
        "score": 0.8,
    },
    "n": {
        "name": "Normal",
        "seconds": 60,
        "shield": 3,
        "spawn_base": 1.1,
        "spawn_floor": 0.42,
        "spawn_scale": 0.055,
        "speed": 1.0,
        "hazard": 0.12,
        "score": 1.0,
    },
    "h": {
        "name": "Hard",
        "seconds": 60,
        "shield": 2,
        "spawn_base": 0.9,
        "spawn_floor": 0.34,
        "spawn_scale": 0.065,
        "speed": 1.22,
        "hazard": 0.18,
        "score": 1.35,
    },
    "i": {
        "name": "Insane",
        "seconds": 45,
        "shield": 1,
        "spawn_base": 0.72,
        "spawn_floor": 0.24,
        "spawn_scale": 0.075,
        "speed": 1.48,
        "hazard": 0.24,
        "score": 1.8,
    },
}

@dataclass
class Orb:
    x: float
    y: float
    vx: float
    vy: float
    radius: int
    color: tuple[int, int, int]
    kind: str
    points: int
    age: float = 0.0


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: tuple[int, int, int]


@dataclass
class Star:
    x: float
    y: float
    speed: float
    radius: int
    brightness: int


def load_high_score():
    if not HIGH_SCORE_PATH.exists():
        return 0
    try:
        data = json.loads(HIGH_SCORE_PATH.read_text(encoding="utf-8"))
        return int(data.get("high_score", 0))
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return 0


def save_high_score(high_score):
    HIGH_SCORE_PATH.write_text(
        json.dumps({"high_score": high_score}, indent=2),
        encoding="utf-8",
    )


def is_key_down(vk_code):
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk_code) & 0x8000)


def spawn_orb(width, height, level, player, difficulty):
    margin = 58
    config = DIFFICULTIES[difficulty]
    speed = (random.uniform(0.35, 0.9) + level * 0.05) * config["speed"]
    kind_roll = random.random()
    hazard_cutoff = config["hazard"]

    if kind_roll < hazard_cutoff:
        kind = "hazard"
        radius = random.randint(20, 30)
        color = (35, 35, 255)
        points = -30
    elif kind_roll < hazard_cutoff + 0.11:
        kind = "bonus"
        radius = random.randint(14, 20)
        color = (0, 255, 255)
        points = 30
    elif kind_roll < hazard_cutoff + 0.18:
        kind = "shield"
        radius = 18
        color = (90, 255, 120)
        points = 0
    elif kind_roll < hazard_cutoff + 0.25:
        kind = "slow"
        radius = 18
        color = (255, 120, 255)
        points = 0
    elif kind_roll < hazard_cutoff + 0.32:
        kind = "double"
        radius = 18
        color = (0, 190, 255)
        points = 0
    elif kind_roll < hazard_cutoff + 0.39:
        kind = "magnet"
        radius = 18
        color = (255, 255, 80)
        points = 0
    else:
        kind = "target"
        radius = random.randint(16, 26)
        color = (255, 180, 40)
        points = 10

    for _ in range(80):
        x = random.randint(margin, width - margin)
        y = random.randint(ARENA_TOP + margin, height - margin)
        if player is None:
            break
        distance = np.linalg.norm(np.array([x - player[0], y - player[1]]))
        if distance > 170:
            break

    angle = random.uniform(0, np.pi * 2)
    direction = np.array([np.cos(angle), np.sin(angle)], dtype=np.float32)

    return Orb(x, y, direction[0] * speed, direction[1] * speed, radius, color, kind, points)


def emit_particles(particles, x, y, color, count=18):
    for _ in range(count):
        angle = random.uniform(0, np.pi * 2)
        speed = random.uniform(2.0, 7.5)
        particles.append(
            Particle(
                x=x,
                y=y,
                vx=np.cos(angle) * speed,
                vy=np.sin(angle) * speed,
                life=random.uniform(0.35, 0.85),
                color=color,
            )
        )


def draw_glow_circle(frame, center, radius, color, thickness=-1):
    overlay = frame.copy()
    for scale, alpha in ((2.3, 0.12), (1.65, 0.18), (1.0, 0.82)):
        cv2.circle(overlay, center, int(radius * scale), color, thickness, cv2.LINE_AA)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)


def draw_background(frame):
    height, width = frame.shape[:2]
    y_axis = np.linspace(0, 1, height, dtype=np.float32)[:, None]
    x_axis = np.linspace(0, 1, width, dtype=np.float32)[None, :]

    nebula_a = np.exp(-(((x_axis - 0.22) ** 2) / 0.035 + ((y_axis - 0.72) ** 2) / 0.08))
    nebula_b = np.exp(-(((x_axis - 0.78) ** 2) / 0.06 + ((y_axis - 0.30) ** 2) / 0.05))

    frame[:, :, 0] = np.clip(16 + y_axis * 35 + nebula_a * 70 + nebula_b * 20, 0, 255)
    frame[:, :, 1] = np.clip(8 + nebula_a * 22 + nebula_b * 28, 0, 255)
    frame[:, :, 2] = np.clip(20 + (1 - y_axis) * 22 + nebula_a * 38 + nebula_b * 72, 0, 255)

    for x in range(0, width, 96):
        cv2.line(frame, (x, ARENA_TOP), (x, height), (35, 46, 76), 1, cv2.LINE_AA)
    for y in range(ARENA_TOP, height, 96):
        cv2.line(frame, (0, y), (width, y), (35, 46, 76), 1, cv2.LINE_AA)

    center = (width // 2, ARENA_TOP + (height - ARENA_TOP) // 2)
    cv2.ellipse(frame, center, (width // 3, (height - ARENA_TOP) // 3), 0, 0, 360, (28, 92, 130), 1, cv2.LINE_AA)


def create_stars(width, height, count=150):
    stars = []
    for _ in range(count):
        stars.append(
            Star(
                x=random.uniform(0, width),
                y=random.uniform(ARENA_TOP, height),
                speed=random.uniform(10, 70),
                radius=random.choice((1, 1, 1, 2)),
                brightness=random.randint(120, 255),
            )
        )
    return stars


def update_and_draw_stars(frame, stars, dt):
    height, width = frame.shape[:2]
    for star in stars:
        star.y += star.speed * dt
        if star.y > height:
            star.x = random.uniform(0, width)
            star.y = ARENA_TOP
            star.speed = random.uniform(10, 70)
            star.radius = random.choice((1, 1, 1, 2))
            star.brightness = random.randint(120, 255)

        color = (star.brightness, star.brightness, star.brightness)
        cv2.circle(frame, (int(star.x), int(star.y)), star.radius, color, -1, cv2.LINE_AA)


def draw_hud(frame, score, combo, shield, time_left, level, paused, high_score, powers, difficulty_name):
    height, width = frame.shape[:2]
    cv2.rectangle(frame, (0, 0), (width, ARENA_TOP - 12), (8, 12, 18), -1)
    cv2.line(frame, (0, ARENA_TOP - 12), (width, ARENA_TOP - 12), (0, 210, 255), 2, cv2.LINE_AA)

    title = "ORBITAL SWARM"
    if paused:
        title += " | PAUSED"

    cv2.putText(frame, title, (18, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.82, (0, 235, 255), 2, cv2.LINE_AA)
    cv2.putText(
        frame,
        f"{difficulty_name}   Score {score:04d}   Best {high_score:04d}   Combo x{combo}   Shield {shield}   Level {level}   Time {int(time_left):02d}s",
        (18, 64),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.58,
        (238, 238, 238),
        1,
        cv2.LINE_AA,
    )
    power_text = "Powers: " + ("  ".join(powers) if powers else "none")
    cv2.putText(
        frame,
        power_text,
        (18, 87),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (0, 235, 255),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        f"Move: WASD/arrows   Space start   R restart   P pause   Q quit",
        (18, 106),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (176, 186, 196),
        1,
        cv2.LINE_AA,
    )


def draw_game_over(frame, score, high_score, difficulty_name):
    height, width = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (width, height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.58, frame, 0.42, 0, frame)

    cv2.putText(frame, "MISSION COMPLETE", (width // 2 - 210, height // 2 - 55), cv2.FONT_HERSHEY_SIMPLEX, 1.25, (0, 235, 255), 3, cv2.LINE_AA)
    cv2.putText(frame, f"{difficulty_name.upper()} SCORE {score}", (width // 2 - 160, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.82, (245, 245, 245), 2, cv2.LINE_AA)
    cv2.putText(frame, f"BEST {high_score}", (width // 2 - 74, height // 2 + 38), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0, 255, 180), 2, cv2.LINE_AA)
    cv2.putText(frame, "Press R to run it back or Q to quit", (width // 2 - 175, height // 2 + 84), cv2.FONT_HERSHEY_SIMPLEX, 0.56, (210, 210, 210), 1, cv2.LINE_AA)


def draw_main_menu(frame, difficulty, selected_index, high_score):
    height, width = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (width, height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.45, frame, 0.55, 0, frame)

    cv2.putText(frame, "ORBITAL SWARM", (width // 2 - 215, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.45, (0, 235, 255), 3, cv2.LINE_AA)
    cv2.putText(frame, f"Best Score {high_score}", (width // 2 - 92, 196), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 255, 180), 1, cv2.LINE_AA)

    start_y = 270
    for index, item in enumerate(MENU_ITEMS):
        label = item
        if item == "Difficulty":
            label = f"Difficulty: {DIFFICULTIES[difficulty]['name']}"

        y = start_y + index * 56
        selected = index == selected_index
        color = (0, 235, 255) if selected else (220, 225, 235)
        prefix = ">" if selected else " "
        cv2.putText(frame, f"{prefix} {label}", (width // 2 - 150, y), cv2.FONT_HERSHEY_SIMPLEX, 0.82, color, 2 if selected else 1, cv2.LINE_AA)

    cv2.putText(frame, "Navigate: W/S or arrows   Select: Enter/Space   Difficulty hotkeys: E/N/H/I", (width // 2 - 335, height - 70), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (180, 190, 205), 1, cv2.LINE_AA)


def draw_controls_screen(frame):
    height, width = frame.shape[:2]
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (width, height), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.50, frame, 0.50, 0, frame)

    cv2.putText(frame, "CONTROLS", (width // 2 - 115, 150), cv2.FONT_HERSHEY_SIMPLEX, 1.25, (0, 235, 255), 3, cv2.LINE_AA)
    lines = [
        "Move ship: WASD or arrow keys",
        "Pause: P",
        "Restart after game over: R",
        "Collect blue/orange/yellow targets",
        "Avoid red hazards",
        "Power-ups: shield, slow, double score, magnet",
        "Back to menu: Enter, Space, or Esc",
    ]
    for index, line in enumerate(lines):
        cv2.putText(frame, line, (width // 2 - 245, 225 + index * 38), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (225, 230, 240), 1, cv2.LINE_AA)


def reset_game(difficulty="n"):
    return {
        "score": 0,
        "combo": 1,
        "shield": DIFFICULTIES[difficulty]["shield"],
        "level": 1,
        "orbs": [],
        "particles": [],
        "start_time": time.monotonic(),
        "last_spawn": 0.0,
        "game_over": False,
        "paused": False,
        "started": False,
        "player": None,
        "velocity": np.array([0.0, 0.0], dtype=np.float32),
        "slow_until": 0.0,
        "double_until": 0.0,
        "magnet_until": 0.0,
        "high_saved": False,
        "difficulty": difficulty,
    }


def make_fallback_frame():
    return np.zeros((WINDOW_HEIGHT, WINDOW_WIDTH, 3), dtype=np.uint8)


def clamp_player(player, width, height):
    x, y = player
    x = min(max(x, PLAYER_RADIUS), width - PLAYER_RADIUS)
    y = min(max(y, ARENA_TOP + PLAYER_RADIUS), height - PLAYER_RADIUS)
    return x, y


def update_keyboard_player(game, dt, width, height):
    direction = np.array([0.0, 0.0], dtype=np.float32)
    if is_key_down(VK_A) or is_key_down(VK_LEFT):
        direction[0] -= 1
    if is_key_down(VK_D) or is_key_down(VK_RIGHT):
        direction[0] += 1
    if is_key_down(VK_W) or is_key_down(VK_UP):
        direction[1] -= 1
    if is_key_down(VK_S) or is_key_down(VK_DOWN):
        direction[1] += 1

    if np.linalg.norm(direction) > 0:
        direction /= np.linalg.norm(direction)
        game["velocity"] += direction * PLAYER_ACCELERATION * dt
    else:
        game["velocity"] *= PLAYER_DRAG

    speed = np.linalg.norm(game["velocity"])
    if speed > PLAYER_MAX_SPEED:
        game["velocity"] = game["velocity"] / speed * PLAYER_MAX_SPEED

    x, y = game["player"]
    x += float(game["velocity"][0] * dt)
    y += float(game["velocity"][1] * dt)
    game["player"] = clamp_player((x, y), width, height)


def active_power_labels(game, now):
    labels = []
    if game["slow_until"] > now:
        labels.append(f"slow {game['slow_until'] - now:.0f}s")
    if game["double_until"] > now:
        labels.append(f"double {game['double_until'] - now:.0f}s")
    if game["magnet_until"] > now:
        labels.append(f"magnet {game['magnet_until'] - now:.0f}s")
    return labels


def main():
    selected_difficulty = "n"
    game = reset_game(selected_difficulty)
    high_score = load_high_score()
    last_frame_time = time.monotonic()
    previous_player = None
    player_speed = 0.0
    stars = None
    screen = "menu"
    selected_menu_index = 0

    try:
        while True:
            frame = make_fallback_frame()

            now = time.monotonic()
            dt = min(now - last_frame_time, 0.05)
            last_frame_time = now

            height, width = frame.shape[:2]
            if stars is None:
                stars = create_stars(width, height)
            if game["player"] is None:
                game["player"] = (width // 2, ARENA_TOP + (height - ARENA_TOP) // 2)
            if KEYBOARD_MODE and game["started"] and not game["game_over"] and not game["paused"]:
                update_keyboard_player(game, dt, width, height)
            draw_background(frame)
            update_and_draw_stars(frame, stars, dt)

            player = game["player"]
            if player is not None and previous_player is not None:
                player_speed = np.linalg.norm(np.array(player) - np.array(previous_player))
            else:
                player_speed = 0.0
            previous_player = player

            difficulty = game["difficulty"]
            difficulty_config = DIFFICULTIES[difficulty]
            elapsed = now - game["start_time"] if game["started"] else 0
            time_left = max(0, difficulty_config["seconds"] - elapsed)

            if game["started"] and (time_left <= 0 or game["shield"] <= 0):
                game["game_over"] = True
                if game["score"] > high_score:
                    high_score = game["score"]
                    if not game["high_saved"]:
                        save_high_score(high_score)
                        game["high_saved"] = True

            if game["started"] and not game["game_over"] and not game["paused"]:
                game["level"] = 1 + game["score"] // 160
                spawn_gap = max(
                    difficulty_config["spawn_floor"],
                    difficulty_config["spawn_base"] - game["level"] * difficulty_config["spawn_scale"],
                )
                orb_speed_multiplier = 0.45 if game["slow_until"] > now else 1.0

                if now - game["last_spawn"] >= spawn_gap and len(game["orbs"]) < 12 + game["level"]:
                    game["orbs"].append(spawn_orb(width, height, game["level"], player, difficulty))
                    game["last_spawn"] = now

                for orb in game["orbs"]:
                    orb.age += dt
                    if game["magnet_until"] > now and orb.kind in ("target", "bonus"):
                        pull = np.array([player[0] - orb.x, player[1] - orb.y], dtype=np.float32)
                        distance = max(np.linalg.norm(pull), 1.0)
                        if distance < 210:
                            pull /= distance
                            orb.vx += pull[0] * 0.035
                            orb.vy += pull[1] * 0.035
                    orb.x += orb.vx * dt * 60 * orb_speed_multiplier
                    orb.y += orb.vy * dt * 60 * orb_speed_multiplier
                    if orb.x < orb.radius or orb.x > width - orb.radius:
                        orb.vx *= -1
                        orb.x = min(max(orb.x, orb.radius), width - orb.radius)
                    if orb.y < ARENA_TOP + orb.radius or orb.y > height - orb.radius:
                        orb.vy *= -1
                        orb.y = min(max(orb.y, ARENA_TOP + orb.radius), height - orb.radius)

                if player is not None:
                    px, py = player
                    for orb in game["orbs"][:]:
                        distance = np.linalg.norm(np.array([orb.x - px, orb.y - py]))
                        active_hit = KEYBOARD_MODE or player_speed >= HIT_MIN_SPEED or orb.kind == "hazard"
                        if active_hit and distance <= orb.radius + PLAYER_RADIUS:
                            game["orbs"].remove(orb)
                            emit_particles(game["particles"], orb.x, orb.y, orb.color, 26)
                            if orb.kind == "hazard":
                                game["shield"] -= 1
                                game["combo"] = 1
                            elif orb.kind == "shield":
                                game["shield"] = min(game["shield"] + 1, 5)
                                game["score"] += 15
                            elif orb.kind == "slow":
                                game["slow_until"] = now + 6.0
                                game["score"] += 15
                            elif orb.kind == "double":
                                game["double_until"] = now + 8.0
                                game["score"] += 15
                            elif orb.kind == "magnet":
                                game["magnet_until"] = now + 8.0
                                game["score"] += 15
                            else:
                                score_multiplier = 2 if game["double_until"] > now else 1
                                game["score"] += int(orb.points * game["combo"] * score_multiplier * difficulty_config["score"])
                                game["combo"] = min(game["combo"] + 1, 9)

                for orb in game["orbs"][:]:
                    if orb.age > 7.5:
                        game["orbs"].remove(orb)
                        if orb.kind == "target":
                            game["combo"] = 1

                for particle in game["particles"][:]:
                    particle.x += particle.vx * dt * 60
                    particle.y += particle.vy * dt * 60
                    particle.life -= dt
                    if particle.life <= 0:
                        game["particles"].remove(particle)

            for orb in game["orbs"]:
                center = (int(orb.x), int(orb.y))
                draw_glow_circle(frame, center, orb.radius, orb.color)
                if orb.kind == "hazard":
                    cv2.line(frame, (center[0] - 9, center[1] - 9), (center[0] + 9, center[1] + 9), (245, 245, 245), 2, cv2.LINE_AA)
                    cv2.line(frame, (center[0] + 9, center[1] - 9), (center[0] - 9, center[1] + 9), (245, 245, 245), 2, cv2.LINE_AA)
                elif orb.kind == "bonus":
                    cv2.circle(frame, center, max(3, orb.radius // 3), (255, 255, 255), -1, cv2.LINE_AA)
                elif orb.kind == "shield":
                    cv2.putText(frame, "+", (center[0] - 8, center[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.78, (255, 255, 255), 2, cv2.LINE_AA)
                elif orb.kind == "slow":
                    cv2.putText(frame, "S", (center[0] - 8, center[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.64, (255, 255, 255), 2, cv2.LINE_AA)
                elif orb.kind == "double":
                    cv2.putText(frame, "2x", (center[0] - 12, center[1] + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 2, cv2.LINE_AA)
                elif orb.kind == "magnet":
                    cv2.putText(frame, "M", (center[0] - 9, center[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.64, (255, 255, 255), 2, cv2.LINE_AA)

            for particle in game["particles"]:
                radius = max(1, int(particle.life * 8))
                cv2.circle(frame, (int(particle.x), int(particle.y)), radius, particle.color, -1, cv2.LINE_AA)

            if player is not None:
                px, py = player
                player_center = (int(px), int(py))
                cv2.circle(frame, player_center, PLAYER_RADIUS + 14, (0, 255, 255), 1, cv2.LINE_AA)
                cv2.circle(frame, player_center, PLAYER_RADIUS, (255, 255, 255), 2, cv2.LINE_AA)
                cv2.circle(frame, player_center, 5, (0, 255, 255), -1, cv2.LINE_AA)
                if not KEYBOARD_MODE and player_speed < HIT_MIN_SPEED and game["started"] and not game["game_over"]:
                    cv2.putText(frame, "SWIPE TO SCORE", (int(px) + 24, int(py) - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 235, 255), 1, cv2.LINE_AA)
            else:
                cv2.putText(frame, "PLAYER LOST", (width // 2 - 105, height - 34), cv2.FONT_HERSHEY_SIMPLEX, 0.76, (0, 80, 255), 2, cv2.LINE_AA)

            draw_hud(
                frame,
                game["score"],
                game["combo"],
                game["shield"],
                time_left,
                game["level"],
                game["paused"],
                high_score,
                active_power_labels(game, now),
                difficulty_config["name"],
            )

            if game["game_over"]:
                draw_game_over(frame, game["score"], high_score, difficulty_config["name"])
            elif screen == "controls":
                draw_controls_screen(frame)
            elif not game["started"]:
                draw_main_menu(frame, selected_difficulty, selected_menu_index, high_score)

            cv2.imshow("AirDrawAI: Orbital Swarm", frame)

            raw_key = cv2.waitKeyEx(1)
            key = raw_key & 0xFF

            if key in (ord("q"), 27):
                if screen == "controls":
                    screen = "menu"
                    continue
                break

            if screen == "controls":
                if key in (13, 32):
                    screen = "menu"
                continue

            if not game["started"]:
                if raw_key in (KEY_UP, ord("w"), ord("W")):
                    selected_menu_index = (selected_menu_index - 1) % len(MENU_ITEMS)
                elif raw_key in (KEY_DOWN, ord("s"), ord("S")):
                    selected_menu_index = (selected_menu_index + 1) % len(MENU_ITEMS)
                elif chr(key).lower() in DIFFICULTIES:
                    selected_difficulty = chr(key).lower()
                    game = reset_game(selected_difficulty)
                    last_frame_time = time.monotonic()
                    previous_player = None
                elif key in (13, 32):
                    selected_item = MENU_ITEMS[selected_menu_index]
                    if selected_item == "Start Game":
                        game["started"] = True
                        game["start_time"] = time.monotonic()
                        game["last_spawn"] = 0.0
                    elif selected_item == "Difficulty":
                        keys = list(DIFFICULTIES)
                        next_index = (keys.index(selected_difficulty) + 1) % len(keys)
                        selected_difficulty = keys[next_index]
                        game = reset_game(selected_difficulty)
                        last_frame_time = time.monotonic()
                        previous_player = None
                    elif selected_item == "Controls":
                        screen = "controls"
                    elif selected_item == "Quit":
                        break
                continue

            if key == 32 and not game["started"] and player is not None:
                game["started"] = True
                game["start_time"] = time.monotonic()
                game["last_spawn"] = 0.0
            elif key == ord("r"):
                game = reset_game(selected_difficulty)
                last_frame_time = time.monotonic()
                previous_player = None
                screen = "menu"
            elif key == ord("p") and not game["game_over"]:
                game["paused"] = not game["paused"]
                if not game["paused"]:
                    game["start_time"] = time.monotonic() - elapsed

    finally:
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
