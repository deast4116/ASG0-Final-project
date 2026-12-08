"""Main file"""
import pygame

from Logic import (
    advance_enemy,
    apply_damage,
    can_place_tower,
    check_server_status,
    enemy_is_in_range,
    TOWER_COST,
)
from entities import Enemy, GameState, Tower, create_default_map
from graphics import draw_game, grid_position_from_pixel


def handle_input(event, game_state, screen):
    """Select a tower with T and place it on an available map tile."""
    if event.type == pygame.KEYDOWN:
        if event.key == pygame.K_t and game_state.bandwidth >= TOWER_COST:
            game_state.tower_selected = True
        elif event.key == pygame.K_ESCAPE:
            game_state.tower_selected = False
        return

    if (
        event.type != pygame.MOUSEBUTTONDOWN
        or event.button != 1
        or not game_state.tower_selected
    ):
        return

    grid_position = grid_position_from_pixel(
        event.pos,
        screen.get_size(),
        game_state.map,
    )
    if grid_position is None:
        return

    occupied_tiles = [tower.grid_position for tower in game_state.towers]
    if can_place_tower(
        grid_position,
        game_state.map.buildable_tiles,
        occupied_tiles,
    ) and game_state.bandwidth >= TOWER_COST:
        game_state.towers.append(Tower(grid_position, range=2, damage=2))
        game_state.bandwidth -= TOWER_COST
        game_state.tower_selected = False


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
    game_map = create_default_map()
    game_state = GameState(game_map)
    game_state.enemies.append(Enemy(game_state.path[0], health=4))
    game_state.towers.append(Tower((1, 2), range=2, damage=2))
    return game_state


def main():
    """Set up the game and run its main loop."""
    pygame.init()
    screen = pygame.display.set_mode((900, 740))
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
                handle_input(event, game_state, screen)

        if running:
            update_game(game_state, elapsed_time)
            draw_game(screen, game_state)
            pygame.display.flip()

    pygame.quit()
    return game_state


if __name__ == "__main__":
    main()