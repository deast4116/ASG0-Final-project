""" Where data is stored"""


class GameMap:
    """Map, path, grid stored here"""

    def __init__(self, path, buildable_tiles, width, height):
        pass


class Enemy:
    """Stores the current state of an individual enemy."""
    """ Remember to add where enemy is on map not just status"""

    def __init__(self, enemy_type, health, speed, is_stealthed=False):
        pass


class Tower:
    """Stores the type, location, attack speed power, and upgrade level of a tower."""

    def __init__(self, tower_type, grid_position, level=1):
        pass


class GameState:
    """Stores the main values that change while a game is running."""
    """Still needs: Server health, wave number, enemy and tower lists, etc"""

    def __init__(self):
        pass