"""Drawing helpers for the game screen."""

import pygame

from Logic import TOWER_COST


MARGIN = 24
HUD_HEIGHT = 94

BACKGROUND = (0, 0, 0)
GRID_LINE = (36, 36, 36)
PATH_COLOR = (145, 145, 145)
TOWER_COLOR = (50, 150, 255)
ENEMY_COLOR = (255, 60, 60)
SERVER_COLOR = (60, 100, 255)
TEXT_COLOR = (230, 230, 230)


def _tile_center(grid_position, left, top, tile_size):
    x, y = grid_position
    return (
        left + x * tile_size + tile_size // 2,
        top + y * tile_size + tile_size // 2,
    )


def _board_geometry(screen_size, game_map):
    screen_width, screen_height = screen_size
    tile_size = max(
        1,
        min(
            (screen_width - 2 * MARGIN) // game_map.width,
            (screen_height - HUD_HEIGHT - 2 * MARGIN) // game_map.height,
        ),
    )
    board_width = tile_size * game_map.width
    board_height = tile_size * game_map.height
    left = (screen_width - board_width) // 2
    top = (screen_height - HUD_HEIGHT - board_height) // 2
    return left, top, tile_size


def grid_position_from_pixel(pixel_position, screen_size, game_map):
    """Return the grid tile at a screen position, or None if it is outside the board."""
    left, top, tile_size = _board_geometry(screen_size, game_map)
    pixel_x, pixel_y = pixel_position
    board_right = left + game_map.width * tile_size
    board_bottom = top + game_map.height * tile_size

    if not (left <= pixel_x < board_right and top <= pixel_y < board_bottom):
        return None

    return (
        (pixel_x - left) // tile_size,
        (pixel_y - top) // tile_size,
    )


def draw_game(screen, game_state):
    """Draw the map, path, server, towers, enemies, and status text."""
    screen_width, screen_height = screen.get_size()
    game_map = game_state.map
    left, top, tile_size = _board_geometry(screen.get_size(), game_map)

    screen.fill(BACKGROUND)
    for y in range(game_map.height):
        for x in range(game_map.width):
            rect = pygame.Rect(
                left + x * tile_size,
                top + y * tile_size,
                tile_size,
                tile_size,
            )
            pygame.draw.rect(screen, GRID_LINE, rect, 1)

    path_points = [
        _tile_center(tile, left, top, tile_size)
        for tile in game_map.path
    ]
    if len(path_points) > 1:
        pygame.draw.lines(
            screen,
            PATH_COLOR,
            False,
            path_points,
            max(1, int(tile_size * 0.56)),
        )
    for point in path_points:
        pygame.draw.circle(
            screen,
            PATH_COLOR,
            point,
            max(1, int(tile_size * 0.28)),
        )

    if game_map.path:
        server_center = _tile_center(game_map.path[-1], left, top, tile_size)
        server_size = max(8, int(tile_size * 0.5))
        server_rect = pygame.Rect(0, 0, server_size, server_size)
        server_rect.center = server_center
        pygame.draw.rect(screen, SERVER_COLOR, server_rect)

    for tower in game_state.towers:
        center = _tile_center(tower.grid_position, left, top, tile_size)
        size = max(8, int(tile_size * 0.42))
        tower_rect = pygame.Rect(0, 0, size, size)
        tower_rect.center = center
        pygame.draw.rect(screen, TOWER_COLOR, tower_rect)

    for enemy in game_state.enemies:
        center = _tile_center(enemy.path_position, left, top, tile_size)
        radius = max(5, int(tile_size * 0.2))
        pygame.draw.circle(screen, ENEMY_COLOR, center, radius)

    hud_top = screen_height - HUD_HEIGHT
    pygame.draw.line(screen, GRID_LINE, (0, hud_top), (screen_width, hud_top), 1)
    font = pygame.font.Font(None, 26)
    status_text = (
        f"Bandwidth: {game_state.bandwidth}     "
        f"Server: {game_state.server_integrity}     "
        f"Enemies: {len(game_state.enemies)}     "
        f"Towers: {len(game_state.towers)}"
    )
    instructions = (
        "Tower selected: click an open tile to place (Esc cancels)"
        if game_state.tower_selected
        else f"Press T to select a tower ({TOWER_COST} BW), then click an open tile"
    )
    instruction_font = pygame.font.Font(None, 22)
    screen.blit(font.render(status_text, True, TEXT_COLOR), (MARGIN, hud_top + 12))
    screen.blit(
        instruction_font.render(instructions, True, TEXT_COLOR),
        (MARGIN, hud_top + 53),
    )
