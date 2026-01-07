import pygame
import sys
import random
import math
from copy import deepcopy
from collections import defaultdict
from battleship_ai import BattleshipAI

pygame.init()

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 700
GRID_SIZE = 10
CELL_SIZE = 50
GRID_PADDING = 50
FPS = 60
MAX_MOVES = 50

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 119, 190)
LIGHT_BLUE = (100, 180, 230)
RED = (220, 50, 50)
GREEN = (50, 200, 50)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
PURPLE = (147, 51, 234)
CYAN = (34, 211, 238)
DARK_BLUE = (30, 58, 138)
LIGHT_GRAY = (200, 200, 200)
TRANSPARENT_WHITE = (255, 255, 255, 180)

SHIPS = [
    ('Carrier', 5),
    ('Battleship', 4),
    ('Cruiser', 3),
    ('Submarine', 3),
    ('Destroyer', 2)
]


class Board:
    def __init__(self, x_offset, y_offset):
        self.x_offset = x_offset
        self.y_offset = y_offset
        self.grid = [[0 for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        self.ships = []
        self.hits = set()
        self.misses = set()
        self.total_ship_cells = 0
    
    def draw(self, screen, show_ships=True):
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                x = self.x_offset + col * CELL_SIZE
                y = self.y_offset + row * CELL_SIZE
                
                pygame.draw.rect(screen, LIGHT_BLUE, (x, y, CELL_SIZE, CELL_SIZE))
                pygame.draw.rect(screen, DARK_GRAY, (x, y, CELL_SIZE, CELL_SIZE), 1)
                
                if show_ships and self.grid[row][col] == 1:
                    pygame.draw.rect(screen, GRAY, (x + 2, y + 2, CELL_SIZE - 4, CELL_SIZE - 4))
                
                if (row, col) in self.hits:
                    pygame.draw.circle(screen, RED, (x + CELL_SIZE // 2, y + CELL_SIZE // 2), CELL_SIZE // 3)
                    pygame.draw.line(screen, WHITE, (x + 10, y + 10), (x + CELL_SIZE - 10, y + CELL_SIZE - 10), 3)
                    pygame.draw.line(screen, WHITE, (x + CELL_SIZE - 10, y + 10), (x + 10, y + CELL_SIZE - 10), 3)
                
                if (row, col) in self.misses:
                    pygame.draw.circle(screen, WHITE, (x + CELL_SIZE // 2, y + CELL_SIZE // 2), 5)
    
    def draw_labels(self, screen, font):
        for col in range(GRID_SIZE):
            x = self.x_offset + col * CELL_SIZE + CELL_SIZE // 2
            y = self.y_offset - 25
            label = font.render(chr(65 + col), True, BLACK)
            label_rect = label.get_rect(center=(x, y))
            screen.blit(label, label_rect)
        
        for row in range(GRID_SIZE):
            x = self.x_offset - 25
            y = self.y_offset + row * CELL_SIZE + CELL_SIZE // 2
            label = font.render(str(row + 1), True, BLACK)
            label_rect = label.get_rect(center=(x, y))
            screen.blit(label, label_rect)
    
    def get_cell_from_pos(self, mouse_pos):
        x, y = mouse_pos
        col = (x - self.x_offset) // CELL_SIZE
        row = (y - self.y_offset) // CELL_SIZE
        
        if 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE:
            return (row, col)
        return None
    
    def place_ship(self, row, col, length, horizontal=True):
        if horizontal:
            if col + length > GRID_SIZE:
                return False
            for c in range(col, col + length):
                if self.grid[row][c] != 0:
                    return False
            for c in range(col, col + length):
                self.grid[row][c] = 1
            self.total_ship_cells += length
        else:
            if row + length > GRID_SIZE:
                return False
            for r in range(row, row + length):
                if self.grid[r][col] != 0:
                    return False
            for r in range(row, row + length):
                self.grid[r][col] = 1
            self.total_ship_cells += length
        return True
    
    def can_place_ship(self, row, col, length, horizontal=True):
        if horizontal:
            if col + length > GRID_SIZE:
                return False
            for c in range(col, col + length):
                if self.grid[row][c] != 0:
                    return False
        else:
            if row + length > GRID_SIZE:
                return False
            for r in range(row, row + length):
                if self.grid[r][col] != 0:
                    return False
        return True
    
    def is_defeated(self):
        return len(self.hits) == self.total_ship_cells
    
    def attack(self, row, col):
        if (row, col) in self.hits or (row, col) in self.misses:
            return None
        
        if self.grid[row][col] == 1:
            self.hits.add((row, col))
            return 'hit'
        else:
            self.misses.add((row, col))
            return 'miss'


class BattleshipGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Battleship Game")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        
        self.player_board = Board(GRID_PADDING, GRID_PADDING + 50)
        self.enemy_board = Board(WINDOW_WIDTH - GRID_PADDING - GRID_SIZE * CELL_SIZE, GRID_PADDING + 50)
        
        self.game_state = 'menu'
        self.current_player = 'player'
        self.message = "Place your ships!"
        
        self.current_ship_index = 0
        self.ship_horizontal = True
        self.preview_cell = None
        
        self.ai_moves_left = MAX_MOVES
        self.player_moves = 0
        
        self.ai_agent = BattleshipAI(grid_size=GRID_SIZE, ships=SHIPS, num_particles=100)
        
        self.ai_hit_rate = 0.0
        self.player_hit_rate = 0.0
        self.show_heatmap = False
        
        self.last_hit_animation = 0
        self.animation_duration = 500
        
        self.start_button = pygame.Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT // 2, 200, 50)
        self.rotate_button = pygame.Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT - 80, 200, 40)
        self.restart_button = pygame.Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT // 2 + 100, 200, 50)
        self.heatmap_button = pygame.Rect(20, WINDOW_HEIGHT - 60, 150, 40)
        
    def draw_ui(self):
        if self.game_state == 'menu':
            self.draw_menu()
            return
        
        if self.game_state == 'game_over':
            self.draw_game_over()
            return
        
        title = self.font.render("BATTLESHIP AI", True, DARK_BLUE)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, 30))
        self.screen.blit(title, title_rect)
        
        self.draw_board_title("Your Fleet", self.player_board.x_offset + GRID_SIZE * CELL_SIZE // 2, 
                             self.player_board.y_offset - 35, GREEN)
        self.draw_board_title("Enemy Waters", self.enemy_board.x_offset + GRID_SIZE * CELL_SIZE // 2, 
                             self.enemy_board.y_offset - 35, RED)
        
        self.draw_message_box()
        
        if self.game_state == 'playing':
            self.draw_statistics_panel()
            self.draw_ai_mode_indicator()
            
            color = PURPLE if self.show_heatmap else GRAY
            pygame.draw.rect(self.screen, color, self.heatmap_button)
            pygame.draw.rect(self.screen, BLACK, self.heatmap_button, 2)
            heatmap_text = self.small_font.render("Heatmap (H)", True, WHITE)
            heatmap_rect = heatmap_text.get_rect(center=self.heatmap_button.center)
            self.screen.blit(heatmap_text, heatmap_rect)
        
        if self.game_state == 'setup':
            if self.current_ship_index < len(SHIPS):
                ship_name, ship_length = SHIPS[self.current_ship_index]
                info = f"Place {ship_name} (Length: {ship_length}) - {'Horizontal' if self.ship_horizontal else 'Vertical'}"
                info_surface = self.small_font.render(info, True, BLACK)
                info_rect = info_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 60))
                self.screen.blit(info_surface, info_rect)
                
                pygame.draw.rect(self.screen, BLUE, self.rotate_button)
                pygame.draw.rect(self.screen, BLACK, self.rotate_button, 2)
                rotate_text = self.small_font.render("Rotate (R)", True, WHITE)
                rotate_rect = rotate_text.get_rect(center=self.rotate_button.center)
                self.screen.blit(rotate_text, rotate_rect)
    
    def draw_menu(self):
        for y in range(WINDOW_HEIGHT):
            color_ratio = y / WINDOW_HEIGHT
            color = (
                int(LIGHT_BLUE[0] + (DARK_BLUE[0] - LIGHT_BLUE[0]) * color_ratio),
                int(LIGHT_BLUE[1] + (DARK_BLUE[1] - LIGHT_BLUE[1]) * color_ratio),
                int(LIGHT_BLUE[2] + (DARK_BLUE[2] - LIGHT_BLUE[2]) * color_ratio)
            )
            pygame.draw.line(self.screen, color, (0, y), (WINDOW_WIDTH, y))
        
        title_font = pygame.font.Font(None, 84)
        title_shadow = title_font.render("BATTLESHIP AI", True, BLACK)
        title = title_font.render("BATTLESHIP AI", True, WHITE)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2 + 2, WINDOW_HEIGHT // 4 + 2))
        self.screen.blit(title_shadow, title_rect)
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 4))
        self.screen.blit(title, title_rect)
        
        subtitle = self.font.render("Advanced AI with Particle Filtering & MCTS", True, CYAN)
        subtitle_rect = subtitle.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 4 + 50))
        self.screen.blit(subtitle, subtitle_rect)
        
        box_rect = pygame.Rect(WINDOW_WIDTH // 2 - 300, WINDOW_HEIGHT // 2 - 120, 600, 180)
        pygame.draw.rect(self.screen, (255, 255, 255, 200), box_rect)
        pygame.draw.rect(self.screen, WHITE, box_rect, 3)
        
        instructions = [
            "🎯 Objective: Sink all enemy ships before AI runs out of moves!",
            f"🤖 The AI uses hybrid strategy with {MAX_MOVES} move limit",
            "📊 Watch AI switch between HUNT, TARGET, and PLANNING modes",
            "🗺️ Toggle heatmap (H) to see AI probability distribution",
            "🎮 Click to place ships (R to rotate) and attack enemy board"
        ]
        
        y = WINDOW_HEIGHT // 2 - 90
        for instruction in instructions:
            text = self.small_font.render(instruction, True, DARK_BLUE)
            text_rect = text.get_rect(center=(WINDOW_WIDTH // 2, y))
            self.screen.blit(text, text_rect)
            y += 35
        
        glow_rect = self.start_button.inflate(10, 10)
        pygame.draw.rect(self.screen, GREEN, glow_rect, border_radius=10)
        pygame.draw.rect(self.screen, GREEN, self.start_button, border_radius=8)
        pygame.draw.rect(self.screen, WHITE, self.start_button, 3, border_radius=8)
        start_text = self.font.render("START GAME", True, WHITE)
        start_rect = start_text.get_rect(center=self.start_button.center)
        self.screen.blit(start_text, start_rect)
    
    def draw_board_title(self, text, x, y, color):
        bg_rect = pygame.Rect(x - 80, y - 15, 160, 30)
        pygame.draw.rect(self.screen, color, bg_rect, border_radius=5)
        pygame.draw.rect(self.screen, WHITE, bg_rect, 2, border_radius=5)
        title = self.small_font.render(text, True, WHITE)
        title_rect = title.get_rect(center=(x, y))
        self.screen.blit(title, title_rect)
    
    def draw_message_box(self):
        msg_surface = self.small_font.render(self.message, True, WHITE)
        msg_rect = msg_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 30))
        
        bg_rect = msg_rect.inflate(30, 15)
        pygame.draw.rect(self.screen, DARK_BLUE, bg_rect, border_radius=8)
        pygame.draw.rect(self.screen, CYAN, bg_rect, 2, border_radius=8)
        self.screen.blit(msg_surface, msg_rect)
    
    def draw_statistics_panel(self):
        panel_x = WINDOW_WIDTH - 250
        panel_y = 80
        panel_width = 230
        panel_height = 140
        
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        pygame.draw.rect(self.screen, (240, 240, 240), panel_rect, border_radius=10)
        pygame.draw.rect(self.screen, DARK_GRAY, panel_rect, 2, border_radius=10)
        
        title = self.small_font.render("Statistics", True, DARK_BLUE)
        self.screen.blit(title, (panel_x + 10, panel_y + 10))
        
        stats = [
            f"AI Moves Left: {self.ai_moves_left}",
            f"Your Moves: {self.player_moves}",
            f"AI Hits: {len(self.player_board.hits)}",
            f"Your Hits: {len(self.enemy_board.hits)}",
        ]
        
        ai_total = len(self.player_board.hits) + len(self.player_board.misses)
        player_total = len(self.enemy_board.hits) + len(self.enemy_board.misses)
        
        if ai_total > 0:
            self.ai_hit_rate = len(self.player_board.hits) / ai_total * 100
            stats.append(f"AI Accuracy: {self.ai_hit_rate:.1f}%")
        
        if player_total > 0:
            self.player_hit_rate = len(self.enemy_board.hits) / player_total * 100
            stats.append(f"Your Accuracy: {self.player_hit_rate:.1f}%")
        
        y = panel_y + 40
        tiny_font = pygame.font.Font(None, 20)
        for stat in stats:
            text = tiny_font.render(stat, True, BLACK)
            self.screen.blit(text, (panel_x + 10, y))
            y += 22
    
    def draw_ai_mode_indicator(self):
        mode_x = 20
        mode_y = 80
        mode_width = 180
        mode_height = 100
        
        mode_colors = {
            'hunt': (34, 197, 94),
            'target': (234, 179, 8),
            'planning': (168, 85, 247)
        }
        
        mode_color = mode_colors.get(self.ai_agent.mode, GRAY)
        
        mode_rect = pygame.Rect(mode_x, mode_y, mode_width, mode_height)
        pygame.draw.rect(self.screen, (240, 240, 240), mode_rect, border_radius=10)
        pygame.draw.rect(self.screen, mode_color, mode_rect, 3, border_radius=10)
        
        title = self.small_font.render("AI Mode", True, DARK_BLUE)
        self.screen.blit(title, (mode_x + 10, mode_y + 10))
        
        mode_text = self.font.render(self.ai_agent.mode.upper(), True, mode_color)
        mode_text_rect = mode_text.get_rect(center=(mode_x + mode_width // 2, mode_y + 55))
        self.screen.blit(mode_text, mode_text_rect)
        
        tiny_font = pygame.font.Font(None, 18)
        particle_text = tiny_font.render(f"Particles: {len(self.ai_agent.particles)}", True, BLACK)
        self.screen.blit(particle_text, (mode_x + 10, mode_y + 80))
    
    def draw_heatmap_overlay(self):
        if not self.show_heatmap:
            return
        
        heatmap = self.ai_agent.compute_probability_heatmap()
        
        max_prob = 0.0
        for row in heatmap:
            max_prob = max(max_prob, max(row))
        
        if max_prob == 0:
            return
        
        for row in range(GRID_SIZE):
            for col in range(GRID_SIZE):
                if (row, col) not in self.enemy_board.hits and (row, col) not in self.enemy_board.misses:
                    prob = heatmap[row][col] / max_prob
                    
                    color = (
                        int(prob * 255),
                        int((1 - prob) * 100),
                        int((1 - prob) * 255)
                    )
                    
                    x = self.enemy_board.x_offset + col * CELL_SIZE
                    y = self.enemy_board.y_offset + row * CELL_SIZE
                    
                    s = pygame.Surface((CELL_SIZE - 4, CELL_SIZE - 4))
                    s.set_alpha(int(prob * 200))
                    s.fill(color)
                    self.screen.blit(s, (x + 2, y + 2))
    
    def draw_game_over(self):
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT))
        overlay.set_alpha(220)
        overlay.fill(WHITE)
        self.screen.blit(overlay, (0, 0))
        
        title_font = pygame.font.Font(None, 84)
        if self.message.startswith("YOU WIN"):
            title = title_font.render("VICTORY!", True, GREEN)
            subtitle = self.font.render(f"Defeated AI in {self.player_moves} moves!", True, DARK_BLUE)
        else:
            title = title_font.render("DEFEAT!", True, RED)
            subtitle = self.font.render(f"AI accuracy: {self.ai_hit_rate:.1f}%", True, DARK_BLUE)
        
        title_rect = title.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 3))
        self.screen.blit(title, title_rect)
        
        subtitle_rect = subtitle.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 3 + 70))
        self.screen.blit(subtitle, subtitle_rect)
        
        detail_box = pygame.Rect(WINDOW_WIDTH // 2 - 250, WINDOW_HEIGHT // 2 - 30, 500, 100)
        pygame.draw.rect(self.screen, LIGHT_GRAY, detail_box, border_radius=10)
        pygame.draw.rect(self.screen, DARK_GRAY, detail_box, 2, border_radius=10)
        
        details = [
            f"Your Accuracy: {self.player_hit_rate:.1f}%",
            f"Total Moves: Player {self.player_moves} | AI {MAX_MOVES - self.ai_moves_left}"
        ]
        
        y = WINDOW_HEIGHT // 2 - 10
        for detail in details:
            detail_text = self.small_font.render(detail, True, BLACK)
            detail_rect = detail_text.get_rect(center=(WINDOW_WIDTH // 2, y))
            self.screen.blit(detail_text, detail_rect)
            y += 30
        
        pygame.draw.rect(self.screen, BLUE, self.restart_button, border_radius=8)
        pygame.draw.rect(self.screen, WHITE, self.restart_button, 3, border_radius=8)
        restart_text = self.font.render("PLAY AGAIN", True, WHITE)
        restart_rect = restart_text.get_rect(center=self.restart_button.center)
        self.screen.blit(restart_text, restart_rect)
    
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    self.handle_click(event.pos)
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key == pygame.K_r and self.game_state == 'setup':
                    self.ship_horizontal = not self.ship_horizontal
                if event.key == pygame.K_h and self.game_state == 'playing':
                    self.show_heatmap = not self.show_heatmap
                if event.key == pygame.K_SPACE and self.game_state == 'game_over':
                    self.reset_game()
            
            if event.type == pygame.MOUSEMOTION and self.game_state == 'setup':
                self.preview_cell = self.player_board.get_cell_from_pos(event.pos)
        
        return True
    
    def handle_click(self, pos):
        if self.game_state == 'menu':
            if self.start_button.collidepoint(pos):
                self.game_state = 'setup'
                self.message = f"Place your {SHIPS[0][0]}"
        
        elif self.game_state == 'setup':
            if self.rotate_button.collidepoint(pos):
                self.ship_horizontal = not self.ship_horizontal
                return
            
            cell = self.player_board.get_cell_from_pos(pos)
            if cell and self.current_ship_index < len(SHIPS):
                row, col = cell
                ship_name, ship_length = SHIPS[self.current_ship_index]
                
                if self.player_board.place_ship(row, col, ship_length, self.ship_horizontal):
                    self.current_ship_index += 1
                    
                    if self.current_ship_index >= len(SHIPS):
                        self.place_ai_ships()
                        self.game_state = 'playing'
                        self.message = "Your turn! Click enemy board to attack"
                    else:
                        ship_name, _ = SHIPS[self.current_ship_index]
                        self.message = f"Place your {ship_name}"
                else:
                    self.message = "Can't place ship there!"
        
        elif self.game_state == 'playing':
            if self.heatmap_button.collidepoint(pos):
                self.show_heatmap = not self.show_heatmap
                return
            
            cell = self.enemy_board.get_cell_from_pos(pos)
            if cell:
                row, col = cell
                result = self.enemy_board.attack(row, col)
                if result == 'hit':
                    self.message = f"HIT at {chr(65 + col)}{row + 1}!"
                    self.player_moves += 1
                    self.last_hit_animation = pygame.time.get_ticks()
                    
                    if self.enemy_board.is_defeated():
                        self.message = f"YOU WIN! Defeated AI in {self.player_moves} moves!"
                        self.game_state = 'game_over'
                        return
                    
                elif result == 'miss':
                    self.message = f"MISS at {chr(65 + col)}{row + 1}!"
                    self.player_moves += 1
                
                if result is not None and self.ai_moves_left > 0:
                    pygame.time.wait(300)
                    self.ai_turn()
        
        elif self.game_state == 'game_over':
            if self.restart_button.collidepoint(pos):
                self.reset_game()
    
    def place_ai_ships(self):
        for ship_name, ship_length in SHIPS:
            placed = False
            attempts = 0
            while not placed and attempts < 100:
                row = random.randint(0, GRID_SIZE - 1)
                col = random.randint(0, GRID_SIZE - 1)
                horizontal = random.choice([True, False])
                placed = self.enemy_board.place_ship(row, col, ship_length, horizontal)
                attempts += 1
    
    def ai_turn(self):
        if self.ai_moves_left <= 0:
            return
        
        move = self.ai_agent.get_next_move()
        
        if move is None:
            return
        
        row, col = move
        result = self.player_board.attack(row, col)
        self.ai_moves_left -= 1
        
        self.ai_agent.update_belief_state(row, col, result)
        
        mode_str = f"[{self.ai_agent.mode.upper()}]"
        
        if result == 'hit':
            self.message = f"{mode_str} AI HIT your ship at {chr(65 + col)}{row + 1}! AI moves left: {self.ai_moves_left}"
            
            if self.player_board.is_defeated():
                self.message = "AI DESTROYED ALL YOUR SHIPS! You lose!"
                self.game_state = 'game_over'
        elif result == 'miss':
            self.message = f"{mode_str} AI missed at {chr(65 + col)}{row + 1}. Your turn! AI moves left: {self.ai_moves_left}"
        
        if self.ai_moves_left <= 0 and not self.player_board.is_defeated():
            self.message = f"AI RAN OUT OF MOVES! You survived! Final score: {len(self.player_board.hits)} hits taken"
            self.game_state = 'game_over'
    
    def reset_game(self):
        self.player_board = Board(GRID_PADDING, GRID_PADDING + 50)
        self.enemy_board = Board(WINDOW_WIDTH - GRID_PADDING - GRID_SIZE * CELL_SIZE, GRID_PADDING + 50)
        self.game_state = 'menu'
        self.current_ship_index = 0
        self.ship_horizontal = True
        self.preview_cell = None
        self.ai_moves_left = MAX_MOVES
        self.player_moves = 0
        self.message = "Place your ships!"
        self.ai_hit_rate = 0.0
        self.player_hit_rate = 0.0
        self.show_heatmap = False
        
        self.ai_agent.reset()
    
    def draw_ship_preview(self):
        if self.preview_cell is None or self.current_ship_index >= len(SHIPS):
            return
        
        row, col = self.preview_cell
        ship_name, ship_length = SHIPS[self.current_ship_index]
        
        can_place = self.player_board.can_place_ship(row, col, ship_length, self.ship_horizontal)
        color = GREEN if can_place else RED
        color = (*color[:3], 128)
        
        if self.ship_horizontal:
            for c in range(col, min(col + ship_length, GRID_SIZE)):
                x = self.player_board.x_offset + c * CELL_SIZE
                y = self.player_board.y_offset + row * CELL_SIZE
                s = pygame.Surface((CELL_SIZE - 4, CELL_SIZE - 4))
                s.set_alpha(128)
                s.fill(color[:3])
                self.screen.blit(s, (x + 2, y + 2))
        else:
            for r in range(row, min(row + ship_length, GRID_SIZE)):
                x = self.player_board.x_offset + col * CELL_SIZE
                y = self.player_board.y_offset + r * CELL_SIZE
                s = pygame.Surface((CELL_SIZE - 4, CELL_SIZE - 4))
                s.set_alpha(128)
                s.fill(color[:3])
                self.screen.blit(s, (x + 2, y + 2))
    
    def run(self):
        running = True
        
        while running:
            running = self.handle_events()
            
            self.screen.fill(WHITE)
            
            if self.game_state == 'menu':
                self.draw_ui()
            if self.game_state in ['setup', 'playing', 'game_over']:
                self.player_board.draw(self.screen, show_ships=True)
                
                if self.game_state == 'playing':
                    self.enemy_board.draw(self.screen, show_ships=False)
                    self.draw_heatmap_overlay()
                elif self.game_state == 'game_over':
                    self.enemy_board.draw(self.screen, show_ships=True)
                else:
                    self.enemy_board.draw(self.screen, show_ships=False)
                
                self.player_board.draw_labels(self.screen, self.small_font)
                self.enemy_board.draw_labels(self.screen, self.small_font)
                
                if self.game_state == 'setup':
                    self.draw_ship_preview()
                
                self.draw_ui()
            
            pygame.display.flip()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    game = BattleshipGame()
    game.run()
