"""Drawing helpers for the game screen."""

from math import cos, hypot, pi, sin

import pygame

from Logic import SCANNER_TOWER_COST, SNIPER_TOWER_COST, TOWER_COST
from entities import SCANNER_TOWER, SNIPER_TOWER


MARGIN = 24
HUD_HEIGHT = 94

BACKGROUND = (0, 0, 0)
GRID_LINE = (36, 36, 36)
PATH_COLOR = (145, 145, 145)
TOWER_COLOR = (50, 150, 255)
SCANNER_TOWER_COLOR = (80, 220, 165)
SNIPER_TOWER_COLOR = (50, 220, 80)
POWER_MARKER_COLOR = (45, 145, 255)
SERVER_HEALTH_COLOR = (65, 220, 90)
SERVER_HEALTH_BACKGROUND = (75, 35, 35)
PROJECTILE_COLOR = (190, 245, 255)
PROJECTILE_TRAIL_COLOR = (55, 170, 230)
ENEMY_COLOR = (255, 60, 60)
TRIANGLE_ENEMY_COLOR = (255, 165, 0)
SPIKED_ENEMY_COLOR = (150, 65, 210)
CAMO_ENEMY_COLOR = (145, 170, 105)
SERVER_COLOR = (60, 100, 255)
TEXT_COLOR = (230, 230, 230)
WIN_COLOR = (80, 220, 100)
LOSS_COLOR = (255, 60, 60)
REPLAY_BUTTON_COLOR = (45, 135, 70)
QUIT_BUTTON_COLOR = (165, 50, 50)
BUTTON_WIDTH = 140
BUTTON_HEIGHT = 48
BUTTON_GAP = 24


def _tile_center(grid_position, left, top, tile_size):
    x, y = grid_position
    return (
        left + x * tile_size + tile_size // 2,
        top + y * tile_size + tile_size // 2,
    )


