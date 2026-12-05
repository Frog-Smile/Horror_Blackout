
import pygame
from settings import *


class Billboard:
    def __init__(self, x, y, image_path, height, altitude, image=None,name=None):
        self.pos = pygame.Vector2(x, y)
        height = 2*height if name == 'urn' else height

        if image is not None:
            self.image = image
        else:
            self.image = pygame.image.load(image_path).convert_alpha()

        self.height = height
        self.width = height * self.image.get_width() / self.image.get_height()
        self.relative_y = altitude
        self.size = 1
