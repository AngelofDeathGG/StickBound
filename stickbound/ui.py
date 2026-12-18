"""Pequeños helpers de dibujo para mantener las pantallas consistentes."""

from __future__ import annotations

import math
from typing import Iterable

import pygame

from .config import (
    BORDER,
    MUTED,
    PANEL,
    PANEL_LIGHT,
    TEXT,
    WHITE,
    lerp_color,
)

_FONTS: dict[tuple[str, int, bool], pygame.font.Font] = {}
_FONT_NAMES = {
    "body": "segoeui,trebuchetms,arial",
    "display": "bahnschrift,segoeui,arial",
    "mono": "consolas,couriernew",
}


def font(size: int, bold: bool = False, family: str = "body") -> pygame.font.Font:
    key = (family, size, bold)
    cached = _FONTS.get(key)
    if cached is None:
        cached = pygame.font.SysFont(_FONT_NAMES.get(family, family), size, bold=bold)
        _FONTS[key] = cached
    return cached


def text(
    surface: pygame.Surface,
    content: str,
    size: int,
    color: tuple[int, ...] = TEXT,
    pos: tuple[float, float] = (0, 0),
    anchor: str = "topleft",
    bold: bool = False,
    shadow: bool = False,
    alpha: int = 255,
    family: str = "body",
) -> pygame.Rect:
    if not content:
        return pygame.Rect(pos, (0, 0))
    rendered = font(size, bold=bold, family=family).render(str(content), True, color)
    rect = rendered.get_rect()
    setattr(rect, anchor, (round(pos[0]), round(pos[1])))
    if shadow:
        dark = font(size, bold=bold, family=family).render(str(content), True, (0, 0, 0))
        dark.set_alpha(150 if alpha >= 255 else int(alpha * 0.55))
        surface.blit(dark, rect.move(2, 3))
    if alpha < 255:
        rendered = rendered.copy()
        rendered.set_alpha(max(0, min(255, alpha)))
    surface.blit(rendered, rect)
    return rect


def multiline(
    surface: pygame.Surface,
    content: str,
    size: int,
    color: tuple[int, ...],
    pos: tuple[float, float],
    anchor: str = "topleft",
    gap: int = 4,
    bold: bool = False,
    shadow: bool = False,
    family: str = "body",
) -> pygame.Rect:
    lines = content.split("\n")
    line_font = font(size, bold=bold, family=family)
    heights = [line_font.size(line)[1] for line in lines]
    total_h = sum(heights) + gap * (len(lines) - 1)
    max_w = max((line_font.size(line)[0] for line in lines), default=0)
    box = pygame.Rect(0, 0, max_w, total_h)
    setattr(box, anchor, (round(pos[0]), round(pos[1])))
    y = box.y
    for line, h in zip(lines, heights):
        text(surface, line, size, color, (box.centerx, y), "midtop", bold, shadow, family=family)
        y += h + gap
    return box


def rect_alpha(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, ...],
    radius: int = 0,
    alpha: int = 255,
) -> None:
    rect = pygame.Rect(rect)
    if alpha >= 255:
        pygame.draw.rect(surface, color, rect, border_radius=radius)
        return
    layer = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(layer, (*color[:3], max(0, min(255, alpha))), layer.get_rect(), border_radius=radius)
    surface.blit(layer, rect.topleft)


def panel(
    surface: pygame.Surface,
    rect: pygame.Rect | tuple[int, int, int, int],
    fill: tuple[int, int, int] = PANEL,
    border: tuple[int, int, int] | None = BORDER,
    radius: int = 16,
    alpha: int = 232,
    border_width: int = 1,
    shadow: bool = True,
) -> pygame.Rect:
    rect = pygame.Rect(rect)
    if shadow:
        shade = pygame.Surface((rect.width + 10, rect.height + 12), pygame.SRCALPHA)
        pygame.draw.rect(shade, (0, 0, 0, 75), (5, 7, rect.width, rect.height), border_radius=radius + 2)
        surface.blit(shade, (rect.x - 2, rect.y - 2))
    rect_alpha(surface, rect, fill, radius=radius, alpha=alpha)
    if border:
        if alpha < 255:
            layer = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(
                layer,
                (*border, alpha),
                layer.get_rect(),
                width=border_width,
                border_radius=radius,
            )
            surface.blit(layer, rect.topleft)
        else:
            pygame.draw.rect(surface, border, rect, width=border_width, border_radius=radius)
    return rect


