""" !!AI GENERATED TESTS!!"""
import unittest
import sys
from unittest.mock import patch

import pygame

from Logic import (
    advance_enemy,
    apply_damage,
    can_tower_target,
    can_place_tower,
    calculate_distance,
    check_server_status,
    enemy_is_in_range,
)
from Main import (
    WAVE_ENEMY_COUNTS,
    _create_enemy,
    create_game_state,
    handle_input,
    start_next_wave,
    update_game,
)
from entities import (
    SCANNER_TOWER,
    STANDARD_TOWER,
    STARTING_TOWER_POSITION,
    TOTAL_WAVES,
    Enemy,
    GameMap,
    GameState,
    SNIPER_TOWER,
    Tower,
    create_default_map,
)
from graphics import _board_geometry, _tile_center


def _pixel_for_tile(screen, game_map, grid_position):
    left, top, tile_size = _board_geometry(screen.get_size(), game_map)
    return _tile_center(grid_position, left, top, tile_size)


class PassFailTestResult(unittest.TextTestResult):
    def addSuccess(self, test):
        super().addSuccess(test)
        self.stream.writeln(f"PASS: {test._testMethodName}")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.stream.writeln(f"FAIL: {test._testMethodName}")

    def addError(self, test, err):
        super().addError(test, err)
        self.stream.writeln(f"FAIL: {test._testMethodName}")


