import random
import math
from copy import deepcopy
from collections import defaultdict


class BattleshipAI:
    
    def __init__(self, grid_size=10, ships=None, num_particles=100):
        self.grid_size = grid_size
        self.ships = ships if ships else [
            ('Carrier', 5),
            ('Battleship', 4),
            ('Cruiser', 3),
            ('Submarine', 3),
            ('Destroyer', 2)
        ]
        self.num_particles = num_particles
        
        self.hits = set()
        self.misses = set()
        self.sunk_ships = []
        self.remaining_ships = [length for _, length in self.ships]
        
        self.particles = []
        self.initialize_particles()
        
        self.mode = 'hunt'
        self.hit_clusters = []
        
    def initialize_particles(self):
        self.particles = []
        attempts = 0
        max_attempts = self.num_particles * 100
        
        while len(self.particles) < self.num_particles and attempts < max_attempts:
            particle = self.generate_random_ship_placement()
            if particle is not None:
                self.particles.append(particle)
            attempts += 1
        
        while len(self.particles) < self.num_particles:
            if self.particles:
                self.particles.append(deepcopy(random.choice(self.particles)))
            else:
                self.particles.append([[0] * self.grid_size for _ in range(self.grid_size)])
    
    def generate_random_ship_placement(self):
        grid = [[0] * self.grid_size for _ in range(self.grid_size)]
        
        for ship_name, ship_length in self.ships:
            placed = False
            attempts = 0
            
            while not placed and attempts < 100:
                row = random.randint(0, self.grid_size - 1)
                col = random.randint(0, self.grid_size - 1)
                horizontal = random.choice([True, False])
                
                if self.can_place_ship_on_grid(grid, row, col, ship_length, horizontal):
                    self.place_ship_on_grid(grid, row, col, ship_length, horizontal)
                    placed = True
                
                attempts += 1
            
            if not placed:
                return None
        
        return grid
    
    def can_place_ship_on_grid(self, grid, row, col, length, horizontal):
        if horizontal:
            if col + length > self.grid_size:
                return False
            for c in range(col, col + length):
                if grid[row][c] != 0:
                    return False
        else:
            if row + length > self.grid_size:
                return False
            for r in range(row, row + length):
                if grid[r][col] != 0:
                    return False
        return True
    
    def place_ship_on_grid(self, grid, row, col, length, horizontal):
        if horizontal:
            for c in range(col, col + length):
                grid[row][c] = 1
        else:
            for r in range(row, row + length):
                grid[r][col] = 1
    
    def update_belief_state(self, row, col, result):
        if result == 'hit':
            self.hits.add((row, col))
        else:
            self.misses.add((row, col))
        
        consistent_particles = []
        for particle in self.particles:
            if result == 'hit' and particle[row][col] == 1:
                consistent_particles.append(particle)
            elif result == 'miss' and particle[row][col] == 0:
                consistent_particles.append(particle)
        
        if consistent_particles:
            while len(consistent_particles) < self.num_particles:
                consistent_particles.append(deepcopy(random.choice(consistent_particles)))
            
            self.particles = consistent_particles[:self.num_particles]
        else:
            self.initialize_particles()
        
        self.update_hit_clusters()
        
        self.update_mode()
    
    def update_hit_clusters(self):
        visited = set()
        self.hit_clusters = []
        
        for hit in self.hits:
            if hit in visited:
                continue
            
            cluster = []
            queue = [hit]
            visited.add(hit)
            
            while queue:
                current = queue.pop(0)
                cluster.append(current)
                
                row, col = current
                for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                    nr, nc = row + dr, col + dc
                    if (0 <= nr < self.grid_size and 0 <= nc < self.grid_size and
                        (nr, nc) in self.hits and (nr, nc) not in visited):
                        visited.add((nr, nc))
                        queue.append((nr, nc))
            
            self.hit_clusters.append(cluster)
    
    def update_mode(self):
        if not self.hit_clusters:
            self.mode = 'hunt'
        elif len(self.hit_clusters) == 1:
            self.mode = 'target'
        else:
            self.mode = 'planning'
    
    def compute_probability_heatmap(self):
        heatmap = [[0.0] * self.grid_size for _ in range(self.grid_size)]
        
        if not self.particles:
            return heatmap
        
        for particle in self.particles:
            for row in range(self.grid_size):
                for col in range(self.grid_size):
                    if particle[row][col] == 1:
                        heatmap[row][col] += 1
        
        for row in range(self.grid_size):
            for col in range(self.grid_size):
                heatmap[row][col] /= len(self.particles)
        
        return heatmap
    
    def apply_parity_constraint(self, heatmap):
        min_ship_length = min(self.remaining_ships) if self.remaining_ships else 2
        
        if min_ship_length >= 2:
            for row in range(self.grid_size):
                for col in range(self.grid_size):
                    if (row + col) % 2 == 1:
                        heatmap[row][col] *= 0.5
        
        return heatmap
    
    def hunt_mode_select_action(self):
        heatmap = self.compute_probability_heatmap()
        heatmap = self.apply_parity_constraint(heatmap)
        
        best_cell = None
        best_score = -1
        
        for row in range(self.grid_size):
            for col in range(self.grid_size):
                if (row, col) not in self.hits and (row, col) not in self.misses:
                    score = heatmap[row][col]
                    if score > best_score:
                        best_score = score
                        best_cell = (row, col)
        
        return best_cell
    
    def compute_expected_reward(self, row, col, cluster):
        expected_reward = 0.0
        
        if len(cluster) == 1:
            directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
            prob_per_dir = 0.25
        else:
            rows = [r for r, c in cluster]
            cols = [c for r, c in cluster]
            
            if len(set(rows)) == 1:
                directions = [(0, 1), (0, -1)]
                prob_per_dir = 0.5
            elif len(set(cols)) == 1:
                directions = [(1, 0), (-1, 0)]
                prob_per_dir = 0.5
            else:
                directions = [(0, 1), (0, -1), (1, 0), (-1, 0)]
                prob_per_dir = 0.25
        
        for dr, dc in directions:
            nr, nc = row + dr, col + dc
            
            reward = 1.0
            
            ship_length = len(cluster) + 1
            if ship_length in self.remaining_ships:
                reward *= 2.0
            
            if any((r - dr, c - dc) in cluster for r, c in cluster):
                reward *= 1.5
            
            expected_reward += prob_per_dir * reward
        
        return expected_reward
    
    def target_mode_select_action(self):
        if not self.hit_clusters:
            return self.hunt_mode_select_action()
        
        cluster = self.hit_clusters[0]
        
        adjacent_cells = set()
        for row, col in cluster:
            for dr, dc in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                nr, nc = row + dr, col + dc
                if (0 <= nr < self.grid_size and 0 <= nc < self.grid_size and
                    (nr, nc) not in self.hits and (nr, nc) not in self.misses):
                    adjacent_cells.add((nr, nc))
        
        if not adjacent_cells:
            return self.hunt_mode_select_action()
        
        best_cell = None
        best_reward = -1
        
        for cell in adjacent_cells:
            reward = self.compute_expected_reward(cell[0], cell[1], cluster)
            if reward > best_reward:
                best_reward = reward
                best_cell = cell
        
        return best_cell
    
    def select_action_mcts(self, num_simulations=100):
        available_actions = []
        for row in range(self.grid_size):
            for col in range(self.grid_size):
                if (row, col) not in self.hits and (row, col) not in self.misses:
                    available_actions.append((row, col))
        
        if not available_actions:
            return None
        
        action_values = defaultdict(float)
        action_visits = defaultdict(int)
        total_visits = 0
        
        heatmap = self.compute_probability_heatmap()
        
        for _ in range(num_simulations):
            if total_visits == 0:
                action = random.choice(available_actions)
            else:
                best_action = None
                best_ucb = -float('inf')
                c = 1.414
                
                for action in available_actions:
                    if action_visits[action] == 0:
                        best_action = action
                        break
                    
                    exploit = action_values[action] / action_visits[action]
                    explore = c * math.sqrt(math.log(total_visits) / action_visits[action])
                    ucb = exploit + explore
                    
                    if ucb > best_ucb:
                        best_ucb = ucb
                        best_action = action
                
                action = best_action
            
            reward = self.simulate_rollout(action, heatmap)
            
            action_values[action] += reward
            action_visits[action] += 1
            total_visits += 1
        
        best_action = None
        best_avg_reward = -float('inf')
        
        for action in available_actions:
            if action_visits[action] > 0:
                avg_reward = action_values[action] / action_visits[action]
                if avg_reward > best_avg_reward:
                    best_avg_reward = avg_reward
                    best_action = action
        
        return best_action if best_action else random.choice(available_actions)
    
    def simulate_rollout(self, first_action, heatmap):
        if not self.particles:
            return 0.0
        
        particle = random.choice(self.particles)
        
        row, col = first_action
        reward = 0.0
        
        if particle[row][col] == 1:
            reward += 10.0
            
            reward += 5.0
        
        reward += heatmap[row][col] * 3.0
        
        return reward
    
    def mark_ship_sunk(self, ship_length):
        if ship_length in self.remaining_ships:
            self.remaining_ships.remove(ship_length)
            self.sunk_ships.append(ship_length)
    
    def get_next_move(self):
        self.update_mode()
        
        if self.mode == 'hunt':
            return self.hunt_mode_select_action()
        elif self.mode == 'target':
            return self.target_mode_select_action()
        elif self.mode == 'planning':
            return self.select_action_mcts(num_simulations=50)
        else:
            return self.hunt_mode_select_action()
    
    def reset(self):
        self.hits = set()
        self.misses = set()
        self.sunk_ships = []
        self.remaining_ships = [length for _, length in self.ships]
        self.hit_clusters = []
        self.mode = 'hunt'
        self.initialize_particles()