def bar(
    surface: pygame.Surface,
    rect: pygame.Rect | tuple[int, int, int, int],
    ratio: float,
    fill: tuple[int, int, int],
    back: tuple[int, int, int] = (8, 15, 26),
    border: tuple[int, int, int] = BORDER,
    radius: int = 7,
    shine: bool = True,
) -> pygame.Rect:
    rect = pygame.Rect(rect)
    ratio = max(0.0, min(1.0, ratio))
    pygame.draw.rect(surface, (0, 0, 0), rect.move(0, 2), border_radius=radius)
    pygame.draw.rect(surface, back, rect, border_radius=radius)
    if ratio > 0.001:
        width = max(2, int(rect.width * ratio))
        inner = pygame.Rect(rect.x + 2, rect.y + 2, max(1, width - 4), rect.height - 4)
        pygame.draw.rect(surface, fill, inner, border_radius=max(2, radius - 2))
        if shine and inner.height >= 7:
            shine_rect = pygame.Rect(inner.x + 2, inner.y + 2, max(1, inner.width - 4), max(2, inner.height // 3))
            light = lerp_color(fill, WHITE, 0.26)
            pygame.draw.rect(surface, light, shine_rect, border_radius=max(1, radius - 3))
    pygame.draw.rect(surface, border, rect, width=1, border_radius=radius)
    return rect


def button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    *,
    active: bool = False,
    hover: bool = False,
    accent: tuple[int, int, int] = (62, 148, 255),
    size: int = 22,
    sublabel: str | None = None,
    icon: str | None = None,
    disabled: bool = False,
) -> None:
    rect = pygame.Rect(rect)
    if disabled:
        fill = (19, 28, 42)
        border = (42, 55, 73)
        label_color = (88, 102, 121)
    elif active:
        fill = lerp_color(PANEL_LIGHT, accent, 0.24)
        border = lerp_color(accent, WHITE, 0.18 if hover else 0.02)
        label_color = WHITE
    else:
        fill = lerp_color(PANEL_LIGHT, accent, 0.07 if hover else 0.0)
        border = lerp_color(BORDER, accent, 0.55 if hover else 0.16)
        label_color = WHITE if hover else TEXT

    if not disabled and (active or hover):
        glow = pygame.Surface((rect.width + 24, rect.height + 24), pygame.SRCALPHA)
        pygame.draw.rect(
            glow,
            (*accent[:3], 24 if active else 14),
            glow.get_rect(),
            border_radius=20,
        )
        surface.blit(glow, (rect.x - 12, rect.y - 12))
    panel(surface, rect, fill=fill, border=border, radius=14, alpha=246, border_width=2 if active else 1)

    if icon:
        text(surface, icon, size + 4, accent if not disabled else label_color, (rect.x + 20, rect.centery), "midleft", True)
    center_x = rect.centerx + (10 if icon else 0)
    if sublabel:
        text(surface, label, size, label_color, (center_x, rect.centery - 11), "center", True)
        text(surface, sublabel, 13, MUTED if not disabled else (76, 88, 105), (center_x, rect.centery + 13), "center")
    else:
        text(surface, label, size, label_color, (center_x, rect.centery), "center", True)


def switch(
    surface: pygame.Surface,
    rect: pygame.Rect,
    enabled: bool,
    accent: tuple[int, int, int] = (57, 215, 125),
    hover: bool = False,
) -> None:
    rect = pygame.Rect(rect)
    track = pygame.Rect(rect.x, rect.y, 58, 30)
    if enabled:
        fill = lerp_color(accent, (0, 0, 0), 0.16)
        border = lerp_color(accent, WHITE, 0.12 if not hover else 0.3)
    else:
        fill = (31, 43, 59)
        border = (72, 90, 113)
    panel(surface, track, fill=fill, border=border, radius=15, alpha=255, border_width=2, shadow=False)
    knob_x = track.right - 16 if enabled else track.x + 16
    pygame.draw.circle(surface, (5, 9, 15), (knob_x, track.centery + 1), 11)
    pygame.draw.circle(surface, WHITE if enabled else (143, 158, 177), (knob_x, track.centery), 10)
    text(
        surface,
        "SÍ" if enabled else "NO",
        14,
        accent if enabled else MUTED,
        (track.right + 12, track.centery),
        "midleft",
        True,
    )


def dashed_line(
    surface: pygame.Surface,
    color: tuple[int, ...],
    start: tuple[float, float],
    end: tuple[float, float],
    dash: int = 8,
    gap: int = 7,
    width: int = 2,
) -> None:
    sx, sy = start
    ex, ey = end
    dx, dy = ex - sx, ey - sy
    length = math.hypot(dx, dy)
    if length <= 0:
        return
    ux, uy = dx / length, dy / length
    cursor = 0.0
    while cursor < length:
        p1 = (sx + ux * cursor, sy + uy * cursor)
        p2 = (sx + ux * min(length, cursor + dash), sy + uy * min(length, cursor + dash))
        pygame.draw.line(surface, color, p1, p2, width)
        cursor += dash + gap


def glow_circle(
    surface: pygame.Surface,
    center: tuple[int, int],
    radius: int,
    color: tuple[int, int, int],
    alpha: int = 80,
    rings: int = 4,
) -> None:
    size = radius * 2 + 12
    layer = pygame.Surface((size, size), pygame.SRCALPHA)
    for i in range(rings, 0, -1):
        r = int(radius * i / rings)
        a = max(1, int(alpha * (1 - i / (rings + 1)) ** 1.5))
        pygame.draw.circle(layer, (*color, a), (size // 2, size // 2), r)
    surface.blit(layer, (center[0] - size // 2, center[1] - size // 2))


def draw_rps_icon(
    surface: pygame.Surface,
    kind: str,
    center: tuple[float, float],
    radius: float,
    color: tuple[int, int, int],
    dim: bool = False,
) -> None:
    """Iconos vectoriales para piedra, papel y tijera."""
    cx, cy = int(center[0]), int(center[1])
    r = int(radius)
    ink = (9, 15, 25) if not dim else (55, 66, 83)
    light = lerp_color(color, WHITE, 0.35)
    if dim:
        color = lerp_color(color, (38, 48, 63), 0.62)
        light = lerp_color(light, (38, 48, 63), 0.62)

    if kind == "rock":
        points = []
        for i in range(9):
            angle = math.tau * i / 9 - 0.7
            rr = r * (0.82 + 0.16 * math.sin(i * 2.4 + 0.9))
            points.append((cx + math.cos(angle) * rr, cy + math.sin(angle) * rr))
        pygame.draw.polygon(surface, ink, points)
        inner = []
        for px, py in points:
            inner.append((cx + (px - cx) * 0.88, cy + (py - cy) * 0.88))
        pygame.draw.polygon(surface, color, inner)
        pygame.draw.polygon(surface, light, inner, width=2)
        pygame.draw.line(surface, ink, (cx - r * 0.2, cy - r * 0.45), (cx + r * 0.05, cy - r * 0.05), 3)
        pygame.draw.line(surface, ink, (cx + r * 0.05, cy - r * 0.05), (cx + r * 0.4, cy + r * 0.15), 2)
        pygame.draw.circle(surface, light, (cx - r * 0.28, cy - r * 0.2), max(2, r // 10))
    elif kind == "paper":
        rect = pygame.Rect(int(cx - r * 0.62), int(cy - r * 0.82), int(r * 1.24), int(r * 1.64))
        pygame.draw.rect(surface, ink, rect.move(0, 2), border_radius=7)
        pygame.draw.rect(surface, color, rect, border_radius=6)
        fold = [(rect.right - r * 0.44, rect.y), (rect.right, rect.y + r * 0.44), (rect.right - r * 0.44, rect.y + r * 0.44)]
        pygame.draw.polygon(surface, light, fold)
        pygame.draw.lines(surface, ink, False, fold, 2)
        for i in range(3):
            y = rect.y + int(r * (0.46 + i * 0.22))
            pygame.draw.line(surface, lerp_color(color, ink, 0.35), (rect.x + 12, y), (rect.right - 13, y), 2)
    elif kind == "scissors":
        a = math.radians(-35)
        b = math.radians(35)
        p1 = (cx + math.cos(a) * r * 0.82, cy + math.sin(a) * r * 0.82)
        p2 = (cx + math.cos(b) * r * 0.82, cy + math.sin(b) * r * 0.82)
        start1 = (cx - math.cos(a) * r * 0.35, cy - math.sin(a) * r * 0.35)
        start2 = (cx - math.cos(b) * r * 0.35, cy - math.sin(b) * r * 0.35)
        pygame.draw.line(surface, ink, start1, p1, max(6, r // 5))
        pygame.draw.line(surface, color, start1, p1, max(3, r // 9))
        pygame.draw.line(surface, ink, start2, p2, max(6, r // 5))
        pygame.draw.line(surface, color, start2, p2, max(3, r // 9))
        pygame.draw.circle(surface, ink, (p1[0] - 6, p1[1] + 10), int(r * 0.24), max(2, r // 9))
        pygame.draw.circle(surface, ink, (p2[0] + 6, p2[1] + 10), int(r * 0.24), max(2, r // 9))
        pygame.draw.circle(surface, color, (p1[0] - 6, p1[1] + 10), int(r * 0.24), max(2, r // 14))
        pygame.draw.circle(surface, color, (p2[0] + 6, p2[1] + 10), int(r * 0.24), max(2, r // 14))
        pygame.draw.circle(surface, light, (cx, cy), max(2, r // 10))
    else:
        pygame.draw.circle(surface, color, (cx, cy), r)


def draw_crown(surface: pygame.Surface, center: tuple[float, float], size: int, color: tuple[int, int, int]) -> None:
    cx, cy = center
    w = size
    h = size * 0.72
    pts = [
        (cx - w / 2, cy + h / 3),
        (cx - w / 2, cy - h / 3),
        (cx - w / 6, cy + h / 12),
        (cx, cy - h / 2),
        (cx + w / 6, cy + h / 12),
        (cx + w / 2, cy - h / 3),
        (cx + w / 2, cy + h / 3),
    ]
    pygame.draw.polygon(surface, (8, 12, 21), [(x, y + 3) for x, y in pts])
    pygame.draw.polygon(surface, color, pts)
    pygame.draw.polygon(surface, lerp_color(color, WHITE, 0.45), pts, 2)
    for gx in (-0.23, 0, 0.23):
        pygame.draw.circle(surface, lerp_color(color, WHITE, 0.55), (int(cx + w * gx), int(cy + h * 0.15)), max(2, size // 14))


def draw_wind_arrow(
    surface: pygame.Surface,
    center: tuple[float, float],
    size: float,
    direction: int,
    color: tuple[int, int, int],
    outline: tuple[int, int, int] = (5, 9, 15),
) -> None:
    """Flecha direccional estilo Windows (bloque con punta) para el viento."""
    cx, cy = center
    d = 1 if direction >= 0 else -1
    s = float(size)

    def pt(dx: float, dy: float) -> tuple[int, int]:
        return (int(round(cx + d * dx * s)), int(round(cy + dy * s)))

    shape = [
        pt(-0.62, -0.15),
        pt(0.12, -0.15),
        pt(0.12, -0.42),
        pt(0.68, 0.0),
        pt(0.12, 0.42),
        pt(0.12, 0.15),
        pt(-0.62, 0.15),
    ]
    pygame.draw.polygon(surface, outline, [(px - d, py + 2) for px, py in shape])
    pygame.draw.polygon(surface, color, shape)
    pygame.draw.polygon(surface, lerp_color(color, WHITE, 0.45), shape, 1)


def draw_shotgun_icon(
    surface: pygame.Surface,
    center: tuple[float, float],
    width: int = 46,
    color: tuple[int, int, int] = (216, 224, 238),
    facing: int = 1,
) -> None:
    """Escopeta estilizada de perfil. `facing` = 1 mira a la derecha."""
    w = max(16, int(width))
    h = max(12, int(w * 0.36))
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    ink = (6, 10, 17)
    wood = (156, 101, 58)
    wood_dark = (92, 60, 36)

    # Culata de madera.
    stock = [(0, h * 0.32), (w * 0.28, h * 0.30), (w * 0.28, h * 0.62), (w * 0.10, h * 0.96), (0, h * 0.96)]
    pygame.draw.polygon(layer, ink, stock)
    inner = [(2, h * 0.38), (w * 0.25, h * 0.36), (w * 0.25, h * 0.58), (w * 0.09, h * 0.88), (2, h * 0.88)]
    pygame.draw.polygon(layer, wood, inner)
    pygame.draw.line(layer, wood_dark, (w * 0.06, h * 0.52), (w * 0.24, h * 0.5), max(1, int(h * 0.06)))

    # Cañones dobles.
    for off in (0.34, 0.54):
        y = h * off
        pygame.draw.line(layer, ink, (w * 0.25, y + 2), (w * 0.99, y), max(3, int(h * 0.12)))
        pygame.draw.line(layer, color, (w * 0.27, y + 2), (w * 0.97, y), max(2, int(h * 0.07)))
    # Guardamanos.
    pygame.draw.line(layer, ink, (w * 0.40, h * 0.66), (w * 0.66, h * 0.62), max(3, int(h * 0.12)))
    pygame.draw.line(layer, wood_dark, (w * 0.41, h * 0.66), (w * 0.65, h * 0.62), max(2, int(h * 0.06)))
    # Gatillo.
    pygame.draw.arc(layer, ink, (w * 0.24, h * 0.42, w * 0.16, h * 0.4), math.pi, math.tau, 2)

    if facing < 0:
        layer = pygame.transform.flip(layer, True, False)
    rect = layer.get_rect(center=(round(center[0]), round(center[1])))
    surface.blit(layer, rect.topleft)


def draw_laser_icon(
    surface: pygame.Surface,
    center: tuple[float, float],
    width: int = 36,
    color: tuple[int, int, int] = (255, 120, 130),
    facing: int = 1,
) -> None:
    """Emisor de láser con un haz fino. `facing` = 1 apunta a la derecha."""
    w = max(16, int(width))
    h = max(12, int(w * 0.44))
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    ink = (6, 10, 17)
    body = pygame.Rect(int(w * 0.06), int(h * 0.3), int(w * 0.34), int(h * 0.42))
    pygame.draw.rect(layer, ink, body.inflate(4, 4), border_radius=4)
    pygame.draw.rect(layer, (176, 184, 200), body, border_radius=3)
    lens = (body.right, int(h * 0.5))
    pygame.draw.circle(layer, ink, lens, max(3, int(h * 0.2)))
    pygame.draw.circle(layer, color, lens, max(2, int(h * 0.14)))
    beam_y = int(h * 0.5)
    pygame.draw.line(layer, (*color, 90), (body.right, beam_y), (w - 2, beam_y), max(4, int(h * 0.22)))
    pygame.draw.line(layer, (*color, 255), (body.right, beam_y), (w - 2, beam_y), max(1, int(h * 0.08)))

    if facing < 0:
        layer = pygame.transform.flip(layer, True, False)
    rect = layer.get_rect(center=(round(center[0]), round(center[1])))
    surface.blit(layer, rect.topleft)


def draw_bomb_icon(surface: pygame.Surface, center: tuple[float, float], radius: int, color: tuple[int, int, int]) -> None:
    cx, cy = int(center[0]), int(center[1])
    pygame.draw.circle(surface, (7, 11, 18), (cx + 2, cy + 3), radius + 2)
    pygame.draw.circle(surface, (29, 35, 47), (cx, cy), radius)
    pygame.draw.circle(surface, (53, 64, 82), (cx, cy), radius, max(1, radius // 4))
    pygame.draw.circle(surface, (104, 121, 142), (cx - radius // 3, cy - radius // 3), max(2, radius // 4))
    fuse_start = (cx + radius // 2, cy - radius // 2)
    fuse_end = (cx + radius + 6, cy - radius - 7)
    pygame.draw.line(surface, (160, 122, 74), fuse_start, fuse_end, 2)
    pygame.draw.circle(surface, color, fuse_end, max(2, radius // 3))
