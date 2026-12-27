"""Software-rendered 3D terrain, runway, clouds, and cockpit HUD."""

import math
import random

import pygame

from .aircraft import FlightState
from .config import (
    CAMERA_FAR_PLANE,
    CAMERA_NEAR_PLANE,
    RUNWAY_END_Z,
    RUNWAY_HALF_WIDTH,
    RUNWAY_START_Z,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TERRAIN_GRID_SIZE,
    TERRAIN_GRID_SPACING,
)
from .terrain import terrain_height


WHITE = (238, 244, 246)
CYAN = (90, 235, 244)
PANEL = (12, 22, 30)


class Renderer:
    def __init__(self) -> None:
        self.font = pygame.font.Font(None, 23)
        self.small_font = pygame.font.Font(None, 18)
        self.large_font = pygame.font.Font(None, 32)
        self.focal_length = SCREEN_WIDTH * 0.82

    def render(
        self,
        surface: pygame.Surface,
        state: FlightState,
        fps: float,
        paused: bool = False,
    ) -> None:
        self._draw_sky(surface)
        self._draw_clouds(surface, state)
        self._draw_terrain(surface, state)
        self._draw_runway(surface, state)
        self._draw_hud(surface, state, fps, paused)

    def _draw_sky(self, surface: pygame.Surface) -> None:
        top = (53, 119, 177)
        bottom = (163, 205, 226)
        for y in range(0, SCREEN_HEIGHT, 4):
            t = y / SCREEN_HEIGHT
            shade = tuple(round(top[i] * (1.0 - t) + bottom[i] * t) for i in range(3))
            pygame.draw.rect(surface, shade, (0, y, SCREEN_WIDTH, 4))

    def _camera_point(
        self,
        point: tuple[float, float, float],
        state: FlightState,
    ) -> tuple[float, float, float]:
        heading = math.radians(state.heading)
        pitch = math.radians(state.pitch)
        bank = math.radians(state.bank)
        dx = point[0] - state.x
        dy = point[1] - state.y
        dz = point[2] - state.z

        right = math.cos(heading) * dx - math.sin(heading) * dz
        forward = (
            math.sin(heading) * math.cos(pitch) * dx
            + math.sin(pitch) * dy
            + math.cos(heading) * math.cos(pitch) * dz
        )
        up = (
            -math.sin(heading) * math.sin(pitch) * dx
            + math.cos(pitch) * dy
            - math.cos(heading) * math.sin(pitch) * dz
        )

        return (
            right * math.cos(bank) + up * math.sin(bank),
            up * math.cos(bank) - right * math.sin(bank),
            forward,
        )

    def _screen_point(
        self, camera_point: tuple[float, float, float]
    ) -> tuple[int, int]:
        x, y, depth = camera_point
        return (
            round(SCREEN_WIDTH / 2 + self.focal_length * x / depth),
            round(SCREEN_HEIGHT / 2 - self.focal_length * y / depth),
        )

    def _draw_clouds(self, surface: pygame.Surface, state: FlightState) -> None:
        grid_x = math.floor(state.x / 900.0)
        grid_z = math.floor(state.z / 900.0)
        for cell_x in range(grid_x - 5, grid_x + 6):
            for cell_z in range(grid_z - 5, grid_z + 6):
                rng = random.Random(cell_x * 1_000_003 + cell_z * 97_409)
                x = cell_x * 900.0 + rng.uniform(-350.0, 350.0)
                z = cell_z * 900.0 + rng.uniform(-350.0, 350.0)
                y = rng.uniform(650.0, 1050.0)
                camera = self._camera_point((x, y, z), state)
                if not CAMERA_NEAR_PLANE < camera[2] < CAMERA_FAR_PLANE:
                    continue
                sx, sy = self._screen_point(camera)
                if sy < -80 or sy > SCREEN_HEIGHT + 80:
                    continue
                radius = max(2, round(self.focal_length * 65.0 / camera[2]))
                if -radius < sx < SCREEN_WIDTH + radius:
                    pygame.draw.ellipse(
                        surface,
                        (225, 238, 243),
                        (sx - radius, sy - radius // 3, radius * 2, max(3, radius // 2)),
                    )

    def _draw_terrain(self, surface: pygame.Surface, state: FlightState) -> None:
        size = TERRAIN_GRID_SIZE
        center = size // 2
        grid: list[list[tuple[tuple[float, float, float], float]]] = []

        for row in range(size):
            line = []
            world_z = state.z + (row - center) * TERRAIN_GRID_SPACING
            for column in range(size):
                world_x = state.x + (column - center) * TERRAIN_GRID_SPACING
                height = terrain_height(world_x, world_z)
                camera = self._camera_point((world_x, height, world_z), state)
                line.append((camera, height))
            grid.append(line)

        triangles = []
        for row in range(size - 1):
            for column in range(size - 1):
                a = grid[row][column]
                b = grid[row + 1][column]
                c = grid[row][column + 1]
                d = grid[row + 1][column + 1]
                triangles.extend(((a, b, c), (c, b, d)))

        visible = []
        for triangle in triangles:
            cameras = [vertex[0] for vertex in triangle]
            depths = [camera[2] for camera in cameras]
            if min(depths) <= CAMERA_NEAR_PLANE or max(depths) >= CAMERA_FAR_PLANE:
                continue
            points = [self._screen_point(camera) for camera in cameras]
            if (
                max(point[0] for point in points) < 0
                or min(point[0] for point in points) > SCREEN_WIDTH
                or max(point[1] for point in points) < 0
                or min(point[1] for point in points) > SCREEN_HEIGHT
            ):
                continue
            height = sum(vertex[1] for vertex in triangle) / 3.0
            visible.append((sum(depths) / 3.0, points, self._terrain_color(height)))

        visible.sort(key=lambda triangle: triangle[0], reverse=True)
        for _, points, shade in visible:
            pygame.draw.polygon(surface, shade, points)

    @staticmethod
    def _terrain_color(height: float) -> tuple[int, int, int]:
        if height > 31.0:
            return (92, 100, 91)
        if height > 19.0:
            return (93, 126, 91)
        if height > 8.0:
            return (82, 137, 79)
        return (70, 126, 68)

    def _clip_near_plane(
        self, points: list[tuple[float, float, float]]
    ) -> list[tuple[float, float, float]]:
        clipped = []
        previous = points[-1]
        previous_inside = previous[2] >= CAMERA_NEAR_PLANE
        for current in points:
            current_inside = current[2] >= CAMERA_NEAR_PLANE
            if current_inside != previous_inside:
                amount = (CAMERA_NEAR_PLANE - previous[2]) / (current[2] - previous[2])
                clipped.append(
                    (
                        previous[0] + (current[0] - previous[0]) * amount,
                        previous[1] + (current[1] - previous[1]) * amount,
                        CAMERA_NEAR_PLANE,
                    )
                )
            if current_inside:
                clipped.append(current)
            previous = current
            previous_inside = current_inside
        return clipped

    def _draw_world_line(
        self,
        surface: pygame.Surface,
        state: FlightState,
        start: tuple[float, float, float],
        end: tuple[float, float, float],
        shade: tuple[int, int, int],
        width: int = 2,
    ) -> None:
        a = self._camera_point(start, state)
        b = self._camera_point(end, state)
        if a[2] < CAMERA_NEAR_PLANE and b[2] < CAMERA_NEAR_PLANE:
            return
        if a[2] < CAMERA_NEAR_PLANE or b[2] < CAMERA_NEAR_PLANE:
            amount = (CAMERA_NEAR_PLANE - a[2]) / (b[2] - a[2])
            intersection = (
                a[0] + (b[0] - a[0]) * amount,
                a[1] + (b[1] - a[1]) * amount,
                CAMERA_NEAR_PLANE,
            )
            if a[2] < CAMERA_NEAR_PLANE:
                a = intersection
            else:
                b = intersection
        pygame.draw.line(surface, shade, self._screen_point(a), self._screen_point(b), width)

    def _draw_runway(self, surface: pygame.Surface, state: FlightState) -> None:
        corners = [
            (-RUNWAY_HALF_WIDTH, 0.25, RUNWAY_START_Z),
            (RUNWAY_HALF_WIDTH, 0.25, RUNWAY_START_Z),
            (RUNWAY_HALF_WIDTH, 0.25, RUNWAY_END_Z),
            (-RUNWAY_HALF_WIDTH, 0.25, RUNWAY_END_Z),
        ]
        camera_polygon = [self._camera_point(point, state) for point in corners]
        clipped = self._clip_near_plane(camera_polygon)
        if len(clipped) >= 3:
            screen_polygon = [self._screen_point(point) for point in clipped]
            pygame.draw.polygon(surface, (62, 67, 70), screen_polygon)

        for x in (-RUNWAY_HALF_WIDTH, RUNWAY_HALF_WIDTH):
            self._draw_world_line(
                surface,
                state,
                (x, 0.4, RUNWAY_START_Z),
                (x, 0.4, RUNWAY_END_Z),
                (231, 231, 220),
                2,
            )

        for z in range(int(RUNWAY_START_Z + 100), int(RUNWAY_END_Z), 150):
            self._draw_world_line(
                surface,
                state,
                (-1.0, 0.45, float(z)),
                (1.0, 0.45, float(z + 65)),
                (235, 235, 226),
                3,
            )

    def _draw_hud(
        self,
        surface: pygame.Surface,
        state: FlightState,
        fps: float,
        paused: bool,
    ) -> None:
        center_x = SCREEN_WIDTH // 2
        center_y = SCREEN_HEIGHT // 2

        for mark in range(-20, 25, 5):
            y = center_y + round((state.pitch - mark) * 8.0)
            if y < 70 or y > SCREEN_HEIGHT - 165:
                continue
            half_width = 42 if mark == 0 else 25
            angle = math.radians(state.bank)
            left = (-half_width, 0)
            right = (half_width, 0)
            endpoints = []
            for dx, dy in (left, right):
                rx = dx * math.cos(angle) - dy * math.sin(angle)
                ry = dx * math.sin(angle) + dy * math.cos(angle)
                endpoints.append((round(center_x + rx), round(y + ry)))
            pygame.draw.line(surface, CYAN, endpoints[0], endpoints[1], 2)

        pygame.draw.line(surface, WHITE, (center_x - 11, center_y), (center_x - 4, center_y), 2)
        pygame.draw.line(surface, WHITE, (center_x + 4, center_y), (center_x + 11, center_y), 2)
        pygame.draw.circle(surface, WHITE, (center_x, center_y), 3, 1)

        panel_y = SCREEN_HEIGHT - 142
        panel = pygame.Surface((SCREEN_WIDTH, 142), pygame.SRCALPHA)
        panel.fill((*PANEL, 225))
        surface.blit(panel, (0, panel_y))

        speed_knots = state.speed * 1.94384
        altitude_feet = state.y * 3.28084
        vertical_fpm = state.vertical_speed * 196.85
        heading = round(state.heading) % 360
        gear_label = "DOWN" if state.gear_down else "UP"
        status_color = (130, 245, 160) if state.airborne else (255, 215, 120)
        if state.crashed:
            status_color = (255, 120, 110)
        if state.landed:
            status_color = (130, 245, 160)

        values = (
            (24, f"AIRSPEED  {speed_knots:05.1f} kt"),
            (280, f"ALTITUDE  {altitude_feet:06.0f} ft"),
            (545, f"HEADING  {heading:03d}°"),
            (790, f"V/S  {vertical_fpm:+.0f} ft/min"),
        )
        for x, label in values:
            surface.blit(self.font.render(label, True, WHITE), (x, panel_y + 17))

        throttle_text = f"THROTTLE  {state.throttle * 100:03.0f}%"
        gear_text = f"GEAR  {gear_label}"
        detail = f"{throttle_text}     {gear_text}     PITCH {state.pitch:+.0f}°     BANK {state.bank:+.0f}°"
        surface.blit(self.small_font.render(detail, True, CYAN), (24, panel_y + 52))
        surface.blit(
            self.font.render(state.message, True, status_color),
            (24, panel_y + 78),
        )
        controls = "UP/DOWN: pitch   LEFT/RIGHT: bank   W/S: throttle   G: gear   R: restart   ESC: quit"
        surface.blit(self.small_font.render(controls, True, (185, 202, 211)), (24, panel_y + 116))
        surface.blit(
            self.small_font.render(f"{fps:04.0f} FPS", True, (170, 190, 201)),
            (SCREEN_WIDTH - 85, 10),
        )

        if paused:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 105))
            surface.blit(overlay, (0, 0))
            title = self.large_font.render("PAUSED  ·  Press P to resume", True, WHITE)
            surface.blit(title, title.get_rect(center=(center_x, center_y)))
