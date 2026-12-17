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
    tower_cost,
)
from entities import (
    SCANNER_TOWER,
    SNIPER_TOWER,
    STANDARD_TOWER,
    STARTING_TOWER_POSITION,
    TOTAL_WAVES,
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
WAVE_ENEMY_COUNTS = (20, 24, 28, 32, 36, 40, 44, 48, 52, 56)
HARD_MODE_SPAWN_INTERVAL_MIN = 0.25
HARD_MODE_SPAWN_INTERVAL_MAX = 0.55
SNIPER_TOWER_DAMAGE = 8
NORMAL_ENEMY_HEALTH = 6
TRIANGLE_ENEMY_HEALTH = NORMAL_ENEMY_HEALTH * 2
TRIANGLE_ENEMY_CHANCE = 1 / 3
SPIKED_ENEMY_HEALTH = NORMAL_ENEMY_HEALTH * 10
SPIKED_ENEMY_CHANCE = 1 / 10
CAMO_ENEMY_CHANCE = 1 / 6
ENEMY_HEALTH_PER_WAVE = 1


def _spawn_interval(game_state):
    spawned_count = game_state.wave_enemy_count - len(game_state.pending_enemies)
    progress = (spawned_count - 1) / (game_state.wave_enemy_count - 2)
    wave_progress = game_state.wave_number - 1
    interval_start = max(0.55, SPAWN_INTERVAL_START - wave_progress * 0.02)
    interval_end = max(0.18, SPAWN_INTERVAL_END - wave_progress * 0.015)
    return interval_start + (interval_end - interval_start) * progress


def _create_enemy(
    path_position,
    is_final=False,
    health_multiplier=1,
    wave_number=1,
):
    health_bonus = max(0, wave_number - 1) * ENEMY_HEALTH_PER_WAVE
    if is_final:
        return Enemy(
            path_position,
            health=(SPIKED_ENEMY_HEALTH + health_bonus) * health_multiplier,
            enemy_type="spiked",
        )

    roll = random.random()
    if roll < SPIKED_ENEMY_CHANCE:
        return Enemy(
            path_position,
            health=(SPIKED_ENEMY_HEALTH + health_bonus) * health_multiplier,
            enemy_type="spiked",
        )
    if roll < SPIKED_ENEMY_CHANCE + TRIANGLE_ENEMY_CHANCE:
        return Enemy(
            path_position,
            health=(TRIANGLE_ENEMY_HEALTH + health_bonus) * health_multiplier,
            enemy_type="triangle",
        )
    if roll < SPIKED_ENEMY_CHANCE + TRIANGLE_ENEMY_CHANCE + CAMO_ENEMY_CHANCE:
        return Enemy(
            path_position,
            health=(NORMAL_ENEMY_HEALTH + health_bonus) * health_multiplier,
            enemy_type="camo",
        )
    return Enemy(
        path_position,
        health=(NORMAL_ENEMY_HEALTH + health_bonus) * health_multiplier,
    )


def handle_input(event, game_state, screen):
    """Build towers with hotkeys or click existing towers to inspect range."""
    if game_state.status in ("won", "lost"):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            return game_over_button_action(
                event.pos,
                screen.get_size(),
                game_state.hard_mode_unlocked,
            )
        return None

    if event.type == pygame.KEYDOWN:
        if game_state.status == "intermission" and event.key == pygame.K_SPACE:
            start_next_wave(game_state)
            return
        tower_types_by_key = {
            pygame.K_t: STANDARD_TOWER,
            pygame.K_c: SCANNER_TOWER,
            pygame.K_s: SNIPER_TOWER,
        }
        if event.key in tower_types_by_key:
            tower_type = tower_types_by_key[event.key]
            game_state.selected_tower = None
            if game_state.bandwidth >= tower_cost(tower_type):
                game_state.selected_tower_type = tower_type
                game_state.tower_selected = True
            else:
                game_state.tower_selected = False
        elif event.key == pygame.K_ESCAPE:
            game_state.tower_selected = False
            game_state.selected_tower = None
        return

    if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
        return

    grid_position = grid_position_from_pixel(
        event.pos,
        screen.get_size(),
        game_state.map,
    )
    if grid_position is None:
        if not game_state.tower_selected:
            game_state.selected_tower = None
        return

    clicked_tower = next(
        (
            tower
            for tower in game_state.towers
            if tower.grid_position == grid_position
        ),
        None,
    )
    if clicked_tower is not None:
        game_state.selected_tower = clicked_tower
        game_state.tower_selected = False
        return

    game_state.selected_tower = None
    if not game_state.tower_selected:
        return

    occupied_tiles = [tower.grid_position for tower in game_state.towers]
    tower_type = game_state.selected_tower_type
    is_sniper = tower_type == SNIPER_TOWER
    if can_place_tower(
        grid_position,
        game_state.map.buildable_tiles,
        occupied_tiles,
    ) and game_state.bandwidth >= tower_cost(tower_type):
        game_state.towers.append(
            Tower(
                grid_position,
                range=float("inf") if is_sniper else 2,
                damage=SNIPER_TOWER_DAMAGE if is_sniper else 2,
                tower_type=tower_type,
            )
        )
        game_state.bandwidth -= tower_cost(tower_type)
        game_state.tower_selected = False


def update_game(game_state, elapsed_time):
    """Advance gameplay and return whether a wave or game state has ended."""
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
    if game_state.hard_mode:
        while game_state.spawn_timer >= game_state.next_spawn_interval:
            game_state.enemies.append(
                _create_enemy(
                    game_state.path[0],
                    health_multiplier=2,
                    wave_number=game_state.wave_number,
                )
            )
            game_state.spawn_timer -= game_state.next_spawn_interval
            game_state.next_spawn_interval = random.uniform(
                HARD_MODE_SPAWN_INTERVAL_MIN,
                HARD_MODE_SPAWN_INTERVAL_MAX,
            )
    else:
        while (
            game_state.pending_enemies
            and game_state.spawn_timer >= _spawn_interval(game_state)
        ):
            spawn_interval = _spawn_interval(game_state)
            is_final_enemy = len(game_state.pending_enemies) == 1
            spawn_position = game_state.pending_enemies.pop(0)
            game_state.enemies.append(
                _create_enemy(
                    spawn_position,
                    is_final=is_final_enemy,
                    wave_number=game_state.wave_number,
                )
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

    if (
        not game_state.hard_mode
        and not game_state.enemies
        and not game_state.pending_enemies
    ):
        game_state.projectiles.clear()
        game_state.status = (
            "won"
            if game_state.wave_number == TOTAL_WAVES
            else "intermission"
        )
        if game_state.status == "won":
            game_state.hard_mode_unlocked = True
        return True

    return False


def _prepare_wave(game_state, wave_number):
    game_state.hard_mode = False
    enemy_count = WAVE_ENEMY_COUNTS[wave_number - 1]
    start_position = game_state.path[0]
    game_state.wave_number = wave_number
    game_state.wave_enemy_count = enemy_count
    game_state.enemies = [
        _create_enemy(start_position, wave_number=wave_number)
    ]
    game_state.pending_enemies = [
        start_position for _ in range(enemy_count - 1)
    ]
    game_state.spawn_timer = 0
    game_state.update_timer = 0
    game_state.projectiles.clear()
    game_state.status = "running"
    for tower in game_state.towers:
        tower.attack_timer = 0


def _prepare_hard_mode(game_state):
    game_state.hard_mode = True
    game_state.hard_mode_unlocked = True
    game_state.wave_number = 0
    game_state.wave_enemy_count = 0
    game_state.enemies = []
    game_state.pending_enemies = []
    game_state.spawn_timer = 0
    game_state.update_timer = 0
    game_state.projectiles.clear()
    game_state.next_spawn_interval = random.uniform(
        HARD_MODE_SPAWN_INTERVAL_MIN,
        HARD_MODE_SPAWN_INTERVAL_MAX,
    )
    game_state.status = "running"
    for tower in game_state.towers:
        tower.attack_timer = 0


def start_next_wave(game_state):
    """Start the next wave after an intermission; return whether it started."""
    if (
        game_state.status != "intermission"
        or game_state.wave_number >= TOTAL_WAVES
    ):
        return False

    _prepare_wave(game_state, game_state.wave_number + 1)
    return True


def create_game_state(hard_mode=False, hard_mode_unlocked=False):
    """Create the starting map, enemy, tower, and server state."""
    game_map = create_default_map()
    game_state = GameState(game_map, server_integrity=10)
    game_state.hard_mode_unlocked = hard_mode or hard_mode_unlocked
    game_state.towers.append(
        Tower(STARTING_TOWER_POSITION, range=2, damage=2)
    )
    if hard_mode:
        _prepare_hard_mode(game_state)
    else:
        _prepare_wave(game_state, 1)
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
                    game_state = create_game_state(
                        hard_mode=game_state.hard_mode,
                        hard_mode_unlocked=game_state.hard_mode_unlocked,
                    )
                elif action == "hard_mode":
                    game_state = create_game_state(
                        hard_mode=True,
                        hard_mode_unlocked=True,
                    )

        if running and game_state.status == "running":
            update_game(game_state, elapsed_time)

        if running:
            draw_game(screen, game_state)
            pygame.display.flip()

    pygame.quit()
    return game_state


if __name__ == "__main__":
    main()