import math
import random
import sys
import pygame

# Initialize Pygame
pygame.init()

# Window setup
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Platformer - JoJo Stand Coins")
clock = pygame.time.Clock()

# Colors
LIGHT_BLUE = (135, 206, 235)
TIME_STOP_BG = (75, 65, 110)
GREEN = (34, 139, 34)
RED = (220, 20, 60)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GOLD = (255, 215, 0)

# Stand Colors
KQ_PINK = (242, 162, 200)
SP_PURPLE = (138, 43, 226)
TH_BLUE = (0, 140, 255)
SF_GRAY = (130, 135, 145)
ENIGMA_PAPER = (245, 245, 235)
HARVEST_GREEN = (50, 205, 50)
CT_ORANGE = (210, 105, 30)  # Cheap Trick brown-orange
EXPLOSION_ORANGE = (255, 120, 0)

# Ground
GROUND_HEIGHT = 80
ground = pygame.Rect(0, HEIGHT - GROUND_HEIGHT, WIDTH, GROUND_HEIGHT)

# Player settings
PLAYER_WIDTH, PLAYER_HEIGHT = 40, 60
BASE_MOVE_SPEED = 5
BASE_GRAVITY = 0.6
BASE_JUMP_STRENGTH = -14

# Fonts
font = pygame.font.SysFont("Arial", 28, bold=True)
small_font = pygame.font.SysFont("Arial", 20, bold=True)
big_font = pygame.font.SysFont("Arial", 54, bold=True)

STAND_TYPES = [
    "killer_queen",
    "star_platinum",
    "the_hand",
    "super_fly",
    "enigma",
    "harvest",
    "cheap_trick",
]


def get_random_pos(size):
    x = random.randint(50, WIDTH - 50 - size)
    y = random.randint(ground.top - 170, ground.top - size - 10)
    return x, y


