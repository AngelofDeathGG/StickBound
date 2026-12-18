"""Lógica y máquina de estados de StickBound."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import pygame

from . import ui
from .config import (
    ANGLE_DEFAULT,
    ANGLE_MAX,
    ANGLE_MIN,
    ANGLE_SPEED,
    BATTLE_CONTROLS,
    BLAST_RADIUS,
    CENTER_X,
    CHARGE_TIME,
    CRATER_DEPTH,
    CRATER_RADIUS,
    DAMAGE_BODY_MULT,
    DAMAGE_HEAD_MULT,
    DAMAGE_LEGS_MULT,
    FPS,
    GAMEOVER_REMATCH_KEYS,
    GOLD,
    ALTITUDE_MEDIUM_BAND,
    HIGH_ALTITUDE_DAMAGE_MULT,
    HIGH_ALTITUDE_Y,
    HUD_Y,
    LOW_ALTITUDE_DAMAGE_MULT,
    MEDIUM_ALTITUDE_DAMAGE_MULT,
    MAPS,
    MAX_BLAST_DAMAGE,
    MAX_HEALTH,
    MAX_LAUNCH_SPEED,
    MAX_MOVE,
    MENU_ACCEPT_KEYS,
    MIN_LAUNCH_SPEED,
    MIN_UNIT_SPACING,
    MOVE_DRAIN,
    MOVE_SPEED,
    MUTED,
    PLACEMENT_MOVE_SPEED,
    RPS_BEATS,
    RPS_KEYS,
    RPS_NAMES,
    SHOTGUN_ANGLE_MIN,
    SHOTGUN_BODY_DAMAGE,
    SHOTGUN_HEAD_RADIUS,
    SHOTGUN_RANGE,
    SIDE_NAMES,
    TERRAIN_SHIELD_MULT,
    TEXT,
    TURN_GRACE,
    TURN_TIME,
    ULTIMATE_DAMAGE,
    ULTIMATE_RANGE,
    WHITE,
    WIDTH,
    HEIGHT,
    WIND_ACCEL_PER_LEVEL,
    WIND_MAX_STRENGTH,
    WIND_MIN_STRENGTH,
    health_color,
    team_color,
    team_light,
)
from .entities import (
    Bomb,
    FloatingText,
    Particle,
    Shockwave,
    Stickman,
    bait_particles,
    blood_particles,
    explosion_particles,
)
from .layout import gameover_regions, menu_regions
from .terrain import Terrain
from .view import RenderMixin


@dataclass
class PlayerState:
    index: int
    side: str
    angle: float = ANGLE_DEFAULT
    units: list[Stickman] = field(default_factory=list)
    shotgun_unlocked: bool = False
    shotgun_spent: bool = False
    ultimate_unlocked: bool = False
    ultimate_spent: bool = False
    weapon: str = "bomb"

    @property
    def color(self) -> tuple[int, int, int]:
        return team_color(self.index)

    @property
    def light(self) -> tuple[int, int, int]:
        return team_light(self.index)

    @property
    def side_name(self) -> str:
        return SIDE_NAMES[self.side]

    def alive_units(self) -> list[Stickman]:
        return [unit for unit in self.units if unit.alive]


class Game(RenderMixin):
    def __init__(self) -> None:
        pygame.init()
        pygame.font.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("StickBound · Duelo de stickmen")
        self._set_window_icon()
        self.clock = pygame.time.Clock()
        self.rng = random.Random(1947)
        self.running = True
        self.state = "MENU"
        self.state_time = 0.0
        self.time = 0.0
        self.mouse_pos = (WIDTH // 2, HEIGHT // 2)

        self.p1_side = "left"
        self.terrain_destruction = True
        self.map_index = 0

        # Decoración del escenario.
        self.background = self._build_background()
        cloud_rng = random.Random(87)
        self.clouds = [
            {
                "x": cloud_rng.uniform(-100, WIDTH + 100),
                "y": cloud_rng.uniform(90, 290),
                "scale": cloud_rng.uniform(0.55, 1.3),
                "speed": cloud_rng.uniform(2.5, 7.0),
                "shade": cloud_rng.choice([(31, 56, 78), (36, 64, 86), (27, 49, 70)]),
            }
            for _ in range(7)
        ]
        self.ambient = [
            {
                "x": cloud_rng.uniform(40, WIDTH - 40),
                "y": cloud_rng.uniform(90, 420),
                "speed": cloud_rng.uniform(3.0, 11.0),
                "radius": cloud_rng.randint(1, 2),
                "phase": cloud_rng.uniform(0, math.tau),
            }
            for _ in range(24)
        ]

        self.terrain = Terrain(MAPS[self.map_index])
        self.players = [PlayerState(0, self.p1_side), PlayerState(1, self._other_side(self.p1_side))]

        # Menú / mensajes.
        self.menu_toast = ""
        self.menu_toast_timer = 0.0
        self.placement_toast = ""
        self.placement_toast_timer = 0.0
        self.placement_turn = 0
        self.placement_cursor_x = CENTER_X

        # Piedra, papel o tijera.
        self.rps_choices: list[str | None] = [None, None]
        self.rps_phase = "choose"
        self.rps_timer = 0.0
        self.rps_result: str | None = None
        self.rps_winner: int | None = None
        self.rps_message = ""
        self.rps_message_timer = 0.0

        # Combate.
        self.turn_player = 0
        self.active_unit: Stickman | None = None
        self.turn_timer = TURN_TIME
        self.turn_grace = TURN_GRACE
        self.movement = MAX_MOVE
        self.charge = 0.0
        self.charging = False
        self.wind_strength = 1
        self.wind_direction = 1
        self.phase = "aiming"
        self.projectile: Bomb | None = None
        self.settle_timer = 0.0
        self.settle_reason = "shot"
        self.last_active = [-1, -1]
        self.shot_power = 0.0
        self.banner_text = ""
        self.banner_timer = 0.0
        self.battle_turn_number = 0

        # Efectos y cámara.
        self.particles: list[Particle] = []
        self.shockwaves: list[Shockwave] = []
        self.tracers: list[list[float]] = []
        self.floating_texts: list[FloatingText] = []
        self.confetti: list[Particle] = []
        self.confetti_timer = 0.0
        self.flash_timer = 0.0
        self.shake_timer = 0.0
        self.shake_duration = 0.0
        self.shake_strength = 0.0
        self.victory_winner: int | None = None
        self.gameover_time = 0.0

        # Botones con hover.
        self.hovered: str | None = None

    # ------------------------------------------------------------------ base

    def _set_window_icon(self) -> None:
        icon = pygame.Surface((32, 32), pygame.SRCALPHA)
        ui.draw_bomb_icon(icon, (15, 16), 9, GOLD)
        pygame.display.set_icon(icon)

    @staticmethod
    def _other_side(side: str) -> str:
        return "right" if side == "left" else "left"

    @property
    def wind_force(self) -> float:
        """Aceleración horizontal de la bomba, en px/s²."""
        return self.wind_direction * self.wind_strength * WIND_ACCEL_PER_LEVEL

    def _roll_wind(self) -> None:
        self.wind_strength = self.rng.randint(WIND_MIN_STRENGTH, WIND_MAX_STRENGTH)
        self.wind_direction = self.rng.choice((-1, 1))

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 1.0 / 30.0)
            self.handle_events()
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    # ------------------------------------------------------------------ entrada

    def handle_events(self) -> None:
        self.mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                self._on_keydown(event.key)
            elif event.type == pygame.KEYUP:
                self._on_keyup(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.mouse_pos = event.pos
                self._on_click(event.pos)
            elif event.type == pygame.WINDOWFOCUSLOST:
                if self.charging:
                    self.charging = False
                    self.charge = 0.0

    def _on_keydown(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.state == "MENU":
                self.running = False
            else:
                self.to_menu()
            return

        if self.state == "MENU":
            if key in (pygame.K_LEFT, pygame.K_a):
                self.p1_side = "left"
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.p1_side = "right"
            elif key == pygame.K_t:
                self.terrain_destruction = not self.terrain_destruction
            elif key == pygame.K_m:
                self._cycle_map(1)
            elif key in MENU_ACCEPT_KEYS:
                self.start_rps()

        elif self.state == "RPS":
            mapped = RPS_KEYS.get(key)
            if mapped and self.rps_phase == "choose":
                player, choice = mapped
                if self.rps_choices[player] is None:
                    self.rps_choices[player] = choice
                    if all(self.rps_choices):
                        self._reveal_rps()

        elif self.state == "PLACEMENT":
            controls = BATTLE_CONTROLS[self.placement_turn]
            accept_keys = set(controls["charge"]) | set(controls["launch"])
            accept_keys.update((pygame.K_RETURN, pygame.K_KP_ENTER))
            if key in accept_keys:
                ok, message = self.place_unit_at(self.placement_cursor_x)
                if not ok:
                    self._set_placement_toast(message)

        elif self.state == "BATTLE":
            controls = BATTLE_CONTROLS[self.turn_player]
            player = self.players[self.turn_player]
            if key in controls["weapon"] and self.phase == "aiming" and not self.charging:
                options = ["bomb"]
                if player.shotgun_unlocked:
                    options.append("shotgun")
                if player.ultimate_unlocked:
                    options.append("ultimate")
                if len(options) > 1:
                    current = options.index(player.weapon) if player.weapon in options else 0
                    player.weapon = options[(current + 1) % len(options)]
                    if player.weapon == "bomb":
                        player.angle = max(ANGLE_MIN, player.angle)
            elif key in controls["charge"] and self.phase == "aiming":
                if player.weapon == "shotgun":
                    if self.turn_grace <= 0 and self.turn_timer > 0:
                        self._fire_shotgun()
                elif player.weapon == "ultimate":
                    if self.turn_grace <= 0 and self.turn_timer > 0:
                        self._fire_ultimate()
                elif self.turn_grace <= 0 and self.turn_timer > 0 and not self.charging:
                    self.charging = True
                    self.charge = 0.0
            elif key in controls["launch"] and self.phase == "aiming":
                if player.weapon == "shotgun":
                    if self.turn_grace <= 0 and self.turn_timer > 0:
                        self._fire_shotgun()
                elif player.weapon == "ultimate":
                    if self.turn_grace <= 0 and self.turn_timer > 0:
                        self._fire_ultimate()
                elif self.charging:
                    self._fire_bomb()

        elif self.state == "GAMEOVER":
            if key in GAMEOVER_REMATCH_KEYS:
                self.start_rps()
            elif key == pygame.K_m:
                self.to_menu()

    def _on_keyup(self, key: int) -> None:
        if self.state == "BATTLE" and self.charging:
            controls = BATTLE_CONTROLS[self.turn_player]
            if key in controls["charge"]:
                if self.phase == "aiming" and self.turn_grace <= 0 and self.turn_timer > 0:
                    self._fire_bomb()
                else:
                    self.charging = False

    def _on_click(self, pos: tuple[int, int]) -> None:
        if self.state == "MENU":
            regions = menu_regions()
            if regions["left"].collidepoint(pos):
                self.p1_side = "left"
            elif regions["right"].collidepoint(pos):
                self.p1_side = "right"
            elif regions["destruct"].collidepoint(pos):
                self.terrain_destruction = not self.terrain_destruction
            elif regions["map"].collidepoint(pos) or regions["map_prev"].collidepoint(pos) or regions["map_next"].collidepoint(pos):
                self._cycle_map(1)
            elif regions["start"].collidepoint(pos):
                self.start_rps()
        elif self.state == "PLACEMENT":
            if 120 < pos[1] < HUD_Y - 6:
                ok, message = self.place_unit_at(pos[0])
                if not ok:
                    self._set_placement_toast(message)
        elif self.state == "GAMEOVER":
            regions = gameover_regions()
            if regions["rematch"].collidepoint(pos):
                self.start_rps()
            elif regions["menu"].collidepoint(pos):
                self.to_menu()

    def _cycle_map(self, step: int) -> None:
        self.map_index = (self.map_index + step) % len(MAPS)
        self.terrain = Terrain(MAPS[self.map_index])
        self.menu_toast = MAPS[self.map_index]["name"]
        self.menu_toast_timer = 1.8

    # ------------------------------------------------------------------ cambios de estado

    def to_menu(self) -> None:
        self.state = "MENU"
        self.state_time = 0.0
        self.players = [PlayerState(0, self.p1_side), PlayerState(1, self._other_side(self.p1_side))]
        self.terrain = Terrain(MAPS[self.map_index])
        self.active_unit = None
        self.projectile = None
        self.charging = False
        self.particles.clear()
        self.shockwaves.clear()
        self.tracers.clear()
        self.floating_texts.clear()
        self.confetti.clear()
        self.victory_winner = None
        self.banner_timer = 0.0
        self.flash_timer = 0.0
        self.rps_message = ""
        self.placement_toast_timer = 0.0
        self.menu_toast = ""
        self.menu_toast_timer = 0.0

    def start_rps(self) -> None:
        self.players = [
            PlayerState(0, self.p1_side),
            PlayerState(1, self._other_side(self.p1_side)),
        ]
        self.terrain = Terrain(MAPS[self.map_index])
        self.state = "RPS"
        self.state_time = 0.0
        self.rps_choices = [None, None]
        self.rps_phase = "choose"
        self.rps_timer = 0.0
        self.rps_result = None
        self.rps_winner = None
        self.rps_message = ""
        self.rps_message_timer = 0.0
        self.active_unit = None
        self.projectile = None
        self.charging = False
        self.victory_winner = None
        self.particles.clear()
        self.shockwaves.clear()
        self.tracers.clear()
        self.floating_texts.clear()
        self.confetti.clear()
        self.banner_timer = 0.0
        self.flash_timer = 0.0
        self.placement_toast_timer = 0.0
        self.menu_toast_timer = 0.0

    def _reveal_rps(self) -> None:
        first = self.rps_choices[0]
        second = self.rps_choices[1]
        if first == second:
            self.rps_result = "tie"
            self.rps_winner = None
        elif (first, second) in RPS_BEATS:
            self.rps_result = "p1"
            self.rps_winner = 0
        else:
            self.rps_result = "p2"
            self.rps_winner = 1
        self.rps_phase = "reveal"
        self.rps_timer = 1.65

    def finish_rps(self) -> None:
        if self.rps_winner is None:
            self.rps_choices = [None, None]
            self.rps_phase = "choose"
            self.rps_result = None
            self.rps_message = "EMPATE · OTRA RONDA"
            self.rps_message_timer = 1.5
            return
        self.start_placement()

    def start_placement(self) -> None:
        self.state = "PLACEMENT"
        self.state_time = 0.0
        self.placement_turn = self.rps_winner if self.rps_winner is not None else 0
        self.placement_toast = ""
        self.placement_toast_timer = 0.0
        self.placement_cursor_x = self._default_placement_x(self.placement_turn)

    def placement_bounds(self, player_idx: int) -> tuple[float, float]:
        side = self.players[player_idx].side
        if side == "left":
            return 38.0, CENTER_X - 28.0
        return CENTER_X + 28.0, WIDTH - 38.0

    def _default_placement_x(self, player_idx: int) -> float:
        low, high = self.placement_bounds(player_idx)
        center = (low + high) / 2
        taken = [unit.x for player in self.players for unit in player.units]
        step = max(12.0, MIN_UNIT_SPACING / 2)
        max_steps = int((high - low) / step) + 1
        for i in range(max_steps + 1):
            for candidate in (center - i * step, center + i * step):
                if low <= candidate <= high and all(
                    abs(candidate - unit_x) >= MIN_UNIT_SPACING for unit_x in taken
                ):
                    return candidate
        return center

    def _refresh_placement_cursor(self) -> None:
        self.placement_cursor_x = self._default_placement_x(self.placement_turn)

    def _update_placement(self, dt: float) -> None:
        if self.state != "PLACEMENT":
            return
        controls = BATTLE_CONTROLS[self.placement_turn]
        keys = pygame.key.get_pressed()
        left = any(keys[key] for key in controls["left"])
        right = any(keys[key] for key in controls["right"])
        if left == right:
            return
        low, high = self.placement_bounds(self.placement_turn)
        direction = 1.0 if right else -1.0
        self.placement_cursor_x = max(
            low,
            min(high, self.placement_cursor_x + direction * PLACEMENT_MOVE_SPEED * dt),
        )

    def place_unit_at(self, x: float) -> tuple[bool, str]:
        if self.state != "PLACEMENT":
            return False, ""
        player = self.players[self.placement_turn]
        if len(player.units) >= 3:
            return False, "Ya colocaste a todos tus stickmen."

        low, high = self.placement_bounds(self.placement_turn)
        if not (low <= x <= high):
            return False, "Debes colocar a tu stickman en tu mitad del mapa."

        for other in self.players:
            for unit in other.units:
                if abs(unit.x - x) < MIN_UNIT_SPACING:
                    return False, "Demasiado cerca de otro stickman."

        y = self.terrain.surface_y(x)
        facing = 1 if player.side == "left" else -1
        unit = Stickman(player.index, len(player.units) + 1, x, y, facing)
        player.units.append(unit)

        if all(len(p.units) >= 3 for p in self.players):
            self.start_battle(self.rps_winner if self.rps_winner is not None else 0)
        else:
            nxt = 1 - self.placement_turn
            if len(self.players[nxt].units) >= 3:
                nxt = self.placement_turn
            self.placement_turn = nxt
            self._refresh_placement_cursor()
            self.placement_toast = ""
            self.placement_toast_timer = 0.0
        return True, ""

    def _set_placement_toast(self, message: str) -> None:
        self.placement_toast = message
        self.placement_toast_timer = 1.8

    # ------------------------------------------------------------------ combate

    def start_battle(self, first_player: int) -> None:
        self.state = "BATTLE"
        self.state_time = 0.0
        self.players[0].angle = ANGLE_DEFAULT
        self.players[1].angle = ANGLE_DEFAULT
        self.last_active = [-1, -1]
        self.battle_turn_number = 0
        self.projectile = None
        self.charging = False
        self.particles.clear()
        self.shockwaves.clear()
        self.tracers.clear()
        self.floating_texts.clear()
        self.begin_turn(first_player, opening=True)

    def _select_next_unit(self, player_idx: int) -> Stickman | None:
        units = self.players[player_idx].units
        if not units:
            return None
        start = self.last_active[player_idx] + 1
        for step in range(len(units)):
            index = (start + step) % len(units)
            if units[index].alive:
                self.last_active[player_idx] = index
                return units[index]
        return None

    def begin_turn(self, player_idx: int, *, opening: bool = False) -> None:
        self.turn_player = player_idx
        self.battle_turn_number += 1
        # El viento se sortea al abrir la batalla y después cada 2 turnos.
        if opening or (self.battle_turn_number - 1) % 2 == 0:
            self._roll_wind()
        self.active_unit = self._select_next_unit(player_idx)
        if self.active_unit is None:
            self._finish_match()
            return
        self.turn_timer = TURN_TIME
        self.turn_grace = TURN_GRACE
        self.movement = MAX_MOVE
        self.players[player_idx].weapon = "bomb"
        self.players[player_idx].angle = max(ANGLE_MIN, self.players[player_idx].angle)
        self.charge = 0.0
        self.charging = False
        self.phase = "aiming"
        self.projectile = None
        self.settle_timer = 0.0
        self.banner_text = "¡A LA BATALLA!" if opening else f"TURNO DEL JUGADOR {player_idx + 1}"
        self.banner_timer = 1.55 if opening else 1.15
        self.shot_power = 0.0

    def _fire_bomb(self) -> None:
        if self.active_unit is None:
            return
        player = self.players[self.turn_player]
        unit = self.active_unit
        angle = math.radians(player.angle)
        speed = MIN_LAUNCH_SPEED + (MAX_LAUNCH_SPEED - MIN_LAUNCH_SPEED) * self.charge
        mx, my = unit.muzzle_pos(player.angle)
        vx = unit.facing * math.cos(angle) * speed
        vy = -math.sin(angle) * speed
        self.projectile = Bomb(mx, my, vx, vy, self.turn_player, unit, wind=self.wind_force)
        self.shot_power = self.charge
        self.charging = False
        self.phase = "projectile"
        self.particles.extend(bait_particles(mx, my, player.light, self.rng))
        self._add_shake(0.16, 3.0)

    def _fire_shotgun(self) -> None:
        if self.active_unit is None:
            return
        player = self.players[self.turn_player]
        if player.weapon != "shotgun" or not player.shotgun_unlocked:
            return
        unit = self.active_unit
        rad = math.radians(player.angle)
        dx = unit.facing * math.cos(rad)
        dy = -math.sin(rad)
        ox, oy = unit.muzzle_pos(player.angle)
        hit_pos = (ox + dx * SHOTGUN_RANGE, oy + dy * SHOTGUN_RANGE)
        enemies = [enemy for enemy in self.players[1 - self.turn_player].units if enemy.alive]
        hit_unit: Stickman | None = None
        is_head = False
        distance = 0.0
        step = 2.0
        while distance <= SHOTGUN_RANGE:
            px = ox + dx * distance
            py = oy + dy * distance
            if px < -20 or px > WIDTH + 20 or py < -40 or py > HEIGHT + 40:
                hit_pos = (px, py)
                break
            if py >= self.terrain.surface_y(px):
                hit_pos = (px, py)
                break
            struck = False
            for enemy in enemies:
                hx, hy = enemy.head
                if math.hypot(px - hx, py - hy) <= SHOTGUN_HEAD_RADIUS:
                    hit_unit = enemy
                    is_head = True
                    hit_pos = (px, py)
                    struck = True
                    break
                if enemy.hit_by_point(px, py, radius=1.0):
                    hit_unit = enemy
                    is_head = False
                    hit_pos = (px, py)
                    struck = True
                    break
            if struck:
                break
            distance += step

        self.tracers.append([ox, oy, hit_pos[0], hit_pos[1], 0.13, 0.13, (255, 238, 190), 2])
        self.particles.extend(bait_particles(ox, oy, player.light, self.rng))
        self._add_shake(0.24, 6.5)
        self.charging = False
        self.charge = 0.0
        player.weapon = "bomb"
        player.shotgun_unlocked = False
        player.shotgun_spent = True
        self.phase = "settle"
        self.settle_timer = 0.95
        self.settle_reason = "shotgun"

        if hit_unit is not None:
            if is_head:
                hx, hy = hit_unit.head
                hit_unit.damage(hit_unit.health + 1.0)
                self.particles.extend(blood_particles(hx, hy, self.rng))
                self.floating_texts.append(
                    FloatingText(hx, hy - 36, "¡HEADSHOT!", (255, 86, 96), 24, 1.35)
                )
                self.floating_texts.append(
                    FloatingText(hx, hy + 26, "K.O.", hit_unit.light, 22, 1.35)
                )
                self.flash_timer = 0.08
            else:
                actual = hit_unit.damage(SHOTGUN_BODY_DAMAGE)
                if actual > 0:
                    self.floating_texts.append(
                        FloatingText(hit_unit.x, hit_unit.y - 74, f"-{int(round(actual))}", WHITE, 24, 1.0)
                    )
                if not hit_unit.alive:
                    self.particles.extend(bait_particles(hit_unit.x, hit_unit.y - 30, hit_unit.light, self.rng))
                    self.floating_texts.append(
                        FloatingText(hit_unit.x, hit_unit.y - 100, "K.O.", hit_unit.light, 28, 1.35)
                    )

    @staticmethod
    def _ray_hits_unit(ox: float, oy: float, dx: float, dy: float, unit: Stickman, max_dist: float) -> bool:
        hx, hy = unit.head
        vx, vy = hx - ox, hy - oy
        proj = vx * dx + vy * dy
        if 0.0 <= proj <= max_dist and abs(vx * dy - vy * dx) <= 11.0:
            return True
        ax, ay = unit.x, unit.y - 50
        bx, by = unit.x, unit.y - 2
        for i in range(0, 14):
            t = i / 13
            px = ax + (bx - ax) * t
            py = ay + (by - ay) * t
            vx, vy = px - ox, py - oy
            proj = vx * dx + vy * dy
            if 0.0 <= proj <= max_dist and abs(vx * dy - vy * dx) <= 9.0:
                return True
        return False

    def _fire_ultimate(self) -> None:
        if self.active_unit is None:
            return
        player = self.players[self.turn_player]
        if player.weapon != "ultimate" or not player.ultimate_unlocked:
            return
        unit = self.active_unit
        rad = math.radians(player.angle)
        dx = unit.facing * math.cos(rad)
        dy = -math.sin(rad)
        ox, oy = unit.muzzle_pos(player.angle)
        ex = ox + dx * ULTIMATE_RANGE
        ey = oy + dy * ULTIMATE_RANGE
        enemies = [enemy for enemy in self.players[1 - self.turn_player].units if enemy.alive]

        for enemy in enemies:
            if not self._ray_hits_unit(ox, oy, dx, dy, enemy, ULTIMATE_RANGE):
                continue
            actual = enemy.damage(ULTIMATE_DAMAGE)
            if actual > 0:
                self.floating_texts.append(
                    FloatingText(enemy.x, enemy.y - 74, f"-{int(round(actual))}", (255, 130, 138), 24, 1.0)
                )
            if not enemy.alive:
                self.particles.extend(bait_particles(enemy.x, enemy.y - 30, enemy.light, self.rng))
                self.floating_texts.append(
                    FloatingText(enemy.x, enemy.y - 100, "K.O.", enemy.light, 28, 1.35)
                )

        self.tracers.append([ox, oy, ex, ey, 0.34, 0.34, (255, 58, 70), 2])
        self.particles.extend(bait_particles(ox, oy, (255, 130, 138), self.rng))
        self._add_shake(0.3, 7.5)
        self.flash_timer = 0.1
        self.charging = False
        self.charge = 0.0
        player.weapon = "bomb"
        player.ultimate_unlocked = False
        player.ultimate_spent = True
        self.phase = "settle"
        self.settle_timer = 0.95
        self.settle_reason = "ultimate"

    def _update_battle(self, dt: float) -> None:
        for player in self.players:
            for unit in player.units:
                unit.update_visual(dt)

        if self.phase == "aiming":
            if self.turn_grace > 0:
                self.turn_grace = max(0.0, self.turn_grace - dt)
                return
            self.turn_timer = max(0.0, self.turn_timer - dt)
            if self.turn_timer <= 0:
                self._timeout_turn()
                return
            if not self.charging:
                self._update_movement(dt)
                self._update_aim(dt)
            if self.charging:
                self.charge = min(1.0, self.charge + dt / CHARGE_TIME)

        elif self.phase == "projectile" and self.projectile:
            all_units = [unit for p in self.players for unit in p.units]
            impact = self.projectile.update(dt, self.terrain, all_units)
            if impact is not None:
                self.projectile = None
                if impact.kind == "void":
                    self.phase = "settle"
                    self.settle_timer = 0.72
                    self.settle_reason = "void"
                    self.banner_text = "LA BOMBA SALIÓ DEL MAPA"
                    self.banner_timer = 1.0
                else:
                    self._explode(impact)

        elif self.phase == "settle":
            self.settle_timer -= dt
            if self.settle_timer <= 0:
                self._after_settle()

    def _update_movement(self, dt: float) -> None:
        if self.active_unit is None:
            return
        unlimited = self.players[self.turn_player].shotgun_unlocked
        controls = BATTLE_CONTROLS[self.turn_player]
        keys = pygame.key.get_pressed()
        left = any(keys[key] for key in controls["left"])
        right = any(keys[key] for key in controls["right"])
        if left == right:
            return
        direction = 1 if right else -1
        # Mirar hacia donde caminas, aunque ya no quede movimiento para avanzar.
        self.active_unit.facing = direction
        if not unlimited and self.movement <= 0:
            return
        old_x = self.active_unit.x
        new_x = max(28.0, min(WIDTH - 28.0, old_x + direction * MOVE_SPEED * dt))
        if abs(new_x - old_x) < 0.01:
            return
        self.active_unit.x = new_x
        self.active_unit.y = self.terrain.surface_y(new_x)
        self.active_unit.walk_phase += dt * 10.5
        if not unlimited:
            self.movement = max(0.0, self.movement - MOVE_DRAIN * dt)

    def _update_aim(self, dt: float) -> None:
        player = self.players[self.turn_player]
        controls = BATTLE_CONTROLS[self.turn_player]
        keys = pygame.key.get_pressed()
        up = any(keys[key] for key in controls["up"])
        down = any(keys[key] for key in controls["down"])
        if up == down:
            return
        min_angle = ANGLE_MIN if player.weapon == "bomb" else SHOTGUN_ANGLE_MIN
        if up:
            player.angle = min(ANGLE_MAX, player.angle + ANGLE_SPEED * dt)
        else:
            player.angle = max(min_angle, player.angle - ANGLE_SPEED * dt)

    def _timeout_turn(self) -> None:
        self.turn_timer = 0.0
        self.charging = False
        self.charge = 0.0
        self.phase = "settle"
        self.settle_timer = 0.86
        self.settle_reason = "timeout"
        self.banner_text = "¡SE ACABÓ EL TIEMPO!"
        self.banner_timer = 1.15
        self._add_shake(0.22, 4.0)

    def _explode(self, impact) -> None:
        self.phase = "settle"
        self.settle_timer = 1.12
        self.settle_reason = "shot"
        x, y = impact.x, impact.y
        team = self.turn_player
        self.particles.extend(explosion_particles(x, y, team, self.rng))
        self.shockwaves.append(Shockwave(x, y, 0.5, 0.5, 96))
        self.shockwaves.append(Shockwave(x, y, 0.32, 0.32, 52, (255, 246, 199)))
        self.shockwaves.append(Shockwave(x, y, 0.68, 0.68, 125, (255, 149, 82)))
        self._add_shake(0.48, 11.0)
        self.flash_timer = 0.12

        peak_y = impact.peak_y
        if peak_y is not None and peak_y <= HIGH_ALTITUDE_Y - ALTITUDE_MEDIUM_BAND:
            damage_multiplier = HIGH_ALTITUDE_DAMAGE_MULT
            self.floating_texts.append(
                FloatingText(x, y - 136, "¡TIRO ALTO!  +30%", GOLD, 15, 1.0)
            )
        elif peak_y is not None and peak_y <= HIGH_ALTITUDE_Y + ALTITUDE_MEDIUM_BAND:
            damage_multiplier = MEDIUM_ALTITUDE_DAMAGE_MULT
            self.floating_texts.append(
                FloatingText(x, y - 136, "TIRO MEDIO", (168, 196, 222), 14, 0.95)
            )
        else:
            damage_multiplier = LOW_ALTITUDE_DAMAGE_MULT
            self.floating_texts.append(
                FloatingText(x, y - 136, "TIRO BAJO  ·  -50%", MUTED, 13, 0.95)
            )

        hit_any = False
        killed_enemy = False
        for player in self.players:
            for unit in player.units:
                if not unit.alive:
                    continue
                distance, zone, zone_point = unit.blast_zone(x, y)
                if distance > BLAST_RADIUS:
                    continue
                hit_any = True
                falloff = max(0.0, 1.0 - distance / BLAST_RADIUS)
                if zone == "head":
                    zone_mult = DAMAGE_HEAD_MULT
                elif zone == "body":
                    zone_mult = DAMAGE_BODY_MULT
                else:
                    zone_mult = DAMAGE_LEGS_MULT
                shielded = self.terrain.blocks_line(x, y, zone_point[0], zone_point[1])
                shield_mult = TERRAIN_SHIELD_MULT if shielded else 1.0
                raw_damage = MAX_BLAST_DAMAGE * (falloff ** 0.75) * damage_multiplier * zone_mult * shield_mult
                if unit is impact.target:
                    raw_damage += 8.0 * shield_mult
                damage = max(1 if shielded else 4, int(round(raw_damage)))
                if shielded:
                    self.floating_texts.append(
                        FloatingText(unit.x, unit.y - 90, "CUBIERTO", MUTED, 12, 0.95)
                    )
                actual = unit.damage(damage)
                if actual > 0:
                    self.floating_texts.append(
                        FloatingText(unit.x, unit.y - 74, f"-{int(round(actual))}", WHITE, 24, 1.0)
                    )
                if not unit.alive:
                    self.particles.extend(bait_particles(unit.x, unit.y - 30, unit.light, self.rng))
                    self.floating_texts.append(
                        FloatingText(unit.x, unit.y - 100, "K.O.", unit.light, 28, 1.35)
                    )
                    if player.index != team:
                        killed_enemy = True

        killer = self.players[team]
        if killed_enemy and not killer.shotgun_unlocked and not killer.shotgun_spent:
            killer.shotgun_unlocked = True
            self.floating_texts.append(
                FloatingText(CENTER_X, 214, "¡ESCOPETA DESBLOQUEADA!", GOLD, 24, 1.8)
            )
            self.banner_text = "¡ESCOPETA DESBLOQUEADA!"
            self.banner_timer = 1.7

        if not hit_any:
            self.floating_texts.append(
                FloatingText(x, y - 28, "¡BOOM!", GOLD, 18, 0.8)
            )

        if self.terrain_destruction and impact.kind in ("ground", "unit"):
            self.terrain.carve(x, CRATER_RADIUS, CRATER_DEPTH)
        self._settle_units()

    def _settle_units(self) -> None:
        for player in self.players:
            for unit in player.units:
                if unit.alive:
                    unit.y = self.terrain.surface_y(unit.x)

    def _after_settle(self) -> None:
        if self._finish_match():
            return
        self._check_ultimate_unlocks()
        self.begin_turn(1 - self.turn_player)

    def _check_ultimate_unlocks(self) -> None:
        for idx, player in enumerate(self.players):
            if player.ultimate_unlocked or player.ultimate_spent:
                continue
            if len(player.alive_units()) != 1:
                continue
            if not self.players[1 - idx].alive_units():
                continue
            player.ultimate_unlocked = True
            self.floating_texts.append(
                FloatingText(CENTER_X, 248, f"¡LÁSER DEFINITIVO DEL JUGADOR {idx + 1}!", (255, 110, 120), 22, 1.8)
            )

    def _finish_match(self) -> bool:
        p1_alive = len(self.players[0].alive_units())
        p2_alive = len(self.players[1].alive_units())
        if p1_alive > 0 and p2_alive > 0:
            return False
        if p1_alive == 0 and p2_alive == 0:
            winner = self.turn_player
        elif p2_alive == 0:
            winner = 0
        else:
            winner = 1
        self._start_gameover(winner)
        return True

    def _start_gameover(self, winner: int) -> None:
        self.state = "GAMEOVER"
        self.state_time = 0.0
        self.victory_winner = winner
        self.gameover_time = 0.0
        self.projectile = None
        self.charging = False
        self.confetti.clear()
        self.confetti_timer = 0.0
        self.banner_timer = 0.0
        self.flash_timer = 0.0
        self._spawn_confetti(80)

    def _spawn_confetti(self, amount: int) -> None:
        if self.victory_winner is None:
            return
        palette = [
            team_color(self.victory_winner),
            team_light(self.victory_winner),
            GOLD,
            (255, 235, 185),
            WHITE,
        ]
        for _ in range(amount):
            self.confetti.append(
                Particle(
                    self.rng.uniform(80, WIDTH - 80),
                    self.rng.uniform(-80, 60),
                    self.rng.uniform(-45, 45),
                    self.rng.uniform(55, 175),
                    self.rng.uniform(2.8, 5.0),
                    5.0,
                    self.rng.uniform(2.0, 4.0),
                    self.rng.choice(palette),
                    gravity=105,
                    drag=0.995,
                    shrink=False,
                    kind="debris",
                )
            )

    def _add_shake(self, duration: float, strength: float) -> None:
        self.shake_duration = max(self.shake_duration, duration)
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_strength = max(self.shake_strength, strength)

    # ------------------------------------------------------------------ update

    def update(self, dt: float) -> None:
        dt = min(dt, 1.0 / 30.0)
        self.time += dt
        self.state_time += dt
        self.mouse_pos = pygame.mouse.get_pos()

        if self.banner_timer > 0:
            self.banner_timer = max(0.0, self.banner_timer - dt)
        if self.menu_toast_timer > 0:
            self.menu_toast_timer = max(0.0, self.menu_toast_timer - dt)
        if self.placement_toast_timer > 0:
            self.placement_toast_timer = max(0.0, self.placement_toast_timer - dt)
        if self.rps_message_timer > 0:
            self.rps_message_timer = max(0.0, self.rps_message_timer - dt)
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)
        if self.shake_timer > 0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            if self.shake_timer <= 0:
                self.shake_strength = 0.0

        if self.state == "RPS":
            if self.rps_phase == "reveal":
                self.rps_timer -= dt
                if self.rps_timer <= 0:
                    self.finish_rps()
            for player in self.players:
                for unit in player.units:
                    unit.update_visual(dt)

        elif self.state == "PLACEMENT":
            self._update_placement(dt)
            for player in self.players:
                for unit in player.units:
                    unit.update_visual(dt)

        elif self.state == "BATTLE":
            self._update_battle(dt)

        elif self.state == "GAMEOVER":
            self.gameover_time += dt
            for particle in self.confetti:
                particle.update(dt)
            self.confetti = [p for p in self.confetti if p.life > 0 and p.y < HEIGHT + 30]
            if self.gameover_time < 2.1:
                self.confetti_timer -= dt
                if self.confetti_timer <= 0:
                    self._spawn_confetti(13)
                    self.confetti_timer = 0.14

        self._update_effects(dt)
        self._update_hover()

    def _update_effects(self, dt: float) -> None:
        for particle in self.particles:
            particle.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        for wave in self.shockwaves:
            wave.update(dt)
        self.shockwaves = [w for w in self.shockwaves if w.life > 0]
        for label in self.floating_texts:
            label.update(dt)
        self.floating_texts = [t for t in self.floating_texts if t.life > 0]
        for tracer in self.tracers:
            tracer[4] -= dt
        self.tracers = [tracer for tracer in self.tracers if tracer[4] > 0]

    def _update_hover(self) -> None:
        self.hovered = None
        if self.state == "MENU":
            for key, rect in menu_regions().items():
                if rect.collidepoint(self.mouse_pos) and key != "card":
                    self.hovered = key
                    break
        elif self.state == "GAMEOVER":
            for key, rect in gameover_regions().items():
                if rect.collidepoint(self.mouse_pos) and key != "card":
                    self.hovered = key
                    break
