
import math
import random
import sys
import pygame

# Match length – override via command-line arg (e.g. python enemies.py 90)
MATCH_TIME = 60.0
if len(sys.argv) > 1:
    try:
        MATCH_TIME = float(sys.argv[1])
    except ValueError:
        pass
    
# Initialize Pygame
pygame.init()

# Window setup
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Stand Coins")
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
SP_HAIR = (30, 25, 45)
SP_SKIN = (185, 145, 235)
TH_BLUE = (0, 140, 255)
TH_LIGHT = (140, 220, 255)
SF_GRAY = (130, 135, 145)
SF_DARK = (75, 80, 90)
ENIGMA_PAPER = (245, 245, 235)
ENIGMA_BLUE = (70, 90, 160)
HARVEST_GREEN = (110, 210, 70)
HARVEST_GOLD = (240, 200, 40)
CT_ORANGE = (210, 105, 30)
CT_RED = (180, 40, 30)
ECHOES_GREEN = (40, 180, 99)
ECHOES_LIGHT = (130, 235, 160)
ECHOES_ORANGE = (255, 140, 0)
LOCK_GOLD = (212, 175, 55)
ARROW_GOLD = (255, 195, 0)
ARROW_PURPLE = (90, 30, 140)
EXPLOSION_ORANGE = (255, 120, 0)

# Ground
GROUND_HEIGHT = 80
ground = pygame.Rect(0, HEIGHT - GROUND_HEIGHT, WIDTH, GROUND_HEIGHT)

# Player settings
PLAYER_WIDTH, PLAYER_HEIGHT = 40, 60
BASE_MOVE_SPEED = 5
BASE_GRAVITY = 0.6
BASE_JUMP_STRENGTH = -14

# How long "TIME'S UP!" is shown before returning to the menu (60 FPS → 45 ≈ 0.75s)
EXIT_DELAY_FRAMES = 45

# Fonts
font = pygame.font.SysFont("Arial", 28, bold=True)
small_font = pygame.font.SysFont("Arial", 20, bold=True)
sfx_font = pygame.font.SysFont("Arial", 18, bold=True)
big_font = pygame.font.SysFont("Arial", 54, bold=True)

STAND_TYPES = [
    "killer_queen",
    "star_platinum",
    "the_hand",
    "super_fly",
    "enigma",
    "harvest",
    "cheap_trick",
    "echoes_act3",
    "echoes_act2",
    "the_lock",
]


def get_random_pos(size):
    x = random.randint(50, WIDTH - 50 - size)
    y = random.randint(ground.top - 170, ground.top - size - 10)
    return x, y


def spawn_stand_coin(state_or_counter):
    # Every 2nd Stand coin is a Mystery Stand Arrow (?) coin
    is_mystery = (state_or_counter % 2 == 0)
    rect = pygame.Rect(0, 0, 38, 38)
    rect.topleft = get_random_pos(38)
    return {
        "rect": rect,
        "type": random.choice(STAND_TYPES),
        "mystery": is_mystery,
        "timer": 0,
    }


