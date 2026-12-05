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
            Enemy(16.5, 4.5, self.map)
        ]
        self.billboards = self.billboards + self.enemies

        pygame.mixer.init()
        pygame.mixer.music.load("sounds/ambient/music.mp3")
        pygame.mixer.music.set_volume(1)
        pygame.mixer.music.play(-1)

        self.scream_sound = pygame.mixer.Sound("sounds/scream.mp3")
        self.scream_sound.set_volume(1)
        self.scream2_sound = pygame.mixer.Sound("sounds/scream2.mp3")
        self.heartbeat = pygame.mixer.Sound("sounds/heartbeat.mp3")
        self.heartbeat.set_volume(5)
        self.jumpscare = pygame.transform.scale_by(pygame.image.load('graphics/momo.jpg').convert(),(1.1,1.1))
        self.hand = pygame.transform.scale_by(pygame.image.load('graphics/hand.png').convert_alpha(),(0.6,0.6))
        self.flashlight_hand = pygame.transform.scale_by(pygame.image.load('graphics/hand_flashlight.png').convert_alpha(),(0.6,0.6))
        self.blood_background = pygame.transform.scale(pygame.image.load('death_effect.png').convert_alpha(),(WINDOW_WIDTH,WINDOW_HEIGHT))
        self.freaky_face = pygame.transform.scale(pygame.image.load('graphics/freaky_face.png'),(WINDOW_WIDTH,WINDOW_HEIGHT))

        self.hand_grab_timer = 0
        self.grab_duration = 0.2

        self.interaction_range = 1.5
        self.nearby_key = None
        self.nearby_lock = None

        self.message = ""
        self.message_timer = 0
        self.message_duration = 2
        self.message_font = pygame.font.Font('font.ttf', 36)
        self.large_font = pygame.font.Font('font.ttf',144)
        self.inventory = []

        self.key_states = {billboard.target: "missing" for billboard in self.billboards if getattr(billboard, "is_key", False)}

        self.intro_timer = 3.0
        self.darkness_started = False

        # Flashlight
        self.darkness_timer = 11
        self.flashlight_collected = False
        self.battery_charge = 0
        self.darkness = 1

        self.battery_drain_per_unit = 0.3
        self.blood_flashes = 10
        self.black_screen_alpha = 255

    def update_lighting(self, dt):
        if not self.darkness_started:
            self.intro_timer -= dt

            self.darkness = float('inf') if self.intro_timer < 1 and int(self.intro_timer*100)%2==0 else 1

            if self.intro_timer <= 0:
                self.darkness_started = True
                self.darkness = float('inf')

        elif self.battery_charge == 0:
            self.darkness_timer = max(self.darkness_timer-dt,1)
            text = self.large_font.render(str(int(self.darkness_timer)),False,(240,240,240));text_rect = text.get_frect(center=(WINDOW_WIDTH/2,WINDOW_HEIGHT/2))
            self.display_surface.blit(text,text_rect.topleft)
            if int(self.darkness_timer)<self.blood_flashes:
                self.display_surface.blit(self.blood_background,(0,0))
                self.blood_flashes-=0.25

        if self.battery_charge != 0 and self.darkness_started:
            self.darkness = self.battery_charge+0.1

        if self.darkness_timer == 1:
            self.display_surface.blit(self.freaky_face,(0,0))
            surface = pygame.Surface((WINDOW_WIDTH,WINDOW_HEIGHT));surface.set_alpha(self.black_screen_alpha)
            self.display_surface.blit(surface,(0,0))
            self.black_screen_alpha = max(0,self.black_screen_alpha-dt*50)
            self.scream2_sound.play()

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
            billboards.append(Billboard(obj.x / 32,obj.y / 32,f'graphics/decorations/{obj.name}.png',1,relative_heights[obj.name]))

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

            if obj.name == "flashlight":
                billboard.is_flashlight = True

            billboards.append(billboard)

        for obj in tmx_map.get_layer_by_name('interact'):
            x = int(obj.x // 32)
            y = int(obj.y // 32)
            target = int(obj.properties["target"])

            world_map[y][x] = 6

            door = {
                "x": x,
                "y": y,
                "target": target,
                "opened": False,
                "locks": []
            }

            # One lock on each face of the door
            lock_positions = [
                (x + 0.5, y - 0.04),   # North
                (x + 0.5, y + 1.04),   # South
                (x - 0.04, y + 0.5),   # West
                (x + 1.04, y + 0.5)    # East
            ]

            for lock_x, lock_y in lock_positions:
                lock = Billboard(
                    lock_x,
                    lock_y,
                    "graphics/interactive/lock.png",
                    1,
                    0
                )

                lock.is_lock = True
                lock.target = target
                lock.door = door
                lock.highlighted = False

                billboards.append(lock)
                door["locks"].append(lock)

            doors.append(door)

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
        self.player.raycaster.render_3d(self.display_surface,self.billboards,self.darkness)

    def update_interactions(self, dt):
        self.nearby_item = None
        self.nearby_lock = None

        closest_item_distance = self.interaction_range

        for billboard in self.billboards:
            billboard.highlighted = False

            distance = billboard.pos.distance_to(self.player.pos)

            if getattr(billboard, "is_key", False):
                if distance < closest_item_distance:
                    closest_item_distance = distance
                    self.nearby_item = billboard

            elif getattr(billboard, "is_lock", False):
                if distance < closest_item_distance:
                    closest_item_distance = distance
                    self.nearby_lock = billboard

            elif getattr(billboard, "is_flashlight", False):
                if distance < closest_item_distance:
                    self.nearby_item = billboard

        if self.nearby_item:
            self.nearby_item.highlighted = True

        if self.nearby_lock:
            self.nearby_lock.highlighted = True

        self.hand_grab_timer = max(
            0,
            self.hand_grab_timer - dt
        )

        self.message_timer = max(0, self.message_timer - dt)

        if self.message_timer == 0:
            self.message = ""

    def draw_message(self):
        if self.message_timer > 0:
            text = self.message_font.render(
                self.message,
                True,
                (255, 255, 255)
            )

            rect = text.get_rect(
                center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 100)
            )

            self.display_surface.blit(text, rect)

    def interact(self):
        self.hand_grab_timer = self.grab_duration

        # Locks take priority over keys
        if self.nearby_lock:
            lock = self.nearby_lock
            door = lock.door
            target = lock.target

            if self.key_states.get(target) == "collected":
                self.key_states[target] = "used"

                if target in self.inventory:
                    self.inventory.remove(target)

                door["opened"] = True
                self.map[door["y"]][door["x"]] = 0

                # Update player collision
                self.player.world_map_rects = (
                    self.player.generate_map_rects(self.map)
                )

                # Remove all four locks
                for door_lock in door["locks"]:
                    if door_lock in self.billboards:
                        self.billboards.remove(door_lock)

                self.nearby_lock = None

            else:
                self.message = "The key doesn't fit."
                self.message_timer = self.message_duration

            return

        # Otherwise collect a nearby key
        if self.nearby_item:
            if hasattr(self.nearby_item, "is_key"):
                target = self.nearby_item.target
                self.key_states[target] = "collected"
                self.inventory.append(target)
            elif hasattr(self.nearby_item, "is_flashlight"):
                self.battery_charge = random.uniform(0.9125,0.9856)
                self.flashlight_collected = True

            self.billboards.remove(self.nearby_item)
            self.nearby_item = None

    def run(self):
        self.update_lighting(0)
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

            self.display_surface.blit(self.hand,(hand_x, hand_y))
            if self.flashlight_collected:
                self.display_surface.blit(self.flashlight_hand, (100,WINDOW_HEIGHT - self.flashlight_hand.get_height()))

                pygame.draw.rect(self.display_surface,(20,20,20),(WINDOW_WIDTH/2-120,80,240,30))
                if self.battery_charge < 0.5:
                    # Red -> Yellow
                    t = self.battery_charge / 0.5
                    r = 255
                    g = int(255 * t)
                    b = 0
                else:
                    # Yellow -> Green
                    t = (self.battery_charge - 0.5) / 0.5
                    r = int(255 * (1 - t))
                    g = 255
                    b = 0
                color = (r,g,b)
                pygame.draw.rect(self.display_surface,color,(WINDOW_WIDTH/2-120,80,self.battery_charge*240,30))
            self.draw_key_bar()
            self.draw_message()
            self.update_lighting(dt)
            if self.player.direction and self.battery_charge > 0:
                self.battery_charge-=dt/1000

            for enemy in self.enemies:
                if self.player.raycaster.can_see(enemy.pos):
                    enemy.speed = 0.8
                else:
                    enemy.speed = 1.6
                enemy.update(dt, self.player.pos)
                if enemy.pos.distance_to(self.player.pos) < 0.5:
                    self.display_surface.blit(self.jumpscare,(0,0))
                    self.scream_sound.play()


            pygame.display.update()

        pygame.quit()

Game().run()