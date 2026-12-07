""" Where main action logic will be kept"""

def calculate_distance(first_position, second_position):
    """Returns distance between two spots for enemy_is_in_range."""
    pass


def can_place_tower(grid_position, buildable_tiles, occupied_tiles):
    """Determines whether or not the player can buld a tower at the selected location
    and rejects any attempts that conflict with an existing tower"""
    pass


def calculate_damage(tower, enemy):
    """Return the damage a specified tower deals to a specified enemy. Needs to
    factor in tower type and enemy status"""
    pass


def enemy_is_in_range(tower, enemy):
    """Return whether or not an enemy is within a tower's attack range."""
    pass


def apply_damage(enemy, damage):
    """Apply damage to an enemy and flag if it has been defeated."""
    pass


def check_server_status(server_integrity):
    """Provides live health bar for main base or "server" """
    pass