def reset_game():
    player = pygame.Rect(0, 0, PLAYER_WIDTH, PLAYER_HEIGHT)
    player.midbottom = (WIDTH // 2, ground.top)

    # Spawn 4 normal gold coins at once
    coins = []
    for _ in range(4):
        cx, cy = get_random_pos(24)
        coins.append(pygame.Rect(cx, cy, 24, 24))

    spawn_count = 1
    stand_coin = spawn_stand_coin(spawn_count)

    return {
        "player": player,
        "player_y": float(player.y),
        "vel_y": 0.0,
        "on_ground": True,
        "facing": 1,
        "score": 0,
        "time_left": MATCH_TIME,
        "game_over": False,
        "game_over_timer": 0,
        "coins": coins,
        "stand_coin": stand_coin,
        "spawn_count": spawn_count,
        # Active Stand effect timers (in frames, 60 FPS)
        "time_stop_timer": 0,      # Star Platinum (2s = 120 frames)
        "tower_zone": None,        # Super Fly cage rect
        "tower_timer": 0,          # Super Fly active cage (4s = 240 frames)
        "metal_timer": 0,          # Metal penalty (2s = 120 frames)
        "paper_timer": 0,          # Enigma paper form (3s = 180 frames)
        "reapers": [],             # Harvest minions list
        "reaper_timer": 0,         # Harvest duration (5s = 300 frames)
        "cheap_trick_timer": 0,    # Cheap Trick on back (4s = 240 frames)
        "lock_timer": 0,           # The Lock guilt penalty (4s = 240 frames)
        "sfx_traps": [],           # Echoes Act 2 sound-effect traps on the ground
        "kq_bombs": [],            # Delayed Killer Queen bombs: {pos, timer, radius}
        "status_msg": "",
        "status_timer": 0,
        # Visual effects
        "explosion": None,
        "slash_line": None,
        "freeze_wave": None,
    }


def trigger_status(state, text):
    state["status_msg"] = text
    state["status_timer"] = 135


def draw_stand_coin(surface, stand_coin):
    rect = stand_coin["rect"]
    cx, cy = rect.center
    r = rect.width // 2

    # Mystery Stand Arrow (?) coin
    if stand_coin["mystery"]:
        pygame.draw.circle(surface, ARROW_PURPLE, (cx, cy), r)
        pygame.draw.circle(surface, ARROW_GOLD, (cx, cy), r, 3)
        # Stand Arrow head silhouette
        arrow_pts = [
            (cx, cy - r + 3),
            (cx + 10, cy - 2),
            (cx + 4, cy - 2),
            (cx + 4, cy + r - 5),
            (cx - 4, cy + r - 5),
            (cx - 4, cy - 2),
            (cx - 10, cy - 2),
        ]
        pygame.draw.polygon(surface, ARROW_GOLD, arrow_pts)
        pygame.draw.polygon(surface, BLACK, arrow_pts, 1)
        q_lbl = sfx_font.render("?", True, ARROW_PURPLE)
        surface.blit(q_lbl, (cx - q_lbl.get_width() // 2, cy - 4))
        return

    stype = stand_coin["type"]

    if stype == "killer_queen":
        # Pink cat-skull with ears, golden slit eyes and skull jaw
        pygame.draw.polygon(surface, KQ_PINK, [(cx - r + 2, cy - 4), (cx - r + 5, cy - r - 6), (cx - 2, cy - r + 3)])
        pygame.draw.polygon(surface, BLACK, [(cx - r + 2, cy - 4), (cx - r + 5, cy - r - 6), (cx - 2, cy - r + 3)], 2)
        pygame.draw.polygon(surface, KQ_PINK, [(cx + r - 2, cy - 4), (cx + r - 5, cy - r - 6), (cx + 2, cy - r + 3)])
        pygame.draw.polygon(surface, BLACK, [(cx + r - 2, cy - 4), (cx + r - 5, cy - r - 6), (cx + 2, cy - r + 3)], 2)
        pygame.draw.circle(surface, KQ_PINK, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        # Jaw
        jaw = pygame.Rect(cx - 7, cy + r - 7, 14, 7)
        pygame.draw.rect(surface, KQ_PINK, jaw)
        pygame.draw.rect(surface, BLACK, jaw, 2)
        # Cat eyes
        pygame.draw.ellipse(surface, GOLD, (cx - 10, cy - 5, 7, 9))
        pygame.draw.ellipse(surface, GOLD, (cx + 3, cy - 5, 7, 9))
        pygame.draw.line(surface, BLACK, (cx - 7, cy - 4), (cx - 7, cy + 3), 2)
        pygame.draw.line(surface, BLACK, (cx + 6, cy - 4), (cx + 6, cy + 3), 2)

    elif stype == "star_platinum":
        # Star Platinum face with spiky hair, golden headband & purple skin
        spiky_hair = [
            (cx - r, cy),
            (cx - r - 3, cy - 10),
            (cx - 8, cy - r - 5),
            (cx, cy - r - 8),
            (cx + 8, cy - r - 5),
            (cx + r + 3, cy - 10),
            (cx + r, cy),
        ]
        pygame.draw.polygon(surface, SP_HAIR, spiky_hair)
        pygame.draw.polygon(surface, BLACK, spiky_hair, 2)
        pygame.draw.circle(surface, SP_SKIN, (cx, cy + 2), r - 3)
        pygame.draw.circle(surface, BLACK, (cx, cy + 2), r - 3, 2)
        # Golden headband with star
        pygame.draw.rect(surface, GOLD, (cx - r + 4, cy - 8, (r - 4) * 2, 5))
        pygame.draw.circle(surface, SP_PURPLE, (cx, cy - 6), 3)
        # Fierce eyes
        pygame.draw.ellipse(surface, WHITE, (cx - 9, cy - 2, 6, 5))
        pygame.draw.ellipse(surface, WHITE, (cx + 3, cy - 2, 6, 5))
        pygame.draw.circle(surface, SP_PURPLE, (cx - 6, cy), 2)
        pygame.draw.circle(surface, SP_PURPLE, (cx + 6, cy), 2)

    elif stype == "the_hand":
        # The Hand helmet/face with white visor fins, blue head & glowing right palm
        pygame.draw.circle(surface, TH_BLUE, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        # Side helmet fins
        pygame.draw.polygon(surface, WHITE, [(cx - r, cy - 2), (cx - r - 5, cy - 10), (cx - r + 4, cy - 10)])
        pygame.draw.polygon(surface, WHITE, [(cx + r, cy - 2), (cx + r + 5, cy - 10), (cx + r - 4, cy - 10)])
        # Yellow eyes + visor line
        pygame.draw.line(surface, WHITE, (cx - 10, cy - 5), (cx + 10, cy - 5), 3)
        pygame.draw.circle(surface, GOLD, (cx - 6, cy - 1), 3)
        pygame.draw.circle(surface, GOLD, (cx + 6, cy - 1), 3)
        # Glowing space-erasing hand palm at bottom-right
        palm = pygame.Rect(cx + 2, cy + 3, 13, 13)
        pygame.draw.rect(surface, TH_LIGHT, palm, border_radius=3)
        pygame.draw.rect(surface, WHITE, palm, 2, border_radius=3)

    elif stype == "super_fly":
        # Miniature steel transmission pylon / tower silhouette
        pygame.draw.circle(surface, LIGHT_BLUE, (cx, cy), r)
        pygame.draw.circle(surface, SF_DARK, (cx, cy), r, 2)
        # Pylon A-frame legs and top spire
        tower_pts = [(cx, cy - r + 3), (cx - 12, cy + r - 4), (cx + 12, cy + r - 4)]
        pygame.draw.polygon(surface, SF_GRAY, tower_pts, 3)
        # Crossbeams
        pygame.draw.line(surface, SF_DARK, (cx - 13, cy - 4), (cx + 13, cy - 4), 3)
        pygame.draw.line(surface, SF_DARK, (cx - 15, cy + 4), (cx + 15, cy + 4), 3)
        pygame.draw.line(surface, SF_DARK, (cx - 6, cy - 4), (cx + 8, cy + 12), 2)
        pygame.draw.line(surface, SF_DARK, (cx + 6, cy - 4), (cx - 8, cy + 12), 2)

    elif stype == "enigma":
        # Enigma hooded face with blue hood, golden eyes & folded paper corner
        pygame.draw.circle(surface, ENIGMA_BLUE, (cx, cy), r)
        pygame.draw.circle(surface, BLACK, (cx, cy), r, 2)
        # Inner pale mask face
        pygame.draw.ellipse(surface, ENIGMA_PAPER, (cx - 11, cy - 9, 22, 22))
        pygame.draw.ellipse(surface, BLACK, (cx - 11, cy - 9, 22, 22), 1)
        # Hood peak
        pygame.draw.polygon(surface, ENIGMA_BLUE, [(cx - 10, cy - 8), (cx, cy - 2), (cx + 10, cy - 8)])
        # Slanted golden eyes
        pygame.draw.line(surface, GOLD, (cx - 8, cy - 1), (cx - 3, cy + 1), 3)
        pygame.draw.line(surface, GOLD, (cx + 8, cy - 1), (cx + 3, cy + 1), 3)
        # Folded paper corner flap
        pygame.draw.polygon(surface, WHITE, [(cx + 4, cy + 4), (cx + r, cy + 4), (cx + 4, cy + r)])
        pygame.draw.polygon(surface, BLACK, [(cx + 4, cy + 4), (cx + r, cy + 4), (cx + 4, cy + r)], 1)

    elif stype == "harvest":
        # Harvest spiky-headed gold/green bug-like Stand head
        pygame.draw.circle(surface, HARVEST_GOLD, (cx, cy + 1), r - 2)
        pygame.draw.circle(surface, BLACK, (cx, cy + 1), r - 2, 2)
        # Signature crown spikes on top of head
        for sx in (-8, 0, 8):
            pygame.draw.polygon(surface, HARVEST_GREEN, [(cx + sx - 3, cy - r + 4), (cx + sx, cy - r - 5), (cx + sx + 3, cy - r + 4)])
            pygame.draw.polygon(surface, BLACK, [(cx + sx - 3, cy - r + 4), (cx + sx, cy - r - 5), (cx + sx + 3, cy - r + 4)], 1)
        # Big compound insect eyes
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx - 11, cy - 4, 8, 9))
        pygame.draw.ellipse(surface, BLACK, (cx - 11, cy - 4, 8, 9), 1)
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx + 3, cy - 4, 8, 9))
        pygame.draw.ellipse(surface, BLACK, (cx + 3, cy - 4, 8, 9), 1)

    elif stype == "cheap_trick":
        # Cheap Trick creepy gremlin face with horns, big grin & round eyes
        pygame.draw.polygon(surface, CT_ORANGE, [(cx - 12, cy - 8), (cx - 17, cy - 20), (cx - 4, cy - 12)])
        pygame.draw.polygon(surface, BLACK, [(cx - 12, cy - 8), (cx - 17, cy - 20), (cx - 4, cy - 12)], 2)
        pygame.draw.polygon(surface, CT_ORANGE, [(cx + 12, cy - 8), (cx + 17, cy - 20), (cx + 4, cy - 12)])
        pygame.draw.polygon(surface, BLACK, [(cx + 12, cy - 8), (cx + 17, cy - 20), (cx + 4, cy - 12)], 2)
        pygame.draw.circle(surface, CT_ORANGE, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        # Wide creepy eyes
        pygame.draw.circle(surface, WHITE, (cx - 6, cy - 3), 5)
        pygame.draw.circle(surface, WHITE, (cx + 6, cy - 3), 5)
        pygame.draw.circle(surface, CT_RED, (cx - 6, cy - 3), 2)
        pygame.draw.circle(surface, CT_RED, (cx + 6, cy - 3), 2)
        # Wicked grin
        pygame.draw.arc(surface, WHITE, (cx - 9, cy + 1, 18, 10), math.pi, 2 * math.pi, 3)

    elif stype == "echoes_act3":
        # Echoes Act 3 robotic green-white head with visor and "3" crest
        pygame.draw.circle(surface, ECHOES_GREEN, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        # White helmet crest & ears
        pygame.draw.rect(surface, WHITE, (cx - 4, cy - r - 2, 8, 10), border_radius=2)
        pygame.draw.rect(surface, BLACK, (cx - 4, cy - r - 2, 8, 10), 1, border_radius=2)
        # Robotic visor eyes
        pygame.draw.rect(surface, ECHOES_LIGHT, (cx - 11, cy - 3, 22, 7), border_radius=3)
        pygame.draw.rect(surface, BLACK, (cx - 11, cy - 3, 22, 7), 1, border_radius=3)
        pygame.draw.circle(surface, BLACK, (cx - 5, cy), 2)
        pygame.draw.circle(surface, BLACK, (cx + 5, cy), 2)

    elif stype == "echoes_act2":
        # Echoes Act 2 streamlined larva/amphibian green head with long tail-crest
        pygame.draw.polygon(surface, ECHOES_GREEN, [(cx - 6, cy - r + 2), (cx + 12, cy - r - 6), (cx + 8, cy - 4)])
        pygame.draw.polygon(surface, BLACK, [(cx - 6, cy - r + 2), (cx + 12, cy - r - 6), (cx + 8, cy - 4)], 2)
        pygame.draw.circle(surface, ECHOES_LIGHT, (cx, cy + 1), r - 2)
        pygame.draw.circle(surface, BLACK, (cx, cy + 1), r - 2, 2)
        # Goggle-like eyes
        pygame.draw.circle(surface, WHITE, (cx - 6, cy - 1), 5)
        pygame.draw.circle(surface, BLACK, (cx - 6, cy - 1), 5, 1)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx - 6, cy - 1), 2)
        pygame.draw.circle(surface, WHITE, (cx + 6, cy - 1), 5)
        pygame.draw.circle(surface, BLACK, (cx + 6, cy - 1), 5, 1)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx + 6, cy - 1), 2)

    elif stype == "the_lock":
        # Ornate golden guilt padlock with heart/keyhole emblem
        pygame.draw.arc(surface, SF_GRAY, (cx - 9, cy - r - 2, 18, 18), 0, math.pi, 4)
        body = pygame.Rect(cx - 12, cy - 4, 24, 20)
        pygame.draw.rect(surface, LOCK_GOLD, body, border_radius=5)
        pygame.draw.rect(surface, BLACK, body, 2, border_radius=5)
        # Keyhole
        pygame.draw.circle(surface, BLACK, (cx, cy + 3), 3)
        pygame.draw.polygon(surface, BLACK, [(cx - 2, cy + 4), (cx + 2, cy + 4), (cx + 3, cy + 11), (cx - 3, cy + 11)])


