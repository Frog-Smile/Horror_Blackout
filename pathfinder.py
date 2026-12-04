
import math


class Node:
    def __init__(self, position):
        self.pos = position
        self.f = 0
        self.g = 0
        self.h = 0
        self.parent = None


class PathFinder:
    def __init__(self, grid, start_loc, end_loc, mode='8_dir'):
        self.nodes = []

        for y, row in enumerate(grid):
            for x, tile in enumerate(row):
                if tile == 0:
                    self.nodes.append(Node((x, y)))

        self.neighbours = (
            [(-1, -1), (0, -1), (1, -1),
             (-1, 0),             (1, 0),
             (-1, 1),  (0, 1),   (1, 1)]
            if mode == '8_dir'
            else [(-1, 0), (0, -1), (1, 0), (0, 1)]
        )

        self.open_list = []
        self.closed_list = []

        self.start_node = self.find_node(start_loc)
        self.end_node = self.find_node(end_loc)

        if self.start_node and self.end_node:
            self.open_list.append(self.start_node)

    def find_node(self, point):
        for node in self.nodes:
            if node.pos == tuple(point):
                return node
        return None

    def get_neighbours(self, point):
        neighbours = []

        for dx, dy in self.neighbours:
            if dx != 0 and dy != 0:
                horizontal = self.find_node((point[0] + dx, point[1]))
                vertical = self.find_node((point[0], point[1] + dy))

                if not horizontal or not vertical:
                    continue

            node = self.find_node((point[0] + dx, point[1] + dy))

            if node:
                neighbours.append(node)

        return neighbours

    def find_nearest_node(self, point):
        nearest_node = None
        nearest_distance = float('inf')

        for node in self.nodes:
            distance = math.dist(point, node.pos)

            if distance < nearest_distance:
                nearest_distance = distance
                nearest_node = node

        return nearest_node

    def find_path(self):
        if not self.start_node or not self.end_node:
            return []

        start_node = self.start_node
        start_node.g = 0
        start_node.h = math.dist(start_node.pos, self.end_node.pos)
        start_node.f = start_node.h

        while self.open_list:
            current_node = min(self.open_list, key=lambda x: x.f)

            self.open_list.remove(current_node)
            self.closed_list.append(current_node)

            if current_node == self.end_node:
                path = []

                while current_node:
                    path.append(current_node)
                    current_node = current_node.parent

                return path[::-1]

            for neighbour in self.get_neighbours(current_node.pos):
                if neighbour in self.closed_list:
                    continue

                move_cost = math.dist(neighbour.pos, current_node.pos)
                new_g = current_node.g + move_cost

                if neighbour not in self.open_list or new_g < neighbour.g:
                    neighbour.g = new_g
                    neighbour.h = math.dist(neighbour.pos, self.end_node.pos)
                    neighbour.f = neighbour.g + neighbour.h
                    neighbour.parent = current_node

                    if neighbour not in self.open_list:
                        self.open_list.append(neighbour)

        return []
