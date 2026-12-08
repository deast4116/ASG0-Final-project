""" !!AI GENERATED TESTS!!"""
import unittest
import sys

import pygame

from Logic import (
    advance_enemy,
    apply_damage,
    can_place_tower,
    calculate_distance,
    check_server_status,
    enemy_is_in_range,
)
from Main import create_game_state, handle_input, update_game
from entities import Enemy, GameMap, GameState, Tower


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

    def test_player_can_select_and_place_tower(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        select_event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t)
        place_event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(87, 59),
        )

        handle_input(select_event, game_state, screen)
        handle_input(place_event, game_state, screen)

        self.assertEqual(len(game_state.towers), 2)
        self.assertEqual(game_state.towers[-1].grid_position, (0, 0))
        self.assertEqual(game_state.bandwidth, 75)
        self.assertFalse(game_state.tower_selected)

    def test_player_cannot_select_tower_without_enough_bandwidth(self):
        game_state = create_game_state()
        game_state.bandwidth = 24
        screen = pygame.Surface((900, 740))

        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t),
            game_state,
            screen,
        )
        handle_input(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(87, 59),
            ),
            game_state,
            screen,
        )

        self.assertEqual(len(game_state.towers), 1)
        self.assertEqual(game_state.bandwidth, 24)
        self.assertFalse(game_state.tower_selected)

    def test_player_cannot_place_tower_on_path_occupied_or_outside_map(self):
        game_state = create_game_state()
        screen = pygame.Surface((900, 740))
        handle_input(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_t),
            game_state,
            screen,
        )

        for position in ((87, 125), (153, 191), (10, 10)):
            handle_input(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=position,
                ),
                game_state,
                screen,
            )

        self.assertEqual(len(game_state.towers), 1)
        self.assertEqual(game_state.bandwidth, 100)
        self.assertTrue(game_state.tower_selected)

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
        self.assertEqual(game_state.server_integrity, 3)
        self.assertEqual(game_state.bandwidth, 100)
        self.assertEqual(len(game_state.enemies), 1)
        self.assertEqual(len(game_state.pending_enemies), 5)
        self.assertEqual(len(game_state.enemies) + len(game_state.pending_enemies), 6)
        self.assertEqual(len(game_state.towers), 1)

    def test_update_game_runs_tower_attack_and_enemy_movement(self):
        game_state = create_game_state()
        enemy = game_state.enemies[0]

        self.assertFalse(update_game(game_state, 0.25))
        self.assertEqual(enemy.path_position, game_state.path[0])

        self.assertFalse(update_game(game_state, 0.25))
        self.assertEqual(enemy.health, 4)
        self.assertEqual(enemy.path_position, game_state.path[1])

        round_finished = False
        for _ in range(12):
            if update_game(game_state, 0.5):
                round_finished = True
                break

        self.assertTrue(round_finished)
        self.assertEqual(game_state.enemies, [])
        self.assertEqual(game_state.status, "won")
        self.assertEqual(game_state.bandwidth, 160)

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
        self.assertEqual(game_state.bandwidth, 100)

    def test_apply_damage_removes_enemy_when_health_reaches_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 4)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)
        self.assertEqual(game_state.bandwidth, 110)

    def test_apply_damage_removes_enemy_when_health_drops_below_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 5)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertLessEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)
        self.assertEqual(game_state.bandwidth, 110)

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