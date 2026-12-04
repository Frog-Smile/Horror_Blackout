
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
            height=2,
            altitude=0,
            image=self.animation.get_image()
        )

        self.state = None
        self.set_state("idle")

        # Map and pathfinding
        self.world_map = world_map
        self.path = []
        self.path_index = 0

        # Movement
        self.speed = 1.4
        self.attack_distance = 0.3

        # Path recalculation
        self.repath_timer = 0
        self.repath_delay = 0.35
        self.last_target_tile = None

        self.grounded = True

        # Chase activation
        self.alerted = False

    def set_state(self, state):
        if state not in self.ANIMATIONS:
            return

        if state != self.state:
            self.state = state
            self.animation.set_animation(self.ANIMATIONS[state])

    def has_line_of_sight(self, target_pos):
        start_x, start_y = self.pos
        end_x, end_y = target_pos

        dx = end_x - start_x
        dy = end_y - start_y

        map_x = int(start_x)
        map_y = int(start_y)

        end_tile_x = int(end_x)
        end_tile_y = int(end_y)

        def is_walkable(x, y):
            return (
                0 <= y < len(self.world_map)
                and 0 <= x < len(self.world_map[0])
                and self.world_map[y][x] == 0
            )

        if not is_walkable(map_x, map_y):
            return False

        if not is_walkable(end_tile_x, end_tile_y):
            return False

        if dx == 0 and dy == 0:
            return True

        step_x = 1 if dx > 0 else -1
        step_y = 1 if dy > 0 else -1

        delta_x = abs(1 / dx) if dx != 0 else float('inf')
        delta_y = abs(1 / dy) if dy != 0 else float('inf')

        if dx > 0:
            side_x = (map_x + 1 - start_x) * delta_x
        elif dx < 0:
            side_x = (start_x - map_x) * delta_x
        else:
            side_x = float('inf')

        if dy > 0:
            side_y = (map_y + 1 - start_y) * delta_y
        elif dy < 0:
            side_y = (start_y - map_y) * delta_y
        else:
            side_y = float('inf')

        while (map_x, map_y) != (end_tile_x, end_tile_y):

            if abs(side_x - side_y) < 1e-9:

                # Prevent diagonal movement through wall corners
                if not (
                    is_walkable(map_x + step_x, map_y)
                    and is_walkable(map_x, map_y + step_y)
                ):
                    return False

                map_x += step_x
                map_y += step_y

                side_x += delta_x
                side_y += delta_y

            elif side_x < side_y:
                map_x += step_x
                side_x += delta_x

            else:
                map_y += step_y
                side_y += delta_y

            if not is_walkable(map_x, map_y):
                return False

        return True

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

        if not nodes:
            self.path = []
            self.path_index = 0
            self.last_target_tile = goal
            return

        self.path = [
            pygame.Vector2(
                node.pos[0] + 0.5,
                node.pos[1] + 0.5
            )
            for node in nodes[1:]
        ]

        # Add the player's actual position as the final destination
        self.path.append(pygame.Vector2(target_pos))

        self.path_index = 0
        self.last_target_tile = goal

    def move_towards(self, target_pos, dt):
        direction = pygame.Vector2(target_pos) - self.pos
        distance = direction.length()

        if distance < 0.05:
            return False

        movement = min(self.speed * dt, distance)

        self.move_with_collision(direction.normalize() * movement)

        return True

    def move_along_path(self, dt):
        while self.path_index < len(self.path):

            target = self.path[self.path_index]
            direction = target - self.pos
            distance = direction.length()

            if distance < 0.08:
                self.path_index += 1
                continue

            movement = min(self.speed * dt, distance)

            self.pos += direction.normalize() * movement

            return True

        return False

    def can_occupy(self, position):
        radius = 0.2

        points = [
            (position.x - radius, position.y - radius),
            (position.x + radius, position.y - radius),
            (position.x - radius, position.y + radius),
            (position.x + radius, position.y + radius)
        ]

        for x, y in points:
            tile_x = int(x)
            tile_y = int(y)

            if not (
                0 <= tile_y < len(self.world_map)
                and 0 <= tile_x < len(self.world_map[0])
                and self.world_map[tile_y][tile_x] == 0
            ):
                return False

        return True

    def move_with_collision(self, movement):
        steps = max(1, int(movement.length() / 0.05) + 1)
        step = movement / steps

        for _ in range(steps):
            # Try horizontal movement
            new_pos = self.pos + pygame.Vector2(step.x, 0)

            if self.can_occupy(new_pos):
                self.pos.x = new_pos.x

            # Try vertical movement
            new_pos = self.pos + pygame.Vector2(0, step.y)

            if self.can_occupy(new_pos):
                self.pos.y = new_pos.y
    
    def update(self, dt, target_pos):
        target_pos = pygame.Vector2(target_pos)

        # Activate chasing permanently when the player is seen
        if self.has_line_of_sight(target_pos):
            self.alerted = True

        # Remain idle until first spotting the player
        if not self.alerted:
            self.set_state("idle")

        else:
            distance = self.pos.distance_to(target_pos)

            # Attack range
            if distance <= self.attack_distance:
                self.path = []
                self.path_index = 0
                self.set_state("idle")

            # Player is visible: pursue directly
            elif self.has_line_of_sight(target_pos) and distance < 1:

                self.path = []
                self.path_index = 0

                self.move_towards(target_pos, dt)
                self.set_state("run")

            # Player is hidden: use A*
            else:
                self.repath_timer -= dt

                target_tile = (
                    int(target_pos.x),
                    int(target_pos.y)
                )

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

        # Update animation
        self.animation.update(dt)

        self.image = self.animation.get_image()

        # Keep billboard dimensions consistent
        self.width = (
            self.height *
            self.image.get_width() /
            self.image.get_height()
        )