""" !!AI GENERATED TESTS!!"""
import unittest
import sys

from Logic import (
    advance_enemy,
    apply_damage,
    calculate_distance,
    check_server_status,
    enemy_is_in_range,
)
from Main import create_game_state, update_game
from entities import Enemy, GameState, Tower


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
    def test_create_game_state_includes_map_path_enemies_and_towers(self):
        game_state = create_game_state()

        self.assertIsNotNone(game_state.map)
        self.assertEqual(game_state.path, game_state.map.path)
        self.assertEqual(game_state.server_integrity, 100)
        self.assertEqual(len(game_state.enemies), 1)
        self.assertEqual(len(game_state.towers), 1)

    def test_update_game_runs_tower_attack_and_enemy_movement(self):
        game_state = create_game_state()
        enemy = game_state.enemies[0]

        self.assertFalse(update_game(game_state, 0.5))
        self.assertEqual(enemy.path_position, game_state.path[0])

        self.assertFalse(update_game(game_state, 0.5))
        self.assertEqual(enemy.health, 2)
        self.assertEqual(enemy.path_position, game_state.path[1])

        self.assertFalse(update_game(game_state, 1.0))
        self.assertEqual(game_state.enemies, [])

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

    def test_apply_damage_removes_enemy_when_health_reaches_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 4)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)

    def test_apply_damage_removes_enemy_when_health_drops_below_zero(self):
        game_state = GameState()
        tower = Tower((0, 0), 5, 5)
        enemy = Enemy((1, 0), 4)
        game_state.enemies.append(enemy)

        defeated = apply_damage(tower, enemy, game_state)

        self.assertTrue(defeated)
        self.assertLessEqual(enemy.health, 0)
        self.assertNotIn(enemy, game_state.enemies)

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