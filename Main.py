"""Main file"""
import random

import pygame

from Logic import (
    advance_enemy,
    apply_damage,
    can_tower_target,
    can_place_tower,
    check_server_status,
    enemy_is_in_range,
    TOWER_COST,
)
from entities import (
    SCANNER_TOWER,
    STANDARD_TOWER,
    Enemy,
    GameState,
    Projectile,
    Tower,
    create_default_map,
)
from graphics import (
    draw_game,
    game_over_button_action,
    grid_position_from_pixel,
)

MOVE_INTERVAL = 0.5
SPAWN_INTERVAL_START = 0.75
SPAWN_INTERVAL_END = 0.35
ROUND_ENEMY_COUNT = 20
NORMAL_ENEMY_HEALTH = 6
TRIANGLE_ENEMY_HEALTH = NORMAL_ENEMY_HEALTH * 2
TRIANGLE_ENEMY_CHANCE = 1 / 3
SPIKED_ENEMY_HEALTH = NORMAL_ENEMY_HEALTH * 10
SPIKED_ENEMY_CHANCE = 1 / 10
CAMO_ENEMY_CHANCE = 1 / 6


def _spawn_interval(game_state):
    spawned_count = ROUND_ENEMY_COUNT - len(game_state.pending_enemies)
    progress = (spawned_count - 1) / (ROUND_ENEMY_COUNT - 2)
    return SPAWN_INTERVAL_START + (
        SPAWN_INTERVAL_END - SPAWN_INTERVAL_START
    ) * progress


def _create_enemy(path_position, is_final=False):
    if is_final:
        return Enemy(
            path_position,
            health=SPIKED_ENEMY_HEALTH,
            enemy_type="spiked",
        )

    roll = random.random()
    if roll < SPIKED_ENEMY_CHANCE:
        return Enemy(
            path_position,
            health=SPIKED_ENEMY_HEALTH,
            enemy_type="spiked",
        )
    if roll < SPIKED_ENEMY_CHANCE + TRIANGLE_ENEMY_CHANCE:
        return Enemy(
            path_position,
            health=TRIANGLE_ENEMY_HEALTH,
            enemy_type="triangle",
        )
    if roll < SPIKED_ENEMY_CHANCE + TRIANGLE_ENEMY_CHANCE + CAMO_ENEMY_CHANCE:
        return Enemy(path_position, health=NORMAL_ENEMY_HEALTH, enemy_type="camo")
    return Enemy(path_position, health=NORMAL_ENEMY_HEALTH)


def handle_input(event, game_state, screen):
    """Select a tower with T and place it on an available map tile."""
    if game_state.status != "running":
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return game_over_button_action(event.pos, screen.get_size())
        return None

    if event.type == pygame.KEYDOWN:
        if event.key in (pygame.K_t, pygame.K_c) and game_state.bandwidth >= TOWER_COST:
            game_state.selected_tower_type = (
                SCANNER_TOWER if event.key == pygame.K_c else STANDARD_TOWER
            )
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
        game_state.towers.append(
            Tower(
                grid_position,
                range=2,
                damage=2,
                tower_type=game_state.selected_tower_type,
            )
        )
        game_state.bandwidth -= TOWER_COST
        game_state.tower_selected = False


def update_game(game_state, elapsed_time):
    """Advance the round and return whether it has reached a terminal state."""
    if game_state.status != "running":
        return True

    if check_server_status(game_state.server_integrity):
        game_state.status = "lost"
        return True

    for projectile in game_state.projectiles:
        projectile.elapsed += elapsed_time
    game_state.projectiles = [
        projectile
        for projectile in game_state.projectiles
        if projectile.elapsed < projectile.duration
    ]

    game_state.spawn_timer += elapsed_time
    while (
        game_state.pending_enemies
        and game_state.spawn_timer >= _spawn_interval(game_state)
    ):
        spawn_interval = _spawn_interval(game_state)
        is_final_enemy = len(game_state.pending_enemies) == 1
        spawn_position = game_state.pending_enemies.pop(0)
        game_state.enemies.append(
            _create_enemy(spawn_position, is_final=is_final_enemy)
        )
        game_state.spawn_timer -= spawn_interval

    for tower in game_state.towers:
        tower.attack_timer += elapsed_time
        while tower.attack_timer >= tower.attack_interval:
            tower.attack_timer -= tower.attack_interval
            target = next(
                (
                    enemy
                    for enemy in game_state.enemies
                    if enemy_is_in_range(tower, enemy)
                    and can_tower_target(tower, enemy)
                ),
                None,
            )
            if target is not None:
                game_state.projectiles.append(
                    Projectile(tower.grid_position, target.path_position)
                )
                apply_damage(tower, target, game_state)

    game_state.update_timer += elapsed_time
    while game_state.update_timer >= MOVE_INTERVAL:
        game_state.update_timer -= MOVE_INTERVAL

        for enemy in list(game_state.enemies):
            if enemy.enemy_type == "spiked":
                enemy.movement_ticks += 1
                if enemy.movement_ticks < 2:
                    continue
                enemy.movement_ticks = 0

            advance_enemy(enemy, game_state)
            if check_server_status(game_state.server_integrity):
                game_state.status = "lost"
                return True

    if not game_state.enemies and not game_state.pending_enemies:
        game_state.status = "won"
        return True

    return False


def create_game_state():
    """Create the starting map, enemy, tower, and server state."""
    game_map = create_default_map()
    game_state = GameState(game_map, server_integrity=3)
    start_position = game_state.path[0]
    game_state.enemies.append(_create_enemy(start_position))
    game_state.pending_enemies.extend(
        [start_position for _ in range(ROUND_ENEMY_COUNT - 1)]
    )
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

    while running:
        elapsed_time = clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                action = handle_input(event, game_state, screen)
                if action == "quit":
                    running = False
                elif action == "replay":
                    game_state = create_game_state()

        if running and game_state.status == "running":
            update_game(game_state, elapsed_time)

        if running:
            draw_game(screen, game_state)
            pygame.display.flip()

    pygame.quit()
    return game_state


if __name__ == "__main__":
    main()