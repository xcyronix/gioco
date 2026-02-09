import random
import sys

import pygame

# --- Config ---
WIDTH, HEIGHT = 500, 700
FPS = 60
TITLE = "Only Up 2D - Avanzato"

WHITE = (245, 245, 245)
BLACK = (10, 10, 10)
PLAYER_COLOR = (220, 50, 50)
TEXT_COLOR = (30, 30, 30)

PLAYER_SIZE = (30, 30)
GRAVITY = 0.5
JUMP_POWER = -10
MOVE_SPEED = 5

PLATFORM_MIN_WIDTH = 60
PLATFORM_MAX_WIDTH = 120
PLATFORM_HEIGHT = 10
PLATFORM_SPEED = 2
SPAWN_Y_THRESHOLD = HEIGHT - 200

RESTART_DELAY_MS = 800
FAILURE_WINDOW = 120
MAX_FAILURES_BEFORE_EASE = 3
DIFFICULTY_STEP = 0.05
MIN_DIFFICULTY = 0.7
MAX_DIFFICULTY = 1.6


class Platform:
    def __init__(self, x: int, y: int, width: int, height: int, color):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color

    def update(self):
        self.rect.y -= PLATFORM_SPEED

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.rect)


class Player:
    def __init__(self):
        self.rect = pygame.Rect(
            WIDTH // 2 - PLAYER_SIZE[0] // 2,
            HEIGHT - PLAYER_SIZE[1],
            *PLAYER_SIZE,
        )
        self.vel_x = 0
        self.vel_y = 0
        self.on_ground = False

    def handle_input(self):
        keys = pygame.key.get_pressed()
        self.vel_x = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.vel_x = -MOVE_SPEED
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.vel_x = MOVE_SPEED
        if (keys[pygame.K_SPACE] or keys[pygame.K_UP]) and self.on_ground:
            self.vel_y = JUMP_POWER
            self.on_ground = False

    def apply_gravity(self):
        self.vel_y += GRAVITY

    def update(self):
        self.rect.x += self.vel_x
        self.rect.y += self.vel_y

    def clamp_to_window(self):
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.right > WIDTH:
            self.rect.right = WIDTH

    def draw(self, surface):
        pygame.draw.rect(surface, PLAYER_COLOR, self.rect)


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 20)
        self.reset()

    def reset(self):
        self.player = Player()
        self.platforms = []
        self.score = 0
        self.best_score = getattr(self, "best_score", 0)
        self.difficulty = 1.0
        self.last_difficulty_score = 0
        self.failures_at_height = {}
        self.game_over = False
        self.last_game_over_time = None
        self._spawn_initial_platform()

    def _spawn_initial_platform(self):
        initial = Platform(
            WIDTH // 2 - 50,
            HEIGHT - 50,
            100,
            PLATFORM_HEIGHT,
            (120, 160, 240),
        )
        self.platforms.append(initial)

    def generate_platform(self):
        width = random.randint(
            int(PLATFORM_MIN_WIDTH / self.difficulty),
            int(PLATFORM_MAX_WIDTH / self.difficulty),
        )
        x = random.randint(0, WIDTH - width)
        y = HEIGHT
        color = (
            random.randint(50, 200),
            random.randint(50, 200),
            random.randint(50, 200),
        )
        return Platform(x, y, width, PLATFORM_HEIGHT, color)

    def spawn_platforms(self):
        if not self.platforms or max(p.rect.y for p in self.platforms) < SPAWN_Y_THRESHOLD:
            self.platforms.append(self.generate_platform())

    def update_platforms(self):
        for platform in self.platforms:
            platform.rect.y -= int(PLATFORM_SPEED * self.difficulty)
        self.platforms = [p for p in self.platforms if p.rect.bottom > 0]

    def check_collisions(self):
        self.player.on_ground = False
        if self.player.vel_y <= 0:
            return
        for platform in self.platforms:
            if self.player.rect.colliderect(platform.rect):
                if self.player.rect.bottom <= platform.rect.bottom:
                    self.player.rect.bottom = platform.rect.top
                    self.player.vel_y = JUMP_POWER
                    self.player.on_ground = True
                    return

    def update_score(self):
        current = HEIGHT - self.player.rect.y
        if current > self.score:
            self.score = current
        if self.score > self.best_score:
            self.best_score = self.score
        if self.score - self.last_difficulty_score >= 200:
            self.difficulty = min(MAX_DIFFICULTY, self.difficulty + DIFFICULTY_STEP)
            self.last_difficulty_score = self.score

    def handle_game_over(self):
        if self.player.rect.top > HEIGHT:
            self.game_over = True
            if self.last_game_over_time is None:
                self.last_game_over_time = pygame.time.get_ticks()
                self.register_failure()

        if self.game_over:
            now = pygame.time.get_ticks()
            if now - self.last_game_over_time >= RESTART_DELAY_MS:
                self.reset()

    def draw_ui(self):
        score_text = self.font.render(f"Score: {self.score}", True, TEXT_COLOR)
        best_text = self.font.render(f"Best: {self.best_score}", True, TEXT_COLOR)
        diff_text = self.font.render(f"Diff: {self.difficulty:.2f}", True, TEXT_COLOR)
        self.screen.blit(score_text, (10, 10))
        self.screen.blit(best_text, (10, 34))
        self.screen.blit(diff_text, (10, 58))

    def draw(self):
        self.screen.fill(WHITE)
        for platform in self.platforms:
            platform.draw(self.screen)
        self.player.draw(self.screen)
        self.draw_ui()
        pygame.display.update()

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            self.player.handle_input()
            self.player.apply_gravity()
            self.player.update()
            self.player.clamp_to_window()

            self.check_collisions()
            self.update_platforms()
            self.spawn_platforms()
            self.update_score()
            self.handle_game_over()
            self.draw()

        pygame.quit()
        sys.exit()

    def register_failure(self):
        checkpoint = int(self.score / FAILURE_WINDOW) * FAILURE_WINDOW
        self.failures_at_height[checkpoint] = self.failures_at_height.get(checkpoint, 0) + 1
        if self.failures_at_height[checkpoint] >= MAX_FAILURES_BEFORE_EASE:
            self.difficulty = max(MIN_DIFFICULTY, self.difficulty - DIFFICULTY_STEP)
            self.failures_at_height[checkpoint] = 0


if __name__ == "__main__":
    Game().run()
