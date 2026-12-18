"""Dibujado de todas las pantallas de StickBound."""

from __future__ import annotations

import math
import random

import pygame

from . import ui
from .config import (
    ANGLE_DEFAULT,
    BATTLE_CONTROLS,
    BLUE,
    BLUE_LIGHT,
    BORDER,
    BORDER_LIGHT,
    CENTER_X,
    CHARGE_TIME,
    DIM,
    GOLD,
    GOLD_LIGHT,
    GRASS_LIGHT,
    HEIGHT,
    HUD_Y,
    MAPS,
    MAX_MOVE,
    MIN_UNIT_SPACING,
    MUTED,
    PANEL,
    PANEL_ALT,
    PANEL_LIGHT,
    RED,
    RED_LIGHT,
    RPS_ICONS,
    RPS_KEY_LABELS,
    RPS_NAMES,
    SIDE_NAMES,
    SKY_HORIZON,
    SKY_MID,
    SKY_TOP,
    TEXT,
    TURN_TIME,
    WHITE,
    WIDTH,
    WORLD_BOTTOM,
    WORLD_TOP,
    health_color,
    lerp_color,
    team_color,
    team_dark,
    team_light,
)
from .entities import Stickman
from .layout import gameover_regions, menu_regions


class RenderMixin:
    # ------------------------------------------------------------------ fondo

    def _build_background(self) -> pygame.Surface:
        bg = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            if y < 330:
                color = lerp_color(SKY_TOP, SKY_MID, y / 330)
            elif y < 500:
                color = lerp_color(SKY_MID, SKY_HORIZON, (y - 330) / 170)
            else:
                color = lerp_color(SKY_HORIZON, (17, 33, 42), min(1.0, (y - 500) / 140))
            pygame.draw.line(bg, color, (0, y), (WIDTH, y))

        rng = random.Random(441)
        for _ in range(95):
            x = rng.randrange(0, WIDTH)
            y = rng.randrange(12, 335)
            shade = rng.randint(95, 190)
            radius = 1 if rng.random() > 0.12 else 2
            pygame.draw.circle(bg, (shade, shade + 18, min(255, shade + 35)), (x, y), radius)

        # Luna/sol bajo y bruma del horizonte.
        ui.glow_circle(bg, (1020, 158), 120, (255, 198, 115), 24, 7)
        pygame.draw.circle(bg, (255, 212, 148), (1020, 158), 39)
        pygame.draw.circle(bg, (255, 232, 191), (1012, 149), 27)
        pygame.draw.circle(bg, (255, 222, 166), (1031, 168), 10)

        horizon_glow = pygame.Surface((WIDTH, 210), pygame.SRCALPHA)
        for i in range(210):
            t = i / 209
            alpha = int(36 * math.sin(t * math.pi) ** 1.7)
            tint = lerp_color((255, 185, 112), (115, 174, 180), t)
            pygame.draw.line(horizon_glow, (*tint, alpha), (0, i), (WIDTH, i), 1)
        bg.blit(horizon_glow, (0, 330))

        # Cordilleras lejanas.
        layers = [
            (448, 44, (19, 40, 59), 0.0045, 1.7, 27),
            (486, 33, (14, 31, 48), 0.0071, 2.4, 19),
            (520, 20, (10, 23, 35), 0.0095, 1.1, 31),
        ]
        for base, amp, color, freq, phase, step in layers:
            points = [(0, HEIGHT), (0, base)]
            for x in range(0, WIDTH + step, step):
                t = x * freq + phase
                y = base - abs(math.sin(t)) * amp - math.sin(t * 2.3 + 0.5) * amp * 0.32
                points.append((x, y))
            points.extend([(WIDTH, HEIGHT)])
            pygame.draw.polygon(bg, color, points)

        # Nubes estáticas muy tenues para dar profundidad detrás de las animadas.
        cloud_rng = random.Random(7)
        for _ in range(4):
            x = cloud_rng.randrange(-50, WIDTH)
            y = cloud_rng.randrange(150, 330)
            w = cloud_rng.randrange(110, 240)
            h = cloud_rng.randrange(24, 48)
            pygame.draw.ellipse(bg, (27, 52, 74), (x, y, w, h))
            pygame.draw.ellipse(bg, (29, 56, 78), (x + w // 4, y - h // 3, int(w * 0.55), h))
        return bg

    def _draw_clouds(self) -> None:
        for cloud in self.clouds:
            scale = cloud["scale"]
            width = int(205 * scale)
            height = int(58 * scale)
            span = WIDTH + width + 300
            x = (cloud["x"] + self.time * cloud["speed"] + 150) % span - width - 150
            y = cloud["y"]
            layer = pygame.Surface((width, height), pygame.SRCALPHA)
            shade = cloud["shade"]
            pygame.draw.ellipse(layer, (*shade, 110), (0, int(height * 0.36), width, int(height * 0.55)))
            pygame.draw.ellipse(layer, (*shade, 125), (int(width * 0.18), int(height * 0.15), int(width * 0.5), int(height * 0.72)))
            pygame.draw.ellipse(layer, (*shade, 100), (int(width * 0.48), int(height * 0.05), int(width * 0.4), int(height * 0.76)))
            self.screen.blit(layer, (int(x), int(y)))

    def _draw_ambient(self) -> None:
        for mote in self.ambient:
            x = (mote["x"] + self.time * mote["speed"]) % (WIDTH + 60) - 30
            y = mote["y"] + math.sin(self.time * 0.7 + mote["phase"]) * 6
            glow = (106, 151, 168) if int(self.time * 2 + mote["phase"]) % 3 else (178, 206, 205)
            pygame.draw.circle(self.screen, glow, (int(x), int(y)), mote["radius"])

    def _draw_scenery(self, terrain_offset: tuple[int, int] = (0, 0)) -> None:
        self.screen.blit(self.background, (0, 0))
        self._draw_clouds()
        self._draw_ambient()
        self.terrain.draw(self.screen, terrain_offset)

    def _shake_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0 or self.shake_strength <= 0:
            return (0, 0)
        power = self.shake_strength * (self.shake_timer / max(0.001, self.shake_duration)) ** 1.4
        return (
            int(self.rng.uniform(-power, power)),
            int(self.rng.uniform(-power, power)),
        )

    # ------------------------------------------------------------------ dibujo principal

    def draw(self) -> None:
        if self.state == "MENU":
            self._draw_menu()
        elif self.state == "RPS":
            self._draw_rps()
        elif self.state == "PLACEMENT":
            self._draw_placement()
        elif self.state == "BATTLE":
            self._draw_battle()
        elif self.state == "GAMEOVER":
            self._draw_gameover()

    def _keycap(self, surface: pygame.Surface, rect: pygame.Rect, label: str, accent=None, size: int = 12) -> None:
        accent = accent or BORDER_LIGHT
        pygame.draw.rect(surface, (4, 8, 15), rect.move(0, 2), border_radius=6)
        pygame.draw.rect(surface, PANEL_ALT, rect, border_radius=5)
        pygame.draw.rect(surface, accent, rect, width=1, border_radius=5)
        ui.text(surface, label, size, WHITE, rect.center, "center", True)

    # ------------------------------------------------------------------ menú

    def _draw_menu(self) -> None:
        self._draw_scenery()
        ui.rect_alpha(self.screen, pygame.Rect(0, 0, WIDTH, HEIGHT), (4, 9, 17), alpha=82)

        # Pequeñas trayectorias decorativas.
        self._draw_menu_arcs()

        ui.text(
            self.screen,
            "DUELO LOCAL  ·  2 JUGADORES  ·  ARTILLERÍA 2D",
            12,
            (148, 174, 198),
            (CENTER_X, 38),
            "center",
            True,
        )
        title_font = ui.font(84, True, "display")
        w1 = title_font.size("STICK")[0]
        w2 = title_font.size("BOUND")[0]
        start_x = CENTER_X - (w1 + w2) / 2
        ui.text(self.screen, "STICK", 84, BLUE_LIGHT, (start_x, 121), "midleft", True, shadow=True, family="display")
        ui.text(self.screen, "BOUND", 84, RED_LIGHT, (start_x + w1, 121), "midleft", True, shadow=True, family="display")
        for i in range(24):
            t = i / 23
            color = lerp_color(BLUE, RED, t)
            pygame.draw.line(self.screen, color, (CENTER_X - 180 + i * 15, 177), (CENTER_X - 180 + i * 15 + 15, 177), 3)
        ui.text(
            self.screen,
            "Apunta, carga y derriba a los tres stickmen enemigos.",
            17,
            (191, 207, 224),
            (CENTER_X, 190),
            "center",
        )

        regions = menu_regions()
        ui.panel(self.screen, regions["card"], fill=(10, 20, 35), border=(42, 64, 93), radius=22, alpha=232)
        ui.text(self.screen, "CONFIGURACIÓN DE PARTIDA", 11, GOLD, (270, 229), "topleft", True)
        ui.text(self.screen, "JUGADOR 1 AZUL  ·  JUGADOR 2 ROJO", 10, DIM, (1010, 230), "topright")

        ui.text(self.screen, "LADO DEL JUGADOR 1", 11, MUTED, (270, 268), "topleft", True)
        self._draw_side_card(regions["left"], "left", "IZQUIERDA", "←")
        self._draw_side_card(regions["right"], "right", "DERECHA", "→")

        self._draw_destruct_card(regions["destruct"])
        self._draw_map_card(regions["map"])

        ui.button(
            self.screen,
            regions["start"],
            "COMENZAR PARTIDA",
            active=True,
            hover=self.hovered == "start",
            accent=GOLD,
            size=23,
            sublabel="Piedra, papel o tijera  ·  Enter / Z",
            icon="→",
        )
        ui.text(self.screen, "ESC para salir", 11, DIM, (1010, 553), "topright")

        self._draw_menu_footer(regions["footer"])
        if self.menu_toast_timer > 0:
            ui.text(self.screen, self.menu_toast, 13, GOLD_LIGHT, (CENTER_X, 610), "center", True, shadow=True)
        ui.text(self.screen, "v1.0", 10, (87, 104, 126), (WIDTH - 18, HEIGHT - 14), "bottomright")

    def _draw_menu_arcs(self) -> None:
        for side, color in (("left", (68, 147, 235)), ("right", (235, 84, 99))):
            start = (55 if side == "left" else WIDTH - 55, 520)
            direction = 1 if side == "left" else -1
            points = []
            for i in range(36):
                t = i / 35
                x = start[0] + direction * (70 + t * 310)
                y = 505 - math.sin(t * math.pi * 0.82) * 145 - t * 25
                if i % 2 == 0:
                    pygame.draw.circle(self.screen, color, (int(x), int(y)), 2 if i < 30 else 3)
            del points
        ui.draw_bomb_icon(self.screen, (78, 504), 9, GOLD)
        ui.draw_bomb_icon(self.screen, (WIDTH - 78, 504), 9, GOLD)

    def _draw_side_card(self, rect: pygame.Rect, side: str, label: str, icon: str) -> None:
        active = self.p1_side == side
        color = BLUE if active else RED
        player_text = "JUGADOR 1 · AZUL" if active else "JUGADOR 2 · ROJO"
        ui.button(
            self.screen,
            rect,
            label,
            active=active,
            hover=self.hovered == side,
            accent=color,
            size=21,
            sublabel=player_text + f"  ·  {SIDE_NAMES[side]}",
            icon=icon,
        )

    def _draw_destruct_card(self, rect: pygame.Rect) -> None:
        hover = self.hovered == "destruct"
        accent = (57, 215, 125) if self.terrain_destruction else (100, 119, 141)
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color(PANEL_LIGHT, accent, 0.06 if not hover else 0.12),
            border=lerp_color(BORDER, accent, 0.5 if hover else 0.18),
            radius=14,
            alpha=246,
            border_width=1,
        )
        ui.text(self.screen, "DESTRUCCIÓN DEL TERRENO", 12, TEXT, (rect.x + 16, rect.y + 13), "topleft", True)
        ui.text(self.screen, "Los cráteres cambian el campo de batalla.", 10, MUTED, (rect.x + 16, rect.y + 34))
        ui.switch(
            self.screen,
            pygame.Rect(rect.right - 94, rect.y + 26, 58, 30),
            self.terrain_destruction,
            accent=(57, 215, 125),
            hover=hover,
        )

    def _draw_map_card(self, rect: pygame.Rect) -> None:
        hover = self.hovered == "map"
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color(PANEL_LIGHT, GOLD, 0.04 if hover else 0.0),
            border=lerp_color(BORDER, GOLD, 0.4 if hover else 0.15),
            radius=14,
            alpha=246,
        )
        map_info = MAPS[self.map_index]
        ui.text(self.screen, f"MAPA  {self.map_index + 1} / {len(MAPS)}", 10, MUTED, (rect.x + 16, rect.y + 12), "topleft", True)
        ui.text(self.screen, map_info["name"], 15, WHITE, (rect.x + 16, rect.y + 28), "topleft", True)
        ui.text(self.screen, "←   →", 10, GOLD_LIGHT if len(MAPS) > 1 else DIM, (rect.x + 16, rect.y + 51))
        preview = pygame.Rect(rect.right - 112, rect.y + 11, 96, 52)
        self.terrain.draw_preview(self.screen, preview)
        ui.text(self.screen, "1/1", 9, TEXT, preview.center, "center", True)

    def _draw_menu_footer(self, rect: pygame.Rect) -> None:
        ui.panel(self.screen, rect, fill=(9, 18, 31), border=(37, 56, 80), radius=16, alpha=228)
        pygame.draw.line(self.screen, (38, 58, 83), (CENTER_X, rect.y + 12), (CENTER_X, rect.bottom - 12), 1)

        left_x = rect.x + 22
        ui.text(self.screen, "PIEDRA, PAPEL O TIJERA", 10, GOLD, (left_x, rect.y + 10), "topleft", True)
        ui.text(self.screen, "J1", 10, BLUE_LIGHT, (left_x, rect.y + 33), "topleft", True)
        for i, key in enumerate(RPS_KEY_LABELS[0]):
            self._keycap(self.screen, pygame.Rect(left_x + 28 + i * 29, rect.y + 30, 23, 23), key, BLUE, 11)
        ui.text(self.screen, "J2", 10, RED_LIGHT, (left_x + 138, rect.y + 33), "topleft", True)
        for i, key in enumerate(RPS_KEY_LABELS[1]):
            self._keycap(self.screen, pygame.Rect(left_x + 166 + i * 29, rect.y + 30, 23, 23), key, RED, 11)
        ui.text(self.screen, "Elecciones simultáneas y secretas.", 10, DIM, (left_x, rect.y + 57))

        right_x = CENTER_X + 28
        ui.text(self.screen, "CONTROLES DE BATALLA", 10, GOLD, (right_x, rect.y + 10), "topleft", True)
        ui.text(self.screen, "J1  A/D mover  ·  W/S ángulo  ·  ESPACIO cargar  ·  Z lanzar", 10, BLUE_LIGHT, (right_x, rect.y + 28))
        ui.text(self.screen, "J2  ←/→ mover  ·  ↑/↓ ángulo  ·  0 cargar y soltar", 10, RED_LIGHT, (right_x, rect.y + 46))

    # ------------------------------------------------------------------ piedra, papel o tijera

    def _draw_rps(self) -> None:
        self._draw_scenery()
        ui.rect_alpha(self.screen, pygame.Rect(0, 0, WIDTH, HEIGHT), (4, 9, 17), alpha=106)
        ui.text(self.screen, "PIEDRA · PAPEL · TIJERA", 42, WHITE, (CENTER_X, 40), "midtop", True, shadow=True, family="display")
        ui.text(
            self.screen,
            "El ganador será el primero en desplegar a sus stickmen.",
            15,
            (185, 202, 220),
            (CENTER_X, 91),
            "midtop",
        )

        panels = [pygame.Rect(96, 143, 476, 424), pygame.Rect(708, 143, 476, 424)]
        for player_idx, panel_rect in enumerate(panels):
            self._draw_rps_panel(panel_rect, player_idx)

        # Círculo VS.
        glow = pygame.Surface((130, 130), pygame.SRCALPHA)
        pygame.draw.circle(glow, (8, 14, 25, 220), (65, 65), 46)
        pygame.draw.circle(glow, (255, 199, 92, 75), (65, 65), 58, 2)
        self.screen.blit(glow, (CENTER_X - 65, 330))
        ui.text(self.screen, "VS", 23, GOLD, (CENTER_X, 360), "center", True)

        status_rect = pygame.Rect(298, 584, 684, 58)
        winner_color = MUTED
        if self.rps_phase == "reveal":
            if self.rps_result == "tie":
                message = "EMPATE  ·  SE JUEGA OTRA RONDA"
                winner_color = GOLD
            else:
                winner_idx = 0 if self.rps_result == "p1" else 1
                winner_color = team_light(winner_idx)
                message = f"JUGADOR {winner_idx + 1} GANA  ·  EMPIEZA EL DESPLIEGUE"
        elif self.rps_message_timer > 0:
            message = self.rps_message
            winner_color = GOLD
        else:
            ready = [i for i, choice in enumerate(self.rps_choices) if choice is not None]
            if len(ready) == 1:
                message = f"JUGADOR {ready[0] + 1} ESTÁ LISTO  ·  ESPERANDO AL RIVAL..."
                winner_color = team_light(ready[0])
            else:
                message = "AMBOS ELIGEN A LA VEZ  ·  LAS JUGADAS PERMANECEN OCULTAS"
        ui.panel(self.screen, status_rect, fill=(9, 18, 31), border=lerp_color(BORDER, winner_color, 0.45), radius=14, alpha=238)
        ui.text(self.screen, message, 15, winner_color if winner_color != MUTED else TEXT, status_rect.center, "center", True)
        ui.text(self.screen, "ESC  volver al menú", 10, DIM, (CENTER_X, 670), "center")

    def _draw_rps_panel(self, rect: pygame.Rect, player_idx: int) -> None:
        player = self.players[player_idx]
        color = player.color
        light = player.light
        revealed = self.rps_phase == "reveal"
        chosen = self.rps_choices[player_idx]
        ready = chosen is not None
        ui.panel(self.screen, rect, fill=(10, 20, 35), border=lerp_color(BORDER, color, 0.44), radius=20, alpha=236)
        pygame.draw.rect(self.screen, color, (rect.x + 14, rect.y, rect.width - 28, 3), border_radius=2)

        ui.text(self.screen, f"JUGADOR {player_idx + 1}", 24, WHITE, (rect.x + 24, rect.y + 21), "topleft", True)
        ui.text(
            self.screen,
            f"{SIDE_NAMES[player.side]}  ·  {'AZUL' if player_idx == 0 else 'ROJO'}",
            11,
            light,
            (rect.x + 25, rect.y + 51),
            "topleft",
            True,
        )
        badge_text = "LISTO" if ready and not revealed else ("ELIGE" if not ready else "REVELADO")
        badge_color = color if ready and not revealed else (GOLD if revealed else MUTED)
        badge_rect = pygame.Rect(rect.right - 104, rect.y + 22, 80, 27)
        ui.panel(self.screen, badge_rect, fill=lerp_color(PANEL, badge_color, 0.18), border=lerp_color(BORDER, badge_color, 0.35), radius=8, alpha=255, shadow=False)
        ui.text(self.screen, badge_text, 9, badge_color, badge_rect.center, "center", True)

        if ready and not revealed:
            ui.text(self.screen, "JUGADA BLOQUEADA", 10, MUTED, (rect.centerx, rect.y + 89), "center", True)
        elif revealed:
            ui.text(self.screen, "Jugada revelada.", 11, MUTED, (rect.centerx, rect.y + 89), "center")
        else:
            ui.text(self.screen, "Pulsa una de las tres opciones.", 11, MUTED, (rect.centerx, rect.y + 89), "center")

        tile_w = 126
        tile_h = 184
        gap = 14
        start = rect.centerx - (tile_w * 3 + gap * 2) / 2
        for i, kind in enumerate(RPS_ICONS):
            tile = pygame.Rect(int(start + i * (tile_w + gap)), rect.y + 122, tile_w, tile_h)
            selected = revealed and chosen == kind
            dim = revealed and not selected
            accent = light if selected else color
            fill = lerp_color(PANEL_LIGHT, color, 0.16 if selected else 0.035)
            border = lerp_color(BORDER, accent, 0.78 if selected else 0.18)
            if selected:
                glow_layer = pygame.Surface((tile.width + 18, tile.height + 18), pygame.SRCALPHA)
                pygame.draw.rect(glow_layer, (*color, 34), glow_layer.get_rect(), border_radius=16)
                self.screen.blit(glow_layer, (tile.x - 9, tile.y - 9))
            ui.panel(self.screen, tile, fill=fill, border=border, radius=14, alpha=244, border_width=2 if selected else 1)
            ui.draw_rps_icon(self.screen, kind, (tile.centerx, tile.y + 63), 33, accent, dim)
            ui.text(self.screen, RPS_NAMES[kind], 12, MUTED if dim else TEXT, (tile.centerx, tile.y + 118), "center", True)
            key = RPS_KEY_LABELS[player_idx][i]
            self._keycap(
                self.screen,
                pygame.Rect(tile.centerx - 14, tile.y + 143, 28, 25),
                key,
                color,
                11,
            )
            if selected:
                ui.draw_crown(self.screen, (tile.centerx, tile.y + 18), 26, GOLD)
            if dim:
                veil = pygame.Surface(tile.size, pygame.SRCALPHA)
                pygame.draw.rect(veil, (5, 10, 18, 105), veil.get_rect(), border_radius=14)
                self.screen.blit(veil, tile.topleft)

        if ready and not revealed:
            veil = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.rect(veil, (4, 9, 17, 48), veil.get_rect(), border_radius=20)
            self.screen.blit(veil, rect.topleft)

        pygame.draw.line(self.screen, (37, 56, 80), (rect.x + 28, rect.bottom - 55), (rect.right - 28, rect.bottom - 55), 1)
        if revealed and chosen:
            footer = f"JUGADA: {RPS_NAMES[chosen]}"
            footer_color = light
        elif ready:
            footer = "JUGADA GUARDADA · ESPERANDO AL RIVAL"
            footer_color = MUTED
        else:
            footer = "PIEDRA > TIJERA  ·  TIJERA > PAPEL  ·  PAPEL > PIEDRA"
            footer_color = DIM
        ui.text(self.screen, footer, 9, footer_color, (rect.centerx, rect.bottom - 38), "center", True)


