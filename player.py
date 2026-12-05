from settings import *
from raycast import Raycaster


class Player:
    def __init__(self,map):
        self.pos = vector(1.5,1.5)
        self.angle = 0
        self.speed = 1.6
        self.mouse_sensitivity = 0.004
        self.world_map_rects = self.generate_map_rects(map)
        self.radius = 0.15
        self.raycaster = Raycaster(self,map)
        self.direction = vector()

    def generate_map_rects(self,map):
        rects = []
        for i,row in enumerate(map):
            for j,col in enumerate(row):
                if col != 0:
                    rects.append(pygame.FRect(j,i,1,1))

        return rects

    def move(self, dt):
        keys = pygame.key.get_pressed()
        mouse_vel = pygame.mouse.get_rel()
        if abs(mouse_vel[0]) > 0.01:
            self.angle += mouse_vel[0]*self.mouse_sensitivity

        movement = vector(keys[pygame.K_w] - keys[pygame.K_s],keys[pygame.K_d] - keys[pygame.K_a]).rotate(degrees(self.angle))

        if movement:
            self.pos.x += movement.normalize().x * self.speed * dt
            self.collision('x')
            self.pos.y += movement.normalize().y * self.speed * dt
            self.collision('y')
        self.direction = movement

    def collision(self,axis):
        for rect in self.world_map_rects:
            distance = dist(self.pos,(max(rect.left, min(self.pos.x, rect.right)),max(rect.top, min(self.pos.y, rect.bottom))))
            if distance < self.radius-0.0001:
                if axis == 'x':
                    if self.pos.x < rect.centerx:
                        self.pos.x = rect.left - self.radius
                    if self.pos.x > rect.centerx:
                        self.pos.x = rect.right + self.radius

                if axis == 'y':
                    if self.pos.y < rect.centery:
                        self.pos.y = rect.top - self.radius
                    if self.pos.y > rect.centery:
                        self.pos.y = rect.bottom + self.radius


    def update(self,dt):
        self.move(dt)