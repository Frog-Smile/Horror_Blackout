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
        self.map, self.billboards, self.doors = self.load_tmx_map()
        self.running = True
        self.clock = pygame.time.Clock()
        self.player = Player(self.map)
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)
        self.enemies = [
            Enemy(28.5, 2.5, self.map)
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
        self.hand = pygame.transform.scale_by(pygame.image.load('graphics/hand.png').convert_alpha(),(0.6,0.6))

        self.hand_grab_timer = 0
        self.grab_duration = 0.2

        self.interaction_range = 1.5
        self.nearby_key = None
        self.nearby_door = None
        self.inventory = []

        self.key_states = {billboard.target: "missing" for billboard in self.billboards if getattr(billboard, "is_key", False)}

    def load_tmx_map(self):
        tmx_map = load_pygame('maps/demo_map.tmx')
        world_map = [[0 for _ in range(tmx_map.width)]for _ in range(tmx_map.height)]
        billboards = []
        doors = []

        for obj in tmx_map.get_layer_by_name('walls'):
            for i in range(int(obj.width // 32)):
                for j in range(int(obj.height // 32)):
                    world_map[int(obj.y // 32) + j][int(obj.x // 32) + i] = int(obj.name)

        for obj in tmx_map.get_layer_by_name('decorations'):
            billboards.append(
                Billboard(
                    obj.x / 32,
                    obj.y / 32,
                    f'graphics/decorations/{obj.name}.png',
                    1,
                    relative_heights[obj.name]
                )
            )

        for obj in tmx_map.get_layer_by_name('items'):
            billboard = Billboard(
                obj.x / 32,
                obj.y / 32,
                f'graphics/interactive/{obj.name}.png',
                1,
                relative_heights[obj.name]
            )

            if obj.name == "key":
                billboard.is_key = True
                billboard.target = int(obj.properties["target"])

            billboards.append(billboard)

        for obj in tmx_map.get_layer_by_name('interact'):
            x = int(obj.x // 32)
            y = int(obj.y // 32)

            target = int(obj.properties["target"])

            world_map[y][x] = 6

            doors.append({
                "x": x,
                "y": y,
                "target": target,
                "opened": False
            })

        return world_map, billboards, doors
    
    
    def draw_key_icon(self, x, y, state):
        if state == "missing":
            colour = (0, 0, 0)
        elif state == "collected":
            colour = (220, 180, 70)
        else:  # used
            colour = (110, 110, 110)

        # Key head
        pygame.draw.circle(self.display_surface, colour, (x + 10, y + 10), 9)

        # Hole in the key head
        pygame.draw.circle(self.display_surface, (25, 25, 25), (x + 10, y + 10), 3)

        # Key shaft
        pygame.draw.rect(self.display_surface, colour, (x + 17, y + 7, 25, 6))

        # Teeth
        pygame.draw.rect(self.display_surface, colour, (x + 33, y + 7, 5, 11))
        pygame.draw.rect(self.display_surface, colour, (x + 39, y + 7, 5, 9))


    def draw_key_bar(self):
        key_width = 55
        total_width = len(self.key_states) * key_width
        start_x = (WINDOW_WIDTH - total_width) // 2

        for i, (target, state) in enumerate(sorted(self.key_states.items())):
            self.draw_key_icon(
                start_x + i * key_width,
                15,
                state
            )

    def draw_map(self):
        for i,row in enumerate(WORLD_MAP):
            for j,col in enumerate(row):
                if col == 1:
                    pygame.draw.rect(self.display_surface,(255,255,255),(j*TILE_SIZE,i*TILE_SIZE,TILE_SIZE,TILE_SIZE),3)

        pygame.draw.circle(self.display_surface,(255,0,0),self.player.pos*TILE_SIZE,self.player.radius*TILE_SIZE)
        pygame.draw.line(self.display_surface,(255,255,0),self.player.pos*TILE_SIZE,self.player.pos*TILE_SIZE+300*vector(cos(self.player.angle),sin(self.player.angle)))
        self.player.raycaster.render_3d(self.display_surface,self.billboards)

    def update_interactions(self, dt):
        self.nearby_key = None
        self.nearby_door = None

        closest_key_distance = self.interaction_range
        closest_door_distance = self.interaction_range

        # Find nearby keys
        for billboard in self.billboards:
            if not getattr(billboard, "is_key", False):
                continue

            billboard.highlighted = False

            distance = billboard.pos.distance_to(self.player.pos)

            if distance < closest_key_distance:
                closest_key_distance = distance
                self.nearby_key = billboard

        if self.nearby_key:
            self.nearby_key.highlighted = True

        # Find nearby doors
        for door in self.doors:
            if door["opened"]:
                continue

            door_pos = vector(
                door["x"] + 0.5,
                door["y"] + 0.5
            )

            distance = door_pos.distance_to(self.player.pos)

            if distance < closest_door_distance:
                closest_door_distance = distance
                self.nearby_door = door

        self.hand_grab_timer = max(
            0,
            self.hand_grab_timer - dt
        )

    def interact(self):
        self.hand_grab_timer = self.grab_duration

        # Prioritise doors if both are nearby
        if self.nearby_door:
            door = self.nearby_door
            target = door["target"]

            if self.key_states.get(target) == "collected":
                self.key_states[target] = "used"

                if target in self.inventory:
                    self.inventory.remove(target)

                door["opened"] = True
                self.map[door["y"]][door["x"]] = 0

                self.nearby_door = None

            return

        # Otherwise collect a nearby key
        if self.nearby_key:
            target = self.nearby_key.target

            self.key_states[target] = "collected"
            self.inventory.append(target)

            self.billboards.remove(self.nearby_key)
            self.nearby_key = None

    def run(self):
        while self.running:
            dt = self.clock.tick(60) / 1000
            self.update_interactions(dt)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    self.running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.interact()

            self.display_surface.fill((0,0,0))
            self.player.update(dt)
            self.draw_map()
            progress = 0
            if self.hand_grab_timer > 0:
                progress = 1 - self.hand_grab_timer / self.grab_duration
            hand_y = WINDOW_HEIGHT - self.hand.get_height() + int(100 * (1 - progress) ** 2)
            hand_x = WINDOW_WIDTH - self.hand.get_width() + int(100 * (1 - progress) ** 2)

            self.display_surface.blit(
                self.hand,
                (hand_x, hand_y)
            )
            self.draw_key_bar()

            for enemy in self.enemies:
                enemy.update(dt,self.player.pos)
                if enemy.pos.distance_to(self.player.pos) < 0.5:
                    self.display_surface.blit(self.jumpscare,(0,0))
                    self.scream_sound.play()


            pygame.display.update()

        pygame.quit()

Game().run()