"""Constantes, paleta y reglas compartidas por StickBound."""

from __future__ import annotations

import pygame

# ---------------------------------------------------------------- ventana
WIDTH = 1280
HEIGHT = 720
FPS = 60

WORLD_TOP = 82
WORLD_BOTTOM = 590
HUD_Y = 590
CENTER_X = WIDTH // 2

# Mitad superior del campo de batalla (50 % de altura).
HIGH_ALTITUDE_Y = WORLD_TOP + (WORLD_BOTTOM - WORLD_TOP) * 0.5
HIGH_ALTITUDE_DAMAGE_MULT = 1.3
MEDIUM_ALTITUDE_DAMAGE_MULT = 1.0
LOW_ALTITUDE_DAMAGE_MULT = 0.5
# Franja de altura "media" alrededor de la mitad del mapa.
ALTITUDE_MEDIUM_BAND = (WORLD_BOTTOM - WORLD_TOP) * 0.125

# ---------------------------------------------------------------- reglas
TURN_TIME = 20.0
TURN_GRACE = 1.15
MAX_MOVE = 100.0
MOVE_SPEED = 150.0
MOVE_DRAIN = 90.0
ANGLE_MIN = 8.0
ANGLE_MAX = 82.0
ANGLE_DEFAULT = 45.0
ANGLE_SPEED = 48.0
CHARGE_TIME = 1.35
GRAVITY = 680.0
MIN_LAUNCH_SPEED = 260.0
MAX_LAUNCH_SPEED = 900.0
MAX_HEALTH = 100.0

# Escopeta: se desbloquea al eliminar a un enemigo.
SHOTGUN_RANGE = 900.0
SHOTGUN_HEAD_RADIUS = 12.0
SHOTGUN_BODY_DAMAGE = 25.0
SHOTGUN_ANGLE_MIN = -40.0

# Zonas de daño de la explosión según dónde golpee al stickman.
DAMAGE_HEAD_MULT = 1.45
DAMAGE_BODY_MULT = 1.0
DAMAGE_LEGS_MULT = 0.35
TERRAIN_SHIELD_MULT = 0.15

# Láser definitivo: se desbloquea al quedarse con un solo stickman.
ULTIMATE_DAMAGE = 80.0
ULTIMATE_RANGE = 1500.0

BLAST_RADIUS = 86.0
MAX_BLAST_DAMAGE = 64.0
CRATER_RADIUS = 66
CRATER_DEPTH = 34

# Viento: fuerza de 1 a 10 y dirección horizontal.
WIND_MIN_STRENGTH = 1
WIND_MAX_STRENGTH = 10
WIND_ACCEL_PER_LEVEL = 20.0

STICK_HEIGHT = 62
MIN_UNIT_SPACING = 64
PLACEMENT_MOVE_SPEED = 260.0

# ---------------------------------------------------------------- colores
SKY_TOP = (7, 16, 34)
SKY_MID = (20, 44, 72)
SKY_HORIZON = (65, 111, 128)
SUN = (255, 209, 133)

BLUE = (62, 148, 255)
BLUE_LIGHT = (139, 197, 255)
BLUE_DARK = (26, 78, 159)

RED = (255, 82, 96)
RED_LIGHT = (255, 161, 168)
RED_DARK = (158, 39, 56)

GOLD = (255, 199, 92)
GOLD_LIGHT = (255, 229, 157)
WHITE = (241, 247, 255)
TEXT = (230, 239, 250)
MUTED = (151, 171, 196)
DIM = (92, 111, 138)

PANEL = (12, 23, 41)
PANEL_LIGHT = (20, 36, 60)
PANEL_ALT = (27, 47, 75)
BORDER = (53, 78, 113)
BORDER_LIGHT = (87, 119, 160)
BLACK = (5, 9, 15)

HEALTH_GREEN = (57, 215, 125)
HEALTH_YELLOW = (255, 202, 64)
HEALTH_RED = (245, 67, 77)

GRASS = (80, 169, 105)
GRASS_LIGHT = (129, 207, 127)
GRASS_DARK = (45, 111, 77)
EARTH = (51, 62, 58)
EARTH_DARK = (29, 38, 39)
EARTH_LIGHT = (67, 80, 68)

FIRE = [(255, 240, 178), (255, 195, 74), (255, 119, 45), (220, 57, 34)]
SMOKE = [(84, 80, 77), (54, 57, 61), (36, 42, 47)]


MAPS = [
    {
        "name": "Colinas de Cobalto",
        "short": "COLINAS",
        "description": "Terreno llano con lomas suaves para ganar altura.",
        "seed": 9184,
    },
]

SIDE_NAMES = {"left": "IZQUIERDA", "right": "DERECHA"}

# Piedra, papel o tijera.
RPS_NAMES = {"rock": "PIEDRA", "paper": "PAPEL", "scissors": "TIJERA"}
RPS_ICONS = ("rock", "paper", "scissors")
RPS_BEATS = {("rock", "scissors"), ("paper", "rock"), ("scissors", "paper")}
RPS_KEYS = {
    pygame.K_a: (0, "rock"),
    pygame.K_s: (0, "paper"),
    pygame.K_d: (0, "scissors"),
    pygame.K_7: (1, "rock"),
    pygame.K_8: (1, "paper"),
    pygame.K_9: (1, "scissors"),
    pygame.K_KP7: (1, "rock"),
    pygame.K_KP8: (1, "paper"),
    pygame.K_KP9: (1, "scissors"),
}
RPS_KEY_LABELS = (("A", "S", "D"), ("7", "8", "9"))

# Cada jugador tiene su propio bloque de teclas, sin importar el lado del mapa.
BATTLE_CONTROLS = {
    0: {
        "left": (pygame.K_a,),
        "right": (pygame.K_d,),
        "up": (pygame.K_w,),
        "down": (pygame.K_s,),
        "charge": (pygame.K_SPACE,),
        "launch": (pygame.K_z,),
        "weapon": (pygame.K_e,),
        "move_hint": "A  D   mover",
        "angle_hint": "W  S   ajustar",
        "weapon_hint": "E  cambiar",
        "fire_hint": "Z  dispara",
    },
    1: {
        "left": (pygame.K_LEFT,),
        "right": (pygame.K_RIGHT,),
        "up": (pygame.K_UP,),
        "down": (pygame.K_DOWN,),
        "charge": (pygame.K_0, pygame.K_KP0),
        "launch": (),
        "weapon": (pygame.K_RETURN,),
        "move_hint": "←  →   mover",
        "angle_hint": "↑  ↓   ajustar",
        "weapon_hint": "Enter  cambiar",
        "fire_hint": "0  dispara",
    },
}

MENU_ACCEPT_KEYS = (
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_SPACE,
    pygame.K_z,
    pygame.K_0,
    pygame.K_KP0,
)
GAMEOVER_REMATCH_KEYS = (
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_r,
    pygame.K_z,
    pygame.K_0,
    pygame.K_KP0,
)


def health_color(ratio: float) -> tuple[int, int, int]:
    """Verde -> amarillo -> rojo sin saltos bruscos."""
    ratio = max(0.0, min(1.0, ratio))
    if ratio > 0.58:
        return HEALTH_GREEN
    if ratio > 0.28:
        return HEALTH_YELLOW
    return HEALTH_RED


def team_color(team: int) -> tuple[int, int, int]:
    return BLUE if team == 0 else RED


def team_light(team: int) -> tuple[int, int, int]:
    return BLUE_LIGHT if team == 0 else RED_LIGHT


def team_dark(team: int) -> tuple[int, int, int]:
    return BLUE_DARK if team == 0 else RED_DARK


def lerp_color(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )
