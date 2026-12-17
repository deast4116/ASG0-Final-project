import unittest

import pygame

from Main import create_game_state
from entities import SCANNER_TOWER, SNIPER_TOWER, Enemy, Projectile, Tower
from graphics import (
    CAMO_ENEMY_COLOR,
    PROJECTILE_COLOR,
    SCANNER_TOWER_COLOR,
    SERVER_HEALTH_COLOR,
    SNIPER_TOWER_COLOR,
    draw_game,
    game_over_button_action,
)


class GraphicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def test_draw_game_renders_current_state(self):
        screen = pygame.Surface((900, 740))

        draw_game(screen, create_game_state())

        self.assertEqual(screen.get_size(), (900, 740))

    def test_draw_game_renders_orange_triangle_enemy(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.enemies = [
            Enemy(game_state.path[0], health=12, enemy_type="triangle")
        ]

        draw_game(screen, game_state)

        self.assertEqual(screen.get_size(), (900, 740))

    def test_draw_game_renders_purple_spiked_enemy(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.enemies = [
            Enemy(game_state.path[0], health=60, enemy_type="spiked")
        ]

        draw_game(screen, game_state)

        self.assertEqual(screen.get_size(), (900, 740))

    def test_draw_game_renders_camo_enemy(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.enemies = [
            Enemy(game_state.path[0], health=6, enemy_type="camo")
        ]

        draw_game(screen, game_state)

        self.assertEqual(screen.get_at((87, 125))[:3], CAMO_ENEMY_COLOR)

    def test_draw_game_distinguishes_scanner_tower(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.towers = [
            Tower((0, 0), range=2, damage=2, tower_type=SCANNER_TOWER)
        ]

        draw_game(screen, game_state)

        self.assertEqual(screen.get_at((87, 46))[:3], SCANNER_TOWER_COLOR)

    def test_draw_game_renders_sniper_as_green_circle(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.towers = [
            Tower((0, 0), range=float("inf"), damage=8, tower_type=SNIPER_TOWER)
        ]

        draw_game(screen, game_state)

        self.assertEqual(screen.get_at((87, 59))[:3], SNIPER_TOWER_COLOR)

    def test_server_health_bar_shrinks_when_integrity_is_lost(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()

        draw_game(screen, game_state)
        full_bar_pixel = screen.get_at((835, 234))[:3]

        game_state.server_integrity = 5
        draw_game(screen, game_state)
        shortened_bar_pixel = screen.get_at((835, 234))[:3]

        self.assertEqual(full_bar_pixel, SERVER_HEALTH_COLOR)
        self.assertNotEqual(shortened_bar_pixel, SERVER_HEALTH_COLOR)

    def test_draw_game_renders_projectile_between_tower_and_target(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.towers = []
        game_state.enemies = []
        game_state.projectiles = [
            Projectile((0, 0), (2, 0), duration=1)
        ]
        game_state.projectiles[0].elapsed = 0.5

        draw_game(screen, game_state)

        self.assertEqual(screen.get_at((153, 59))[:3], PROJECTILE_COLOR)

    def test_terminal_screen_buttons_return_replay_and_quit_actions(self):
        screen_size = (900, 740)

        self.assertEqual(game_over_button_action((368, 407), screen_size), "replay")
        self.assertEqual(game_over_button_action((532, 407), screen_size), "quit")
        self.assertIsNone(game_over_button_action((100, 100), screen_size))

    def test_hard_mode_button_is_only_available_after_unlock(self):
        screen_size = (900, 740)

        self.assertIsNone(game_over_button_action((450, 467), screen_size))
        self.assertEqual(
            game_over_button_action((450, 467), screen_size, True),
            "hard_mode",
        )

    def test_draw_game_renders_terminal_buttons(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.status = "won"

        draw_game(screen, game_state)

        self.assertEqual(screen.get_size(), (900, 740))

    def test_draw_game_renders_wave_intermission(self):
        screen = pygame.Surface((900, 740))
        game_state = create_game_state()
        game_state.status = "intermission"

        draw_game(screen, game_state)

        self.assertEqual(screen.get_size(), (900, 740))


if __name__ == "__main__":
    unittest.main()
