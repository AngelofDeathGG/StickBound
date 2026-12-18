"""Coordenadas compartidas por la lógica de entrada y el dibujado."""

from __future__ import annotations

import pygame


def menu_regions() -> dict[str, pygame.Rect]:
    return {
        "card": pygame.Rect(240, 212, 800, 392),
        "left": pygame.Rect(270, 294, 364, 62),
        "right": pygame.Rect(646, 294, 364, 62),
        "destruct": pygame.Rect(270, 376, 364, 74),
        "map": pygame.Rect(646, 376, 364, 74),
        "map_prev": pygame.Rect(940, 398, 28, 28),
        "map_next": pygame.Rect(974, 398, 28, 28),
        "start": pygame.Rect(270, 474, 740, 64),
        "footer": pygame.Rect(240, 620, 800, 74),
    }


def gameover_regions() -> dict[str, pygame.Rect]:
    return {
        "card": pygame.Rect(330, 132, 620, 474),
        "rematch": pygame.Rect(365, 518, 268, 62),
        "menu": pygame.Rect(647, 518, 268, 62),
    }