def reset_game():
    player = pygame.Rect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT)
    player.midbottom = (WIDTH // 2, ground.top)

    # Spawn 4 normal gold coins at once
    coins = []
    for _ in range(4):
        cx, cy = get_random_pos(24)
        coins.append(pygame.Rect(cx, cy, 24, 24))

    stand_coin = {
        "rect": pygame.Rect(0, 0, 34, 34),
        "type": random.choice(STAND_TYPES),
        "timer": 0,
    }
    stand_coin["rect"].topleft = get_random_pos(34)

    return {
        "player": player,
        "player_y": float(player.y),
        "vel_y": 0.0,
        "on_ground": True,
        "facing": 1,
        "score": 0,
        "time_left": 60.0,  # 60 seconds match limit
        "game_over": False,
        "coins": coins,
        "stand_coin": stand_coin,
        # Active Stand effect timers (in frames, 60 FPS)
        "time_stop_timer": 0,      # Star Platinum (2s = 120 frames)
        "tower_zone": None,        # Super Fly cage rect
        "tower_timer": 0,          # Super Fly active cage (4s = 240 frames)
        "metal_timer": 0,          # Metal penalty (2s = 120 frames)
        "paper_timer": 0,          # Enigma paper form (3s = 180 frames)
        "reapers": [],             # Harvest minions list
        "reaper_timer": 0,         # Harvest duration (5s = 300 frames)
        "cheap_trick_timer": 0,    # Cheap Trick on back (4s = 240 frames)
        "status_msg": "",
        "status_timer": 0,
        # Visual effects
        "explosion": None,
        "slash_line": None,
    }


def trigger_status(state, text):
    state["status_msg"] = text
    state["status_timer"] = 120


def draw_stand_coin(surface, stand_coin):
    rect = stand_coin["rect"]
    stype = stand_coin["type"]
    cx, cy = rect.center
    r = rect.width // 2

    if stype == "killer_queen":
        # Pink cat-skull
        pygame.draw.polygon(surface, KQ_PINK, [(cx - r + 2, cy - 4), (cx - r + 5, cy - r - 5), (cx - 2, cy - r + 3)])
        pygame.draw.polygon(surface, KQ_PINK, [(cx + r - 2, cy - 4), (cx + r - 5, cy - r - 5), (cx + 2, cy - r + 3)])
        pygame.draw.circle(surface, KQ_PINK, (cx, cy), r)
        pygame.draw.circle(surface, BLACK, (cx, cy), r, 2)
        pygame.draw.ellipse(surface, GOLD, (cx - 9, cy - 4, 6, 8))
        pygame.draw.ellipse(surface, GOLD, (cx + 3, cy - 4, 6, 8))

    elif stype == "star_platinum":
        # Purple coin with gold star
        pygame.draw.circle(surface, SP_PURPLE, (cx, cy), r)
        pygame.draw.circle(surface, GOLD, (cx, cy), r, 2)
        pygame.draw.polygon(surface, GOLD, [(cx, cy - 10), (cx + 8, cy + 7), (cx - 9, cy - 3), (cx + 9, cy - 3), (cx - 8, cy + 7)])

    elif stype == "the_hand":
        # Blue coin with white space-slash
        pygame.draw.circle(surface, TH_BLUE, (cx, cy), r)
        pygame.draw.circle(surface, WHITE, (cx, cy), r, 2)
        pygame.draw.line(surface, WHITE, (cx - 8, cy + 8), (cx + 8, cy - 8), 4)

    elif stype == "super_fly":
        # Gray tower grid coin
        pygame.draw.rect(surface, SF_GRAY, rect, border_radius=6)
        pygame.draw.rect(surface, BLACK, rect, 2, border_radius=6)
        pygame.draw.line(surface, BLACK, (cx, rect.top), (cx, rect.bottom), 2)
        pygame.draw.line(surface, BLACK, (rect.left, cy), (rect.right, cy), 2)

    elif stype == "enigma":
        # Folded white paper sheet
        paper = pygame.Rect(cx - 10, cy - 12, 20, 24)
        pygame.draw.rect(surface, ENIGMA_PAPER, paper)
        pygame.draw.rect(surface, BLACK, paper, 2)
        pygame.draw.line(surface, BLACK, (cx - 5, cy - 4), (cx + 5, cy - 4), 2)
        pygame.draw.line(surface, BLACK, (cx - 5, cy + 2), (cx + 5, cy + 2), 2)

    elif stype == "harvest":
        # Green-gold reaper coin with scythe blade
        pygame.draw.circle(surface, HARVEST_GREEN, (cx, cy), r)
        pygame.draw.circle(surface, GOLD, (cx, cy), r, 2)
        pygame.draw.arc(surface, WHITE, (cx - 10, cy - 10, 20, 16), 0.2, 3.0, 3)
        pygame.draw.line(surface, GOLD, (cx + 4, cy - 6), (cx - 4, cy + 10), 2)

    elif stype == "cheap_trick":
        # Brown-orange gremlin coin with horns and sneaky eyes
        pygame.draw.polygon(surface, CT_ORANGE, [(cx - 12, cy - 8), (cx - 16, cy - 18), (cx - 4, cy - 12)])
        pygame.draw.polygon(surface, CT_ORANGE, [(cx + 12, cy - 8), (cx + 16, cy - 18), (cx + 4, cy - 12)])
        pygame.draw.circle(surface, CT_ORANGE, (cx, cy), r)
        pygame.draw.circle(surface, BLACK, (cx, cy), r, 2)
        pygame.draw.circle(surface, WHITE, (cx - 6, cy - 2), 4)
        pygame.draw.circle(surface, WHITE, (cx + 6, cy - 2), 4)
        pygame.draw.circle(surface, BLACK, (cx - 6, cy - 2), 2)
        pygame.draw.circle(surface, BLACK, (cx + 6, cy - 2), 2)


state = reset_game()

# Main game loop
running = True
while running:
    dt = clock.tick(60) / 1000.0  # Delta time in seconds

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if state["game_over"] and event.key == pygame.K_r:
                state = reset_game()
            elif not state["game_over"]:
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and state["on_ground"]:
                    jump = BASE_JUMP_STRENGTH
                    if state["metal_timer"] > 0:
                        jump *= 0.65
                    if state["cheap_trick_timer"] > 0:
                        jump *= 0.55  # Lower jump while Cheap Trick is on the player's back
                    state["vel_y"] = jump
                    state["on_ground"] = False

    if not state["game_over"]:
        player = state["player"]

        # Update match timer (paused during Star Platinum Time Stop)
        if state["time_stop_timer"] > 0:
            state["time_stop_timer"] -= 1
        else:
            state["time_left"] -= dt
            if state["time_left"] <= 0:
                state["time_left"] = 0
                state["game_over"] = True

        # Active transformation modifiers
        move_speed = BASE_MOVE_SPEED
        gravity = BASE_GRAVITY
        player.width = PLAYER_WIDTH

        if state["metal_timer"] > 0:
            state["metal_timer"] -= 1
            move_speed = 2.2
            gravity = 1.1

        if state["paper_timer"] > 0:
            state["paper_timer"] -= 1
            player.width = 14  # Thin like a sheet of paper
            gravity = 0.18     # Floats slowly down
            player.x += int(math.sin(pygame.time.get_ticks() * 0.01) * 2)  # Light wind drift

        if state["cheap_trick_timer"] > 0:
            state["cheap_trick_timer"] -= 1

        # Player horizontal movement
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            player.x -= move_speed
            state["facing"] = -1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            player.x += move_speed
            state["facing"] = 1

        player.clamp_ip(screen.get_rect())

        # Gravity and vertical movement
        state["vel_y"] += gravity
        state["player_y"] += state["vel_y"]
        player.y = round(state["player_y"])

        if player.bottom >= ground.top:
            player.bottom = ground.top
            state["player_y"] = float(player.y)
            state["vel_y"] = 0.0
            state["on_ground"] = True

        # Super Fly (Tower) zone check
        if state["tower_timer"] > 0 and state["tower_zone"] is not None:
            state["tower_timer"] -= 1
            if not state["tower_zone"].contains(player):
                state["metal_timer"] = 120  # Turn into heavy metal for 2s
                state["tower_timer"] = 0
                state["tower_zone"] = None
                trigger_status(state, "SUPER FLY: Left the tower! Turned to METAL!")
            elif state["tower_timer"] == 0:
                state["tower_zone"] = None

        # Collect normal gold coins (+10 pts)
        for coin in state["coins"]:
            if player.colliderect(coin):
                state["score"] += 10
                coin.topleft = get_random_pos(24)

        # Collect Stand Coin
        sc = state["stand_coin"]
        if player.colliderect(sc["rect"]):
            stype = sc["type"]

            if stype == "killer_queen":
                state["score"] = max(0, state["score"] - 15)
                state["explosion"] = [sc["rect"].center, 10, 18]
                trigger_status(state, "KILLER QUEEN: Bomb exploded! -15 pts")

            elif stype == "star_platinum":
                state["time_stop_timer"] = 120  # 2 seconds
                trigger_status(state, "STAR PLATINUM: Time stopped for 2s!")

            elif stype == "the_hand":
                nearest = min(state["coins"], key=lambda c: math.hypot(c.centerx - player.centerx, c.centery - player.centery))
                old_pos = player.center
                player.center = nearest.center
                state["player_y"] = float(player.y)
                state["vel_y"] = 0.0
                state["slash_line"] = [old_pos, player.center, 15]
                trigger_status(state, "THE HAND: Space erased! Teleported to coin!")

            elif stype == "super_fly":
                state["tower_zone"] = player.inflate(110, 90)
                state["tower_timer"] = 240  # Stay inside for 4 seconds
                trigger_status(state, "SUPER FLY: Stay inside the cage for 4s!")

            elif stype == "enigma":
                state["paper_timer"] = 180  # 3 seconds
                trigger_status(state, "ENIGMA: Turned into paper for 3s!")

            elif stype == "harvest":
                state["reaper_timer"] = 300  # 5 seconds
                state["reapers"] = [
                    pygame.Rect(player.centerx + offset, player.centery - 20, 16, 16)
                    for offset in (-25, 0, 25)
                ]
                trigger_status(state, "HARVEST: 3 Reapers collecting coins for 5s!")

            elif stype == "cheap_trick":
                state["cheap_trick_timer"] = 240  # 4 seconds
                trigger_status(state, "CHEAP TRICK: Attached to your back! Jump reduced for 4s!")

            # Respawn new random Stand coin
            sc["type"] = random.choice(STAND_TYPES)
            sc["rect"].topleft = get_random_pos(34)
            sc["timer"] = 0

        # Relocate Stand coin every 7 seconds if uncollected (paused in Time Stop)
        if state["time_stop_timer"] == 0:
            sc["timer"] += 1
            if sc["timer"] >= 420:
                sc["type"] = random.choice(STAND_TYPES)
                sc["rect"].topleft = get_random_pos(34)
                sc["timer"] = 0

        # Update Harvest Reapers (autonomous coin collectors)
        if state["reaper_timer"] > 0:
            state["reaper_timer"] -= 1
            for reaper in state["reapers"]:
                target = min(state["coins"], key=lambda c: math.hypot(c.centerx - reaper.centerx, c.centery - reaper.centery))
                dx = target.centerx - reaper.centerx
                dy = target.centery - reaper.centery
                dist = max(1.0, math.hypot(dx, dy))
                reaper.x += round((dx / dist) * 6)
                reaper.y += round((dy / dist) * 6)

                if reaper.colliderect(target):
                    state["score"] += 10
                    target.topleft = get_random_pos(24)
            if state["reaper_timer"] == 0:
                state["reapers"] = []

    # --- DRAWING ---
    screen.fill(TIME_STOP_BG if state["time_stop_timer"] > 0 else LIGHT_BLUE)
    pygame.draw.rect(screen, GREEN, ground)

    # Draw gold coins
    for coin in state["coins"]:
        pygame.draw.ellipse(screen, GOLD, coin)
        pygame.draw.ellipse(screen, BLACK, coin, 2)

    # Draw Stand coin
    draw_stand_coin(screen, state["stand_coin"])

    # Draw Super Fly tower cage if active
    if state["tower_zone"] is not None:
        pygame.draw.rect(screen, SF_GRAY, state["tower_zone"], 4)

    # Draw player (color changes based on Metal or Paper state)
    player = state["player"]
    player_color = RED
    if state["metal_timer"] > 0:
        player_color = SF_GRAY
    elif state["paper_timer"] > 0:
        player_color = ENIGMA_PAPER

    pygame.draw.rect(screen, player_color, player)
    pygame.draw.rect(screen, BLACK, player, 2)

    # Draw Cheap Trick clinging to the player's back when active
    if state["cheap_trick_timer"] > 0:
        back_x = player.left - 10 if state["facing"] == 1 else player.right + 10
        back_y = player.centery - 4
        pygame.draw.circle(screen, CT_ORANGE, (back_x, back_y), 11)
        pygame.draw.circle(screen, BLACK, (back_x, back_y), 11, 2)
        pygame.draw.circle(screen, WHITE, (back_x - state["facing"] * 3, back_y - 2), 3)

    # Eyes
    eye_y = player.top + 18
    eye_x = player.centerx + state["facing"] * (3 if state["paper_timer"] > 0 else 8)
    pygame.draw.circle(screen, WHITE, (eye_x, eye_y), 5)
    pygame.draw.circle(screen, BLACK, (eye_x + state["facing"] * 2, eye_y), 2)

    # Draw Harvest Reapers
    for reaper in state["reapers"]:
        pygame.draw.circle(screen, HARVEST_GREEN, reaper.center, 8)
        pygame.draw.circle(screen, GOLD, reaper.center, 8, 2)

    # Draw Killer Queen explosion
    if state["explosion"] is not None:
        pos, rad, timer = state["explosion"]
        pygame.draw.circle(screen, KQ_PINK, pos, rad)
        pygame.draw.circle(screen, EXPLOSION_ORANGE, pos, max(4, rad - 10), 4)
        state["explosion"][1] += 5
        state["explosion"][2] -= 1
        if state["explosion"][2] <= 0:
            state["explosion"] = None

    # Draw The Hand space slash
    if state["slash_line"] is not None:
        p1, p2, timer = state["slash_line"]
        pygame.draw.line(screen, TH_BLUE, p1, p2, 6)
        pygame.draw.line(screen, WHITE, p1, p2, 2)
        state["slash_line"][2] -= 1
        if state["slash_line"][2] <= 0:
            state["slash_line"] = None

    # UI: Score & Timer
    text_color = WHITE if state["time_stop_timer"] > 0 else BLACK
    score_text = font.render(f"Points: {state['score']}", True, text_color)
    time_text = font.render(f"Time: {math.ceil(state['time_left'])}s", True, text_color)
    screen.blit(score_text, (20, 15))
    screen.blit(time_text, (WIDTH - 150, 15))

    # Active Stand notification banner
    if state["status_timer"] > 0:
        state["status_timer"] -= 1
        msg_surf = small_font.render(state["status_msg"], True, text_color)
        screen.blit(msg_surf, (WIDTH // 2 - msg_surf.get_width() // 2, 55))

    # Game Over screen
    if state["game_over"]:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        go_text = big_font.render("TIME'S UP!", True, GOLD)
        final_score = font.render(f"Final Score: {state['score']}", True, WHITE)
        restart_text = small_font.render("Press R to play again", True, WHITE)

        screen.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, HEIGHT // 2 - 80))
        screen.blit(final_score, (WIDTH // 2 - final_score.get_width() // 2, HEIGHT // 2 - 10))
        screen.blit(restart_text, (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 40))

    pygame.display.flip()

pygame.quit()
sys.exit()
