
import pygame


class AnimatedSprite:
    def __init__(self, image_path, columns=8, rows=4):
        self.sheet = pygame.image.load(image_path).convert_alpha()

        self.columns = columns
        self.rows = rows

        self.animations = []

        sheet_width, sheet_height = self.sheet.get_size()

        for row in range(rows):
            frames = []

            for col in range(columns):
                left = round(col * sheet_width / columns) + 80
                right = round((col + 1) * sheet_width / columns)

                top = round(row * sheet_height / rows)
                bottom = round((row + 1) * sheet_height / rows)

                frame = self.sheet.subsurface(
                    (left, top, right - left, bottom - top)
                ).copy()
                frame.set_colorkey((0,0,0))

                frames.append(frame)

            self.animations.append(frames)

        self.current_animation = 0
        self.frame_index = 0
        self.animation_timer = 0

        self.animation_speeds = {
            0: 0.15,  # Idle
            1: 0.12,  # Walk
            2: 0.08,  # Run
            3: 0.10   # Attack
        }

    def set_animation(self, animation):
        if animation != self.current_animation:
            self.current_animation = animation
            self.frame_index = 0
            self.animation_timer = 0

    def update(self, dt):
        self.animation_timer += dt

        frame_duration = self.animation_speeds[
            self.current_animation
        ]

        if self.animation_timer >= frame_duration:
            self.animation_timer -= frame_duration

            self.frame_index += 1

            if self.frame_index >= 8:
                self.frame_index = 0

    def get_image(self):
        return self.animations[self.current_animation][self.frame_index]
