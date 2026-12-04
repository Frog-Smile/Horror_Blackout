import pygame
from settings import *
from player import Player
from billboard import Billboard
from pytmx import load_pygame
import numpy as np
from enemy import Enemy

class Game:
    def __init__(self):
        pygame.init()
        self.display_surface = pygame.display.set_mode((WINDOW_WIDTH,WINDOW_HEIGHT))
        pygame.display.set_caption('Raycast')
        self.map,self.billboards = self.load_tmx_map()
        self.running = True
        self.clock = pygame.time.Clock()
        self.player = Player(self.map)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        self.enemies = [
            Enemy(5.5, 5.5, self.map)
        ]
        self.billboards = self.billboards + self.enemies

        pygame.mixer.init()
        pygame.mixer.music.load("sounds/ambient/music.mp3")
        pygame.mixer.music.set_volume(1)
        pygame.mixer.music.play(-1)

        self.scream_sound = pygame.mixer.Sound("sounds/scream.mp3")
        self.scream_sound.set_volume(1)
        self.heartbeat = pygame.mixer.Sound("sounds/heartbeat.mp3")
        self.heartbeat.set_volume(5)
        self.jumpscare = pygame.transform.scale_by(pygame.image.load('graphics/momo.jpg').convert(),(1.1,1.1))
        self.hand = pygame.transform.scale_by(pygame.image.load('graphics/hand.png').convert_alpha(),(0.7,0.7))

    def load_tmx_map(self):
        tmx_map = load_pygame('maps/demo_map.tmx')

        world_map = [
            [0 for _ in range(tmx_map.width)]
            for _ in range(tmx_map.height)
        ]
        billboards = []

        for obj in tmx_map.get_layer_by_name('walls'):
            print(obj.name)
            for i in range(int(obj.width//32)):
                for j in range(int(obj.height//32)):
                    world_map[int(obj.y//32)+j][int(obj.x//32)+i] = int(obj.name)

        for obj in tmx_map.get_layer_by_name('decorations'):
            billboards.append(Billboard(obj.x/32,obj.y/32,f'graphics/decorations/{obj.name}.png',1,relative_heights[obj.name]))

        for obj in tmx_map.get_layer_by_name('items'):
            billboards.append(Billboard(obj.x/32,obj.y/32,f'graphics/decorations/{obj.name}.png',1,relative_heights[obj.name]))

        print(world_map)

        return world_map,billboards
    
    def draw_map(self):
        for i,row in enumerate(WORLD_MAP):
            for j,col in enumerate(row):
                if col == 1:
                    pygame.draw.rect(self.display_surface,(255,255,255),(j*TILE_SIZE,i*TILE_SIZE,TILE_SIZE,TILE_SIZE),3)

        pygame.draw.circle(self.display_surface,(255,0,0),self.player.pos*TILE_SIZE,self.player.radius*TILE_SIZE)
        pygame.draw.line(self.display_surface,(255,255,0),self.player.pos*TILE_SIZE,self.player.pos*TILE_SIZE+300*vector(cos(self.player.angle),sin(self.player.angle)))
        self.player.raycaster.render_3d(self.display_surface,self.billboards)

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    self.running = False

            self.display_surface.fill((0,0,0))
            self.player.update(dt)
            self.draw_map()
            self.display_surface.blit(self.hand,(200,200))

            for enemy in self.enemies:
                enemy.update(dt,self.player.pos)
                if enemy.pos.distance_to(self.player.pos) < 1:
                    self.display_surface.blit(self.jumpscare,(0,0))
                    self.scream_sound.play()
                if enemy.pos.distance_to(self.player.pos) < 3:
                    self.heartbeat.play()


            pygame.display.update()

        pygame.quit()

Game().run()