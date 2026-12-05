from settings import *
from billboard import Billboard
import numpy as np
import random

class Raycaster:
    def __init__(self, player,map):
        self.player = player
        self.wall_textures = {
            1: pygame.image.load("textures/brick.png").convert(),
            2: pygame.image.load("textures/green_brick.png").convert(),
            3: pygame.image.load("textures/white_brick.png").convert(),
            4: pygame.image.load("textures/square_brick.png").convert(),
            5: pygame.image.load("textures/red_brick.png").convert(),
            6: pygame.image.load("graphics/doors_windows/door.png").convert(),
        }
        self.texture_width = self.wall_textures[1].get_width()
        self.texture_height = self.wall_textures[1].get_height()
        self.wall_textures[6] = pygame.transform.scale(
            self.wall_textures[6],
            (self.texture_width, self.texture_height)
        )
        self.map = map

        self.wall_variants = {}
        blood = pygame.image.load(
            "graphics/bloodstain.png"
        ).convert_alpha()

        for y, row in enumerate(self.map):
            for x, wall_id in enumerate(row):
                if wall_id == 0:
                    continue
                texture = self.wall_textures[wall_id].copy()
                
                # Doors should not receive random blood stains
                if wall_id == 6:
                    self.wall_variants[(x, y)] = texture
                    continue
                        

                # 10% chance for this individual wall
                if random.random() < 0.10:
                    scale = random.uniform(0.15, 0.35)

                    stain_width = int(texture.get_width() * scale)
                    stain_height = int(
                        stain_width * blood.get_height() / blood.get_width()
                    )

                    stain = pygame.transform.scale(
                        blood, (stain_width, stain_height)
                    )

                    stain_x = random.randint(0, texture.get_width() - stain_width)
                    stain_y = random.randint(0, texture.get_height() - stain_height)

                    texture.blit(stain, (stain_x, stain_y))

                self.wall_variants[(x, y)] = texture

        self.floor_texture = pygame.image.load(
            "textures/floor_brown.png"
        ).convert()

        self.floor_texture = pygame.transform.scale(
            self.floor_texture, (256, 256)
        )

        self.floor_width = self.floor_texture.get_width()
        self.floor_height = self.floor_texture.get_height()
        self.ceiling_texture = pygame.image.load("textures/ceiling.png").convert()
        self.ceiling_texture = pygame.transform.scale(self.ceiling_texture, (256, 256))
        self.ceiling_width = self.ceiling_texture.get_width()
        self.ceiling_height = self.ceiling_texture.get_height()

    def add_blood_stain(self, wall_texture):
        if random.random() > 0.10:
            return wall_texture

        stained_texture = wall_texture.copy()

        blood = pygame.image.load(
            "graphics/blood_stain.png"
        ).convert_alpha()

        # Random stain size
        scale = random.uniform(0.15, 0.35)

        stain_width = int(wall_texture.get_width() * scale)
        stain_height = int(stain_width * blood.get_height() / blood.get_width())

        blood = pygame.transform.scale(
            blood,
            (stain_width, stain_height)
        )

        # Random position, keeping the stain inside the wall
        max_x = wall_texture.get_width() - stain_width
        max_y = wall_texture.get_height() - stain_height

        x = random.randint(0, max_x)
        y = random.randint(0, max_y)

        stained_texture.blit(blood, (x, y))

        return stained_texture

    def render_floor(self, surface,charge):
        proj_plane = (WINDOW_WIDTH / 2) / tan(FOV / 2)
        horizon = WINDOW_HEIGHT // 2

        floor_texture = pygame.surfarray.array3d(self.floor_texture)
        ceiling_texture = pygame.surfarray.array3d(self.ceiling_texture)

        dir_x = cos(self.player.angle)
        dir_y = sin(self.player.angle)

        plane_x = -dir_y * tan(FOV / 2)
        plane_y = dir_x * tan(FOV / 2)

        screen_x = np.arange(WINDOW_WIDTH)

        camera_x = 2 * screen_x / WINDOW_WIDTH - 1

        ray_dir_x = dir_x + plane_x * camera_x
        ray_dir_y = dir_y + plane_y * camera_x

        # -----------------------------
        # FLOOR CASTING
        # -----------------------------

        for y in range(horizon + 1, WINDOW_HEIGHT):

            row_distance = 0.5 * proj_plane / (y - horizon)

            world_x = self.player.pos.x + ray_dir_x * row_distance
            world_y = self.player.pos.y + ray_dir_y * row_distance

            tex_x = (world_x % 1 * self.floor_width).astype(int)
            tex_y = (world_y % 1 * self.floor_height).astype(int)

            pixels = floor_texture[tex_x, tex_y]

            # Distance-based darkness
            brightness = 255 / (1 + row_distance * 0.6 * charge)
            brightness = max(15, min(255, int(brightness)))

            pixels = (pixels.astype(float) * brightness / 255).astype(np.uint8)

            pygame.surfarray.blit_array(
                surface.subsurface((0, y, WINDOW_WIDTH, 1)),
                pixels.reshape(WINDOW_WIDTH, 1, 3)
            )

        # -----------------------------
        # CEILING CASTING
        # -----------------------------

        for y in range(horizon - 1, -1, -1):

            row_distance = 0.5 * proj_plane / (horizon - y)

            world_x = self.player.pos.x + ray_dir_x * row_distance
            world_y = self.player.pos.y + ray_dir_y * row_distance

            tex_x = (world_x % 1 * self.ceiling_width).astype(int)
            tex_y = (world_y % 1 * self.ceiling_height).astype(int)

            pixels = ceiling_texture[tex_x, tex_y]

            # Ceiling fades into darkness more quickly
            brightness = 255 / (1 + row_distance * 0.6 *charge)
            brightness = max(5, min(255, int(brightness)))

            pixels = (pixels.astype(float) * brightness / 255).astype(np.uint8)

            pygame.surfarray.blit_array(
                surface.subsurface((0, y, WINDOW_WIDTH, 1)),
                pixels.reshape(WINDOW_WIDTH, 1, 3)
            )

    def cast_ray(self, ray_angle):
        ray_dir = vector(cos(ray_angle), sin(ray_angle))
        map_x = int(self.player.pos.x); map_y = int(self.player.pos.y)

        delta_dist_x = abs(1 / ray_dir.x) if ray_dir.x != 0 else float('inf')
        delta_dist_y = abs(1 / ray_dir.y) if ray_dir.y != 0 else float('inf')

        step_x = 1 if ray_dir.x > 0 else -1
        step_y = 1 if ray_dir.y > 0 else -1

        if ray_dir.x > 0:
            side_dist_x = (map_x + 1 - self.player.pos.x) * delta_dist_x
        else:
            side_dist_x = (self.player.pos.x - map_x) * delta_dist_x

        if ray_dir.y > 0:
            side_dist_y = (map_y + 1 - self.player.pos.y) * delta_dist_y
        else:
            side_dist_y = (self.player.pos.y - map_y) * delta_dist_y

        side = None

        while True:
            if side_dist_x < side_dist_y:
                side_dist_x += delta_dist_x
                map_x += step_x
                side = 0
            else:
                side_dist_y += delta_dist_y
                map_y += step_y
                side = 1

            if not (0 <= map_x < len(self.map[0]) and
                    0 <= map_y < len(self.map)):
                return None

            wall_id = self.map[map_y][map_x]

            if wall_id != 0:
                break

        if side == 0:
            distance = side_dist_x - delta_dist_x
            wall_hit = self.player.pos.y + distance * ray_dir.y
        else:
            distance = side_dist_y - delta_dist_y
            wall_hit = self.player.pos.x + distance * ray_dir.x

        # Fractional position along the wall
        wall_x = wall_hit - floor(wall_hit)

        # Select the corresponding texture column
        texture_x = int(wall_x * self.texture_width)

        # Flip texture orientation where necessary
        if side == 0 and ray_dir.x > 0:
            texture_x = self.texture_width - texture_x - 1
        if side == 1 and ray_dir.y < 0:
            texture_x = self.texture_width - texture_x - 1

        return distance, (map_x, map_y), side, texture_x,wall_id

    def raycast_fov(self):
        ray_results = []

        for ray in range(NUM_RAYS):
            camera_x = 2 * ray / NUM_RAYS - 1
            ray_angle = self.player.angle + atan(
                camera_x * tan(FOV / 2)
            )

            result = self.cast_ray(ray_angle)

            if result is not None:
                distance, wall_pos, side, texture_x, wall_id = result

                # Fish-eye correction
                distance *= cos(ray_angle - self.player.angle)

                ray_results.append(
                    (distance, wall_pos, side, ray_angle, texture_x,wall_id)
                )

        return ray_results

    def draw_rays(self, surface):
        results = self.raycast_fov()

        for distance, wall_pos, side, ray_angle in results:
            ray_dir = vector(cos(ray_angle), sin(ray_angle))

            ray_distance = distance / cos(ray_angle - self.player.angle)
            end_pos = self.player.pos + ray_dir * ray_distance

            pygame.draw.line(
                surface,
                (255, 255, 0),
                self.player.pos * TILE_SIZE,
                end_pos * TILE_SIZE,
                1
            )
    
    def draw_billboard(self, surface, billboard, depth_buffer):
        proj_plane = (WINDOW_WIDTH / 2) / tan(FOV / 2)

        forward = vector(cos(self.player.angle), sin(self.player.angle))
        right = vector(-sin(self.player.angle), cos(self.player.angle))

        relative = billboard.pos - self.player.pos

        depth = relative.dot(forward)
        lateral = relative.dot(right)

        if depth <= 0.1:
            return

        screen_x = WINDOW_WIDTH / 2 + lateral * proj_plane / depth

        sprite_height = max(1, int(
            billboard.height * proj_plane / depth / 3 * billboard.size
        ))

        sprite_width = max(1, int(
            billboard.width * proj_plane / depth / 3 * billboard.size
        ))

        sprite = pygame.transform.scale(
            billboard.image,
            (sprite_width, sprite_height)
        )
        if getattr(billboard, "highlighted", False):
            mask = pygame.mask.from_surface(sprite)
            points = mask.outline()

            if len(points) > 1:
                outline = pygame.Surface(sprite.get_size(), pygame.SRCALPHA)

                pygame.draw.lines(
                    outline,
                    (255, 255, 255, 255),
                    True,
                    points,
                    2
                )

                sprite.blit(outline, (0, 0))

        if getattr(billboard, "grounded", False):
            # Enemy: anchor its feet to the projected floor
            bottom_y = (
                WINDOW_HEIGHT // 2
                + 0.5 * proj_plane / depth
                - billboard.relative_y * proj_plane / depth
            )

            rect = sprite.get_rect(
                midbottom=(int(screen_x), int(bottom_y))
            )
        else:
            # Everything else: preserve original positioning
            rect = sprite.get_rect(
                center=(
                    int(screen_x),
                    WINDOW_HEIGHT // 2
                    + billboard.relative_y * proj_plane / depth
                )
            )

        start_x = max(0, rect.left)
        end_x = min(WINDOW_WIDTH, rect.right)

        for x in range(start_x, end_x):
            ray_index = min(
                int(x * len(depth_buffer) / WINDOW_WIDTH),
                len(depth_buffer) - 1
            )

            if depth < depth_buffer[ray_index]:
                source_x = x - rect.left

                column = sprite.subsurface(
                    (source_x, 0, 1, sprite_height)
                )

                surface.blit(column, (x, rect.top))

    def can_see(self, target_pos):
        to_target = target_pos - self.player.pos
        distance = to_target.length()

        target_angle = atan2(to_target.y, to_target.x)

        angle_difference = (
            target_angle - self.player.angle + pi
        ) % (2 * pi) - pi

        # Outside the player's FOV
        if abs(angle_difference) > FOV / 2:
            return False

        # Cast a ray towards the enemy
        result = self.cast_ray(target_angle)

        # No wall hit, or enemy is closer than the wall
        return result is None or distance < result[0]
    
    def render_3d(self, surface, billboards,charge):
        results = self.raycast_fov()
        depth_buffer = [result[0] for result in results]

        proj_plane = (WINDOW_WIDTH / 2) / tan(FOV / 2)

        pygame.draw.rect(
            surface,
            (35, 35, 35),
            (0, WINDOW_HEIGHT // 2, WINDOW_WIDTH, WINDOW_HEIGHT // 2)
        )

        self.render_floor(surface,charge)

        ray_width = WINDOW_WIDTH / NUM_RAYS

        for i, (distance, wall_pos, side, ray_angle, texture_x, wall_id) in enumerate(results):

            distance = max(distance, 0.001)

            wall_height = proj_plane / distance
            wall_top = (WINDOW_HEIGHT - wall_height) / 2

            # texture = self.wall_textures[wall_id]

            texture = self.wall_variants[wall_pos]
            texture_column = texture.subsurface(
                (texture_x, 0, 1, self.texture_height)
            )

            wall_strip = pygame.transform.scale(
                texture_column,
                (max(1, round(ray_width) + 1), max(1, round(wall_height)))
            )

            brightness = 255 / (1 + distance * 0.6 * charge)

            if side == 1:
                brightness *= 0.7

            brightness = max(0, min(255, int(brightness)))

            wall_strip.fill(
                (brightness, brightness, brightness),
                special_flags=pygame.BLEND_RGB_MULT
            )

            surface.blit(
                wall_strip,
                (round(i * ray_width), round(wall_top))
            )

        for billboard in billboards:
            self.draw_billboard(surface, billboard, depth_buffer)