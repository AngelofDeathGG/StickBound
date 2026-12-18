"""Terreno dibujado por columnas, con relieve y cráteres opcionales."""

from __future__ import annotations

import math
import random

import pygame

from .config import (
    BORDER,
    CRATER_DEPTH,
    CRATER_RADIUS,
    EARTH,
    EARTH_DARK,
    EARTH_LIGHT,
    GRASS,
    GRASS_DARK,
    GRASS_LIGHT,
    HEIGHT,
    MAPS,
    WIDTH,
)


def _gauss(x: float, center: float, width: float) -> float:
    return math.exp(-((x - center) / width) ** 2)


class Terrain:
    """Una altura por columna. Es simple, rápida y permite cráteres."""

    def __init__(self, map_info: dict | None = None) -> None:
        self.map_info = map_info or MAPS[0]
        self.width = WIDTH
        self.max_surface = 560
        self.min_surface = 470
        self.heights: list[float] = []
        self.decorations: list[tuple[int, str, float]] = []
        self._generate()

    @property
    def name(self) -> str:
        return self.map_info["name"]

    def _generate(self) -> None:
        random.seed(self.map_info.get("seed", 1))
        heights: list[float] = []
        for x in range(self.width):
            t = x / max(1, self.width - 1)
            h = 526.0
            h += 2.8 * math.sin(t * math.tau * 5.2 + 0.4)
            h += 1.7 * math.sin(t * math.tau * 11.0 + 1.3)
            h -= 36.0 * _gauss(t, 0.155, 0.055)
            h -= 14.0 * _gauss(t, 0.325, 0.090)
            h -= 28.0 * _gauss(t, 0.505, 0.070)
            h -= 21.0 * _gauss(t, 0.690, 0.080)
            h -= 38.0 * _gauss(t, 0.855, 0.055)
            h += 4.0 * _gauss(t, 0.24, 0.045)
            h += 3.0 * _gauss(t, 0.94, 0.040)
            # Pequeños escalones/planicies utilizables para colocarse.
            h -= 5.0 * _gauss(t, 0.08, 0.025)
            h -= 4.0 * _gauss(t, 0.42, 0.035)
            h -= 3.0 * _gauss(t, 0.76, 0.030)
            h = max(self.min_surface, min(546.0, h))
            heights.append(h)

        # Suavizado mínimo para que el trazado se vea limpio.
        for _ in range(2):
            smoothed = heights[:]
            for i in range(1, len(heights) - 1):
                smoothed[i] = heights[i] * 0.72 + (heights[i - 1] + heights[i + 1]) * 0.14
            heights = smoothed
        self.heights = heights

        self.decorations = []
        for _ in range(72):
            x = random.randint(10, WIDTH - 11)
            kind = random.choices(["grass", "grass", "grass", "flower", "stone"], [5, 5, 5, 1, 2])[0]
            scale = random.uniform(0.65, 1.3)
            self.decorations.append((x, kind, scale))

    def surface_y(self, x: float) -> float:
        if x <= 0:
            return self.heights[0]
        if x >= self.width - 1:
            return self.heights[-1]
        i = int(x)
        frac = x - i
        return self.heights[i] * (1.0 - frac) + self.heights[i + 1] * frac

    def blocks_line(self, x1: float, y1: float, x2: float, y2: float) -> bool:
        """True si el terreno se interpone en algún punto del segmento."""
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1.0:
            return False
        steps = max(2, int(length / 3.0))
        for i in range(1, steps):
            t = i / steps
            px = x1 + dx * t
            py = y1 + dy * t
            if px < 0 or px > self.width - 1:
                continue
            if py > self.surface_y(px) + 1.0:
                return True
        return False

    def carve(self, cx: float, radius: int = CRATER_RADIUS, depth: int = CRATER_DEPTH) -> bool:
        """Hunde el terreno alrededor de un impacto. Devuelve True si cambió algo."""
        left = max(0, int(cx - radius))
        right = min(self.width - 1, int(cx + radius))
        changed = False
        for x in range(left, right + 1):
            dist = abs(x - cx) / max(1, radius)
            if dist >= 1.0:
                continue
            # Cráter redondeado, con bordes algo levantados.
            bowl = (1.0 - dist * dist) ** 1.35
            extra = depth * bowl
            if dist > 0.78:
                extra = -2.8 * ((dist - 0.78) / 0.22) * (1.0 - (dist - 0.78) / 0.22)
            new_height = min(self.max_surface, self.heights[x] + extra)
            new_height = max(self.min_surface, new_height)
            if abs(new_height - self.heights[x]) > 0.01:
                self.heights[x] = new_height
                changed = True
        return changed

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0), *, detailed: bool = True) -> None:
        ox, oy = offset
        step = 3
        top_points: list[tuple[float, float]] = []
        for x in range(0, WIDTH, step):
            top_points.append((x + ox, self.heights[x] + oy))
        top_points.append((WIDTH - 1 + ox, self.heights[-1] + oy))

        ground_poly = top_points + [(WIDTH + ox, HEIGHT + 40 + oy), (ox, HEIGHT + 40 + oy)]
        pygame.draw.polygon(surface, EARTH_DARK, ground_poly)

        # Capa de tierra y franja de césped siguiendo el contorno.
        earth_layer = [(x, y + 3) for x, y in top_points] + [(x, y + 28) for x, y in reversed(top_points)]
        pygame.draw.polygon(surface, EARTH, earth_layer)
        light_layer = [(x, y) for x, y in top_points] + [(x, y + 8) for x, y in reversed(top_points)]
        pygame.draw.polygon(surface, GRASS_DARK, light_layer)
        grass_layer = [(x, y - 1) for x, y in top_points] + [(x, y + 4) for x, y in reversed(top_points)]
        pygame.draw.polygon(surface, GRASS, grass_layer)
        pygame.draw.lines(surface, GRASS_LIGHT, False, top_points, 2)

        if detailed:
            # Vetas del subsuelo con curvas paralelas al relieve.
            for depth, color in ((38, EARTH_LIGHT), (68, (40, 50, 47)), (104, (38, 47, 45))):
                points = []
                for x in range(0, WIDTH, 6):
                    points.append((x + ox, min(HEIGHT + 20, self.heights[x] + depth + math.sin(x * 0.045 + depth) * 2.0) + oy))
                pygame.draw.lines(surface, color, False, points, 1)

            # Puntitos de tierra.
            for x in range(14, WIDTH, 47):
                y = min(HEIGHT + 10, self.surface_y(x) + 44 + (x * 17) % 70)
                pygame.draw.circle(surface, (65, 74, 65), (x + ox, int(y) + oy), 1 + x % 3)

            self._draw_decorations(surface, offset)

    def _draw_decorations(self, surface: pygame.Surface, offset: tuple[int, int]) -> None:
        ox, oy = offset
        for x, kind, scale in self.decorations:
            y = self.surface_y(x)
            if y >= self.max_surface - 2:
                continue
            sy = int(y + oy)
            sx = int(x + ox)
            if kind == "grass":
                h = int(7 * scale)
                for i in range(3):
                    dx = (i - 1) * 3
                    pygame.draw.line(
                        surface,
                        GRASS_LIGHT if i == 1 else GRASS,
                        (sx + dx, sy - 1),
                        (sx + dx + int((i - 1) * 2), sy - h - i * 2),
                        1,
                    )
            elif kind == "flower":
                stem_h = int(9 * scale)
                pygame.draw.line(surface, GRASS_DARK, (sx, sy), (sx, sy - stem_h), 1)
                color = (255, 220, 143) if x % 2 else (183, 211, 255)
                pygame.draw.circle(surface, color, (sx, sy - stem_h), max(1, int(2 * scale)))
            elif kind == "stone":
                w = max(3, int(5 * scale))
                h = max(2, int(3 * scale))
                pygame.draw.ellipse(surface, (76, 86, 79), (sx - w // 2, sy - h, w, h))
                pygame.draw.ellipse(surface, (113, 123, 110), (sx - w // 2, sy - h, w, max(1, h // 2)), 1)

    def draw_preview(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        rect = pygame.Rect(rect)
        pygame.draw.rect(surface, (11, 24, 41), rect, border_radius=10)
        horizon_y = rect.y + rect.height * 0.58
        pygame.draw.rect(surface, (22, 43, 62), (rect.x, rect.y, rect.width, int(rect.height * 0.62)), border_radius=10)
        pygame.draw.circle(surface, (255, 198, 119), (rect.right - 30, rect.y + 24), 9)
        steps = 42
        points = [(rect.x, rect.bottom)]
        for i in range(steps + 1):
            t = i / steps
            x = int(t * (WIDTH - 1))
            y = self.surface_y(x)
            py = horizon_y + (y - 490) * 0.42
            points.append((rect.x + t * rect.width, min(rect.bottom - 3, py)))
        points.append((rect.right, rect.bottom))
        pygame.draw.polygon(surface, (40, 60, 54), points)
        line = [(rect.x + (i / steps) * rect.width, min(rect.bottom - 3, horizon_y + (self.surface_y(int((i / steps) * (WIDTH - 1))) - 490) * 0.42)) for i in range(steps + 1)]
        pygame.draw.lines(surface, GRASS_LIGHT, False, line, 2)
        pygame.draw.rect(surface, BORDER, rect, width=1, border_radius=10)
