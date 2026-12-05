import pygame
from settings import *
from player import Player
from billboard import Billboard
from pytmx import load_pygame
import numpy as np
from enemy import Enemy
from drawing_animation import DrawingAnimation

class Game:
    def __init__(self):
        pygame.init()
        self.display_surface = pygame.display.set_mode((WINDOW_WIDTH,WINDOW_HEIGHT))
        pygame.display.set_caption('Raycast')
        self.map, self.billboards, self.doors = self.load_tmx_map()
        self.running = True
        self.clock = pygame.time.Clock()
        self.player = Player(self.map)
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        self.enemies = [
            Enemy(19.5, 6.5, self.map)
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

        # Enemy footsteps use their own channel so their volume can change
        # continuously as the enemy approaches or moves away.
        self.footstep_sound = pygame.mixer.Sound("sounds/footstep.ogg")
        self.footstep_channel = pygame.mixer.Channel(2)
        self.footstep_timer = 0
        self.footstep_hearing_distance = 7.0
        self.jumpscare = pygame.transform.scale_by(pygame.image.load('graphics/momo.jpg').convert(),(1.1,1.1))
        self.hand = pygame.transform.scale_by(pygame.image.load('graphics/hand.png').convert_alpha(),(0.6,0.6))
        self.flashlight_hand = pygame.transform.scale_by(pygame.image.load('graphics/hand_flashlight.png').convert_alpha(),(0.6,0.6))
        self.blood_background = pygame.transform.scale(pygame.image.load('death_effect.png').convert_alpha(),(WINDOW_WIDTH,WINDOW_HEIGHT))
        self.freaky_face = pygame.transform.scale(pygame.image.load('graphics/freaky_face.png'),(WINDOW_WIDTH,WINDOW_HEIGHT))
        self.launch = pygame.transform.scale(pygame.image.load('graphics/launch.png'),(WINDOW_WIDTH,WINDOW_HEIGHT))
        self.start_button = pygame.transform.scale_by(pygame.image.load('graphics/start_button.png').convert_alpha(),(0.15,0.15))
        self.start_button_rect = self.start_button.get_rect(center=(WINDOW_WIDTH/2,WINDOW_HEIGHT/2+100))
        self.mute_buttons = [
            pygame.transform.scale_by(pygame.image.load('graphics/mute.png').convert_alpha(), (0.15, 0.15)),
            pygame.transform.scale_by(pygame.image.load('graphics/unmute.png').convert_alpha(), (0.15, 0.15))
        ]
        self.mute_button_rect = self.mute_buttons[0].get_rect(
            center=(WINDOW_WIDTH / 2, WINDOW_HEIGHT / 2 + 190)
        )

        # False = sound on, True = muted.
        self.muted = False
        self.sound_effects = [
            self.scream_sound,
            self.scream2_sound,
            self.heartbeat,
            self.footstep_sound
        ]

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

        self.state = 'intro'
        self.intro_animation = DrawingAnimation(NIRVANA)
        self.char_index = 0
        self.load_alpha = 0

        self.game_over_image = pygame.transform.scale(pygame.image.load('graphics/game_over.png').convert(),(WINDOW_WIDTH, WINDOW_HEIGHT))
        self.win_screen = pygame.transform.scale(pygame.image.load('graphics/win_screen.png').convert(),(WINDOW_WIDTH, WINDOW_HEIGHT))
        self.jumpscare_timer = 0

    def toggle_mute(self):
        self.muted = not self.muted

        # Music and every sound effect share the same mute toggle.
        pygame.mixer.music.set_volume(0 if self.muted else 1)

        for sound in self.sound_effects:
            sound.set_volume(0 if self.muted else 1)

        # The footsteps use a dedicated channel with distance-based volume.
        if self.muted:
            self.footstep_channel.set_volume(0)
        else:
            self.footstep_channel.set_volume(1)

    def reset_game(self):
        self.map, self.billboards, self.doors = self.load_tmx_map()

        self.player = Player(self.map)

        self.enemies = [
            Enemy(19.5, 6.5, self.map)
        ]

        self.billboards += self.enemies

        self.key_states = {
            billboard.target: "missing"
            for billboard in self.billboards
            if getattr(billboard, "is_key", False)
        }

        self.inventory = []
        self.nearby_item = None
        self.nearby_lock = None

        self.flashlight_collected = False
        self.battery_charge = 0
        self.darkness = 1
        self.darkness_timer = 11
        self.darkness_started = False
        self.intro_timer = 3.0

        self.message = ""
        self.message_timer = 0
        self.hand_grab_timer = 0
        self.nearby_item = None
        self.blood_flashes = 10
        self.black_screen_alpha = 255

        self.scream_sound.stop()
        self.scream2_sound.stop()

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
            self.darkness = self.battery_charge**-1

        # Running out of time triggers the darkness jumpscare once.
        if self.darkness_timer <= 1 and self.state == 'play':
            self.start_death(self.freaky_face, self.scream2_sound)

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
            billboard = Billboard(obj.x / 32,obj.y / 32,f'graphics/decorations/{obj.name}.png',1,relative_heights[obj.name],name=obj.name)
            if obj.name.lower() == 'urn':
                billboard.is_urn = True
            billboards.append(billboard)

        for obj in tmx_map.get_layer_by_name('items'):
            billboard = Billboard(
                obj.x / 32,
                obj.y / 32,
                f'graphics/interactive/{obj.name}.png',
                1,
                relative_heights[obj.name]
            )

            if obj.name.lower() == "urn":
                billboard.is_urn = True

            if obj.name == "key":
                billboard.is_key = True
                billboard.target = int(obj.properties["target"])
                billboard.image.fill(target_colors[billboard.target],special_flags=pygame.BLEND_RGB_MULT)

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
                lock.image.fill(target_colors[target],special_flags=pygame.BLEND_RGB_MULT)

                billboards.append(lock)
                door["locks"].append(lock)

            doors.append(door)

        return world_map, billboards, doors
    
    
    def draw_key_icon(self, x, y, state,target):
        if state == "missing":
            colour = (0, 0, 0)
        elif state == "collected":
            colour = target_colors[target]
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
                state,
                target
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

    def update_enemy_footsteps(self, dt):
        if not self.enemies or self.state != 'play':
            self.footstep_channel.stop()
            return

        # Use the closest enemy, so the sound reflects the immediate threat.
        enemy = min(
            self.enemies,
            key=lambda item: item.pos.distance_to(self.player.pos)
        )
        distance = enemy.pos.distance_to(self.player.pos)

        if distance >= self.footstep_hearing_distance or enemy.state == 'idle':
            self.footstep_channel.stop()
            self.footstep_timer = 0
            return

        volume = 1 - distance / self.footstep_hearing_distance
        self.footstep_channel.set_volume(0 if self.muted else max(0, min(1, volume)))

        self.footstep_timer -= dt
        if self.footstep_timer <= 0:
            self.footstep_channel.play(self.footstep_sound)
            # Faster enemy movement produces more frequent footsteps.
            self.footstep_timer = 0.3

    def start_death(self, image, sound):
        self.footstep_channel.stop()
        if self.state != 'play':
            return

        self.state = 'jumpscare'
        self.current_jumpscare = image
        self.jumpscare_timer = sound.get_length()

        sound.play()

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
                self.message = "Missing compatible key."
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
            if self.state == 'play':
                self.update_interactions(dt)

            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    self.running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE and self.state == 'play':
                        self.interact()

            if self.state == 'intro':
                pygame.draw.rect(self.display_surface,(0,0,40),(WINDOW_WIDTH/2-30,0,WINDOW_WIDTH/2+30,WINDOW_HEIGHT))
                self.intro_animation.update(dt)
                self.intro_animation.draw(self.display_surface)
                if self.intro_animation.finished:
                    char_index = min(self.char_index,len('ENTERTAINMENT'))
                    entertain_message = 'ENTERTAINMENT'[:int(char_index)]
                    text = self.message_font.render(entertain_message,False,(230,230,230)).convert()
                    self.display_surface.blit(pygame.transform.gaussian_blur(text,5),(400,460))
                    self.display_surface.blit(text,(400,460))
                    self.char_index = self.char_index+dt*10
                    if self.char_index > len('ENTERTAINMENT')+5:
                        surf = pygame.Surface((WINDOW_WIDTH,WINDOW_HEIGHT))
                        surf.set_alpha(self.load_alpha)
                        self.load_alpha = min(self.load_alpha+dt*200,255)
                        self.display_surface.blit(surf,(0,0))

                    if self.char_index >= 40:
                        self.state = 'open'

            elif self.state == 'open':
                self.display_surface.blit(self.launch,(0,0))
                surf = pygame.Surface((WINDOW_WIDTH,WINDOW_HEIGHT))
                surf.set_alpha(self.load_alpha)
                self.load_alpha = max(self.load_alpha-dt*200,0)
                self.display_surface.blit(surf,(0,0))
                self.display_surface.blit(self.start_button, self.start_button_rect.topleft)

                # Show the action the player can take: MUTE or UNMUTE.
                mute_image = self.mute_buttons[0] if not self.muted else self.mute_buttons[1]
                self.display_surface.blit(mute_image, self.mute_button_rect.topleft)

                mouse = pygame.mouse.get_pos()
                mouse_click = pygame.mouse.get_just_pressed()

                if self.mute_button_rect.collidepoint(mouse) and mouse_click[0]:
                    self.toggle_mute()
                elif self.start_button_rect.collidepoint(mouse) and mouse_click[0]:
                    pygame.event.set_grab(True)
                    pygame.mouse.set_visible(False)
                    self.state = 'play'

            elif self.state == 'play':
                self.display_surface.fill((0,0,0))
                self.player.update(dt)
                self.draw_map()

                # Touching the urn completes the game.
                for billboard in self.billboards:
                    if getattr(billboard, 'is_urn', False):
                        if billboard.pos.distance_to(self.player.pos) < 0.5:
                            pygame.mixer.music.fadeout(2000)
                            pygame.mixer.music.load("sounds/victory_music.mp3")
                            pygame.mixer.music.play(loops=-1)
                            self.state = 'victory'
                            self.footstep_channel.stop()
                            pygame.event.set_grab(False)
                            pygame.mouse.set_visible(True)
                            break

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
                if self.state == 'play':
                    self.draw_key_bar()
                    self.draw_message()
                    self.update_lighting(dt)
                if self.state == 'play' and self.player.direction and self.battery_charge > 0:
                    self.battery_charge=max(self.battery_charge-dt/500,0)

                # Only update enemies if the player has not just died
                # from running out of darkness time.
                if self.state == 'play':
                    for enemy in self.enemies:
                        if self.player.raycaster.can_see(enemy.pos):
                            enemy.speed = 0.6
                        else:
                            enemy.speed = 1.6

                        enemy.update(dt, self.player.pos)

                        if enemy.pos.distance_to(self.player.pos) < 0.5:
                            self.start_death(self.jumpscare, self.scream_sound)
                            break

                    if self.state == 'play':
                        self.update_enemy_footsteps(dt)

            elif self.state == 'jumpscare':
                self.display_surface.blit(self.current_jumpscare, (0, 0))
                self.jumpscare_timer -= dt

                if self.jumpscare_timer <= 0:
                    self.state = 'game_over'
                    self.game_over_timer = 3.0

            elif self.state == 'game_over':
                self.display_surface.blit(self.game_over_image, (0, 0))

                self.game_over_timer -= dt

                if self.game_over_timer <= 0:
                    self.state = 'open'
                    pygame.event.set_grab(False)
                    pygame.mouse.set_visible(True)
                    self.reset_game()

            elif self.state == 'victory':
                self.display_surface.blit(self.win_screen, (0, 0))

            pygame.display.update()

        pygame.quit()

Game().run()