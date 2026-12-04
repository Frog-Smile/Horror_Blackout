import pygame
from settings import *

class Billboard:
    def __init__(self, x, y, image_path, height=1.0):
        self.pos = pygame.Vector2(x, y)
        self.image = pygame.image.load(image_path).convert_alpha()
        self.height = height
        self.width = height * self.image.get_width() / self.image.get_height()
        self.relative_y = -0.4