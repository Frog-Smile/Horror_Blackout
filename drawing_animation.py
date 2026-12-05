import pygame
import math
from settings import *

class DrawingAnimation:
    def __init__(self, strokes, speed=600, pen_pause=0.02):
        self.strokes = strokes
        self.speed = speed
        self.pen_pause = pen_pause

        self.current_stroke = 0
        self.current_segment = 0
        self.progress = 0

        self.pause_timer = 0
        self.finished = False

        self.drawn_points = []

        self.colours = [
            (225, 220, 0) if i == 7 else (0, 230, 230)
            for i in range(len(strokes))
        ]

        self.stroke_speeds = [
            2 if i == 7 else 1
            for i in range(len(strokes))
        ]

    def update(self, dt):
        if self.finished:
            return

        # Pause between pen strokes
        if self.pause_timer > 0:
            self.pause_timer -= dt
            return

        stroke = self.strokes[self.current_stroke]

        start = stroke[self.current_segment]
        end = stroke[self.current_segment + 1]

        distance = math.dist(start, end)

        if distance == 0:
            self.next_segment()
            return

        self.progress += (
            self.speed * self.stroke_speeds[self.current_stroke] * dt / distance
        )

        if self.progress >= 1:
            self.drawn_points.append((self.current_stroke, start, end))
            self.next_segment()

    def next_segment(self):
        self.progress = 0
        self.current_segment += 1

        stroke = self.strokes[self.current_stroke]

        if self.current_segment >= len(stroke) - 1:
            self.current_stroke += 1
            self.current_segment = 0
            self.pause_timer = self.pen_pause

            if self.current_stroke >= len(self.strokes):
                self.finished = True

    def draw(self, surface):

        offset = vector(280, 300)

        # Draw completed segments
        for stroke_index, start, end in self.drawn_points:

            color = self.colours[stroke_index]

            pygame.draw.line(
                surface, color,
                vector(start) + offset,
                vector(end) + offset,
                15
            )

            pygame.draw.line(
                surface, (0, 0, 230),
                vector(start) + offset,
                vector(end) + offset,
                3
            )

        if self.finished or self.pause_timer > 0:
            return

        # Draw the currently moving pen
        stroke = self.strokes[self.current_stroke]

        start = vector(stroke[self.current_segment])
        end = vector(stroke[self.current_segment + 1])

        current_pos = start.lerp(end, self.progress)

        color = self.colours[self.current_stroke]

        pygame.draw.line(
            surface, color,
            start + offset,
            current_pos + offset,
            15
        )

        pygame.draw.line(
            surface, (0, 0, 230),
            start + offset,
            current_pos + offset,
            3
        )