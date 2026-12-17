""" Where main action logic will be kept"""

from math import hypot

from entities import SCANNER_TOWER, SNIPER_TOWER, STANDARD_TOWER


TOWER_COST = 40
SCANNER_TOWER_COST = 60
SNIPER_TOWER_COST = 90
ENEMY_BANDWIDTH_REWARD = 10


def advance_enemy(enemy, game_state):
    """Move an enemy one tile, or remove it and damage the server at the end of the path."""
    current_index = game_state.path.index(enemy.path_position)
    next_index = current_index + 1

    if next_index >= len(game_state.path) - 1:
        game_state.server_integrity -= 1
        game_state.enemies.remove(enemy)
        return

    enemy.path_position = game_state.path[next_index]


def calculate_distance(first_position, second_position):
    """Returns distance between two spots for enemy_is_in_range."""
    return hypot(
        first_position[0] - second_position[0],
        first_position[1] - second_position[1],
    )


def can_place_tower(grid_position, buildable_tiles, occupied_tiles):
    """Return whether a tile is buildable and not occupied by another tower."""
    return grid_position in buildable_tiles and grid_position not in occupied_tiles


def tower_cost(tower_type):
    """Return the price for a tower type."""
    if tower_type == SNIPER_TOWER:
        return SNIPER_TOWER_COST
    if tower_type == SCANNER_TOWER:
        return SCANNER_TOWER_COST
    if tower_type == STANDARD_TOWER:
        return TOWER_COST
    raise ValueError(f"Unknown tower type: {tower_type}")


def calculate_damage(tower, enemy):
    """Return the damage a specified tower deals to a specified enemy. Needs to
    factor in tower type and enemy status"""
    pass


def enemy_is_in_range(tower, enemy):
    """Return whether or not an enemy is within a tower's attack range."""
    distance = calculate_distance(tower.grid_position, enemy.path_position)
    return distance <= tower.range


def can_tower_target(tower, enemy):
    """Return whether a tower type can attack the given enemy type."""
    return enemy.enemy_type != "camo" or tower.tower_type == SCANNER_TOWER


def apply_damage(tower, enemy, game_state):
    """Apply tower damage and remove dead enemies from the board."""
    enemy.health -= tower.damage
    if enemy.health <= 0:
        game_state.enemies.remove(enemy)
        game_state.bandwidth += ENEMY_BANDWIDTH_REWARD
        return True
    return False


def check_server_status(server_integrity):
    """Return whether the game is lost depending on server health."""
    if server_integrity <= 0:
        return True
    else:
        return False