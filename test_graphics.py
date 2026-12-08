import unittest

import pygame

from Main import create_game_state
from graphics import draw_game


class GraphicsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def test_draw_game_renders_current_state(self):
        screen = pygame.Surface((900, 740))

        draw_game(screen, create_game_state())

        self.assertEqual(screen.get_size(), (900, 740))


if __name__ == "__main__":
    unittest.main()