def _draw_power_marker(screen, center, tile_size):
    line_height = max(8, int(tile_size * 0.24))
    line_offset = max(2, line_height // 4)
    line_width = max(2, tile_size // 32)
    for offset in (-line_offset, line_offset):
        pygame.draw.line(
            screen,
            POWER_MARKER_COLOR,
            (center[0] + offset, center[1] - line_height // 2),
            (center[0] + offset, center[1] + line_height // 2),
            line_width,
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


def _terminal_button_rects(screen_size):
    screen_width, screen_height = screen_size
    center_x = screen_width // 2
    center_y = (screen_height - HUD_HEIGHT) // 2
    button_y = center_y + 60
    return {
        "replay": pygame.Rect(
            center_x - BUTTON_GAP // 2 - BUTTON_WIDTH,
            button_y,
            BUTTON_WIDTH,
            BUTTON_HEIGHT,
        ),
        "quit": pygame.Rect(
            center_x + BUTTON_GAP // 2,
            button_y,
            BUTTON_WIDTH,
            BUTTON_HEIGHT,
        ),
    }


def _hard_mode_button_rect(screen_size):
    screen_width, screen_height = screen_size
    button_y = (screen_height - HUD_HEIGHT) // 2 + 60 + BUTTON_HEIGHT + 12
    return pygame.Rect(
        screen_width // 2 - BUTTON_WIDTH // 2,
        button_y,
        BUTTON_WIDTH,
        BUTTON_HEIGHT,
    )


def game_over_button_action(pixel_position, screen_size, hard_mode_unlocked=False):
    """Return the action for a clicked terminal-screen button."""
    if (
        hard_mode_unlocked
        and _hard_mode_button_rect(screen_size).collidepoint(pixel_position)
    ):
        return "hard_mode"

    for action, button_rect in _terminal_button_rects(screen_size).items():
        if button_rect.collidepoint(pixel_position):
            return action
    return None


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

    occupied_tiles = {tower.grid_position for tower in game_state.towers}
    for grid_position in game_map.buildable_tiles:
        if grid_position not in occupied_tiles:
            _draw_power_marker(
                screen,
                _tile_center(grid_position, left, top, tile_size),
                tile_size,
            )

    if game_map.path:
        server_center = _tile_center(game_map.path[-1], left, top, tile_size)
        server_size = max(8, int(tile_size * 0.5))
        server_rect = pygame.Rect(0, 0, server_size, server_size)
        server_rect.center = server_center
        pygame.draw.rect(screen, SERVER_COLOR, server_rect)

        health_ratio = 0
        if game_state.max_server_integrity > 0:
            health_ratio = max(
                0,
                min(
                    game_state.server_integrity / game_state.max_server_integrity,
                    1,
                ),
            )
        bar_width = max(16, int(tile_size * 0.72))
        bar_height = max(4, int(tile_size * 0.09))
        health_bar = pygame.Rect(0, 0, bar_width, bar_height)
        health_bar.midbottom = (
            server_center[0],
            server_center[1] - server_size // 2 - 4,
        )
        pygame.draw.rect(screen, SERVER_HEALTH_BACKGROUND, health_bar)
        fill_width = round((bar_width - 2) * health_ratio)
        if fill_width:
            fill_rect = pygame.Rect(
                health_bar.left + 1,
                health_bar.top + 1,
                fill_width,
                health_bar.height - 2,
            )
            pygame.draw.rect(screen, SERVER_HEALTH_COLOR, fill_rect)
        pygame.draw.rect(screen, GRID_LINE, health_bar, 1)

    if game_state.selected_tower is not None:
        tower_center = _tile_center(
            game_state.selected_tower.grid_position,
            left,
            top,
            tile_size,
        )
        board_width = tile_size * game_map.width
        board_height = tile_size * game_map.height
        local_center = (tower_center[0] - left, tower_center[1] - top)
        if game_state.selected_tower.range == float("inf"):
            radius = max(
                hypot(local_center[0] - corner_x, local_center[1] - corner_y)
                for corner_x, corner_y in (
                    (0, 0),
                    (board_width, 0),
                    (0, board_height),
                    (board_width, board_height),
                )
            )
        else:
            radius = round(game_state.selected_tower.range * tile_size)

        range_overlay = pygame.Surface(
            (board_width, board_height),
            pygame.SRCALPHA,
        )
        pygame.draw.circle(
            range_overlay,
            (100, 180, 255, 42),
            local_center,
            radius,
        )
        pygame.draw.circle(
            range_overlay,
            (130, 205, 255, 150),
            local_center,
            radius,
            2,
        )
        screen.blit(range_overlay, (left, top))

    for tower in game_state.towers:
        center = _tile_center(tower.grid_position, left, top, tile_size)
        size = max(8, int(tile_size * 0.42))
        if tower.tower_type == SNIPER_TOWER:
            pygame.draw.circle(screen, SNIPER_TOWER_COLOR, center, size // 2)
        elif tower.tower_type == SCANNER_TOWER:
            radius = size // 2
            pygame.draw.circle(screen, SCANNER_TOWER_COLOR, center, radius)
            pygame.draw.circle(screen, TOWER_COLOR, center, max(3, size // 4))
        else:
            tower_rect = pygame.Rect(0, 0, size, size)
            tower_rect.center = center
            pygame.draw.rect(screen, TOWER_COLOR, tower_rect)

    for enemy in game_state.enemies:
        """ Got stuck and asked ai for help here"""
        center = _tile_center(enemy.path_position, left, top, tile_size)
        radius = max(5, int(tile_size * 0.2))
        if enemy.enemy_type == "spiked":
            points = []
            for point_index in range(16):
                angle = -pi / 2 + point_index * pi / 8
                point_radius = radius if point_index % 2 == 0 else radius * 0.5
                points.append(
                    (
                        round(center[0] + cos(angle) * point_radius),
                        round(center[1] + sin(angle) * point_radius),
                    )
                )
            pygame.draw.polygon(screen, SPIKED_ENEMY_COLOR, points)
        elif enemy.enemy_type == "triangle":
            points = [
                (center[0], center[1] - radius),
                (center[0] - radius, center[1] + radius),
                (center[0] + radius, center[1] + radius),
            ]
            pygame.draw.polygon(screen, TRIANGLE_ENEMY_COLOR, points)
        elif enemy.enemy_type == "camo":
            points = [
                (center[0], center[1] - radius),
                (center[0] + radius, center[1]),
                (center[0], center[1] + radius),
                (center[0] - radius, center[1]),
            ]
            pygame.draw.polygon(screen, CAMO_ENEMY_COLOR, points)
        else:
            pygame.draw.circle(screen, ENEMY_COLOR, center, radius)

    for projectile in game_state.projectiles:
        start = _tile_center(projectile.start_position, left, top, tile_size)
        target = _tile_center(projectile.target_position, left, top, tile_size)
        progress = min(projectile.elapsed / projectile.duration, 1)
        current = (
            round(start[0] + (target[0] - start[0]) * progress),
            round(start[1] + (target[1] - start[1]) * progress),
        )
        distance = hypot(target[0] - start[0], target[1] - start[1])
        if distance:
            trail_length = min(10, distance * progress)
            trail_start = (
                round(current[0] - (target[0] - start[0]) / distance * trail_length),
                round(current[1] - (target[1] - start[1]) / distance * trail_length),
            )
            pygame.draw.line(
                screen,
                PROJECTILE_TRAIL_COLOR,
                trail_start,
                current,
                3,
            )
        pygame.draw.circle(screen, PROJECTILE_TRAIL_COLOR, current, 5)
        pygame.draw.circle(screen, PROJECTILE_COLOR, current, 2)

    if game_state.status in ("won", "lost", "intermission"):
        if game_state.status == "intermission":
            message = f"WAVE {game_state.wave_number} COMPLETE"
            message_color = WIN_COLOR
        elif game_state.status == "won":
            message = "ALL WAVES CLEARED"
            message_color = WIN_COLOR
        elif game_state.hard_mode:
            message = "HARD MODE OVER"
            message_color = LOSS_COLOR
        else:
            message = "SERVER LOST"
            message_color = LOSS_COLOR
        message_surface = pygame.font.Font(None, 52).render(
            message,
            True,
            message_color,
        )
        message_rect = message_surface.get_rect(
            center=(screen_width // 2, (screen_height - HUD_HEIGHT) // 2)
        )
        pygame.draw.rect(screen, BACKGROUND, message_rect.inflate(24, 18))
        screen.blit(message_surface, message_rect)

        if game_state.status in ("won", "lost"):
            buttons = _terminal_button_rects(screen.get_size())
            button_labels = {"replay": "Replay", "quit": "Quit"}
            button_colors = {
                "replay": REPLAY_BUTTON_COLOR,
                "quit": QUIT_BUTTON_COLOR,
            }
            if game_state.hard_mode_unlocked:
                buttons["hard_mode"] = _hard_mode_button_rect(screen.get_size())
                button_labels["hard_mode"] = (
                    "Retry Hard" if game_state.hard_mode else "Hard Mode"
                )
                button_colors["hard_mode"] = (105, 65, 155)
            button_font = pygame.font.Font(None, 28)
            for action, button_rect in buttons.items():
                pygame.draw.rect(screen, button_colors[action], button_rect)
                label = button_font.render(button_labels[action], True, TEXT_COLOR)
                screen.blit(label, label.get_rect(center=button_rect.center))

    hud_top = screen_height - HUD_HEIGHT
    pygame.draw.line(screen, GRID_LINE, (0, hud_top), (screen_width, hud_top), 1)
    font = pygame.font.Font(None, 26)
    status_text = (
        (
            "HARD MODE (ENDLESS)     "
            if game_state.hard_mode
            else f"Wave: {game_state.wave_number}/{game_state.total_waves}     "
        )
        + f"Bandwidth: {game_state.bandwidth}     "
        + (
            f"Server: {game_state.server_integrity}/"
            f"{game_state.max_server_integrity}"
        )
    )
    if game_state.status in ("won", "lost"):
        if game_state.hard_mode_unlocked:
            instructions = "Replay, Hard Mode, or Quit"
        else:
            instructions = "Click Replay to start again or Quit to close"
    elif game_state.status == "intermission":
        if game_state.tower_selected:
            tower_name = (
                "Scanner tower"
                if game_state.selected_tower_type == SCANNER_TOWER
                else "Standard tower"
            )
            instructions = (
                f"{tower_name} selected: click to place | Space: Next wave"
            )
        else:
            instructions = "Space: Next wave | T/C/S select tower | click to place"
    elif game_state.tower_selected:
        tower_name = (
            "Scanner tower"
            if game_state.selected_tower_type == SCANNER_TOWER
            else "Standard tower"
        )
        instructions = f"{tower_name} selected: click an open tile (Esc cancels)"
    else:
        instructions = (
            f"T: Standard {TOWER_COST} BW | C: Scanner {SCANNER_TOWER_COST} BW "
            f"| S: Sniper {SNIPER_TOWER_COST} BW (global, slow)"
        )
    instruction_font = pygame.font.Font(None, 22)
    screen.blit(font.render(status_text, True, TEXT_COLOR), (MARGIN, hud_top + 12))
    screen.blit(
        instruction_font.render(instructions, True, TEXT_COLOR),
        (MARGIN, hud_top + 53),
    )
