
import pygame

from billboard import Billboard
from animate_sprite import AnimatedSprite
from pathfinder import PathFinder


class Enemy(Billboard):

    ANIMATIONS = {
        "idle": 0,
        "walk": 1,
        "run": 2,
        "attack": 3
    }

    def __init__(self, x, y, world_map):
        self.animation = AnimatedSprite("graphics/enemy.png")

        super().__init__(
            x,
            y,
            image_path=None,
            height=1.0,
            altitude=0,
            image=self.animation.get_image()
        )

        self.state = None

        # Pathfinding
        self.world_map = world_map
        self.path = []
        self.path_index = 0

        self.speed = 1.8
        self.repath_timer = 0
        self.repath_delay = 0.35
        self.last_target_tile = None

        self.set_state("idle")

    def set_state(self, state):
        if state not in self.ANIMATIONS:
            return

        if state != self.state:
            self.state = state
            self.animation.set_animation(self.ANIMATIONS[state])

    def find_path_to_player(self, target_pos):
        start = (int(self.pos.x), int(self.pos.y))
        goal = (int(target_pos.x), int(target_pos.y))

        pathfinder = PathFinder(
            self.world_map,
            start,
            goal,
            mode='8_dir'
        )

        nodes = pathfinder.find_path()

        # Convert grid positions into world-space tile centres
        self.path = [
            pygame.Vector2(node.pos[0] + 0.5, node.pos[1] + 0.5)
            for node in nodes[1:]
        ]

        # Finish at the player's actual position, not just their tile centre
        if nodes:
            self.path.append(pygame.Vector2(target_pos))

        self.path_index = 0
        self.last_target_tile = goal

    def move_along_path(self, dt):
        if self.path_index >= len(self.path):
            return False

        target = self.path[self.path_index]
        direction = target - self.pos
        distance = direction.length()

        if distance < 0.08:
            self.path_index += 1
            return self.path_index < len(self.path)

        movement = min(self.speed * dt, distance)
        self.pos += direction.normalize() * movement

        return True

    def update(self, dt, target_pos):
        self.animation.update(dt)

        target_pos = pygame.Vector2(target_pos)
        target_tile = (int(target_pos.x), int(target_pos.y))

        distance_to_player = self.pos.distance_to(target_pos)

        # Stop when close enough to attack
        if distance_to_player < 0.7:
            self.path = []
            self.path_index = 0
            self.set_state("idle")

        else:
            self.repath_timer -= dt

            # Recalculate periodically or when the player enters another tile
            if (
                self.repath_timer <= 0
                or target_tile != self.last_target_tile
            ):
                self.find_path_to_player(target_pos)
                self.repath_timer = self.repath_delay

            if self.move_along_path(dt):
                self.set_state("run")
            else:
                self.set_state("idle")

        self.image = self.animation.get_image()

        self.width = (
            self.height *
            self.image.get_width() /
            self.image.get_height()
        )
