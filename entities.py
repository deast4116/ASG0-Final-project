""" Where data is stored"""

not_monkey_meadow = [(0, 2), (1, 2), (2, 2)]


class GameMap:
    """Map, path, grid stored here"""

    def __init__(self, path, buildable_tiles, width, height):
        self.path = path
        self.buildable_tiles = buildable_tiles
        self.width = width
        self.height = height


class Enemy:
    """Stores the current state of an individual enemy."""
    
    def __init__(self, path_position, health):
        self.path_position = path_position
        self.health = health


class Tower:
    """Stores a tower's position, range, and damage."""

    def __init__(self, grid_position, range, damage):
        self.grid_position = grid_position
        self.range = range
        self.damage = damage


class GameState:
    """Stores the main values that change while a game is running."""

    def __init__(self, game_map=None, server_integrity=100):
        if game_map is None:
            game_map = GameMap(list(not_monkey_meadow), [], 3, 3)

        self.map = game_map
        self.path = self.map.path
        self.enemies = []
        self.towers = []
        self.server_integrity = server_integrity
        self.update_timer = 0