class LogicTests(unittest.TestCase):
    def test_can_place_tower_rejects_non_buildable_or_occupied_tiles(self):
        self.assertTrue(can_place_tower((0, 0), [(0, 0)], []))
        self.assertFalse(can_place_tower((0, 1), [(0, 0)], []))
        self.assertFalse(can_place_tower((0, 0), [(0, 0)], [(0, 0)]))

    def test_default_map_randomly_limits_buildable_tiles_to_non_path_tiles(self):
        game_map = create_default_map()
        buildable_tiles = set(game_map.buildable_tiles)
        non_path_tiles = {
            (x, y)
            for x in range(game_map.width)
            for y in range(game_map.height)
            if (x, y) not in game_map.path
        }

        self.assertIn(STARTING_TOWER_POSITION, buildable_tiles)
        self.assertTrue(buildable_tiles.issubset(non_path_tiles))
        self.assertLess(len(buildable_tiles), len(non_path_tiles))

    def test_player_can_select_and_place_tower(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        build_position = next(
            tile
            for tile in game_state.map.buildable_tiles
            if tile not in {tower.grid_position for tower in game_state.towers}
        )
        select_event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t)
        place_event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=_pixel_for_tile(screen, game_state.map, build_position),
        )

        handle_input(select_event, game_state, screen)
        handle_input(place_event, game_state, screen)

        self.assertEqual(len(game_state.towers), 2)
        self.assertEqual(game_state.towers[-1].grid_position, build_position)
        self.assertEqual(game_state.bandwidth, 60)
        self.assertFalse(game_state.tower_selected)

    def test_player_can_select_and_place_scanner_tower(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        build_position = next(
            tile
            for tile in game_state.map.buildable_tiles
            if tile not in {tower.grid_position for tower in game_state.towers}
        )

        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_c),
            game_state,
            screen,
        )
        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=_pixel_for_tile(screen, game_state.map, build_position),
            ),
            game_state,
            screen,
        )

        scanner = game_state.towers[-1]
        self.assertEqual(scanner.tower_type, SCANNER_TOWER)
        self.assertEqual(scanner.attack_interval, 0.6)
        self.assertEqual(game_state.bandwidth, 40)

    def test_player_can_buy_global_range_sniper_tower(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        build_position = next(
            tile
            for tile in game_state.map.buildable_tiles
            if tile not in {tower.grid_position for tower in game_state.towers}
        )

        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s),
            game_state,
            screen,
        )
        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=_pixel_for_tile(screen, game_state.map, build_position),
            ),
            game_state,
            screen,
        )

        sniper = game_state.towers[-1]
        far_enemy = Enemy(game_state.path[-1], health=6)
        camo_enemy = Enemy(game_state.path[-1], health=6, enemy_type="camo")
        self.assertEqual(sniper.tower_type, SNIPER_TOWER)
        self.assertEqual(game_state.bandwidth, 10)
        self.assertEqual(sniper.attack_interval, 2.0)
        self.assertEqual(sniper.damage, 8)
        self.assertTrue(enemy_is_in_range(sniper, far_enemy))
        self.assertTrue(can_tower_target(sniper, far_enemy))
        self.assertFalse(can_tower_target(sniper, camo_enemy))

    def test_clicking_a_tower_selects_it_and_clicking_empty_space_deselects(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        tower = game_state.towers[0]

        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(153, 191),
            ),
            game_state,
            screen,
        )
        self.assertIs(game_state.selected_tower, tower)

        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(87, 59),
            ),
            game_state,
            screen,
        )
        self.assertIsNone(game_state.selected_tower)

    def test_player_cannot_select_tower_without_enough_bandwidth(self):
        game_state = create_game_state()
        game_state.bandwidth = 39
        screen = pygame.Surface((900, 740))
        build_position = next(
            tile
            for tile in game_state.map.buildable_tiles
            if tile not in {tower.grid_position for tower in game_state.towers}
        )

        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t),
            game_state,
            screen,
        )
        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=_pixel_for_tile(screen, game_state.map, build_position),
            ),
            game_state,
            screen,
        )

        self.assertEqual(len(game_state.towers), 1)
        self.assertEqual(game_state.bandwidth, 39)
        self.assertFalse(game_state.tower_selected)

    def test_player_cannot_place_tower_on_path_blank_or_outside_map(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        blank_tile = next(
            (x, y)
            for x in range(game_state.map.width)
            for y in range(game_state.map.height)
            if (x, y) not in game_state.map.path
            and (x, y) not in game_state.map.buildable_tiles
        )
        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t),
            game_state,
            screen,
        )

        invalid_positions = (
            game_state.map.path[0],
            blank_tile,
        )
        for grid_position in invalid_positions:
            handle_input(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=_pixel_for_tile(screen, game_state.map, grid_position),
                ),
                game_state,
                screen,
            )
        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(10, 10),
            ),
            game_state,
            screen,
        )

        self.assertEqual(len(game_state.towers), 1)
        self.assertEqual(game_state.bandwidth, 150)
        self.assertTrue(game_state.tower_selected)

    def test_clicking_occupied_tile_does_not_place_selected_tower(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        starting_tower = game_state.towers[0]
        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t),
            game_state,
            screen,
        )

        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=_pixel_for_tile(
                    screen,
                    game_state.map,
                    STARTING_TOWER_POSITION,
                ),
            ),
            game_state,
            screen,
        )

        self.assertEqual(len(game_state.towers), 1)
        self.assertEqual(game_state.bandwidth, 150)
        self.assertIs(game_state.selected_tower, starting_tower)
        self.assertFalse(game_state.tower_selected)

    def test_terminal_screen_clicks_return_replay_and_quit_actions(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        click_replay = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(368, 407),
        )
        click_quit = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(532, 407),
        )

        game_state.status = "won"
        self.assertEqual(handle_input(click_replay, game_state, screen), "replay")

        game_state.status = "lost"
        self.assertEqual(handle_input(click_quit, game_state, screen), "quit")

    def test_create_game_state_includes_map_path_enemies_and_towers(self):
        game_state = create_game_state()

        self.assertIsNotNone(game_state.map)
        self.assertEqual(game_state.path, game_state.map.path)
        self.assertEqual(game_state.server_integrity, 10)
        self.assertEqual(game_state.max_server_integrity, 10)
        self.assertEqual(game_state.bandwidth, 150)
        self.assertEqual(len(game_state.enemies), 1)
        self.assertEqual(len(game_state.pending_enemies), 19)
        self.assertEqual(len(game_state.enemies) + len(game_state.pending_enemies), 20)
        self.assertEqual(game_state.wave_number, 1)
        self.assertEqual(game_state.wave_enemy_count, WAVE_ENEMY_COUNTS[0])
        self.assertEqual(len(game_state.towers), 1)
        self.assertTrue(
            all(position == game_state.path[0] for position in game_state.pending_enemies)
        )

    def test_each_spawn_has_independent_triangle_chance_and_double_health(self):
        with patch("Main.random.random", return_value=0.1):
            game_state = create_game_state()
        self.assertEqual(game_state.enemies[0].enemy_type, "triangle")
        self.assertEqual(game_state.enemies[0].health, 12)

        with patch("Main.random.random", side_effect=[0.9, 0.2]):
            game_state = create_game_state()
            update_game(game_state, 0.75)

        self.assertEqual(game_state.enemies[0].enemy_type, "normal")
        spawned_enemy = game_state.enemies[1]
        self.assertEqual(spawned_enemy.enemy_type, "triangle")
        self.assertEqual(spawned_enemy.health, 12)

    def test_spiked_enemy_has_ten_times_health_and_one_in_ten_chance(self):
        with patch("Main.random.random", return_value=0.099):
            game_state = create_game_state()

        enemy = game_state.enemies[0]
        self.assertEqual(enemy.enemy_type, "spiked")
        self.assertEqual(enemy.health, 60)

    def test_camo_enemy_has_a_random_spawn_chance(self):
        with patch("Main.random.random", return_value=0.5):
            game_state = create_game_state()

        enemy = game_state.enemies[0]
        self.assertEqual(enemy.enemy_type, "camo")
        self.assertEqual(enemy.health, 6)

    def test_campaign_enemy_health_increases_by_one_each_wave(self):
        with patch("Main.random.random", return_value=0.9):
            wave_one_enemy = _create_enemy((0, 0), wave_number=1)
            wave_two_enemy = _create_enemy((0, 0), wave_number=2)

        self.assertEqual(wave_one_enemy.health, 6)
        self.assertEqual(wave_two_enemy.health, 7)

    def test_hard_mode_doubles_health_for_every_enemy_type(self):
        cases = (
            (0.05, "spiked", 120),
            (0.2, "triangle", 24),
            (0.5, "camo", 12),
            (0.9, "normal", 12),
        )
        for roll, enemy_type, expected_health in cases:
            with self.subTest(enemy_type=enemy_type):
                with patch("Main.random.random", return_value=roll):
                    enemy = _create_enemy((0, 0), health_multiplier=2)

                self.assertEqual(enemy.enemy_type, enemy_type)
                self.assertEqual(enemy.health, expected_health)

    def test_last_enemy_spawned_is_always_spiked(self):
        game_state = GameState()
        game_state.pending_enemies = [game_state.path[0]]

        with patch("Main.random.random", return_value=0.9) as random_roll:
            update_game(game_state, 0.75)

        enemy = game_state.enemies[0]
        self.assertEqual(enemy.enemy_type, "spiked")
        self.assertEqual(enemy.health, 60)
        random_roll.assert_not_called()

    def test_spiked_enemy_moves_at_half_speed(self):
        game_state = GameState()
        enemy = Enemy(game_state.path[0], health=60, enemy_type="spiked")
        game_state.enemies.append(enemy)

        update_game(game_state, 0.5)
        self.assertEqual(enemy.path_position, game_state.path[0])

        update_game(game_state, 0.5)
        self.assertEqual(enemy.path_position, game_state.path[1])

    def test_update_game_gradually_increases_enemy_density(self):
        with patch("Main.random.random", return_value=0.9):
            game_state = create_game_state()
        enemy = game_state.enemies[0]

        self.assertFalse(update_game(game_state, 0.25))
        self.assertEqual(enemy.path_position, game_state.path[0])

        self.assertFalse(update_game(game_state, 0.25))
        self.assertEqual(enemy.health, 4)
        self.assertEqual(enemy.path_position, game_state.path[1])
        self.assertEqual(len(game_state.enemies), 1)
        self.assertEqual(len(game_state.pending_enemies), 19)

        self.assertFalse(update_game(game_state, 0.25))
        self.assertEqual(len(game_state.enemies), 2)
        self.assertEqual(len(game_state.pending_enemies), 18)

        self.assertFalse(update_game(game_state, 0.72))
        self.assertEqual(len(game_state.pending_enemies), 18)

        self.assertFalse(update_game(game_state, 0.01))
        self.assertEqual(len(game_state.enemies), 3)
        self.assertEqual(len(game_state.pending_enemies), 17)

    def test_tower_damages_one_target_per_attack_tick(self):
        game_state = create_game_state()
        first_enemy = Enemy(game_state.path[0], health=6)
        second_enemy = Enemy(game_state.path[0], health=6)
        game_state.enemies = [first_enemy, second_enemy]
        game_state.pending_enemies = []

        update_game(game_state, 0.5)

        self.assertEqual(first_enemy.health, 4)
        self.assertEqual(second_enemy.health, 6)

    def test_only_scanner_tower_can_attack_camo_and_it_fires_slower(self):
        game_state = GameState()
        standard = Tower(
            (0, 0),
            range=3,
            damage=2,
            tower_type=STANDARD_TOWER,
        )
        scanner = Tower(
            (0, 0),
            range=3,
            damage=2,
            tower_type=SCANNER_TOWER,
        )
        sniper = Tower(
            (0, 0),
            range=float("inf"),
            damage=8,
            tower_type=SNIPER_TOWER,
        )
        enemy = Enemy(game_state.path[0], health=20, enemy_type="camo")
        game_state.towers = [standard, scanner]
        game_state.enemies.append(enemy)

        self.assertFalse(can_tower_target(standard, enemy))
        self.assertTrue(can_tower_target(scanner, enemy))
        self.assertFalse(can_tower_target(sniper, enemy))

        update_game(game_state, 0.5)
        self.assertEqual(enemy.health, 20)
        self.assertEqual(game_state.projectiles, [])

        update_game(game_state, 0.1)
        self.assertEqual(enemy.health, 18)
        self.assertEqual(len(game_state.projectiles), 1)

    def test_sniper_waits_two_seconds_between_attacks(self):
        game_state = GameState()
        sniper = Tower(
            (0, 0),
            range=float("inf"),
            damage=8,
            tower_type=SNIPER_TOWER,
        )
        enemy = Enemy(game_state.path[0], health=20)
        game_state.towers.append(sniper)
        game_state.enemies.append(enemy)

        for _ in range(3):
            update_game(game_state, 0.5)

        self.assertEqual(enemy.health, 20)
        update_game(game_state, 0.5)
        self.assertEqual(enemy.health, 12)

    def test_tower_attack_creates_and_expires_projectile(self):
        game_state = GameState()
        tower = Tower((0, 0), range=2, damage=2)
        enemy = Enemy(game_state.path[0], health=6)
        game_state.towers.append(tower)
        game_state.enemies.append(enemy)
        target_position = enemy.path_position

        update_game(game_state, 0.5)

        self.assertEqual(len(game_state.projectiles), 1)
        projectile = game_state.projectiles[0]
        self.assertEqual(projectile.start_position, tower.grid_position)
        self.assertEqual(projectile.target_position, target_position)
        self.assertEqual(enemy.health, 4)

        update_game(game_state, projectile.duration)

        self.assertEqual(game_state.projectiles, [])

    def test_clearing_a_wave_enters_intermission(self):
        game_state = GameState()

        self.assertTrue(update_game(game_state, 0))
        self.assertEqual(game_state.status, "intermission")

    def test_next_wave_preserves_progress_and_increases_enemy_count(self):
        game_state = create_game_state()
        original_towers = list(game_state.towers)
        game_state.bandwidth = 75
        game_state.server_integrity = 2
        game_state.enemies.clear()
        game_state.pending_enemies.clear()
        update_game(game_state, 0)

        with patch("Main.random.random", return_value=0.9):
            self.assertTrue(start_next_wave(game_state))

        self.assertEqual(game_state.wave_number, 2)
        self.assertEqual(game_state.wave_enemy_count, WAVE_ENEMY_COUNTS[1])
        self.assertEqual(len(game_state.enemies) + len(game_state.pending_enemies), 24)
        self.assertEqual(game_state.enemies[0].health, 7)
        self.assertEqual(game_state.towers, original_towers)
        self.assertEqual(game_state.bandwidth, 75)
        self.assertEqual(game_state.server_integrity, 2)

        game_state.towers.clear()
        game_state.spawn_timer = 0.75
        with patch("Main.random.random", return_value=0.9):
            update_game(game_state, 0)
        self.assertEqual(
            [enemy.health for enemy in game_state.enemies],
            [7, 7],
        )

    def test_final_wave_sets_victory_state(self):
        game_state = GameState()
        game_state.wave_number = TOTAL_WAVES
        game_state.wave_enemy_count = WAVE_ENEMY_COUNTS[-1]

        self.assertTrue(update_game(game_state, 0))
        self.assertEqual(game_state.status, "won")
        self.assertTrue(game_state.hard_mode_unlocked)

    def test_hard_mode_spawns_endlessly_with_randomized_intervals(self):
        with (
            patch("Main.random.uniform", return_value=0.25) as interval_roll,
            patch("Main.random.random", return_value=0.9),
        ):
            game_state = create_game_state(hard_mode=True)
            self.assertTrue(game_state.hard_mode)
            self.assertTrue(game_state.hard_mode_unlocked)
            self.assertEqual(game_state.pending_enemies, [])

            update_game(game_state, 0.25)
            update_game(game_state, 0.25)
            update_game(game_state, 0.25)

        self.assertEqual(len(game_state.enemies), 3)
        self.assertEqual(game_state.status, "running")
        self.assertEqual(interval_roll.call_count, 4)
        self.assertTrue(all(enemy.health <= 12 for enemy in game_state.enemies))

    def test_hard_mode_button_starts_hard_mode(self):
        game_state = create_game_state()
        game_state.status = "won"
        game_state.hard_mode_unlocked = True
        screen = pygame.Surface((900, 740))

        action = handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(450, 467),
            ),
            game_state,
            screen,
        )

        self.assertEqual(action, "hard_mode")

    def test_space_starts_the_next_wave(self):
        game_state = create_game_state()
        game_state.status = "intermission"
        screen = pygame.Surface((900, 740))

        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
            game_state,
            screen,
        )

        self.assertEqual(game_state.wave_number, 2)
        self.assertEqual(game_state.status, "running")

    def test_round_enemy_takes_three_tower_hits_to_defeat(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 2)
        enemy = Enemy((1, 0), 6)
        game_state.enemies.append(enemy)

        self.assertFalse(apply_damage(tower, enemy, game_state))
        self.assertEqual(enemy.health, 4)
        self.assertFalse(apply_damage(tower, enemy, game_state))
        self.assertEqual(enemy.health, 2)
        self.assertTrue(apply_damage(tower, enemy, game_state))
        self.assertEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)

    def test_server_reaching_zero_sets_loss_state(self):
        game_map = GameMap([(0, 0), (1, 0)], [], 2, 1)
        game_state = GameState(game_map, server_integrity=1)
        enemy = Enemy(game_state.path[0], health=10)
        game_state.enemies.append(enemy)

        self.assertTrue(update_game(game_state, 0.5))

        self.assertEqual(game_state.server_integrity, 0)
        self.assertEqual(game_state.status, "lost")
        self.assertNotIn(enemy, game_state.enemies)

    def test_advance_enemy_moves_to_next_path_tile(self):
        game_state = GameState()
        enemy = Enemy(game_state.path[0], 10)
        game_state.enemies.append(enemy)

        advance_enemy(enemy, game_state)

        self.assertEqual(enemy.path_position, game_state.path[1])
        self.assertIn(enemy, game_state.enemies)
        self.assertEqual(game_state.server_integrity, 100)

    def test_advance_enemy_removes_enemy_at_end_of_path(self):
        game_state = GameState()
        enemy = Enemy(game_state.path[-2], 10)
        game_state.enemies.append(enemy)

        advance_enemy(enemy, game_state)

        self.assertNotIn(enemy, game_state.enemies)
        self.assertEqual(game_state.server_integrity, 99)

    def test_calculate_distance_returns_grid_distance(self):
        self.assertEqual(calculate_distance((0, 0), (3, 4)), 5)

    def test_enemy_is_in_range_inside_tower_range(self):
        tower = Tower((0, 0), 5, 10)
        enemy = Enemy((3, 3), 10)

        self.assertTrue(enemy_is_in_range(tower, enemy))

    def test_enemy_is_in_range_includes_range_boundary(self):
        tower = Tower((0, 0), 5, 10)
        enemy = Enemy((3, 4), 10)

        self.assertTrue(enemy_is_in_range(tower, enemy))

    def test_enemy_is_not_in_range_outside_tower_range(self):
        tower = Tower((0, 0), 5, 10)
        enemy = Enemy((4, 4), 10)

        self.assertFalse(enemy_is_in_range(tower, enemy))

    def test_apply_damage_keeps_enemy_alive_when_health_remains(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 4)
        enemy = Enemy((1, 0), 10)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertFalse(defeated)
        self.assertEqual(enemy.health, 6)
        self.assertIn(enemy, game_state.enemies)
        self.assertEqual(game_state.bandwidth, 150)

    def test_apply_damage_removes_enemy_when_health_reaches_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 4)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)
        self.assertEqual(game_state.bandwidth, 160)

    def test_apply_damage_removes_enemy_when_health_drops_below_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 5)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertLessEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)
        self.assertEqual(game_state.bandwidth, 160)

    def test_check_server_status_reports_loss_at_zero_or_below(self):
        self.assertFalse(check_server_status(1))
        self.assertTrue(check_server_status(0))
        self.assertTrue(check_server_status(-1))


if __name__ == "__main__":
    test_runner = unittest.TextTestRunner(
        stream=sys.stdout,
        verbosity=0,
        resultclass=PassFailTestResult,
    )
    unittest.main(testRunner=test_runner)