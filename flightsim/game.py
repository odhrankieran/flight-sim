"""Pygame application loop and keyboard controls."""

import sys

import pygame

from .aircraft import Aircraft, ControlInput
from .config import FPS, SCREEN_HEIGHT, SCREEN_WIDTH, WINDOW_TITLE
from .renderer import Renderer


def run() -> None:
    pygame.init()
    pygame.display.set_caption(WINDOW_TITLE)
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    clock = pygame.time.Clock()

    aircraft = Aircraft()
    renderer = Renderer()
    paused = False
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_g:
                    aircraft.state.gear_down = not aircraft.state.gear_down
                elif event.key == pygame.K_r:
                    aircraft.reset()
                elif event.key == pygame.K_p:
                    paused = not paused

        keys = pygame.key.get_pressed()
        if not paused:
            controls = ControlInput(
                pitch=float(keys[pygame.K_UP]) - float(keys[pygame.K_DOWN]),
                roll=float(keys[pygame.K_RIGHT]) - float(keys[pygame.K_LEFT]),
                throttle=float(keys[pygame.K_w]) - float(keys[pygame.K_s]),
            )
            aircraft.update(dt, controls)

        renderer.render(screen, aircraft.state, clock.get_fps(), paused)
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)
