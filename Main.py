"""Main file"""
import pygame

from Logic import (
    advance_enemy,
    apply_damage,
    check_server_status,
    enemy_is_in_range,
)
from entities import Enemy, GameMap, GameState, Tower, not_monkey_meadow

def handle_input(event, game_state):
    """Handles when player selects and places a tower"""
    pass


def update_game(game_state, elapsed_time):
    """Run timed tower attacks and enemy movement; return whether the game is lost."""
    if check_server_status(game_state.server_integrity):
        return True

    game_state.update_timer += elapsed_time
    while game_state.update_timer >= 1:
        game_state.update_timer -= 1

        for tower in game_state.towers:
            for enemy in list(game_state.enemies):
                if enemy_is_in_range(tower, enemy):
                    apply_damage(tower, enemy, game_state)

        for enemy in list(game_state.enemies):
            advance_enemy(enemy, game_state)

    return check_server_status(game_state.server_integrity)


def create_game_state():
    """Create the starting map, enemy, tower, and server state."""
    game_map = GameMap(
        path=list(not_monkey_meadow),
        buildable_tiles=[
            (0, 0), (1, 0), (2, 0),
            (0, 1), (1, 1), (2, 1),
        ],
        width=3,
        height=3,
    )
    game_state = GameState(game_map)
    game_state.enemies.append(Enemy(game_state.path[0], health=4))
    game_state.towers.append(Tower((0, 1), range=2, damage=2))
    return game_state


def main():
    """Set up the game and run its main loop."""
    pygame.init()
    pygame.display.set_mode((640, 480))
    pygame.display.set_caption("System Packet Defender")
    clock = pygame.time.Clock()
    game_state = create_game_state()
    running = True

    while running and not check_server_status(game_state.server_integrity):
        elapsed_time = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                handle_input(event, game_state)

        if running:
            update_game(game_state, elapsed_time)

    pygame.quit()
    return game_state


if __name__ == "__main__":
    main()