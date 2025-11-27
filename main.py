# Welcome to
# __________         __    __  .__                               __
# \______   \_____ _/  |__/  |_|  |   ____   ______ ____ _____  |  | __ ____
#  |    |  _/\__  \\   __\   __\  | _/ __ \ /  ___//    \\__  \ |  |/ // __ \
#  |    |   \ / __ \|  |  |  | |  |_\  ___/ \___ \|   |  \/ __ \|    <\  ___/
#  |________/(______/__|  |__| |____/\_____>______>___|__(______/__|__\\_____>
#
# Strategic Battlesnake with Perpetual Looping and Safe Food Targeting

import random
import typing
from collections import deque
from typing import Dict, List, Tuple, Set, Optional


def info() -> typing.Dict:
    """Snake appearance configuration"""
    print("INFO")
    return {
        "apiversion": "1",
        "author": "strategic_snake",
        "color": "#FF6B35",
        "head": "beluga",
        "tail": "sharp",
    }


def start(game_state: typing.Dict):
    """Called when game starts"""
    print("GAME START - Perpetual Loop Strategy Activated")


def end(game_state: typing.Dict):
    """Called when game ends"""
    print("GAME OVER\n")


class SnakeStrategy:
    """Main strategy class for the snake"""

    def __init__(self, game_state: Dict):
        self.game_state = game_state
        self.board_width = game_state['board']['width']
        self.board_height = game_state['board']['height']
        self.my_snake = game_state['you']
        self.my_head = tuple(self.my_snake['body'][0].values())
        self.my_body = [tuple(segment.values()) for segment in self.my_snake['body']]
        self.my_health = self.my_snake['health']
        self.my_length = len(self.my_body)
        self.turn = game_state['turn']

        # Get all snakes including ourselves
        self.all_snakes = game_state['board']['snakes']
        self.enemy_snakes = [s for s in self.all_snakes if s['id'] != self.my_snake['id']]

        # Food positions
        self.food = [tuple(f.values()) for f in game_state['board']['food']]

        # Movement vectors
        self.moves = {
            'up': (0, 1),
            'down': (0, -1),
            'left': (-1, 0),
            'right': (1, 0)
        }

    def get_next_position(self, pos: Tuple[int, int], move: str) -> Tuple[int, int]:
        """Get the next position after a move"""
        dx, dy = self.moves[move]
        return (pos[0] + dx, pos[1] + dy)

    def is_valid_position(self, pos: Tuple[int, int]) -> bool:
        """Check if position is within board boundaries"""
        x, y = pos
        return 0 <= x < self.board_width and 0 <= y < self.board_height

    def get_basic_safe_moves(self) -> Dict[str, bool]:
        """Get moves that avoid immediate death (walls, self, other snakes)"""
        safe_moves = {"up": True, "down": True, "left": True, "right": True}

        # Don't move backwards (into neck)
        if len(self.my_body) > 1:
            my_neck = self.my_body[1]
            for move in self.moves:
                next_pos = self.get_next_position(self.my_head, move)
                if next_pos == my_neck:
                    safe_moves[move] = False

        # Check walls
        for move in self.moves:
            next_pos = self.get_next_position(self.my_head, move)
            if not self.is_valid_position(next_pos):
                safe_moves[move] = False

        # Check collision with self (excluding tail if not eating)
        for move in self.moves:
            if not safe_moves[move]:
                continue
            next_pos = self.get_next_position(self.my_head, move)
            # Exclude tail from collision check (it will move unless we eat)
            body_to_check = self.my_body[:-1] if len(self.my_body) > 1 else self.my_body
            if next_pos in body_to_check:
                safe_moves[move] = False

        # Check collision with other snakes
        for snake in self.enemy_snakes:
            enemy_body = [tuple(segment.values()) for segment in snake['body']]
            # For enemy snakes, exclude tail only if they're not about to eat
            enemy_head = enemy_body[0]
            enemy_might_eat = enemy_head in self.food

            body_to_check = enemy_body if enemy_might_eat else enemy_body[:-1]

            for move in self.moves:
                if not safe_moves[move]:
                    continue
                next_pos = self.get_next_position(self.my_head, move)
                if next_pos in body_to_check:
                    safe_moves[move] = False

        return safe_moves

    def bfs_distance(self, start: Tuple[int, int], target: Tuple[int, int],
                    obstacles: Set[Tuple[int, int]]) -> Optional[int]:
        """BFS to find shortest distance between two points"""
        if start == target:
            return 0

        queue = deque([(start, 0)])
        visited = {start}

        while queue:
            pos, dist = queue.popleft()

            for move in self.moves.values():
                next_pos = (pos[0] + move[0], pos[1] + move[1])

                if next_pos == target:
                    return dist + 1

                if (self.is_valid_position(next_pos) and
                    next_pos not in visited and
                    next_pos not in obstacles):
                    visited.add(next_pos)
                    queue.append((next_pos, dist + 1))

        return None

    def find_path_bfs(self, start: Tuple[int, int], target: Tuple[int, int],
                     obstacles: Set[Tuple[int, int]]) -> Optional[List[str]]:
        """BFS to find path to target"""
        if start == target:
            return []

        queue = deque([(start, [])])
        visited = {start}

        while queue:
            pos, path = queue.popleft()

            for move_name, move_vec in self.moves.items():
                next_pos = (pos[0] + move_vec[0], pos[1] + move_vec[1])

                if next_pos == target:
                    return path + [move_name]

                if (self.is_valid_position(next_pos) and
                    next_pos not in visited and
                    next_pos not in obstacles):
                    visited.add(next_pos)
                    queue.append((next_pos, path + [move_name]))

        return None

    def predict_snake_reachable_area(self, snake: Dict, num_moves: int) -> Set[Tuple[int, int]]:
        """Predict all positions a snake can reach in num_moves"""
        snake_body = [tuple(segment.values()) for segment in snake['body']]
        snake_head = snake_body[0]

        # Start with current head position
        reachable = {snake_head}
        current_positions = {snake_head}

        # Simulate snake movement for num_moves
        for move_num in range(num_moves):
            next_positions = set()

            for pos in current_positions:
                for move_vec in self.moves.values():
                    next_pos = (pos[0] + move_vec[0], pos[1] + move_vec[1])

                    # Check if position is valid
                    if self.is_valid_position(next_pos):
                        # Simplified check - snake body will have moved by then
                        # For more accuracy, we'd need to simulate tail movement
                        next_positions.add(next_pos)
                        reachable.add(next_pos)

            current_positions = next_positions

        return reachable

    def find_nearest_food(self) -> Optional[Tuple[Tuple[int, int], int]]:
        """Find the nearest food and distance to it"""
        if not self.food:
            return None

        # Get current obstacles (all snake bodies)
        obstacles = set()
        for snake in self.all_snakes:
            snake_body = [tuple(segment.values()) for segment in snake['body']]
            # Exclude tails as they might move
            if len(snake_body) > 1:
                obstacles.update(snake_body[:-1])
            else:
                obstacles.update(snake_body)

        nearest_food = None
        min_distance = float('inf')

        for food_pos in self.food:
            dist = self.bfs_distance(self.my_head, food_pos, obstacles)
            if dist is not None and dist < min_distance:
                min_distance = dist
                nearest_food = food_pos

        if nearest_food:
            return (nearest_food, min_distance)
        return None

    def is_food_safe_to_pursue(self, food_pos: Tuple[int, int], distance: int) -> bool:
        """Check if we can safely reach food before enemies"""
        # Check if any enemy can reach the food faster or at the same time
        for enemy in self.enemy_snakes:
            enemy_head = tuple(enemy['body'][0].values())
            enemy_length = len(enemy['body'])

            # Create obstacles for enemy path (exclude their own body)
            obstacles = set()
            for snake in self.all_snakes:
                if snake['id'] != enemy['id']:
                    snake_body = [tuple(segment.values()) for segment in snake['body']]
                    obstacles.update(snake_body[:-1] if len(snake_body) > 1 else snake_body)

            enemy_dist = self.bfs_distance(enemy_head, food_pos, obstacles)

            # If enemy can reach food faster or at same time and is bigger, it's not safe
            if enemy_dist is not None:
                if enemy_dist < distance:
                    return False
                elif enemy_dist == distance and enemy_length >= self.my_length:
                    return False

        # Also check if enemy snakes can cut us off
        enemy_reachable = set()
        for enemy in self.enemy_snakes:
            # Predict where enemy can be when we reach the food
            reachable = self.predict_snake_reachable_area(enemy, distance)
            enemy_reachable.update(reachable)

        # Check if path to food goes through enemy reachable areas
        obstacles = set()
        for snake in self.all_snakes:
            snake_body = [tuple(segment.values()) for segment in snake['body']]
            obstacles.update(snake_body[:-1] if len(snake_body) > 1 else snake_body)

        path = self.find_path_bfs(self.my_head, food_pos, obstacles)
        if path:
            # Simulate our movement along the path
            current_pos = self.my_head
            for i, move in enumerate(path):
                current_pos = self.get_next_position(current_pos, move)
                # Check if this position might be occupied by an enemy
                if current_pos in enemy_reachable:
                    # More detailed check could be done here
                    return False

        return True

    def find_safe_loop_move(self, safe_moves: Dict[str, bool]) -> Optional[str]:
        """Find a move that maximizes space and creates a loop pattern"""
        valid_moves = [m for m, safe in safe_moves.items() if safe]

        if not valid_moves:
            return None

        # Score each move based on available space and looping potential
        move_scores = {}

        for move in valid_moves:
            next_pos = self.get_next_position(self.my_head, move)
            score = 0

            # Count available spaces using flood fill
            visited = set()
            queue = deque([next_pos])
            visited.add(next_pos)

            # Get current obstacles
            obstacles = set()
            for snake in self.all_snakes:
                snake_body = [tuple(segment.values()) for segment in snake['body']]
                # When counting space, be conservative - include full snake bodies
                obstacles.update(snake_body)

            # Remove our tail as it will move
            if len(self.my_body) > 1 and self.my_body[-1] not in self.food:
                obstacles.discard(self.my_body[-1])

            # Flood fill to count reachable spaces
            space_count = 0
            while queue and space_count < 100:  # Limit for performance
                pos = queue.popleft()
                space_count += 1

                for move_vec in self.moves.values():
                    check_pos = (pos[0] + move_vec[0], pos[1] + move_vec[1])
                    if (self.is_valid_position(check_pos) and
                        check_pos not in visited and
                        check_pos not in obstacles):
                        visited.add(check_pos)
                        queue.append(check_pos)

            # ADJUSTED SPACE SCORING: Reduce weight when tight looping
            # Check if we're close to our tail (tight looping)
            if len(self.my_body) > 3:
                tail_pos = self.my_body[-1]
                dist_to_tail = abs(next_pos[0] - tail_pos[0]) + abs(next_pos[1] - tail_pos[1])
                if dist_to_tail <= 2:
                    # We're tight looping - space is less important
                    score += space_count * 3  # Reduced weight
                else:
                    # Normal space weighting
                    score += space_count * 10
            else:
                score += space_count * 10

            # TIGHT LOOPING: Prefer moves that put us right behind the tail
            if len(self.my_body) > 3:
                tail_pos = self.my_body[-1]
                dist_to_tail = abs(next_pos[0] - tail_pos[0]) + abs(next_pos[1] - tail_pos[1])

                # Heavily reward being exactly 1 unit from tail (right behind it)
                if dist_to_tail == 1:
                    score += 100  # Strong preference for tight following
                elif dist_to_tail == 2:
                    score += 30   # Moderate preference for being close
                elif dist_to_tail == 0:
                    # We're at the tail position - this is good as tail will move
                    score += 80
                # Penalize being too far from tail
                elif dist_to_tail > 4:
                    score -= 20

                # PATH FOLLOWING: Check if this move is on the optimal path to tail
                # Create a temporary obstacles set for pathfinding
                path_obstacles = set()
                for snake in self.all_snakes:
                    snake_body = [tuple(segment.values()) for segment in snake['body']]
                    # For our snake, exclude the tail since it will move
                    if snake['id'] == self.my_snake['id']:
                        if len(snake_body) > 1:
                            path_obstacles.update(snake_body[:-1])
                    else:
                        # For other snakes, include most of body
                        path_obstacles.update(snake_body[:-1] if len(snake_body) > 1 else snake_body)

                # Find the optimal path from next_pos to tail
                path_to_tail = self.find_path_bfs(next_pos, tail_pos, path_obstacles)
                if path_to_tail is not None:
                    # Bonus for moves that have a clear path to tail
                    score += 50
                    # Additional bonus for short paths (tight looping)
                    if len(path_to_tail) <= 2:
                        score += 50

            # Prefer moves toward center of board (more options)
            # But reduce this preference when tight looping
            center_x, center_y = self.board_width // 2, self.board_height // 2
            dist_to_center = abs(next_pos[0] - center_x) + abs(next_pos[1] - center_y)

            # Check if we're in tight loop mode
            tail_dist = abs(next_pos[0] - self.my_body[-1][0]) + abs(next_pos[1] - self.my_body[-1][1])
            if tail_dist <= 2 and len(self.my_body) > 3:
                # In tight loop - center is less important
                score -= dist_to_center // 2
            else:
                score -= dist_to_center

            # Avoid corners (less penalty when tight looping)
            if (next_pos[0] in [0, self.board_width-1] and
                next_pos[1] in [0, self.board_height-1]):
                if tail_dist <= 2 and len(self.my_body) > 3:
                    score -= 20  # Reduced penalty when tight looping
                else:
                    score -= 50

            # Check if move leads to dead end (only one escape)
            escape_count = 0
            for escape_vec in self.moves.values():
                escape_pos = (next_pos[0] + escape_vec[0], next_pos[1] + escape_vec[1])
                if (self.is_valid_position(escape_pos) and
                    escape_pos not in obstacles and
                    escape_pos != self.my_head):
                    escape_count += 1

            if escape_count <= 1:
                score -= 100

            move_scores[move] = score

        # Return move with highest score
        if move_scores:
            return max(move_scores, key=move_scores.get)
        return None

    def avoid_head_collisions(self, safe_moves: Dict[str, bool]) -> Dict[str, bool]:
        """Avoid potential head-on collisions with larger snakes"""
        for move in list(safe_moves.keys()):
            if not safe_moves[move]:
                continue

            next_pos = self.get_next_position(self.my_head, move)

            # Check if we might collide heads with a larger snake
            for enemy in self.enemy_snakes:
                enemy_head = tuple(enemy['body'][0].values())
                enemy_length = len(enemy['body'])

                # Check all positions enemy could move to
                for enemy_move in self.moves.values():
                    enemy_next = (enemy_head[0] + enemy_move[0],
                                 enemy_head[1] + enemy_move[1])

                    # If we might meet at the same spot
                    if next_pos == enemy_next:
                        # Avoid if enemy is larger or equal size
                        if enemy_length >= self.my_length:
                            safe_moves[move] = False
                            break

        return safe_moves

    def get_best_move(self) -> str:
        """Main strategy: Loop perpetually, pursue food when safe"""

        # Step 1: Get basic safe moves
        safe_moves = self.get_basic_safe_moves()

        # Step 2: Avoid head collisions with larger snakes
        safe_moves = self.avoid_head_collisions(safe_moves)

        # Check if we have any safe moves
        valid_moves = [m for m, safe in safe_moves.items() if safe]

        if not valid_moves:
            # No safe moves - pick least bad option
            print(f"Turn {self.turn}: No safe moves! Attempting survival move")
            # Try to find any move that at least doesn't hit a wall
            for move in self.moves:
                next_pos = self.get_next_position(self.my_head, move)
                if self.is_valid_position(next_pos):
                    return move
            return "up"  # Last resort

        # Step 3: Check if we should pursue food
        food_target = self.find_nearest_food()

        if food_target and (self.my_health < 40 or len(self.food) <= 2):
            # We need food urgently or food is scarce
            food_pos, distance = food_target

            # Check if food is safe to pursue
            if self.is_food_safe_to_pursue(food_pos, distance):
                # Get current obstacles
                obstacles = set()
                for snake in self.all_snakes:
                    snake_body = [tuple(segment.values()) for segment in snake['body']]
                    obstacles.update(snake_body[:-1] if len(snake_body) > 1 else snake_body)

                # Find path to food
                path = self.find_path_bfs(self.my_head, food_pos, obstacles)

                if path and path[0] in valid_moves:
                    print(f"Turn {self.turn}: Pursuing food at {food_pos} (distance: {distance})")
                    return path[0]

        # Step 4: If not pursuing food, execute looping strategy
        # ENHANCED: Try to actively chase tail for tight looping when snake is long
        if len(self.my_body) >= 4 and self.my_health > 25:
            # Try to find direct path to tail position
            tail_pos = self.my_body[-1]
            obstacles = set()
            for snake in self.all_snakes:
                snake_body = [tuple(segment.values()) for segment in snake['body']]
                # For our snake, exclude tail since it will move
                if snake['id'] == self.my_snake['id']:
                    if len(snake_body) > 1:
                        obstacles.update(snake_body[:-1])
                else:
                    obstacles.update(snake_body[:-1] if len(snake_body) > 1 else snake_body)

            # Find path to tail
            tail_path = self.find_path_bfs(self.my_head, tail_pos, obstacles)

            if tail_path and tail_path[0] in valid_moves:
                # Check if this move is safe (has escape routes)
                next_pos = self.get_next_position(self.my_head, tail_path[0])
                escape_count = 0
                for escape_vec in self.moves.values():
                    escape_pos = (next_pos[0] + escape_vec[0], next_pos[1] + escape_vec[1])
                    if (self.is_valid_position(escape_pos) and
                        escape_pos not in obstacles and
                        escape_pos != self.my_head):
                        escape_count += 1

                # Only take direct path if we have at least one escape route
                if escape_count >= 1:
                    dist_to_tail = len(tail_path)
                    print(f"Turn {self.turn}: Chasing tail (distance: {dist_to_tail}, escape routes: {escape_count})")
                    return tail_path[0]

        # Otherwise use the scored looping strategy
        loop_move = self.find_safe_loop_move(safe_moves)

        if loop_move:
            print(f"Turn {self.turn}: Looping move: {loop_move}")
            return loop_move

        # Fallback: random safe move
        move = random.choice(valid_moves)
        print(f"Turn {self.turn}: Fallback move: {move}")
        return move


