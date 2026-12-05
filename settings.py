from math import *
import pygame
import random
from pygame.math import Vector2 as vector

WORLD_MAP = [
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    [1,0,0,0,0,0,0,0,0,0,0,0,1,1,0,1],
    [1,0,1,1,1,0,1,1,1,1,0,1,1,1,0,1],
    [1,0,1,0,0,0,0,0,0,1,0,1,0,0,0,1],
    [1,0,1,0,2,2,2,2,0,1,0,1,0,1,0,1],
    [1,0,0,0,1,0,0,0,0,0,0,1,0,1,0,1],
    [1,2,2,0,1,0,1,1,1,1,0,1,0,1,0,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,0,1,0,1],
    [1,0,1,1,1,0,1,0,1,1,1,1,0,1,0,1],
    [1,0,0,0,1,0,0,0,1,0,0,0,0,0,0,1],
    [1,1,1,0,1,1,1,0,1,0,4,4,4,4,0,1],
    [1,0,0,0,0,0,1,0,0,0,0,0,0,4,0,1],
    [1,0,1,1,1,0,3,3,3,3,3,3,0,4,0,1],
    [1,0,0,0,0,0,0,0,0,0,0,3,0,0,0,1],
    [1,0,1,1,1,1,1,1,1,1,0,0,0,1,0,1],
    [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
]

NIRVANA = [
    # N
    [(20, 150), (20, 20)],
    [(20, 20), (100, 150)],
    [(100, 150), (100, 20)],

    # I
    [(130, 20), (130, 150)],

    # R
    [(160, 150), (160, 20)],
    [(160, 20), (205, 20), (225, 35), (225, 55),
     (205, 75), (160, 75)],
    [(185, 75), (230, 150)],

    # V
    [(20,-15),(250, -15), (290, 150), (330, -15),(602,-15)],

    # A
    [(345, 150), (380, 20), (415, 150)],
    [(358, 105), (402, 105)],

    # N
    [(440, 150), (440, 20)],
    [(440, 20), (520, 150)],
    [(520, 150), (520, 20)],

    # A
    [(545, 150), (580, 20), (615, 150)],
    [(558, 105), (602, 105)]
]

intro_sequence = ['pd -100y ']

MAP_WIDTH = len(WORLD_MAP[0])
MAP_HEIGHT = len(WORLD_MAP)

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800

TILE_SIZE = 64

FOV = 2 * pi / 4
NUM_RAYS = 2000

relative_heights = {
    'chandelier': -0.4,
    'skull': 0.45,
    'doll':0.4,
    'key':0.4,
    'flashlight':0.5,
    'urn': 0.3
}

target_colors = {
    1:(255,0,0),
    2:(0,255,0),
    3:(0,0,255),
    4:(255,255,0)
}

def draw_glowing_text(surface, text_surface, pos, colour):
    glow_surface = pygame.Surface(
        surface.get_size(), pygame.SRCALPHA
    )

    x, y = pos

    # Build the glow around the text
    for radius in range(1, 9):
        alpha = max(5, 45 - radius * 5)

        for dx, dy in [
            (radius, 0), (-radius, 0),
            (0, radius), (0, -radius),
            (radius, radius), (-radius, -radius),
            (radius, -radius), (-radius, radius)
        ]:
            glow_surface.blit(
                pygame.font.Font(None, text_surface.get_height()).render(
                    "", True, colour
                ),
                (0, 0)
            )

            coloured_text = text_surface.copy()
            coloured_text.fill((*colour, 255), special_flags=pygame.BLEND_RGBA_MULT)

            glow_surface.blit(coloured_text, (x + dx, y + dy))

    glow_surface.set_alpha(100)
    surface.blit(glow_surface, (0, 0))

    # Original sharp text
    surface.blit(text_surface, pos)