# __VIEW_CONTINUES__
    # ------------------------------------------------------------------ despliegue

    def _draw_placement(self) -> None:
        self._draw_scenery()
        ui.rect_alpha(self.screen, pygame.Rect(0, WORLD_TOP, WIDTH, HUD_Y - WORLD_TOP), (4, 9, 17), alpha=38)

        current = self.players[self.placement_turn]
        current_side = current.side
        # Resaltar la mitad activa.
        active_rect = pygame.Rect(0, WORLD_TOP, CENTER_X, HUD_Y - WORLD_TOP)
        if current_side == "right":
            active_rect.x = CENTER_X
        ui.rect_alpha(self.screen, active_rect, current.color, alpha=19)
        # Oscurecer ligeramente la mitad rival.
        inactive_rect = pygame.Rect(CENTER_X if current_side == "left" else 0, WORLD_TOP, CENTER_X, HUD_Y - WORLD_TOP)
        ui.rect_alpha(self.screen, inactive_rect, (4, 8, 15), alpha=32)
        ui.dashed_line(self.screen, (96, 123, 155), (CENTER_X, WORLD_TOP + 18), (CENTER_X, HUD_Y - 4), dash=10, gap=8, width=1)

        labels = [
            (CENTER_X // 2, "ZONA JUGADOR 1" if self.players[0].side == "left" else "ZONA JUGADOR 2", team_color(0 if self.players[0].side == "left" else 1)),
            (CENTER_X + CENTER_X // 2, "ZONA JUGADOR 2" if self.players[1].side == "right" else "ZONA JUGADOR 1", team_color(1 if self.players[1].side == "right" else 0)),
        ]
        for cx, label, color in labels:
            pill = pygame.Rect(0, 94, 192, 24)
            pill.center = (cx, 104)
            ui.panel(self.screen, pill, fill=(8, 16, 28), border=lerp_color(BORDER, color, 0.45), radius=12, alpha=218, shadow=False)
            ui.text(self.screen, label, 9, color, pill.center, "center", True)

        # Unidades ya colocadas.
        ordered_units = sorted(
            [unit for p in self.players for unit in p.units],
            key=lambda unit: (unit.team, unit.number),
        )
        for unit in ordered_units:
            unit.draw(self.screen, active=False, time=self.time)

        self._draw_placement_ghost()

        # Tarjetas superiores.
        left_rect = pygame.Rect(18, 14, 292, 70)
        center_rect = pygame.Rect(326, 14, 628, 70)
        right_rect = pygame.Rect(970, 14, 292, 70)
        self._draw_deploy_card(left_rect, 0)
        self._draw_deploy_card(right_rect, 1)

        ui.panel(self.screen, center_rect, fill=(9, 18, 31), border=lerp_color(BORDER, current.color, 0.52), radius=16, alpha=238)
        ui.text(self.screen, "DESPLIEGUE", 9, GOLD, (center_rect.centerx, center_rect.y + 8), "midtop", True)
        ui.text(
            self.screen,
            f"TURNO DEL JUGADOR {self.placement_turn + 1}",
            20,
            current.light,
            (center_rect.centerx, center_rect.y + 21),
            "midtop",
            True,
        )
        ui.text(
            self.screen,
            "Mueve al stickman y confirma para colocarlo.",
            10,
            MUTED,
            (center_rect.centerx, center_rect.y + 48),
            "midtop",
        )

        bottom = pygame.Rect(270, 604, 740, 86)
        ui.panel(self.screen, bottom, fill=(9, 18, 31), border=lerp_color(BORDER, current.color, 0.36), radius=16, alpha=240)
        remaining = 3 - len(current.units)
        nxt = len(current.units) + 1
        ui.text(
            self.screen,
            f"COLOCA TU STICKMAN {nxt}  ·  QUEDAN {remaining}",
            15,
            current.light,
            (bottom.centerx, bottom.y + 14),
            "midtop",
            True,
        )
        ui.text(
            self.screen,
            "A/D mover  ·  ESPACIO o Z colocar  ·  también puedes hacer clic"
            if self.placement_turn == 0
            else "←/→ mover  ·  0 colocar  ·  también puedes hacer clic",
            10,
            MUTED,
            (bottom.centerx, bottom.y + 39),
            "midtop",
        )
        if self.placement_toast_timer > 0:
            ui.text(self.screen, self.placement_toast, 11, (255, 145, 131), (bottom.centerx, bottom.y + 61), "midtop", True)
        else:
            ui.text(self.screen, "ESC para volver al menú", 10, DIM, (bottom.centerx, bottom.y + 61), "midtop")

    def _draw_deploy_card(self, rect: pygame.Rect, player_idx: int) -> None:
        player = self.players[player_idx]
        active = player_idx == self.placement_turn
        color = player.color
        if active:
            pulse = int(70 + 40 * (0.5 + 0.5 * math.sin(self.time * 4)))
            glow = pygame.Surface((rect.width + 12, rect.height + 12), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, pulse // 3), glow.get_rect(), border_radius=15)
            self.screen.blit(glow, (rect.x - 6, rect.y - 6))
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color(PANEL_LIGHT, color, 0.11 if active else 0.02),
            border=lerp_color(BORDER, color, 0.7 if active else 0.18),
            radius=16,
            alpha=240,
            border_width=2 if active else 1,
        )
        pygame.draw.rect(self.screen, color, (rect.x + 12, rect.y + 12, 4, rect.height - 24), border_radius=2)
        ui.text(self.screen, f"JUGADOR {player_idx + 1}", 14, WHITE if active else TEXT, (rect.x + 26, rect.y + 10), "topleft", True)
        ui.text(self.screen, f"{player.side_name} · {'AZUL' if player_idx == 0 else 'ROJO'}", 9, player.light, (rect.x + 27, rect.y + 30))
        ui.text(self.screen, f"{len(player.units)}/3", 16, player.light, (rect.right - 16, rect.y + 12), "topright", True)
        for i in range(3):
            bar_rect = pygame.Rect(rect.x + 27 + i * 38, rect.y + 49, 32, 6)
            pygame.draw.rect(self.screen, (4, 9, 16), bar_rect, border_radius=3)
            if i < len(player.units):
                pygame.draw.rect(self.screen, color, bar_rect.inflate(-2, -2), border_radius=2)
            else:
                pygame.draw.rect(self.screen, color, bar_rect, width=1, border_radius=3)
        if active:
            pygame.draw.rect(self.screen, color, (rect.x + 1, rect.y + 1, rect.width - 2, rect.height - 2), width=1, border_radius=15)

    def _placement_candidate(self) -> tuple[float, float, bool, str] | None:
        x = self.placement_cursor_x
        player = self.players[self.placement_turn]
        low, high = self.placement_bounds(self.placement_turn)
        if not (low <= x <= high):
            return None
        y = self.terrain.surface_y(x)
        valid = True
        reason = ""
        for other in self.players:
            for unit in other.units:
                if abs(unit.x - x) < MIN_UNIT_SPACING:
                    valid = False
                    reason = "Demasiado cerca de otro stickman."
                    break
            if not valid:
                break
        return float(x), y, valid, reason

    def _draw_placement_ghost(self) -> None:
        candidate = self._placement_candidate()
        if candidate is None:
            return
        x, y, valid, _ = candidate
        color = (57, 215, 125) if valid else (255, 106, 106)
        self.screen.set_clip(pygame.Rect(0, 0, WIDTH, HUD_Y))
        for i in range(6):
            yy = y - i * 17 - 4
            pygame.draw.circle(self.screen, lerp_color(color, SKY_TOP, i / 8), (int(x), int(yy)), 1)
        pygame.draw.ellipse(self.screen, (5, 10, 16), (int(x) - 23, int(y) - 4, 46, 13))
        pygame.draw.ellipse(self.screen, color, (int(x) - 23, int(y) - 4, 46, 13), 2)
        self.screen.set_clip(None)

        if valid:
            player = self.players[self.placement_turn]
            ghost = Stickman(
                player.index,
                len(player.units) + 1,
                x,
                y,
                1 if player.side == "left" else -1,
            )
            layer = pygame.Surface((100, 128), pygame.SRCALPHA)
            ghost.draw(layer, offset=(50 - x, 110 - y), active=False, ghost=True, time=self.time)
            layer.set_alpha(156)
            self.screen.blit(layer, (int(x) - 50, int(y) - 110))
        else:
            pygame.draw.line(self.screen, color, (x - 7, y - 18), (x + 7, y - 8), 2)
            pygame.draw.line(self.screen, color, (x + 7, y - 18), (x - 7, y - 8), 2)

    # ------------------------------------------------------------------ combate: mundo

    def _draw_battle_world(self, *, show_active: bool = True) -> None:
        offset = self._shake_offset()
        self._draw_scenery(offset)

        active = self.active_unit if show_active else None
        player = self.players[self.turn_player] if self.players else None

        if show_active and active is not None and self.state == "BATTLE":
            self._draw_aim_guide(offset)

        # Marcas tenues donde cayeron los stickmen.
        for p in self.players:
            for unit in p.units:
                if not unit.alive:
                    self._draw_fallen_marker(unit, offset)

        units = [unit for p in self.players for unit in p.units if unit.alive]
        units.sort(key=lambda unit: unit is active)
        for unit in units:
            is_active = show_active and unit is active
            angle = self.players[unit.team].angle if is_active else ANGLE_DEFAULT
            unit.draw(
                self.screen,
                offset=offset,
                active=is_active,
                angle=angle,
                charging=is_active and self.charging,
                time=self.time,
                weapon=player.weapon if is_active and player is not None else "bomb",
            )

        if show_active and self.projectile is not None:
            self.projectile.draw(self.screen, offset=offset, color=GOLD_LIGHT)

        self._draw_effects(offset)

        for label in self.floating_texts:
            label.draw(self.screen, offset)

        if self.flash_timer > 0:
            alpha = int(95 * min(1.0, self.flash_timer / 0.12))
            ui.rect_alpha(self.screen, pygame.Rect(0, 0, WIDTH, HUD_Y), (255, 230, 174), alpha=alpha)

    def _draw_fallen_marker(self, unit: Stickman, offset: tuple[int, int]) -> None:
        x = int(unit.x + offset[0])
        y = int(unit.y + offset[1])
        color = lerp_color(team_dark(unit.team), SKY_TOP, 0.3)
        pygame.draw.line(self.screen, (5, 9, 14), (x - 7, y - 20), (x + 7, y - 8), 3)
        pygame.draw.line(self.screen, (5, 9, 14), (x + 7, y - 20), (x - 7, y - 8), 3)
        pygame.draw.line(self.screen, color, (x - 6, y - 19), (x + 6, y - 9), 1)
        pygame.draw.line(self.screen, color, (x + 6, y - 19), (x - 6, y - 9), 1)
        ui.text(self.screen, f"K.O. {unit.number}", 8, color, (x, y + 2), "midtop", True)

    def _draw_aim_guide(self, offset: tuple[int, int]) -> None:
        if self.active_unit is None:
            return
        player = self.players[self.turn_player]
        color = player.light
        angle = math.radians(player.angle)
        mx, my = self.active_unit.muzzle_pos(player.angle)
        ox, oy = offset
        end = (mx + self.active_unit.facing * math.cos(angle) * 86 + ox, my - math.sin(angle) * 86 + oy)
        ui.dashed_line(self.screen, lerp_color(color, SKY_TOP, 0.28), (mx + ox, my + oy), end, dash=6, gap=6, width=2)

    def _draw_effects(self, offset: tuple[int, int]) -> None:
        if not self.particles and not self.shockwaves and not self.tracers:
            return
        layer = getattr(self, "_fx_layer", None)
        if layer is None:
            layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            self._fx_layer = layer
        else:
            layer.fill((0, 0, 0, 0))
        for x1, y1, x2, y2, life, max_life, color, core_width in self.tracers:
            ratio = max(0.0, min(1.0, life / max(0.001, max_life)))
            p1 = (int(x1 + offset[0]), int(y1 + offset[1]))
            p2 = (int(x2 + offset[0]), int(y2 + offset[1]))
            pygame.draw.line(layer, (*color, int(60 * ratio)), p1, p2, max(2, int(core_width * 3)))
            pygame.draw.line(layer, (*color, int(235 * ratio)), p1, p2, max(1, int(core_width * ratio)))
        for wave in self.shockwaves:
            wave.draw(layer, offset)
        for particle in self.particles:
            particle.draw(layer, offset)
        self.screen.blit(layer, (0, 0))

    # ------------------------------------------------------------------ combate: HUD

    def _draw_battle(self) -> None:
        self._draw_battle_world()
        self._draw_battle_hud()
        self._draw_battle_banner()

    def _draw_battle_hud(self) -> None:
        self._draw_team_card(0, pygame.Rect(18, 14, 290, 64))
        self._draw_team_card(1, pygame.Rect(972, 14, 290, 64))
        self._draw_timer_card(pygame.Rect(566, 14, 148, 64))
        self._draw_wind_card(pygame.Rect(728, 14, 230, 64))

        pygame.draw.rect(self.screen, (9, 17, 29), (0, HUD_Y, WIDTH, HEIGHT - HUD_Y))
        pygame.draw.line(self.screen, team_color(self.turn_player), (0, HUD_Y), (WIDTH, HUD_Y), 2)
        accent = team_color(self.turn_player)
        pygame.draw.line(self.screen, lerp_color(accent, (9, 17, 29), 0.35), (0, HUD_Y + 1), (WIDTH, HUD_Y + 1), 1)

        player = self.players[self.turn_player]
        unit = self.active_unit
        if unit is None:
            return
        controls = BATTLE_CONTROLS[self.turn_player]

        # Tarjeta del stickman activo.
        card = pygame.Rect(18, 604, 230, 98)
        ui.panel(self.screen, card, fill=lerp_color(PANEL, accent, 0.07), border=lerp_color(BORDER, accent, 0.52), radius=14, alpha=246)
        pygame.draw.rect(self.screen, accent, (card.x + 11, card.y + 12, 4, card.height - 24), border_radius=2)
        ui.text(self.screen, f"TURNO · JUGADOR {self.turn_player + 1}", 9, accent, (card.x + 24, card.y + 9), "topleft", True)
        ui.text(self.screen, f"STICK {unit.number}", 22, WHITE, (card.x + 23, card.y + 22), "topleft", True)
        ui.text(self.screen, f"{player.side_name} · {'AZUL' if self.turn_player == 0 else 'ROJO'}", 9, MUTED, (card.x + 25, card.y + 47))
        hp_color = health_color(unit.ratio)
        ui.text(self.screen, f"HP {int(unit.health)}", 10, hp_color, (card.right - 13, card.y + 50), "topright", True)
        ui.bar(self.screen, pygame.Rect(card.x + 23, card.y + 69, card.width - 46, 8), unit.ratio, hp_color, border=(35, 51, 72))

        # Arma.
        self._draw_weapon_card(pygame.Rect(254, 604, 146, 98))

        # Movimiento.
        mx = 410
        unlimited = player.shotgun_unlocked
        ui.text(self.screen, "MOVIMIENTO", 10, MUTED, (mx, 606), "topleft", True)
        if unlimited:
            move_color = GOLD_LIGHT
            move_label = "ILIMITADO"
            move_ratio = 1.0
        else:
            move_color = accent if self.movement > 0 else (255, 96, 99)
            move_label = f"{int(round(self.movement))}%" if self.movement > 0 else "AGOTADO"
            move_ratio = self.movement / MAX_MOVE
        ui.text(self.screen, move_label, 10, move_color, (610, 606), "topright", True)
        ui.bar(self.screen, pygame.Rect(mx, 626, 200, 14), move_ratio, move_color, border=(35, 51, 72), radius=6)
        ui.text(self.screen, controls["move_hint"], 10, DIM, (mx, 650))
        ui.text(self.screen, "Sin límite este turno." if unlimited else "Se repone al empezar tu turno.", 9, DIM, (mx, 671))

        # Ángulo.
        pygame.draw.line(self.screen, (35, 52, 74), (620, 604), (620, 699), 1)
        ui.text(self.screen, "ÁNGULO", 10, MUTED, (632, 606), "topleft", True)
        ui.text(self.screen, f"{int(round(player.angle))}°", 30, WHITE, (632, 621), "topleft", True)
        ui.text(self.screen, controls["angle_hint"], 10, DIM, (632, 671))

        # Carga.
        pygame.draw.line(self.screen, (35, 52, 74), (756, 604), (756, 699), 1)
        cx = 768
        ui.text(self.screen, "CARGA DE LANZAMIENTO", 10, MUTED, (cx, 606), "topleft", True)
        charge_color = lerp_color(GOLD, (255, 105, 67), self.charge)
        ui.text(self.screen, f"{int(round(self.charge * 100))}%", 10, charge_color, (1262, 606), "topright", True)
        charge_rect = pygame.Rect(cx, 626, 494, 18)
        ui.bar(self.screen, charge_rect, self.charge, charge_color, border=(43, 59, 80), radius=7)
        for tick in (0.25, 0.5, 0.75):
            tx = int(charge_rect.x + charge_rect.width * tick)
            pygame.draw.line(self.screen, (10, 16, 24), (tx, charge_rect.y + 3), (tx, charge_rect.bottom - 3), 1)
        if self.charging:
            pulse = int(100 + 80 * (0.5 + 0.5 * math.sin(self.time * 10)))
            glow = pygame.Surface((charge_rect.width + 10, charge_rect.height + 10), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*GOLD_LIGHT, pulse), glow.get_rect(), width=2, border_radius=10)
            self.screen.blit(glow, (charge_rect.x - 5, charge_rect.y - 5))
        if self.phase == "projectile":
            status = "BOMBA EN VUELO  ·  El tiempo está en pausa"
            status_color = GOLD_LIGHT
        elif self.phase == "settle":
            if self.settle_reason == "shotgun":
                status = "ESCOPETA DISPARADA  ·  Resolviendo el impacto..."
            elif self.settle_reason == "ultimate":
                status = "LÁSER DISPARADO  ·  Resolviendo el impacto..."
            else:
                status = "RESOLVIENDO EL IMPACTO..."
            status_color = MUTED
        elif self.turn_grace > 0:
            status = "PREPARADO  ·  El contador comienza en un instante"
            status_color = team_light(self.turn_player)
        elif player.weapon == "shotgun":
            status = f"ESCOPETA LISTA  ·  {controls['fire_hint']}  ·  Apunta a la cabeza"
            status_color = GOLD_LIGHT
        elif player.weapon == "ultimate":
            status = f"LÁSER DEFINITIVO LISTO  ·  {controls['fire_hint']}  ·  Atraviesa todo"
            status_color = (255, 130, 138)
        elif self.charging:
            if self.turn_player == 0:
                status = "MANTÉN ESPACIO  ·  Z O SUELTA PARA LANZAR"
            else:
                status = "MANTÉN 0  ·  SUELTA PARA LANZAR"
            status_color = GOLD_LIGHT
        else:
            if self.turn_player == 0:
                status = "MANTÉN ESPACIO para cargar  ·  Z o suelta para lanzar"
            else:
                status = "MANTÉN 0 para cargar  ·  SUELTA para lanzar"
            status_color = DIM
        ui.text(self.screen, status, 10, status_color, (cx, 654), "topleft", True)
        if player.weapon == "shotgun":
            hint = "Un solo uso  ·  Si aciertas en la cabeza, K.O. instantáneo."
        elif player.weapon == "ultimate":
            hint = "Un solo uso  ·  Línea recta que lo atraviesa todo  ·  80 de daño  ·  No destruye el terreno."
        else:
            hint = "Alto +30%  ·  Medio normal  ·  Bajo -50%  ·  Cabeza: más daño  ·  Pies: muy poco."
        ui.text(self.screen, hint, 9, DIM, (cx, 674))

    def _draw_weapon_card(self, rect: pygame.Rect) -> None:
        player = self.players[self.turn_player]
        controls = BATTLE_CONTROLS[self.turn_player]
        has_shotgun = player.shotgun_unlocked
        has_laser = player.ultimate_unlocked
        selected = player.weapon
        if selected == "shotgun" and not has_shotgun:
            selected = "bomb"
        elif selected == "ultimate" and not has_laser:
            selected = "bomb"
        team_accent = team_color(self.turn_player)
        laser_selected = selected == "ultimate"
        shotgun_selected = selected == "shotgun"
        accent = (255, 70, 82) if laser_selected else GOLD if shotgun_selected else team_accent
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color(PANEL, accent, 0.14 if (shotgun_selected or laser_selected) else 0.03),
            border=lerp_color(BORDER, accent, 0.85 if (shotgun_selected or laser_selected) else 0.32),
            radius=14,
            alpha=246,
            border_width=2 if (shotgun_selected or laser_selected) else 1,
        )
        ui.text(self.screen, "ARMA", 8, MUTED, (rect.x + 8, rect.y + 6), "topleft", True)

        slot_y = rect.y + 19
        slot_w, slot_h = 40, 38
        bomb_rect = pygame.Rect(rect.x + 7, slot_y, slot_w, slot_h)
        bomb_selected = selected == "bomb"
        bomb_fill = lerp_color(PANEL_LIGHT, team_accent, 0.34 if bomb_selected else 0.08)
        bomb_border = lerp_color(BORDER, team_accent, 0.85 if bomb_selected else 0.35)
        ui.panel(self.screen, bomb_rect, fill=bomb_fill, border=bomb_border, radius=8, alpha=250, border_width=2 if bomb_selected else 1, shadow=False)
        ui.draw_bomb_icon(self.screen, bomb_rect.center, 6, GOLD if bomb_selected else lerp_color(GOLD, DIM, 0.35))

        facing = 1 if player.side == "left" else -1

        if not player.shotgun_spent:
            shot_rect = pygame.Rect(rect.x + 51, slot_y, slot_w, slot_h)
            if has_shotgun:
                fill = lerp_color(PANEL, GOLD, 0.42 if shotgun_selected else 0.28)
                border = GOLD_LIGHT if shotgun_selected else GOLD
                icon_color = GOLD_LIGHT
                border_width = 2 if shotgun_selected else 1
            else:
                fill = (36, 42, 52)
                border = (76, 86, 100)
                icon_color = (124, 134, 150)
                border_width = 1
            ui.panel(self.screen, shot_rect, fill=fill, border=border, radius=8, alpha=250, border_width=border_width, shadow=False)
            ui.draw_shotgun_icon(self.screen, shot_rect.center, 36, icon_color, facing)

        if not player.ultimate_spent:
            laser_rect = pygame.Rect(rect.x + 95, slot_y, slot_w, slot_h)
            if has_laser:
                fill = lerp_color(PANEL, (255, 60, 72), 0.5 if laser_selected else 0.36)
                border = (255, 140, 148) if laser_selected else (255, 90, 100)
                icon_color = (255, 196, 200)
                border_width = 2 if laser_selected else 1
            else:
                fill = (36, 42, 52)
                border = (76, 86, 100)
                icon_color = (124, 134, 150)
                border_width = 1
            ui.panel(self.screen, laser_rect, fill=fill, border=border, radius=8, alpha=250, border_width=border_width, shadow=False)
            ui.draw_laser_icon(self.screen, laser_rect.center, 32, icon_color, facing)

        if selected == "shotgun":
            ui.text(self.screen, "ESCOPETA", 9, GOLD_LIGHT, (rect.centerx, rect.y + 62), "midtop", True)
            ui.text(self.screen, controls["fire_hint"], 8, GOLD_LIGHT, (rect.centerx, rect.y + 75), "midtop", True)
            ui.text(self.screen, controls["weapon_hint"], 8, MUTED, (rect.centerx, rect.y + 86), "midtop", True)
        elif selected == "ultimate":
            ui.text(self.screen, "LÁSER", 9, (255, 150, 156), (rect.centerx, rect.y + 62), "midtop", True)
            ui.text(self.screen, controls["fire_hint"], 8, (255, 150, 156), (rect.centerx, rect.y + 75), "midtop", True)
            ui.text(self.screen, controls["weapon_hint"], 8, MUTED, (rect.centerx, rect.y + 86), "midtop", True)
        elif has_shotgun or has_laser:
            ui.text(self.screen, "BOMBA", 9, WHITE, (rect.centerx, rect.y + 62), "midtop", True)
            ui.text(self.screen, controls["weapon_hint"], 8, MUTED, (rect.centerx, rect.y + 75), "midtop", True)
            ui.text(self.screen, "Un solo uso", 8, DIM, (rect.centerx, rect.y + 86), "midtop", True)
        else:
            ui.text(self.screen, "BOMBA", 9, WHITE, (rect.centerx, rect.y + 62), "midtop", True)
            ui.text(self.screen, "BLOQUEADAS", 8, (130, 138, 152), (rect.centerx, rect.y + 76), "midtop", True)
            ui.text(self.screen, "Mata a un rival", 8, DIM, (rect.centerx, rect.y + 87), "midtop", True)

    def _draw_team_card(self, player_idx: int, rect: pygame.Rect) -> None:
        player = self.players[player_idx]
        active = player_idx == self.turn_player
        color = player.color
        border = lerp_color(BORDER, color, 0.78 if active else 0.22)
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color(PANEL, color, 0.09 if active else 0.025),
            border=border,
            radius=14,
            alpha=242,
            border_width=2 if active else 1,
        )
        pygame.draw.rect(self.screen, color, (rect.x + 10, rect.y + 12, 4, rect.height - 24), border_radius=2)
        ui.text(self.screen, f"JUGADOR {player_idx + 1}", 12, WHITE if active else TEXT, (rect.x + 22, rect.y + 8), "topleft", True)
        ui.text(self.screen, f"{player.side_name} · {'AZUL' if player_idx == 0 else 'ROJO'}", 9, player.light, (rect.x + 23, rect.y + 25))
        alive = len(player.alive_units())
        ui.text(self.screen, f"{alive}/3", 15, color if alive else (130, 68, 78), (rect.right - 14, rect.y + 8), "topright", True)
        # Tres barras de vida compactas.
        inner_w = rect.width - 36
        gap = 5
        width = (inner_w - gap * 2) // 3
        for i, unit in enumerate(player.units):
            bx = rect.x + 22 + i * (width + gap)
            by = rect.y + 45
            pygame.draw.rect(self.screen, (5, 10, 17), (bx, by, width, 7), border_radius=3)
            if unit.alive:
                fill_color = health_color(unit.ratio)
                pygame.draw.rect(self.screen, fill_color, (bx + 1, by + 1, max(1, int((width - 2) * unit.ratio)), 5), border_radius=2)
            else:
                pygame.draw.rect(self.screen, (92, 42, 50), (bx, by, width, 7), width=1, border_radius=3)
        if active:
            pulse_alpha = int(16 + 10 * (0.5 + 0.5 * math.sin(self.time * 4)))
            glow = pygame.Surface((rect.width + 16, rect.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow, (*color, pulse_alpha), glow.get_rect(), border_radius=16)
            self.screen.blit(glow, (rect.x - 8, rect.y - 8))

    def _draw_timer_card(self, rect: pygame.Rect) -> None:
        color = team_light(self.turn_player)
        if self.turn_timer <= 5:
            color = (255, 102, 102) if int(self.time * 5) % 2 == 0 else GOLD
        elif self.turn_timer <= 10:
            color = GOLD
        ui.panel(self.screen, rect, fill=(9, 18, 31), border=lerp_color(BORDER, color, 0.55), radius=14, alpha=245)
        ui.text(self.screen, "TIEMPO DE TURNO", 8, MUTED, (rect.centerx, rect.y + 7), "midtop", True)
        timer_text = f"{self.turn_timer:04.1f}" if self.turn_timer < TURN_TIME else f"{TURN_TIME:04.1f}"
        ui.text(self.screen, timer_text, 25, color, (rect.centerx, rect.y + 17), "midtop", True, shadow=True, family="mono")
        ui.bar(
            self.screen,
            pygame.Rect(rect.x + 22, rect.bottom - 9, rect.width - 44, 4),
            max(0.0, min(1.0, self.turn_timer / TURN_TIME)),
            color,
            back=(23, 33, 48),
            border=(27, 39, 57),
            radius=2,
            shine=False,
        )

    def _draw_wind_card(self, rect: pygame.Rect) -> None:
        strength = self.wind_strength
        direction = self.wind_direction
        ratio = max(0.0, min(1.0, (strength - 1) / 9))
        color = lerp_color((118, 166, 197), GOLD, ratio)
        side_label = "DERECHA" if direction > 0 else "IZQUIERDA"
        ui.panel(
            self.screen,
            rect,
            fill=lerp_color((9, 18, 31), color, 0.04),
            border=lerp_color(BORDER, color, 0.55),
            radius=14,
            alpha=245,
        )
        ui.text(self.screen, "VIENTO  ·  CADA 2 TURNOS", 8, MUTED, (rect.x + 13, rect.y + 5), "topleft", True)
        ui.text(self.screen, side_label, 8, color, (rect.right - 13, rect.y + 6), "topright", True)

        # Icono circular: fondo proporcional a la fuerza y flecha de dirección.
        dial_c = (rect.x + 39, rect.y + 37)
        radius = 19
        pygame.draw.circle(self.screen, (3, 7, 12), (dial_c[0], dial_c[1] + 2), radius + 3)
        pygame.draw.circle(self.screen, (12, 24, 40), dial_c, radius + 1)
        pygame.draw.circle(self.screen, lerp_color((26, 43, 63), color, 0.35 + 0.35 * ratio), dial_c, radius)
        if ratio > 0.01:
            pie = [dial_c]
            for i in range(25):
                a = -math.pi / 2 + math.tau * ratio * i / 24
                pie.append((dial_c[0] + math.cos(a) * (radius - 1), dial_c[1] + math.sin(a) * (radius - 1)))
            pygame.draw.polygon(self.screen, lerp_color((30, 48, 70), color, 0.55), pie)
        for i in range(40):
            if i / 40 > ratio:
                break
            a = -math.pi / 2 + math.tau * (i / 40)
            px = dial_c[0] + math.cos(a) * (radius - 1)
            py = dial_c[1] + math.sin(a) * (radius - 1)
            pygame.draw.circle(self.screen, color, (int(px), int(py)), 1)
        pygame.draw.circle(self.screen, (4, 8, 14), dial_c, radius + 1, 2)
        pygame.draw.circle(self.screen, lerp_color(BORDER, color, 0.7), dial_c, radius + 2, 1)
        arrow_color = WHITE if ratio > 0.55 else lerp_color(color, WHITE, 0.35)
        ui.draw_wind_arrow(self.screen, (dial_c[0], dial_c[1]), 13.0, direction, arrow_color)

        ui.text(self.screen, f"{strength}/10", 24, WHITE, (rect.x + 68, rect.y + 33), "midleft", True, shadow=True, family="display")
        ui.text(self.screen, "FUERZA", 8, MUTED, (rect.x + 70, rect.y + 48), "midleft", True)

    def _draw_battle_banner(self) -> None:
        if self.banner_timer <= 0 or not self.banner_text:
            return
        alpha = int(255 * min(1.0, self.banner_timer / 0.4))
        color = team_light(self.turn_player)
        if "TIEMPO" in self.banner_text:
            color = (255, 142, 130)
        center_y = 101
        box = pygame.Rect(0, center_y - 23, 520, 42)
        box.centerx = CENTER_X
        layer = pygame.Surface(box.size, pygame.SRCALPHA)
        alpha_panel = int(min(180, alpha * 0.7))
        pygame.draw.rect(layer, (6, 12, 22, alpha_panel), layer.get_rect(), border_radius=12)
        pygame.draw.rect(layer, (*color, int(alpha * 0.7)), layer.get_rect(), width=1, border_radius=12)
        self.screen.blit(layer, box.topleft)
        ui.text(self.screen, self.banner_text, 20, color, (CENTER_X, center_y), "center", True, shadow=True, alpha=alpha)

    # ------------------------------------------------------------------ victoria

    def _draw_gameover(self) -> None:
        self._draw_battle_world(show_active=False)
        ui.rect_alpha(self.screen, pygame.Rect(0, 0, WIDTH, HEIGHT), (3, 7, 13), alpha=158)

        # Confeti por encima del velo.
        if self.confetti:
            layer = getattr(self, "_fx_layer", None)
            if layer is None:
                layer = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                self._fx_layer = layer
            else:
                layer.fill((0, 0, 0, 0))
            for particle in self.confetti:
                particle.draw(layer, (0, 0))
            self.screen.blit(layer, (0, 0))

        if self.victory_winner is None:
            return
        winner = self.victory_winner
        color = team_color(winner)
        light = team_light(winner)
        other = 1 - winner
        regions = gameover_regions()
        card = regions["card"]

        glow = pygame.Surface((card.width + 80, card.height + 80), pygame.SRCALPHA)
        for i in range(5, 0, -1):
            pygame.draw.rect(
                glow,
                (*color, int(8 + i * 3)),
                glow.get_rect().inflate(-i * 14, -i * 14),
                border_radius=30,
            )
        self.screen.blit(glow, (card.x - 40, card.y - 40))
        ui.panel(self.screen, card, fill=(8, 16, 28), border=lerp_color(BORDER, color, 0.8), radius=24, alpha=248, border_width=2)
        pygame.draw.rect(self.screen, color, (card.x + 28, card.y, card.width - 56, 3), border_radius=2)

        ui.text(self.screen, "FIN DE LA PARTIDA", 10, GOLD, (CENTER_X, card.y + 18), "midtop", True)
        ui.draw_crown(self.screen, (CENTER_X, card.y + 61), 50, GOLD)
        ui.text(self.screen, f"Player {winner + 1} wins", 54, light, (CENTER_X, card.y + 112), "center", True, shadow=True, family="display")
        ui.text(
            self.screen,
            f"JUGADOR {winner + 1}  ·  {'AZUL' if winner == 0 else 'ROJO'}",
            16,
            color,
            (CENTER_X, card.y + 156),
            "center",
            True,
        )
        ui.text(self.screen, "El rival se quedó sin stickmen.", 10, MUTED, (CENTER_X, card.y + 180), "center")
        pygame.draw.line(self.screen, (42, 62, 87), (card.x + 42, card.y + 203), (card.right - 42, card.y + 203), 1)

        # Resumen de cada equipo.
        card_w = 250
        summary_y = card.y + 223
        for idx in (winner, other):
            sx = card.centerx - card_w - 7 if idx == winner else card.centerx + 7
            s_rect = pygame.Rect(sx, summary_y, card_w, 72)
            alive = len(self.players[idx].alive_units())
            p_color = team_color(idx)
            active_color = p_color if idx == winner else (87, 105, 126)
            ui.panel(
                self.screen,
                s_rect,
                fill=lerp_color(PANEL, active_color, 0.09 if idx == winner else 0.02),
                border=lerp_color(BORDER, active_color, 0.5 if idx == winner else 0.18),
                radius=12,
                alpha=240,
                shadow=False,
            )
            ui.text(self.screen, f"JUGADOR {idx + 1}", 11, active_color, (s_rect.x + 14, s_rect.y + 9), "topleft", True)
            ui.text(self.screen, f"{alive}/3 en pie", 18, WHITE if alive else MUTED, (s_rect.right - 14, s_rect.y + 8), "topright", True)
            for i, unit in enumerate(self.players[idx].units):
                bx = s_rect.x + 14 + i * ((s_rect.width - 28 - 8) // 3 + 4)
                by = s_rect.y + 48
                bw = (s_rect.width - 28 - 8) // 3
                pygame.draw.rect(self.screen, (5, 10, 17), (bx, by, bw, 6), border_radius=3)
                if unit.alive:
                    pygame.draw.rect(self.screen, health_color(unit.ratio), (bx + 1, by + 1, max(1, int((bw - 2) * unit.ratio)), 4), border_radius=2)

        ui.text(self.screen, "VICTORIA POR ELIMINACIÓN", 9, MUTED, (CENTER_X, card.y + 309), "midtop", True)
        ui.button(
            self.screen,
            regions["rematch"],
            "REVANCHA",
            active=True,
            hover=self.hovered == "rematch",
            accent=color,
            size=20,
            sublabel="Enter / R / Z / 0",
            icon="→",
        )
        ui.button(
            self.screen,
            regions["menu"],
            "MENÚ PRINCIPAL",
            hover=self.hovered == "menu",
            accent=GOLD,
            size=20,
            sublabel="M",
        )
        ui.text(self.screen, "Se jugará piedra, papel o tijera otra vez.", 9, DIM, (CENTER_X, card.bottom - 16), "midtop")