def move(game_state: typing.Dict) -> typing.Dict:
    """Main move function called each turn"""
    try:
        strategy = SnakeStrategy(game_state)
        next_move = strategy.get_best_move()
        return {"move": next_move}
    except Exception as e:
        # Fallback on error
        print(f"Error in strategy: {e}")

        # Basic safe move logic as fallback
        my_head = game_state["you"]["body"][0]
        my_neck = game_state["you"]["body"][1] if len(game_state["you"]["body"]) > 1 else my_head

        safe_moves = []
        moves = ["up", "down", "left", "right"]

        for m in moves:
            next_x, next_y = my_head["x"], my_head["y"]
            if m == "up":
                next_y += 1
            elif m == "down":
                next_y -= 1
            elif m == "left":
                next_x -= 1
            elif m == "right":
                next_x += 1

            # Check boundaries
            if 0 <= next_x < game_state['board']['width'] and 0 <= next_y < game_state['board']['height']:
                # Check not moving into neck
                if not (next_x == my_neck["x"] and next_y == my_neck["y"]):
                    safe_moves.append(m)

        if safe_moves:
            return {"move": random.choice(safe_moves)}
        return {"move": "up"}


# Start server when `python main.py` is run
if __name__ == "__main__":
    from server import run_server

    run_server({"info": info, "start": start, "move": move, "end": end})