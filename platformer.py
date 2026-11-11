import sys
import pygame

# Initialize Pygame
pygame.init()

# Window setup
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Platformer Starter")
clock = pygame.time.Clock()

# Colors
LIGHT_BLUE = (135, 206, 235)
GREEN = (34, 139, 34)
RED = (220, 20, 60)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Ground: static green rectangle at the bottom of the screen
GROUND_HEIGHT = 80
ground = pygame.Rect(0, HEIGHT - GROUND_HEIGHT, WIDTH, GROUND_HEIGHT)

# Character: red rectangle standing on top of the ground
PLAYER_WIDTH, PLAYER_HEIGHT = 40, 60
player = pygame.Rect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT)
player.midbottom = (WIDTH // 2, ground.top)

# Movement settings
MOVE_SPEED = 5
GRAVITY = 0.6
JUMP_STRENGTH = -14

# Movement state
player_y = float(player.y)  # exact vertical position (rect only stores integers)
vel_y = 0.0
on_ground = True
facing = 1  # 1 = right, -1 = left

# Main game loop
running = True
while running:
    # Handle events (including the window close button)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        # Jump (only when standing on the ground)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and on_ground:
                vel_y = JUMP_STRENGTH
                on_ground = False

    # Move left / right
    keys = pygame.key.get_pressed()
    if keys[pygame.K_LEFT] or keys[pygame.K_a]:
        player.x -= MOVE_SPEED
        facing = -1
    if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
        player.x += MOVE_SPEED
        facing = 1

    # Keep the player inside the window
    player.clamp_ip(screen.get_rect())

    # Gravity and vertical movement
    vel_y += GRAVITY
    player_y += vel_y
    player.y = round(player_y)

    # Landing on the ground
    if player.bottom >= ground.top:
        player.bottom = ground.top
        player_y = float(player.y)
        vel_y = 0.0
        on_ground = True

    # Draw everything
    screen.fill(LIGHT_BLUE)
    pygame.draw.rect(screen, GREEN, ground)
    pygame.draw.rect(screen, RED, player)

    # Little eyes that look in the walking direction
    eye_y = player.top + 18
    eye_x = player.centerx + facing * 8
    pygame.draw.circle(screen, WHITE, (eye_x, eye_y), 7)
    pygame.draw.circle(screen, BLACK, (eye_x + facing * 2, eye_y), 3)

    # Update the display and cap the frame rate at 60 FPS
    pygame.display.flip()
    clock.tick(60)

# Clean shutdown
pygame.quit()
sys.exit()