state = reset_game()

# Main game loop
running = True
while running:
    dt = clock.tick(60) / 1000.0  # Delta time in seconds

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if not state["game_over"]:
                if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and state["on_ground"]:
                    jump = BASE_JUMP_STRENGTH
                    if state["metal_timer"] > 0:
                        jump *= 0.65
                    if state["cheap_trick_timer"] > 0:
                        jump *= 0.55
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
                state["game_over_timer"] = EXIT_DELAY_FRAMES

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
            player.width = 14
            gravity = 0.18
            player.x += int(math.sin(pygame.time.get_ticks() * 0.01) * 2)

        if state["cheap_trick_timer"] > 0:
            state["cheap_trick_timer"] -= 1

        # The Lock: slows player down proportionally to their current score for 4 seconds
        if state["lock_timer"] > 0:
            state["lock_timer"] -= 1
            guilt_slow = min(2.8, (state["score"] / 100.0) * 1.5)
            move_speed = max(1.6, move_speed - guilt_slow)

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

        # Delayed Killer Queen bombs update (Risk & Reward: escape blast radius in 1.2s for +30 pts!)
        for bomb in state["kq_bombs"][:]:
            if state["time_stop_timer"] == 0:
                bomb["timer"] -= 1
            if bomb["timer"] <= 0:
                bx, by = bomb["pos"]
                dist = math.hypot(player.centerx - bx, player.centery - by)
                state["explosion"] = [(bx, by), 15, 18]
                if dist > bomb["radius"]:
                    state["score"] += 30
                    trigger_status(state, "KILLER QUEEN: Escaped the blast! +30 pts!")
                else:
                    state["score"] = max(0, state["score"] - 15)
                    trigger_status(state, "KILLER QUEEN: Caught in blast! -15 pts!")
                state["kq_bombs"].remove(bomb)

        # Echoes Act 2 SFX Traps check & update
        for trap in state["sfx_traps"][:]:
            trap["timer"] -= 1
            if trap["timer"] <= 0:
                state["sfx_traps"].remove(trap)
                continue
            if player.colliderect(trap["rect"]):
                if trap["kind"] == "BOING":
                    state["vel_y"] = -20.0
                    state["on_ground"] = False
                    trigger_status(state, "ECHOES ACT 2: BOING! Launched up!")
                elif trap["kind"] == "WHOOSH":
                    push_dir = 1 if player.centerx < WIDTH // 2 else -1
                    player.x += push_dir * 140
                    player.clamp_ip(screen.get_rect())
                    trigger_status(state, "ECHOES ACT 2: WHOOSH! Blown away!")
                state["sfx_traps"].remove(trap)

        # Super Fly (Tower) zone check (+30 pts reward if player stays inside for 4s!)
        if state["tower_timer"] > 0 and state["tower_zone"] is not None:
            state["tower_timer"] -= 1
            if not state["tower_zone"].contains(player):
                state["metal_timer"] = 120
                state["tower_timer"] = 0
                state["tower_zone"] = None
                trigger_status(state, "SUPER FLY: Left the tower! Turned to METAL!")
            elif state["tower_timer"] == 0:
                state["tower_zone"] = None
                state["score"] += 30
                trigger_status(state, "SUPER FLY: Survived the tower! +30 pts!")

        # Collect normal gold coins (+10 pts)
        for coin in state["coins"]:
            if player.colliderect(coin):
                state["score"] += 10
                coin.topleft = get_random_pos(24)

        # Collect Stand Coin (Risk & Reward + Mystery Arrow bonus)
        sc = state["stand_coin"]
        if player.colliderect(sc["rect"]):
            stype = sc["type"]
            mystery_bonus = 15 if sc["mystery"] else 0
            if mystery_bonus > 0:
                state["score"] += mystery_bonus

            if stype == "killer_queen":
                state["kq_bombs"].append({
                    "pos": sc["rect"].center,
                    "timer": 72,
                    "radius": 115,
                })
                trigger_status(state, f"KILLER QUEEN: Escape the circle in 1.2s for +30 pts! (+{mystery_bonus} mystery)" if mystery_bonus else "KILLER QUEEN: Escape the circle in 1.2s for +30 pts!")

            elif stype == "star_platinum":
                state["time_stop_timer"] = 120
                trigger_status(state, f"STAR PLATINUM: Time stopped for 2s! (+{mystery_bonus} pts)" if mystery_bonus else "STAR PLATINUM: Time stopped for 2s!")

            elif stype == "the_hand":
                nearest = min(state["coins"], key=lambda c: math.hypot(c.centerx - player.centerx, c.centery - player.centery))
                old_pos = player.center
                player.center = nearest.center
                state["player_y"] = float(player.y)
                state["vel_y"] = 0.0
                state["slash_line"] = [old_pos, player.center, 15]
                trigger_status(state, f"THE HAND: Space erased! (+{mystery_bonus} pts)" if mystery_bonus else "THE HAND: Space erased! Teleported to coin!")

            elif stype == "super_fly":
                state["tower_zone"] = player.inflate(110, 90)
                state["tower_timer"] = 240
                trigger_status(state, f"SUPER FLY: Stay inside 4s for +30 pts! (+{mystery_bonus} mystery)" if mystery_bonus else "SUPER FLY: Stay inside the cage 4s for +30 pts!")

            elif stype == "enigma":
                state["score"] += 15
                state["paper_timer"] = 180
                trigger_status(state, f"ENIGMA: +{15 + mystery_bonus} pts! Paper form for 3s!")

            elif stype == "harvest":
                state["reaper_timer"] = 300
                state["reapers"] = [
                    pygame.Rect(player.centerx + offset, player.centery - 20, 16, 16)
                    for offset in (-25, 0, 25)
                ]
                trigger_status(state, f"HARVEST: 3 Reapers collecting coins! (+{mystery_bonus} pts)" if mystery_bonus else "HARVEST: 3 Reapers collecting coins for 5s!")

            elif stype == "cheap_trick":
                state["score"] += 25
                state["cheap_trick_timer"] = 240
                trigger_status(state, f"CHEAP TRICK: +{25 + mystery_bonus} pts! Jump reduced for 4s!")

            elif stype == "echoes_act3":
                for coin in state["coins"]:
                    coin.bottom = ground.top - 4
                state["freeze_wave"] = 18
                trigger_status(state, f"ECHOES ACT 3: 3 Freeze! (+{mystery_bonus} pts)" if mystery_bonus else "ECHOES ACT 3: 3 Freeze! Coins dropped to ground!")

            elif stype == "echoes_act2":
                state["score"] += 20
                state["sfx_traps"] = []
                for kind in ("BOING", "WHOOSH"):
                    tx = random.randint(80, WIDTH - 160)
                    state["sfx_traps"].append({
                        "kind": kind,
                        "rect": pygame.Rect(tx, ground.top - 26, 80, 26),
                        "timer": 420,
                    })
                trigger_status(state, f"ECHOES ACT 2: +{20 + mystery_bonus} pts! Sound traps placed!")

            elif stype == "the_lock":
                state["score"] += 25
                state["lock_timer"] = 240
                trigger_status(state, f"THE LOCK: +{25 + mystery_bonus} pts! Guilt weight for 4s!")

            # Respawn next Stand coin
            state["spawn_count"] += 1
            state["stand_coin"] = spawn_stand_coin(state["spawn_count"])

        # Relocate Stand coin every 7 seconds if uncollected (paused in Time Stop)
        if state["time_stop_timer"] == 0:
            sc["timer"] += 1
            if sc["timer"] >= 420:
                state["spawn_count"] += 1
                state["stand_coin"] = spawn_stand_coin(state["spawn_count"])

        # Update Harvest Reapers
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
    else:
        # Game over: brief "TIME'S UP!" flash, then hand control back to ui.py
        state["game_over_timer"] -= 1
        if state["game_over_timer"] <= 0:
            running = False

    # --- DRAWING ---
    screen.fill(TIME_STOP_BG if state["time_stop_timer"] > 0 else LIGHT_BLUE)
    pygame.draw.rect(screen, GREEN, ground)

    # Echoes Act 3 gravity flash
    if state["freeze_wave"] is not None:
        pygame.draw.rect(screen, ECHOES_GREEN, (0, ground.top - 8, WIDTH, 8))
        state["freeze_wave"] -= 1
        if state["freeze_wave"] <= 0:
            state["freeze_wave"] = None

    # Draw armed Killer Queen danger zones
    for bomb in state["kq_bombs"]:
        bx, by = bomb["pos"]
        rad = bomb["radius"]
        pygame.draw.circle(screen, KQ_PINK, (bx, by), rad, 3)
        pygame.draw.circle(screen, EXPLOSION_ORANGE, (bx, by), int(rad * (1 - bomb["timer"] / 72.0)), 2)
        sec_txt = sfx_font.render(f"{bomb['timer'] / 60.0:.1f}s", True, BLACK)
        screen.blit(sec_txt, (bx - sec_txt.get_width() // 2, by - sec_txt.get_height() // 2))

    # Draw Echoes Act 2 SFX traps on ground
    for trap in state["sfx_traps"]:
        color = ECHOES_GREEN if trap["kind"] == "BOING" else ECHOES_ORANGE
        pygame.draw.rect(screen, color, trap["rect"], border_radius=6)
        pygame.draw.rect(screen, BLACK, trap["rect"], 2, border_radius=6)
        txt = sfx_font.render(trap["kind"], True, WHITE)
        screen.blit(txt, (trap["rect"].centerx - txt.get_width() // 2, trap["rect"].centery - txt.get_height() // 2))

    # Draw gold coins
    for coin in state["coins"]:
        pygame.draw.ellipse(screen, GOLD, coin)
        pygame.draw.ellipse(screen, BLACK, coin, 2)

    # Draw Stand coin
    draw_stand_coin(screen, state["stand_coin"])

    # Draw Super Fly tower cage if active
    if state["tower_zone"] is not None:
        pygame.draw.rect(screen, SF_GRAY, state["tower_zone"], 4)

    # Draw player
    player = state["player"]
    player_color = RED
    if state["metal_timer"] > 0:
        player_color = SF_GRAY
    elif state["paper_timer"] > 0:
        player_color = ENIGMA_PAPER

    pygame.draw.rect(screen, player_color, player)
    pygame.draw.rect(screen, BLACK, player, 2)

    # Draw Cheap Trick on back
    if state["cheap_trick_timer"] > 0:
        back_x = player.left - 10 if state["facing"] == 1 else player.right + 10
        back_y = player.centery - 4
        pygame.draw.circle(screen, CT_ORANGE, (back_x, back_y), 11)
        pygame.draw.circle(screen, BLACK, (back_x, back_y), 11, 2)
        pygame.draw.circle(screen, WHITE, (back_x - state["facing"] * 3, back_y - 2), 3)

    # Draw The Lock padlock on player's chest
    if state["lock_timer"] > 0:
        lock_scale = min(14, 6 + state["score"] // 25)
        lx, ly = player.centerx, player.centery + 8
        pygame.draw.arc(screen, SF_GRAY, (lx - lock_scale + 2, ly - lock_scale - 6, (lock_scale - 2) * 2, 12), 0, math.pi, 2)
        lock_rect = pygame.Rect(lx - lock_scale, ly - lock_scale // 2, lock_scale * 2, int(lock_scale * 1.4))
        pygame.draw.rect(screen, LOCK_GOLD, lock_rect, border_radius=3)
        pygame.draw.rect(screen, BLACK, lock_rect, 2, border_radius=3)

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
        state["explosion"][1] += 6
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

    # Game Over screen (brief flash before returning to menu)
    if state["game_over"]:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        screen.blit(overlay, (0, 0))

        go_text = big_font.render("TIME'S UP!", True, GOLD)
        final_score = font.render(f"Final Score: {state['score']}", True, WHITE)
        next_text = small_font.render("Returning to menu...", True, WHITE)

        screen.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, HEIGHT // 2 - 80))
        screen.blit(final_score, (WIDTH // 2 - final_score.get_width() // 2, HEIGHT // 2 - 10))
        screen.blit(next_text, (WIDTH // 2 - next_text.get_width() // 2, HEIGHT // 2 + 40))

    pygame.display.flip()

print(f"FINAL_SCORE:{state['score']}")
pygame.quit()
sys.exit()
