"""Stickmen, bombas y efectos visuales del campo de batalla."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame

from . import ui
from .config import (
    BLACK,
    GOLD,
    GOLD_LIGHT,
    GRAVITY,
    HEALTH_RED,
    MAX_HEALTH,
    PANEL,
    SKY_TOP,
    TEXT,
    WHITE,
    health_color,
    lerp_color,
    team_color,
    team_dark,
    team_light,
)


# ------------------------------------------------------------------ utilidades


def _distance_point_segment(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + dx * t), py - (ay + dy * t))


def _limb(surface: pygame.Surface, color: tuple[int, int, int], a: tuple[float, float], b: tuple[float, float], width: int = 3) -> None:
    p1 = (round(a[0]), round(a[1]))
    p2 = (round(b[0]), round(b[1]))
    pygame.draw.line(surface, (3, 7, 12), p1, p2, width + 3)
    pygame.draw.line(surface, color, p1, p2, width)
    pygame.draw.circle(surface, (3, 7, 12), p1, max(1, width // 2 + 1))
    pygame.draw.circle(surface, color, p1, max(1, width // 2))


# ------------------------------------------------------------------ stickman


class Stickman:
    def __init__(self, team: int, number: int, x: float, y: float, facing: int) -> None:
        self.team = team
        self.number = number
        self.x = float(x)
        self.y = float(y)
        self.facing = 1 if facing >= 0 else -1
        self.health = MAX_HEALTH
        self.alive = True
        self.hit_flash = 0.0
        self.walk_phase = 0.0
        self.death_x = x
        self.death_y = y

    @property
    def color(self) -> tuple[int, int, int]:
        return team_color(self.team)

    @property
    def light(self) -> tuple[int, int, int]:
        return team_light(self.team)

    @property
    def dark(self) -> tuple[int, int, int]:
        return team_dark(self.team)

    @property
    def ratio(self) -> float:
        return max(0.0, min(1.0, self.health / MAX_HEALTH))

    @property
    def head(self) -> tuple[float, float]:
        return (self.x, self.y - 55)

    @property
    def shoulder(self) -> tuple[float, float]:
        return (self.x, self.y - 44)

    @property
    def torso_center(self) -> tuple[float, float]:
        return (self.x, self.y - 32)

    def set_ground(self, y: float) -> None:
        self.y = float(y)

    def update_visual(self, dt: float) -> None:
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if not self.alive:
            self.death_x = self.x
            self.death_y = self.y

    def damage(self, amount: float) -> float:
        if not self.alive:
            return 0.0
        before = self.health
        self.health = max(0.0, self.health - amount)
        self.hit_flash = 0.18
        if self.health <= 0:
            self.alive = False
            self.death_x, self.death_y = self.x, self.y
        return before - self.health

    def hand_pos(self, angle_deg: float) -> tuple[float, float]:
        rad = math.radians(angle_deg)
        dist = 24.0
        return (
            self.x + self.facing * math.cos(rad) * dist,
            self.shoulder[1] - math.sin(rad) * dist,
        )

    def muzzle_pos(self, angle_deg: float) -> tuple[float, float]:
        hx, hy = self.hand_pos(angle_deg)
        rad = math.radians(angle_deg)
        return (hx + self.facing * math.cos(rad) * 10, hy - math.sin(rad) * 10)

    def hit_by_point(self, px: float, py: float, radius: float = 7.0) -> bool:
        if not self.alive:
            return False
        head_d = math.hypot(px - self.head[0], py - self.head[1])
        if head_d <= 10 + radius:
            return True
        torso = _distance_point_segment(px, py, self.x, self.y - 50, self.x, self.y - 24)
        if torso <= 8 + radius:
            return True
        # Piernas y brazo extendido: un poco más indulgentes para que se sienta justo.
        legs = _distance_point_segment(px, py, self.x, self.y - 24, self.x, self.y - 2)
        return legs <= 6 + radius

    def distance_to(self, px: float, py: float) -> float:
        return _distance_point_segment(px, py, self.x, self.y - 58, self.x, self.y - 4)

    def blast_zone(self, px: float, py: float) -> tuple[float, str, tuple[float, float]]:
        """Devuelve (distancia, zona afectada, punto de esa zona) para una explosión."""
        hx, hy = self.head
        d_head = max(0.0, math.hypot(px - hx, py - hy) - 10.0)
        d_body = _distance_point_segment(px, py, self.x, self.y - 50, self.x, self.y - 24)
        d_legs = _distance_point_segment(px, py, self.x, self.y - 24, self.x, self.y - 2)
        if d_head <= d_body and d_head <= d_legs:
            return d_head, "head", (hx, hy)
        if d_body <= d_legs:
            return d_body, "body", (self.x, self.y - 37)
        return d_legs, "legs", (self.x, self.y - 13)

    def draw(
        self,
        surface: pygame.Surface,
        *,
        offset: tuple[int, int] = (0, 0),
        active: bool = False,
        angle: float = 45.0,
        charging: bool = False,
        time: float = 0.0,
        ghost: bool = False,
        weapon: str = "bomb",
    ) -> None:
        if not self.alive:
            return
        ox, oy = offset
        x = self.x + ox
        y = self.y + oy
        body_color = WHITE if self.hit_flash > 0.08 else self.color
        light = WHITE if self.hit_flash > 0.08 else self.light
        dark = self.dark
        width = 3 if not active else 4

        # Sombra y aura del turno.
        shadow = pygame.Rect(0, 0, 34, 9)
        shadow.center = (int(x), int(y) + 2)
        pygame.draw.ellipse(surface, (4, 8, 13), shadow)
        if active:
            pulse = 0.5 + 0.5 * math.sin(time * 3.2)
            ring = pygame.Rect(0, 0, int(44 + pulse * 8), int(12 + pulse * 3))
            ring.center = (int(x), int(y) + 1)
            pygame.draw.ellipse(surface, lerp_color(self.color, WHITE, 0.2), ring, 2)
            glow_layer = pygame.Surface((70, 22), pygame.SRCALPHA)
            pygame.draw.ellipse(glow_layer, (*self.color, 48), glow_layer.get_rect())
            surface.blit(glow_layer, (int(x) - 35, int(y) - 11))

        hip = (x, y - 26)
        shoulder = (x, y - 45)
        head = (x, y - 55)
        stride = math.sin(self.walk_phase) * 7.0 if active else 0.0
        if ghost:
            body_color = lerp_color(body_color, SKY_TOP, 0.35)
            light = lerp_color(light, SKY_TOP, 0.35)

        # Piernas.
        left_foot = (x - 6 + stride, y - 2)
        right_foot = (x + 6 - stride, y - 2)
        _limb(surface, body_color, hip, left_foot, width)
        _limb(surface, body_color, hip, right_foot, width)

        # Brazos.
        aim_hand = self.hand_pos(angle)
        aim_hand = (aim_hand[0] + ox, aim_hand[1] + oy)
        off_hand = (x - self.facing * 11, y - 29 - math.sin(time * 1.8) * 1.5)
        if active:
            _limb(surface, body_color, shoulder, aim_hand, width)
        else:
            _limb(surface, body_color, shoulder, (x + self.facing * 9, y - 29), width)
        _limb(surface, body_color, shoulder, off_hand, width)

        # Torso y cabeza.
        pygame.draw.line(surface, (3, 7, 12), shoulder, hip, width + 3)
        pygame.draw.line(surface, body_color, shoulder, hip, width)
        pygame.draw.circle(surface, (3, 7, 12), (round(head[0]), round(head[1])), 11)
        pygame.draw.circle(surface, dark, (round(head[0]), round(head[1])), 9)
        pygame.draw.circle(surface, light, (round(head[0]), round(head[1])), 9, 2)
        eye_x = head[0] + self.facing * 3.4
        pygame.draw.circle(surface, WHITE, (round(eye_x), round(head[1] - 1)), 1)
        pygame.draw.circle(surface, BLACK, (round(eye_x + self.facing), round(head[1] - 1)), 1)

        # Arma en la mano del stickman activo.
        if active:
            bomb_center = aim_hand
            if weapon == "shotgun":
                ui.draw_shotgun_icon(
                    surface,
                    (bomb_center[0] + self.facing * 10, bomb_center[1] - 2),
                    44,
                    GOLD_LIGHT if charging else self.light,
                    self.facing,
                )
            elif weapon == "ultimate":
                ui.draw_laser_icon(
                    surface,
                    (bomb_center[0] + self.facing * 10, bomb_center[1] - 2),
                    40,
                    (255, 120, 130),
                    self.facing,
                )
            else:
                ui.draw_bomb_icon(surface, bomb_center, 6, GOLD)
                if charging:
                    pulse = int(2 + 2 * (0.5 + 0.5 * math.sin(time * 11)))
                    pygame.draw.circle(surface, (255, 221, 126), (int(bomb_center[0]), int(bomb_center[1])), 8 + pulse, 1)

        self._draw_health(surface, x, y, active, time)

    def _draw_health(self, surface: pygame.Surface, x: float, y: float, active: bool, time: float) -> None:
        ratio = self.ratio
        color = health_color(ratio)
        w = 48 if active else 44
        bar_rect = pygame.Rect(0, 0, w, 7)
        bar_rect.center = (int(x), int(y) - 84)
        # Fondo y borde.
        pygame.draw.rect(surface, (4, 8, 14), bar_rect.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surface, (33, 42, 53), bar_rect, border_radius=3)
        fill_w = max(0, int((bar_rect.width - 2) * ratio))
        if fill_w > 0:
            fill = pygame.Rect(bar_rect.x + 1, bar_rect.y + 1, fill_w, bar_rect.height - 2)
            pygame.draw.rect(surface, color, fill, border_radius=2)
            if fill.height >= 5:
                pygame.draw.line(
                    surface,
                    lerp_color(color, WHITE, 0.38),
                    (fill.x + 2, fill.y + 1),
                    (fill.right - 2, fill.y + 1),
                    1,
                )
        pygame.draw.rect(surface, (9, 14, 21), bar_rect, width=1, border_radius=3)
        # Número de stickman en un mini escudo.
        badge = pygame.Rect(0, 0, 15, 13)
        badge.midright = (bar_rect.x - 4, bar_rect.centery)
        pygame.draw.rect(surface, (5, 10, 17), badge, border_radius=4)
        pygame.draw.rect(surface, color, badge, width=1, border_radius=4)
        ui.text(surface, str(self.number), 9, color, badge.center, "center", True)
        if active:
            bob = math.sin(time * 4.0) * 2
            tip_y = bar_rect.y - 9 + bob
            points = [(x - 5, tip_y - 5), (x + 5, tip_y - 5), (x, tip_y + 1)]
            pygame.draw.polygon(surface, (5, 9, 15), [(px, py + 2) for px, py in points])
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, lerp_color(color, WHITE, 0.4), points, 1)


# ------------------------------------------------------------------ bomba


@dataclass
class Impact:
    kind: str
    x: float
    y: float
    target: Stickman | None = None
    peak_y: float | None = None


class Bomb:
    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        team: int,
        owner: Stickman | None,
        *,
        radius: float = 7.0,
        wind: float = 0.0,
    ) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.team = team
        self.owner = owner
        self.radius = radius
        self.wind = wind
        self.age = 0.0
        self.angle = 0.0
        self.peak_y = y
        self.trail: list[list[float]] = []
        self._trail_timer = 0.0

    def update(self, dt: float, terrain, units: list[Stickman]) -> Impact | None:
        # Sub-pasos para que una bomba rápida no atraviese una loma.
        travel = max(abs(self.vx), abs(self.vy)) * dt
        steps = max(1, min(16, int(math.ceil(travel / 4.0))))
        h = dt / steps
        for _ in range(steps):
            self.vy += GRAVITY * h
            self.vx += self.wind * h
            self.x += self.vx * h
            self.y += self.vy * h
            self.age += h
            self.angle += 8.5 * h
            self.peak_y = min(self.peak_y, self.y)
            self._trail_timer += h
            if self._trail_timer >= 0.018:
                self._trail_timer = 0.0
                self.trail.append([self.x, self.y, 0.42])
            for point in self.trail:
                point[2] -= h
            self.trail = [p for p in self.trail if p[2] > 0]

            for unit in units:
                if unit.hit_by_point(self.x, self.y, self.radius):
                    return Impact("unit", self.x, self.y, unit, self.peak_y)

            if self.x <= -35 or self.x >= 1315 or self.y > 745:
                return Impact("void", self.x, self.y, peak_y=self.peak_y)
            if terrain is not None and self.y >= terrain.surface_y(self.x):
                self.y = terrain.surface_y(self.x)
                return Impact("ground", self.x, self.y, peak_y=self.peak_y)
        return None

    def draw(self, surface: pygame.Surface, *, offset: tuple[int, int] = (0, 0), color=(255, 169, 75)) -> None:
        ox, oy = offset
        for i, (tx, ty, life) in enumerate(self.trail):
            ratio = max(0.0, min(1.0, life / 0.42))
            radius = max(1, int(ratio * 5))
            shade = lerp_color((61, 52, 43), color, ratio * 0.75)
            pygame.draw.circle(surface, shade, (int(tx + ox), int(ty + oy)), radius)
        center = (int(self.x + ox), int(self.y + oy))
        ui.draw_bomb_icon(surface, center, int(self.radius), GOLD_LIGHT)
        pygame.draw.ellipse(
            surface,
            (21, 27, 35),
            (center[0] - int(self.radius) - 1, center[1] - int(self.radius) - 1, self.radius * 2 + 2, self.radius * 2 + 2),
            width=2,
        )


# ------------------------------------------------------------------ efectos


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    radius: float
    color: tuple[int, int, int]
    gravity: float = 280.0
    drag: float = 0.98
    shrink: bool = True
    kind: str = "circle"

    def update(self, dt: float) -> None:
        self.life -= dt
        self.vy += self.gravity * dt
        self.vx *= self.drag ** (dt * 60)
        self.vy *= self.drag ** (dt * 60)
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        if self.life <= 0:
            return
        alpha = int(255 * max(0.0, min(1.0, self.life / max(0.001, self.max_life))))
        if self.shrink:
            radius = max(1, int(self.radius * (0.3 + 0.7 * self.life / self.max_life)))
        else:
            radius = max(1, int(self.radius))
        pos = (int(self.x + offset[0]), int(self.y + offset[1]))
        if self.kind == "smoke":
            shade = lerp_color(self.color, (18, 24, 30), 1.0 - alpha / 255)
            pygame.draw.circle(surface, (*shade, int(alpha * 0.55)), pos, radius)
        elif self.kind == "spark":
            end = (int(pos[0] - self.vx * 0.012), int(pos[1] - self.vy * 0.012))
            pygame.draw.line(surface, (*self.color, alpha), pos, end, max(1, int(self.radius)))
        elif self.kind == "debris":
            pygame.draw.rect(surface, (*self.color, alpha), (pos[0] - 2, pos[1] - 2, 4, 4))
        else:
            pygame.draw.circle(surface, (*self.color, alpha), pos, radius)


@dataclass
class Shockwave:
    x: float
    y: float
    life: float
    max_life: float
    max_radius: float
    color: tuple[int, int, int] = (255, 206, 121)

    def update(self, dt: float) -> None:
        self.life -= dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        if self.life <= 0:
            return
        t = 1.0 - self.life / self.max_life
        radius = int(self.max_radius * (t ** 0.55))
        alpha = int(190 * (1.0 - t) ** 1.4)
        if radius > 1 and alpha > 0:
            pygame.draw.circle(
                surface,
                (*self.color, alpha),
                (int(self.x + offset[0]), int(self.y + offset[1])),
                radius,
                width=max(1, 4 - int(t * 3)),
            )


@dataclass
class FloatingText:
    x: float
    y: float
    content: str
    color: tuple[int, int, int] = WHITE
    size: int = 24
    life: float = 1.0
    max_life: float = 1.0
    vy: float = -48.0
    bold: bool = True

    def update(self, dt: float) -> None:
        self.life -= dt
        self.y += self.vy * dt
        self.vy *= 0.96

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        if self.life <= 0:
            return
        alpha = int(255 * max(0.0, min(1.0, self.life / self.max_life)))
        ui.text(
            surface,
            self.content,
            self.size,
            self.color,
            (self.x + offset[0], self.y + offset[1]),
            "center",
            self.bold,
            shadow=True,
            alpha=alpha,
        )


def explosion_particles(x: float, y: float, team: int, rng: random.Random | None = None) -> list[Particle]:
    rng = rng or random.Random()
    base = team_color(team)
    particles: list[Particle] = []

    # Núcleo luminoso, grande y de vida corta.
    for _ in range(7):
        life = rng.uniform(0.18, 0.4)
        particles.append(
            Particle(
                x + rng.uniform(-6, 6),
                y + rng.uniform(-6, 6),
                rng.uniform(-20, 20),
                rng.uniform(-35, 20),
                life,
                life,
                rng.uniform(16, 31),
                rng.choice([(255, 247, 204), (255, 213, 120), (255, 157, 63)]),
                gravity=-35,
                drag=0.94,
                kind="circle",
            )
        )

    # Núcleo de fuego.
    fire_colors = [(255, 244, 190), (255, 205, 91), (255, 135, 48), (230, 66, 36)]
    for _ in range(42):
        angle = rng.uniform(0, math.tau)
        speed = rng.uniform(35, 330)
        life = rng.uniform(0.32, 0.82)
        particles.append(
            Particle(
                x + rng.uniform(-7, 7),
                y + rng.uniform(-7, 7),
                math.cos(angle) * speed,
                math.sin(angle) * speed - rng.uniform(20, 100),
                life,
                life,
                rng.uniform(3.5, 10.5),
                rng.choice(fire_colors),
                gravity=190,
                drag=0.965,
                kind="circle",
            )
        )

    # Chispas veloces.
    for _ in range(18):
        angle = rng.uniform(-math.pi, 0)
        speed = rng.uniform(160, 440)
        life = rng.uniform(0.25, 0.55)
        particles.append(
            Particle(
                x,
                y,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                life,
                life,
                rng.uniform(1, 2),
                rng.choice([GOLD_LIGHT, (255, 236, 173), WHITE]),
                gravity=390,
                drag=0.985,
                kind="spark",
            )
        )

    # Humo y escombros.
    for _ in range(14):
        angle = rng.uniform(0, math.tau)
        speed = rng.uniform(15, 70)
        life = rng.uniform(0.55, 1.25)
        particles.append(
            Particle(
                x + rng.uniform(-8, 8),
                y - rng.uniform(0, 10),
                math.cos(angle) * speed,
                math.sin(angle) * speed - rng.uniform(5, 35),
                life,
                life,
                rng.uniform(7, 15),
                rng.choice([(98, 92, 82), (71, 72, 70), (54, 58, 60)]),
                gravity=-22,
                drag=0.975,
                kind="smoke",
            )
        )
    for _ in range(13):
        angle = rng.uniform(math.pi, math.tau)
        speed = rng.uniform(80, 240)
        life = rng.uniform(0.5, 0.95)
        particles.append(
            Particle(
                x,
                y - 4,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                life,
                life,
                2.5,
                rng.choice([(86, 123, 79), (114, 93, 61), (66, 78, 69), base]),
                gravity=500,
                drag=0.99,
                shrink=False,
                kind="debris",
            )
        )
    return particles


def blood_particles(x: float, y: float, rng: random.Random | None = None) -> list[Particle]:
    """Chorros de sangre que brotan de la cabeza tras un headshot."""
    rng = rng or random.Random()
    colors = [(198, 26, 38), (160, 16, 28), (226, 46, 54), (120, 10, 20)]
    particles: list[Particle] = []
    for _ in range(34):
        angle = rng.uniform(0, math.tau)
        speed = rng.uniform(50, 280)
        life = rng.uniform(0.35, 0.85)
        particles.append(
            Particle(
                x + rng.uniform(-3, 3),
                y + rng.uniform(-3, 3),
                math.cos(angle) * speed,
                math.sin(angle) * speed - rng.uniform(20, 110),
                life,
                life,
                rng.uniform(1.6, 4.6),
                rng.choice(colors),
                gravity=520,
                drag=0.985,
                kind="circle",
            )
        )
    for _ in range(8):
        angle = rng.uniform(-math.pi, 0)
        speed = rng.uniform(180, 420)
        life = rng.uniform(0.25, 0.5)
        particles.append(
            Particle(
                x,
                y,
                math.cos(angle) * speed,
                math.sin(angle) * speed,
                life,
                life,
                rng.uniform(1.2, 2.2),
                rng.choice(colors),
                gravity=620,
                drag=0.99,
                kind="spark",
            )
        )
    return particles


def bait_particles(x: float, y: float, color: tuple[int, int, int], rng: random.Random | None = None) -> list[Particle]:
    rng = rng or random.Random()
    particles: list[Particle] = []
    for _ in range(12):
        angle = rng.uniform(0, math.tau)
        speed = rng.uniform(20, 90)
        life = rng.uniform(0.3, 0.7)
        particles.append(
            Particle(
                x,
                y,
                math.cos(angle) * speed,
                math.sin(angle) * speed - 20,
                life,
                life,
                rng.uniform(1.5, 4),
                color,
                gravity=220,
                drag=0.97,
                kind="spark",
            )
        )
    return particles
