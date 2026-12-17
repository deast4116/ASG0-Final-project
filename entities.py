""" Where data is stored"""

import random

GRID_WIDTH = 12
GRID_HEIGHT = 9
BUILDABLE_TILE_RATIO = 0.45
STARTING_TOWER_POSITION = (1, 2)
STARTING_BANDWIDTH = 150
TOTAL_WAVES = 10
STANDARD_TOWER = "standard"
SCANNER_TOWER = "scanner"
SNIPER_TOWER = "sniper"
STANDARD_TOWER_ATTACK_INTERVAL = 0.5
SCANNER_TOWER_ATTACK_INTERVAL = 0.6
SNIPER_TOWER_ATTACK_INTERVAL = 2.0
DEFAULT_PATH = [
    (0, 1), (1, 1), (2, 1), (3, 1), (4, 1), (5, 1), (6, 1),
    (6, 2), (6, 3), (6, 4),
    (5, 4), (4, 4), (3, 4), (2, 4),
    (2, 5), (2, 6), (2, 7),
    (3, 7), (4, 7), (5, 7), (6, 7), (7, 7), (8, 7),
    (8, 6), (8, 5), (8, 4), (8, 3),
    (9, 3), (10, 3), (11, 3),
]


class GameMap:
    """Map, path, grid stored here"""

    def __init__(self, path, buildable_tiles, width, height):
        self.path = path
        self.buildable_tiles = buildable_tiles
        self.width = width
        self.height = height


def create_default_map():
    """Create a tooooootally original map thats not monkey meadow from bloons tower defense"""
    path = list(DEFAULT_PATH)
    path_tiles = set(path)
    candidate_tiles = [
        (x, y)
        for y in range(GRID_HEIGHT)
        for x in range(GRID_WIDTH)
        if (x, y) not in path_tiles
    ]
    required_tiles = {STARTING_TOWER_POSITION}
    optional_tiles = [
        tile for tile in candidate_tiles if tile not in required_tiles
    ]
    buildable_count = round(len(candidate_tiles) * BUILDABLE_TILE_RATIO)
    random_tiles = random.sample(
        optional_tiles,
        max(0, buildable_count - len(required_tiles)),
    )
    buildable_set = required_tiles | set(random_tiles)
    buildable_tiles = [
        tile for tile in candidate_tiles if tile in buildable_set
    ]
    return GameMap(path, buildable_tiles, GRID_WIDTH, GRID_HEIGHT)


class Enemy:
    """Stores the current state of an individual enemy."""
    
    def __init__(self, path_position, health, enemy_type="normal"):
        self.path_position = path_position
        self.health = health
        self.enemy_type = enemy_type
        self.movement_ticks = 0


class Tower:
    """Stores a tower's position, range, and damage."""

    def __init__(self, grid_position, range, damage, tower_type=STANDARD_TOWER):
        if tower_type not in (STANDARD_TOWER, SCANNER_TOWER, SNIPER_TOWER):
            raise ValueError(f"Unknown tower type: {tower_type}")

        self.grid_position = grid_position
        self.range = range
        self.damage = damage
        self.tower_type = tower_type
        attack_intervals = {
            STANDARD_TOWER: STANDARD_TOWER_ATTACK_INTERVAL,
            SCANNER_TOWER: SCANNER_TOWER_ATTACK_INTERVAL,
            SNIPER_TOWER: SNIPER_TOWER_ATTACK_INTERVAL,
        }
        self.attack_interval = attack_intervals[tower_type]
        self.attack_timer = 0


class Projectile:
    """Stores a brief visual shot from a tower to its target."""

    def __init__(self, start_position, target_position, duration=0.16):
        self.start_position = start_position
        self.target_position = target_position
        self.duration = duration
        self.elapsed = 0


class GameState:
    """Stores the main values that change while a game is running."""

    def __init__(
        self,
        game_map=None,
        server_integrity=100,
        bandwidth=STARTING_BANDWIDTH,
    ):
        if game_map is None:
            game_map = create_default_map()

        self.map = game_map
        self.path = self.map.path
        self.enemies = []
        self.towers = []
        self.projectiles = []
        self.selected_tower = None
        self.server_integrity = server_integrity
        self.max_server_integrity = server_integrity
        self.bandwidth = bandwidth
        self.update_timer = 0
        self.pending_enemies = []
        self.spawn_timer = 0
        self.tower_selected = False
        self.selected_tower_type = STANDARD_TOWER
        self.wave_number = 1
        self.wave_enemy_count = 0
        self.total_waves = TOTAL_WAVES
        self.hard_mode = False
        self.hard_mode_unlocked = False
        self.next_spawn_interval = 0
        self.status = "running"