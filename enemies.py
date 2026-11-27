
import os
import sys
import json
import math
import random
import pygame

# --- Constants ---
WIDTH, HEIGHT = 800, 600

DARK_BG   = (25, 25, 40)
WHITE     = (255, 255, 255)
BLACK     = (0, 0, 0)
GOLD      = (255, 215, 0)
HIGHLIGHT = (255, 255, 150)
GRAY      = (120, 120, 130)

# Game Colors
LIGHT_BLUE    = (135, 206, 235)
TIME_STOP_BG  = (65, 55, 105)
GREEN         = (34, 139, 34)
DARK_GREEN    = (24, 105, 24)
BROWN         = (139, 90, 43)
RED           = (220, 20, 60)
HP_RED        = (225, 45, 55)
HP_GREEN      = (46, 204, 113)
ENERGY_PURPLE = (155, 89, 182)
SHIELD_CYAN   = (100, 230, 255)
ULT_CYAN      = (0, 220, 255)

# Stand Colors
KQ_PINK          = (242, 162, 200)
SP_PURPLE        = (138, 43, 226)
SP_HAIR          = (30, 25, 45)
SP_SKIN          = (185, 145, 235)
TH_BLUE          = (0, 140, 255)
TH_LIGHT         = (140, 220, 255)
SF_GRAY          = (130, 135, 145)
SF_DARK          = (75, 80, 90)
ENIGMA_PAPER     = (245, 245, 235)
ENIGMA_BLUE      = (70, 90, 160)
HARVEST_GREEN    = (110, 210, 70)
HARVEST_GOLD     = (240, 200, 40)
CT_ORANGE        = (210, 105, 30)
CT_RED           = (180, 40, 30)
ECHOES_GREEN     = (40, 180, 99)
ECHOES_LIGHT     = (130, 235, 160)
ECHOES_ORANGE    = (255, 140, 0)
LOCK_GOLD        = (212, 175, 55)
ARROW_GOLD       = (255, 195, 0)
ARROW_PURPLE     = (90, 30, 140)
EXPLOSION_ORANGE = (255, 120, 0)
BUBBLE_CYAN      = (175, 238, 255)
RHCP_YELLOW      = (255, 230, 40)
RHCP_BOLT        = (255, 255, 140)
CD_PINK          = (255, 130, 185)
CD_BLUE          = (100, 195, 245)

# World & Player Settings
GROUND_HEIGHT      = 80
GROUND_Y           = HEIGHT - GROUND_HEIGHT
CHUNK_WIDTH        = 680
PLAYER_WIDTH       = 40
PLAYER_HEIGHT      = 60
BASE_MOVE_SPEED    = 5.2
BASE_GRAVITY       = 0.6
BASE_JUMP_STRENGTH = -14.2

SCORES_FILE  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
TIME_OPTIONS = [90, 60, 30]

STORABLE_STANDS = {"star_platinum", "the_hand", "echoes_act3", "harvest", "killer_queen"}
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
    "crazy_diamond",
]

# Globals set in init_ui()
screen = None
clock = None
big_font = None
font = None
small_font = None
tiny_font = None
hud_font = None
sfx_font = None


def init_ui():
    global screen, clock, big_font, font, small_font, tiny_font, hud_font, sfx_font
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Stand Coins")
    clock = pygame.time.Clock()
    big_font   = pygame.font.SysFont("Arial", 56, bold=True)
    font       = pygame.font.SysFont("Arial", 32, bold=True)
    small_font = pygame.font.SysFont("Arial", 20, bold=True)
    tiny_font  = pygame.font.SysFont("Arial", 17)
    hud_font   = pygame.font.SysFont("Arial", 24, bold=True)
    sfx_font   = pygame.font.SysFont("Arial", 15, bold=True)


# ---------- Highscores ----------

def load_scores():
    default = {str(t): [] for t in TIME_OPTIONS}
    if not os.path.isfile(SCORES_FILE):
        return default
    try:
        with open(SCORES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        for t in TIME_OPTIONS:
            key = str(t)
            if key not in data or not isinstance(data[key], list):
                data[key] = []
        return data
    except (json.JSONDecodeError, OSError):
        return default


def save_scores(data):
    try:
        with open(SCORES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError as e:
        print(f"[ui] Could not save scores: {e}")


def add_score(category, name, score):
    data = load_scores()
    key = str(category)
    data[key].append({"name": name, "score": score})
    data[key].sort(key=lambda e: e["score"], reverse=True)
    data[key] = data[key][:10]
    save_scores(data)
    return data[key]


# ---------- Game Helpers ----------

def get_difficulty_level(world_x):
    return 1 + max(0, int(world_x) // 1000)


def spawn_dropped_coins(state, cx, cy, base_count):
    bonus = min(4, state["combo"] // 2)
    count = base_count + bonus
    for i in range(count):
        offset_x = (i - (count - 1) / 2) * 26
        coin_rect = pygame.Rect(int(cx + offset_x - 12), min(GROUND_Y - 28, int(cy - 12)), 24, 24)
        state["coins"].append(coin_rect)


def generate_chunk(state):
    start_x = state["world_end_x"]
    end_x = start_x + CHUNK_WIDTH
    diff = get_difficulty_level(start_x)

    num_platforms = random.randint(1, 2)
    chunk_platforms = []
    for i in range(num_platforms):
        pw = random.randint(130, 195)
        px = start_x + 70 + i * 290 + random.randint(-20, 40)
        py = GROUND_Y - random.randint(95, 155)
        plat = pygame.Rect(px, py, pw, 18)
        state["platforms"].append(plat)
        chunk_platforms.append(plat)

        for c in range(random.randint(2, 3)):
            cx = plat.left + 20 + c * 42
            if cx < plat.right - 20:
                state["coins"].append(pygame.Rect(cx, plat.top - 34, 24, 24))

    for _ in range(random.randint(2, 3)):
        cx = random.randint(start_x + 40, end_x - 60)
        cy = GROUND_Y - random.randint(32, 110)
        state["coins"].append(pygame.Rect(cx, cy, 24, 24))

    state["spawn_count"] += 1
    is_mystery = (state["spawn_count"] % 2 == 0)
    sc_x = random.randint(start_x + 120, end_x - 100)
    sc_y = GROUND_Y - random.randint(55, 165)
    state["stand_coins"].append({
        "rect": pygame.Rect(sc_x, sc_y, 38, 38),
        "type": random.choice(STAND_TYPES),
        "mystery": is_mystery,
    })

    if start_x > 0:
        min_enemies = 1 if diff < 3 else 2
        max_enemies = 2 if diff < 4 else 3
        num_enemies = random.randint(min_enemies, max_enemies)

        weights = [
            max(8, 30 - diff * 4),
            max(12, 26 - diff * 2),
            16 + diff * 3,
            10 + diff * 5,
            8 + diff * 5,
        ]
        extra_hp = (diff - 1) // 2
        speed_mult = 1.0 + min(0.8, (diff - 1) * 0.12)
        cooldown_mult = max(0.55, 1.0 - (diff - 1) * 0.08)

        spacing = (CHUNK_WIDTH - 180) // max(1, num_enemies)
        for e_idx in range(num_enemies):
            etype = random.choices(
                ["bad_company", "stray_cat", "sheer_heart_attack", "rhcp", "killer_queen_boss"],
                weights=weights,
            )[0]
            ex = start_x + 130 + e_idx * spacing + random.randint(-20, 20)

            if etype == "bad_company":
                hp = 2 + extra_hp
                state["enemies"].append({
                    "type": "bad_company",
                    "rect": pygame.Rect(ex, GROUND_Y - 34, 34, 34),
                    "hp": hp, "max_hp": hp,
                    "vx": random.choice([-2.2, 2.2]) * speed_mult,
                    "speed_mult": speed_mult, "cd_mult": cooldown_mult,
                    "min_x": ex - 100, "max_x": ex + 100,
                    "shoot_timer": 0, "hit_flash": 0, "stun_timer": 0,
                })
            elif etype == "stray_cat":
                hp = 3 + extra_hp
                ey = GROUND_Y - 40
                if chunk_platforms and random.random() < 0.5:
                    p = random.choice(chunk_platforms)
                    ex = p.centerx - 18
                    ey = p.top - 40
                state["enemies"].append({
                    "type": "stray_cat",
                    "rect": pygame.Rect(ex, ey, 36, 40),
                    "hp": hp, "max_hp": hp, "vx": 0.0,
                    "speed_mult": speed_mult, "cd_mult": cooldown_mult,
                    "min_x": ex, "max_x": ex,
                    "shoot_timer": int(random.randint(55, 110) * cooldown_mult),
                    "hit_flash": 0, "stun_timer": 0,
                })
            elif etype == "sheer_heart_attack":
                hp = 4 + extra_hp
                state["enemies"].append({
                    "type": "sheer_heart_attack",
                    "rect": pygame.Rect(ex, GROUND_Y - 32, 42, 32),
                    "hp": hp, "max_hp": hp, "vx": -1.7 * speed_mult,
                    "speed_mult": speed_mult, "cd_mult": cooldown_mult,
                    "min_x": ex - 170, "max_x": ex + 170,
                    "shoot_timer": 0, "hit_flash": 0, "stun_timer": 0,
                })
            elif etype == "rhcp":
                hp = 6 + extra_hp * 2
                state["enemies"].append({
                    "type": "rhcp",
                    "rect": pygame.Rect(ex, GROUND_Y - 56, 40, 56),
                    "hp": hp, "max_hp": hp, "vx": 0.0,
                    "speed_mult": speed_mult, "cd_mult": cooldown_mult,
                    "min_x": ex - 220, "max_x": ex + 220,
                    "shoot_timer": int(85 * cooldown_mult),
                    "hit_flash": 0, "stun_timer": 0,
                })
            elif etype == "killer_queen_boss":
                hp = 8 + extra_hp * 2
                state["enemies"].append({
                    "type": "killer_queen_boss",
                    "rect": pygame.Rect(ex, GROUND_Y - 64, 44, 64),
                    "hp": hp, "max_hp": hp, "vx": 0.0,
                    "speed_mult": speed_mult, "cd_mult": cooldown_mult,
                    "min_x": ex - 200, "max_x": ex + 200,
                    "shoot_timer": int(105 * cooldown_mult),
                    "hit_flash": 0, "stun_timer": 0,
                })

    state["world_end_x"] = end_x


def reset_game(match_time):
    player = pygame.Rect(120, GROUND_Y - PLAYER_HEIGHT, PLAYER_WIDTH, PLAYER_HEIGHT)
    state = {
        "player": player,
        "player_y": float(player.y),
        "vel_y": 0.0,
        "on_ground": True,
        "facing": 1,
        "hp": 4,
        "max_hp": 4,
        "invincible_timer": 0,
        # Player's own Stand
        "stand_pos": [player.centerx - 36.0, player.centery - 15.0],
        "stand_energy": 100.0,
        "max_stand_energy": 100.0,
        "ult_charge": 0.0,        # Charges to 100% -> Press T for Ultimate Time Stop!
        "max_ult_charge": 100.0,
        "barrage_active": False,
        "barrage_tick": 0,
        "star_finger_timer": 0,
        "star_finger_hit_ids": set(),
        "parry_timer": 0,
        "parry_cooldown": 0,
        "stored_stand": None,
        "combo": 0,
        "score": 0,
        "time_left": float(match_time),
        "game_over": False,
        "game_over_reason": "",
        "camera_x": 0.0,
        "world_end_x": 0,
        "spawn_count": 0,
        "platforms": [],
        "coins": [],
        "stand_coins": [],
        "enemies": [],
        "projectiles": [],
        "player_bombs": [],
        "impact_flashes": [],
        # Stand effects
        "time_stop_timer": 0,
        "tower_zone": None,
        "tower_timer": 0,
        "metal_timer": 0,
        "paper_timer": 0,
        "reapers": [],
        "reaper_timer": 0,
        "cheap_trick_timer": 0,
        "lock_timer": 0,
        "sfx_traps": [],
        "status_msg": "E/F: Barrage | C: Star Finger | Shift: Parry | Q: Stand | T: Ult Time Stop",
        "status_timer": 260,
        "explosion": None,
        "slash_line": None,
        "freeze_wave": None,
    }
    for _ in range(3):
        generate_chunk(state)
    return state


def trigger_status(state, text):
    state["status_msg"] = text
    state["status_timer"] = 135


def damage_player(state, reason="Hit by enemy!"):
    if state["invincible_timer"] > 0:
        return
    state["hp"] -= 1
    state["combo"] = 0
    state["invincible_timer"] = 90
    trigger_status(state, f"OUCH! {reason} (-1 HP, Combo Reset)")
    if state["hp"] <= 0:
        state["hp"] = 0
        state["game_over"] = True
        state["game_over_reason"] = "YOU WERE DEFEATED!"


def hit_enemy(state, enemy, dmg, knockback_dir=0, source="ORA"):
    enemy["hp"] -= dmg
    enemy["hit_flash"] = 8
    if knockback_dir != 0:
        enemy["rect"].x += knockback_dir * 20
        enemy["stun_timer"] = max(enemy["stun_timer"], 10)
    state["impact_flashes"].append([enemy["rect"].centerx, enemy["rect"].centery, 8])

    if enemy["hp"] <= 0:
        state["combo"] += 1
        # Defeating enemies charges Ultimate Time Stop!
        state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 14.0)
        drops = {"bad_company": 2, "stray_cat": 2, "sheer_heart_attack": 3, "rhcp": 4, "killer_queen_boss": 6}
        spawn_dropped_coins(state, enemy["rect"].centerx, enemy["rect"].centery, drops.get(enemy["type"], 2))
        if enemy in state["enemies"]:
            state["enemies"].remove(enemy)
        nice_name = enemy["type"].replace("_boss", "").replace("_", " ").upper()
        trigger_status(state, f"{source}! Defeated {nice_name}! (Combo x{state['combo']})")
        return True
    return False


def activate_stored_stand(state):
    stype = state["stored_stand"]
    if stype is None:
        trigger_status(state, "No Stand ability stored! Collect a Stand Coin first.")
        return

    player = state["player"]
    state["stored_stand"] = None

    if stype == "star_platinum":
        state["time_stop_timer"] = 180
        trigger_status(state, "STAR PLATINUM [Q]: 3s Time Stop + Bonus DMG!")

    elif stype == "the_hand":
        erased_any = False
        ahead_enemies = [e for e in state["enemies"] if 0 < (e["rect"].centerx - player.centerx) * state["facing"] < 340]
        if ahead_enemies:
            target = min(ahead_enemies, key=lambda e: abs(e["rect"].centerx - player.centerx))
            old_pos = target["rect"].center
            target["rect"].centerx = player.centerx + state["facing"] * 75
            state["slash_line"] = [old_pos, target["rect"].center, 18]
            hit_enemy(state, target, 3, 0, "THE HAND ERASE")
            erased_any = True

        for coin in state["coins"][:]:
            if abs(coin.centerx - player.centerx) < 260:
                state["score"] += 10
                state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 8)
                state["coins"].remove(coin)

        trigger_status(state, "THE HAND [Q]: Space Erased! Pulled & slashed enemy (-3 HP)!" if erased_any else "THE HAND [Q]: Space Erased! Pulled nearby coins!")

    elif stype == "echoes_act3":
        for coin in state["coins"]:
            if abs(coin.centerx - player.centerx) < 520:
                coin.bottom = GROUND_Y - 4
        for enemy in state["enemies"][:]:
            if abs(enemy["rect"].centerx - player.centerx) < 400:
                enemy["rect"].bottom = GROUND_Y
                enemy["stun_timer"] = 150
                hit_enemy(state, enemy, 2, 0, "3 FREEZE")
        state["freeze_wave"] = 22
        trigger_status(state, "ECHOES ACT 3 [Q]: 3 FREEZE! Crushed & stunned enemies (-2 HP)!")

    elif stype == "harvest":
        state["reaper_timer"] = 360
        state["reapers"] = [
            {"rect": pygame.Rect(player.centerx + offset, player.centery - 20, 16, 16), "bite_cd": 0}
            for offset in (-25, 0, 25)
        ]
        trigger_status(state, "HARVEST [Q]: 3 Reapers attacking enemies & looting coins (6s)!")

    elif stype == "killer_queen":
        state["player_bombs"].append({
            "rect": pygame.Rect(player.centerx, player.centery - 10, 22, 22),
            "vx": state["facing"] * 9.5,
            "vy": -5.5,
        })
        trigger_status(state, "KILLER QUEEN [Q]: First Bomb thrown (-4 AoE DMG)!")


# ---------- Game Drawing ----------

def draw_stand_icon(surface, stype, cx, cy, r):
    if stype == "killer_queen":
        pygame.draw.polygon(surface, KQ_PINK, [(cx - r + 2, cy - 4), (cx - r + 5, cy - r - 5), (cx - 2, cy - r + 3)])
        pygame.draw.polygon(surface, KQ_PINK, [(cx + r - 2, cy - 4), (cx + r - 5, cy - r - 5), (cx + 2, cy - r + 3)])
        pygame.draw.circle(surface, KQ_PINK, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.ellipse(surface, GOLD, (cx - 9, cy - 4, 6, 8))
        pygame.draw.ellipse(surface, GOLD, (cx + 3, cy - 4, 6, 8))
    elif stype == "star_platinum":
        pygame.draw.circle(surface, SP_SKIN, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.rect(surface, GOLD, (cx - r + 3, cy - 7, (r - 3) * 2, 5))
        pygame.draw.circle(surface, SP_PURPLE, (cx - 5, cy + 1), 2)
        pygame.draw.circle(surface, SP_PURPLE, (cx + 5, cy + 1), 2)
    elif stype == "the_hand":
        pygame.draw.circle(surface, TH_BLUE, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.line(surface, WHITE, (cx - 9, cy - 4), (cx + 9, cy - 4), 3)
        pygame.draw.circle(surface, GOLD, (cx - 5, cy), 3)
        pygame.draw.circle(surface, GOLD, (cx + 5, cy), 3)
    elif stype == "super_fly":
        pygame.draw.circle(surface, LIGHT_BLUE, (cx, cy), r - 1)
        pygame.draw.circle(surface, SF_DARK, (cx, cy), r - 1, 2)
        pygame.draw.polygon(surface, SF_GRAY, [(cx, cy - r + 4), (cx - 10, cy + r - 4), (cx + 10, cy + r - 4)], 3)
    elif stype == "enigma":
        pygame.draw.circle(surface, ENIGMA_BLUE, (cx, cy), r - 1)
        pygame.draw.ellipse(surface, ENIGMA_PAPER, (cx - 9, cy - 7, 18, 18))
        pygame.draw.line(surface, GOLD, (cx - 6, cy), (cx - 2, cy + 1), 2)
        pygame.draw.line(surface, GOLD, (cx + 6, cy), (cx + 2, cy + 1), 2)
    elif stype == "harvest":
        pygame.draw.circle(surface, HARVEST_GOLD, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx - 9, cy - 3, 7, 8))
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx + 2, cy - 3, 7, 8))
    elif stype == "cheap_trick":
        pygame.draw.circle(surface, CT_ORANGE, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.circle(surface, WHITE, (cx - 5, cy - 2), 4)
        pygame.draw.circle(surface, WHITE, (cx + 5, cy - 2), 4)
    elif stype == "echoes_act3":
        pygame.draw.circle(surface, ECHOES_GREEN, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.rect(surface, ECHOES_LIGHT, (cx - 9, cy - 3, 18, 6), border_radius=2)
    elif stype == "echoes_act2":
        pygame.draw.circle(surface, ECHOES_LIGHT, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx - 5, cy), 3)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx + 5, cy), 3)
    elif stype == "the_lock":
        pygame.draw.arc(surface, SF_GRAY, (cx - 8, cy - r, 16, 16), 0, math.pi, 3)
        pygame.draw.rect(surface, LOCK_GOLD, (cx - 10, cy - 3, 20, 16), border_radius=4)
        pygame.draw.rect(surface, BLACK, (cx - 10, cy - 3, 20, 16), 2, border_radius=4)
    elif stype == "crazy_diamond":
        # Josuke's Crazy Diamond: pink & sky-blue helmet with golden heart crest!
        pygame.draw.circle(surface, CD_PINK, (cx, cy), r - 1)
        pygame.draw.arc(surface, CD_BLUE, (cx - r + 2, cy - r + 2, (r - 2) * 2, (r - 2) * 2), 0, math.pi, 5)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        # Golden heart on forehead
        pygame.draw.circle(surface, GOLD, (cx - 3, cy - 3), 4)
        pygame.draw.circle(surface, GOLD, (cx + 3, cy - 3), 4)
        pygame.draw.polygon(surface, GOLD, [(cx - 7, cy - 2), (cx + 7, cy - 2), (cx, cy + 7)])


def draw_stand_coin(surface, stand_coin, cam_x):
    rect = stand_coin["rect"].move(-int(cam_x), 0)
    if rect.right < -40 or rect.left > WIDTH + 40:
        return
    cx, cy = rect.center
    r = rect.width // 2

    if stand_coin["mystery"]:
        pygame.draw.circle(surface, ARROW_PURPLE, (cx, cy), r)
        pygame.draw.circle(surface, ARROW_GOLD, (cx, cy), r, 3)
        q_lbl = hud_font.render("?", True, ARROW_GOLD)
        surface.blit(q_lbl, (cx - q_lbl.get_width() // 2, cy - q_lbl.get_height() // 2))
        return

    draw_stand_icon(surface, stand_coin["type"], cx, cy, r)


def draw_player_stand(surface, state, cam_x):
    sx = int(state["stand_pos"][0] - cam_x)
    sy = int(state["stand_pos"][1] + math.sin(pygame.time.get_ticks() * 0.008) * 5)
    facing = state["facing"]

    stand_surf = pygame.Surface((70, 80), pygame.SRCALPHA)
    alpha = 215 if (state["barrage_active"] or state["star_finger_timer"] > 0 or state["parry_timer"] > 0) else 145

    aura_col = (0, 220, 255, 95) if state["ult_charge"] >= 100 else (155, 89, 182, 70)
    pygame.draw.ellipse(stand_surf, aura_col, (8, 6, 54, 68))
    hair = [(20, 22), (16, 10), (26, 4), (35, 2), (44, 4), (54, 10), (50, 22)]
    pygame.draw.polygon(stand_surf, (30, 25, 50, alpha), hair)
    pygame.draw.circle(stand_surf, (185, 145, 235, alpha), (35, 24), 12)
    pygame.draw.rect(stand_surf, (255, 215, 0, alpha), (23, 15, 24, 4))
    eye_off = 3 * facing
    pygame.draw.circle(stand_surf, (255, 255, 255, alpha), (32 + eye_off, 23), 2)
    pygame.draw.circle(stand_surf, (255, 255, 255, alpha), (39 + eye_off, 23), 2)
    pygame.draw.polygon(stand_surf, (138, 43, 226, alpha), [(21, 36), (49, 36), (43, 66), (27, 66)])
    pygame.draw.circle(stand_surf, (255, 215, 0, alpha), (19, 39), 7)
    pygame.draw.circle(stand_surf, (255, 215, 0, alpha), (51, 39), 7)
    pygame.draw.rect(stand_surf, (220, 60, 120, alpha), (25, 34, 20, 5))

    surface.blit(stand_surf, (sx - 35, sy - 40))

    if state["barrage_active"]:
        for _ in range(4):
            fx = sx + facing * random.randint(25, 78)
            fy = sy + random.randint(-24, 20)
            pygame.draw.line(surface, (210, 170, 255), (fx - facing * 22, fy), (fx, fy), 3)
            pygame.draw.circle(surface, SP_PURPLE, (fx, fy), 8)
            pygame.draw.circle(surface, GOLD, (fx, fy), 8, 2)
        ora_txt = small_font.render("ORA ORA!", True, GOLD)
        surface.blit(ora_txt, (sx - 28, sy - 58))

    if state["star_finger_timer"] > 0:
        start_p = (sx + facing * 20, sy - 5)
        end_p = (sx + facing * 195, sy - 5)
        pygame.draw.line(surface, SP_PURPLE, start_p, end_p, 10)
        pygame.draw.line(surface, GOLD, start_p, end_p, 4)
        sf_txt = sfx_font.render("STAR FINGER!", True, GOLD)
        surface.blit(sf_txt, (sx - 30, sy - 55))

    if state["parry_timer"] > 0:
        shield_x = int(state["player"].centerx - cam_x) + facing * 28
        shield_y = state["player"].centery
        pygame.draw.circle(surface, SHIELD_CYAN, (shield_x, shield_y), 34, 4)
        pygame.draw.circle(surface, GOLD, (shield_x, shield_y), 28, 2)


def draw_enemy(surface, enemy, cam_x):
    r = enemy["rect"].move(-int(cam_x), 0)
    if r.right < -60 or r.left > WIDTH + 60:
        return

    etype = enemy["type"]
    flash = enemy["hit_flash"] > 0

    if etype == "bad_company":
        body_col = WHITE if flash else DARK_GREEN
        pygame.draw.rect(surface, body_col, r, border_radius=5)
        pygame.draw.rect(surface, BLACK, r, 2, border_radius=5)
        pygame.draw.arc(surface, GREEN, (r.left - 2, r.top - 6, r.width + 4, 18), 0, math.pi, 5)
        pygame.draw.circle(surface, GOLD, (r.centerx, r.centery), 4)
    elif etype == "stray_cat":
        col = WHITE if flash else (110, 215, 130)
        pygame.draw.rect(surface, (160, 90, 50), (r.left + 4, r.bottom - 14, r.width - 8, 14))
        pygame.draw.circle(surface, col, (r.centerx, r.top + 14), 14)
        pygame.draw.circle(surface, BLACK, (r.centerx, r.top + 14), 14, 2)
        pygame.draw.polygon(surface, col, [(r.left + 4, r.top + 6), (r.left + 2, r.top - 4), (r.left + 12, r.top + 2)])
        pygame.draw.polygon(surface, col, [(r.right - 4, r.top + 6), (r.right - 2, r.top - 4), (r.right - 12, r.top + 2)])
        pygame.draw.circle(surface, KQ_PINK, (r.centerx - 5, r.top + 13), 3)
        pygame.draw.circle(surface, KQ_PINK, (r.centerx + 5, r.top + 13), 3)
    elif etype == "sheer_heart_attack":
        col = WHITE if flash else (60, 65, 80)
        pygame.draw.rect(surface, col, r, border_radius=6)
        pygame.draw.rect(surface, GOLD, r, 2, border_radius=6)
        pygame.draw.rect(surface, BLACK, (r.left - 2, r.bottom - 8, r.width + 4, 8), border_radius=3)
        pygame.draw.circle(surface, GOLD, (r.centerx, r.centery - 2), 8)
        pygame.draw.circle(surface, BLACK, (r.centerx - 3, r.centery - 3), 2)
        pygame.draw.circle(surface, BLACK, (r.centerx + 3, r.centery - 3), 2)
    elif etype == "rhcp":
        col = WHITE if flash else RHCP_YELLOW
        pygame.draw.circle(surface, RHCP_BOLT, r.center, 26, 2)
        pygame.draw.polygon(surface, col, [(r.centerx, r.top - 10), (r.left + 6, r.top + 10), (r.right - 6, r.top + 10)])
        pygame.draw.rect(surface, col, (r.left + 4, r.top + 8, r.width - 8, r.height - 8), border_radius=8)
        pygame.draw.rect(surface, BLACK, (r.left + 4, r.top + 8, r.width - 8, r.height - 8), 2, border_radius=8)
        pygame.draw.circle(surface, RED, (r.centerx - 6, r.top + 18), 3)
        pygame.draw.circle(surface, RED, (r.centerx + 6, r.top + 18), 3)
        pygame.draw.line(surface, EXPLOSION_ORANGE, (r.centerx + 4, r.top + 28), (r.centerx - 4, r.top + 40), 3)
    elif etype == "killer_queen_boss":
        col = WHITE if flash else KQ_PINK
        pygame.draw.polygon(surface, col, [(r.left + 6, r.top + 12), (r.left + 4, r.top - 8), (r.left + 18, r.top + 6)])
        pygame.draw.polygon(surface, col, [(r.right - 6, r.top + 12), (r.right - 4, r.top - 8), (r.right - 18, r.top + 6)])
        pygame.draw.rect(surface, col, (r.left + 4, r.top + 6, r.width - 8, r.height - 6), border_radius=8)
        pygame.draw.rect(surface, BLACK, (r.left + 4, r.top + 6, r.width - 8, r.height - 6), 2, border_radius=8)
        pygame.draw.ellipse(surface, GOLD, (r.centerx - 11, r.top + 14, 7, 8))
        pygame.draw.ellipse(surface, GOLD, (r.centerx + 4, r.top + 14, 7, 8))
        pygame.draw.rect(surface, BLACK, (r.left + 4, r.top + 38, r.width - 8, 8))
        pygame.draw.circle(surface, GOLD, (r.centerx, r.top + 42), 4)

    if enemy["stun_timer"] > 15:
        pygame.draw.circle(surface, ECHOES_GREEN, (r.centerx, r.top - 22), 5)

    bar_w = r.width + 10
    bar_h = 7
    bar_x = r.centerx - bar_w // 2
    bar_y = r.top - 16
    pygame.draw.rect(surface, HP_RED, (bar_x, bar_y, bar_w, bar_h))
    hp_ratio = max(0.0, enemy["hp"] / enemy["max_hp"])
    pygame.draw.rect(surface, HP_GREEN, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))
    pygame.draw.rect(surface, BLACK, (bar_x, bar_y, bar_w, bar_h), 1)


def draw_heart(surface, x, y, filled):
    col = HP_RED if filled else (120, 120, 130)
    pygame.draw.circle(surface, col, (x - 5, y), 6)
    pygame.draw.circle(surface, col, (x + 5, y), 6)
    pygame.draw.polygon(surface, col, [(x - 11, y + 2), (x + 11, y + 2), (x, y + 14)])


# ---------- Main Gameplay Loop (integrated directly with UI) ----------

def run_game(match_time):
    state = reset_game(match_time)

    while True:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if state["game_over"]:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_r):
                        return state["score"]
                else:
                    if event.key == pygame.K_ESCAPE:
                        return state["score"]

                    if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and state["on_ground"]:
                        jump = BASE_JUMP_STRENGTH
                        if state["metal_timer"] > 0:
                            jump *= 0.65
                        if state["cheap_trick_timer"] > 0:
                            jump *= 0.55
                        state["vel_y"] = jump
                        state["on_ground"] = False

                    if event.key == pygame.K_q:
                        activate_stored_stand(state)

                    # Ultimate Time Stop [T] when charged to 100%
                    if event.key == pygame.K_t:
                        if state["ult_charge"] >= state["max_ult_charge"]:
                            state["ult_charge"] = 0.0
                            state["time_stop_timer"] = 210  # 3.5 seconds!
                            trigger_status(state, "ULTIMATE [T]: ZA WARUDO! 3.5s Time Stop + Bonus DMG!")
                        else:
                            trigger_status(state, f"Ultimate charging... ({int(state['ult_charge'])}%)")

                    if event.key == pygame.K_c:
                        if state["star_finger_timer"] == 0 and state["stand_energy"] >= 30:
                            state["stand_energy"] -= 30
                            state["star_finger_timer"] = 14
                            state["star_finger_hit_ids"] = set()
                        elif state["stand_energy"] < 30:
                            trigger_status(state, "Need 30 Stand Energy for Star Finger!")

                    if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        if state["parry_cooldown"] == 0 and state["stand_energy"] >= 15:
                            state["stand_energy"] -= 15
                            state["parry_timer"] = 22
                            state["parry_cooldown"] = 45

        if not state["game_over"]:
            player = state["player"]
            keys = pygame.key.get_pressed()

            # Passive Ultimate charge (+4% per second)
            if state["time_stop_timer"] == 0:
                state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 4.0 * dt)

            # Stand Barrage (hold E or F)
            if (keys[pygame.K_e] or keys[pygame.K_f]) and state["stand_energy"] >= 4:
                state["barrage_active"] = True
                state["stand_energy"] = max(0.0, state["stand_energy"] - 48.0 * dt)
                state["barrage_tick"] += 1
            else:
                state["barrage_active"] = False
                state["barrage_tick"] = 0
                state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 10.0 * dt)

            if state["invincible_timer"] > 0:
                state["invincible_timer"] -= 1
            if state["star_finger_timer"] > 0:
                state["star_finger_timer"] -= 1
            if state["parry_timer"] > 0:
                state["parry_timer"] -= 1
            if state["parry_cooldown"] > 0:
                state["parry_cooldown"] -= 1

            if state["time_stop_timer"] > 0:
                state["time_stop_timer"] -= 1
            else:
                state["time_left"] -= dt
                if state["time_left"] <= 0:
                    state["time_left"] = 0
                    state["game_over"] = True
                    state["game_over_reason"] = "TIME'S UP!"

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

            if state["lock_timer"] > 0:
                state["lock_timer"] -= 1
                guilt_slow = min(2.8, (state["score"] / 100.0) * 1.5)
                move_speed = max(1.6, move_speed - guilt_slow)

            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                player.x -= move_speed
                state["facing"] = -1
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                player.x += move_speed
                state["facing"] = 1

            min_x = max(0, int(state["camera_x"]))
            if player.left < min_x:
                player.left = min_x

            prev_bottom = player.bottom
            state["vel_y"] += gravity
            state["player_y"] += state["vel_y"]
            player.y = round(state["player_y"])
            state["on_ground"] = False

            if state["vel_y"] >= 0:
                for plat in state["platforms"]:
                    if player.colliderect(plat) and prev_bottom <= plat.top + 10:
                        player.bottom = plat.top
                        state["player_y"] = float(player.y)
                        state["vel_y"] = 0.0
                        state["on_ground"] = True
                        break

            if player.bottom >= GROUND_Y:
                player.bottom = GROUND_Y
                state["player_y"] = float(player.y)
                state["vel_y"] = 0.0
                state["on_ground"] = True

            target_sx = player.centerx + (state["facing"] * 28 if (state["barrage_active"] or state["star_finger_timer"] > 0) else -state["facing"] * 38)
            target_sy = player.centery - 14
            state["stand_pos"][0] += (target_sx - state["stand_pos"][0]) * 0.22
            state["stand_pos"][1] += (target_sy - state["stand_pos"][1]) * 0.22

            target_cam_x = max(state["camera_x"], player.centerx - WIDTH // 3)
            state["camera_x"] += (target_cam_x - state["camera_x"]) * 0.15

            while state["world_end_x"] < state["camera_x"] + WIDTH + CHUNK_WIDTH:
                generate_chunk(state)

            cleanup_x = state["camera_x"] - 320
            state["platforms"] = [p for p in state["platforms"] if p.right > cleanup_x]
            state["coins"] = [c for c in state["coins"] if c.right > cleanup_x]
            state["stand_coins"] = [sc for sc in state["stand_coins"] if sc["rect"].right > cleanup_x]
            state["enemies"] = [e for e in state["enemies"] if e["rect"].right > cleanup_x]

            ts_bonus = 1 if state["time_stop_timer"] > 0 else 0

            barrage_hitbox = None
            if state["barrage_active"] and state["barrage_tick"] % 8 == 1:
                if state["facing"] == 1:
                    barrage_hitbox = pygame.Rect(player.right, player.top - 10, 82, player.height + 20)
                else:
                    barrage_hitbox = pygame.Rect(player.left - 82, player.top - 10, 82, player.height + 20)

            finger_hitbox = None
            if state["star_finger_timer"] > 0:
                if state["facing"] == 1:
                    finger_hitbox = pygame.Rect(player.right, player.centery - 18, 195, 28)
                else:
                    finger_hitbox = pygame.Rect(player.left - 195, player.centery - 18, 195, 28)

            parry_hitbox = None
            if state["parry_timer"] > 0:
                parry_hitbox = pygame.Rect(player.centerx + state["facing"] * 28 - 32, player.centery - 34, 64, 68)

            for pb in state["player_bombs"][:]:
                pb["vy"] += 0.35
                pb["rect"].x += pb["vx"]
                pb["rect"].y += pb["vy"]
                exploded = pb["rect"].bottom >= GROUND_Y
                for enemy in state["enemies"]:
                    if pb["rect"].colliderect(enemy["rect"]):
                        exploded = True
                        break
                if exploded:
                    bx, by = pb["rect"].center
                    state["explosion"] = [(bx, by), 15, 18]
                    for enemy in state["enemies"][:]:
                        if math.hypot(enemy["rect"].centerx - bx, enemy["rect"].centery - by) < 130:
                            hit_enemy(state, enemy, 4, state["facing"], "KILLER QUEEN BOMB")
                    state["player_bombs"].remove(pb)

            for enemy in state["enemies"][:]:
                if enemy["hit_flash"] > 0:
                    enemy["hit_flash"] -= 1
                if enemy["stun_timer"] > 0:
                    enemy["stun_timer"] -= 1

                if state["time_stop_timer"] == 0 and enemy["stun_timer"] == 0:
                    dist_x = player.centerx - enemy["rect"].centerx
                    sm = enemy["speed_mult"]
                    cm = enemy["cd_mult"]

                    if enemy["type"] == "bad_company":
                        enemy["rect"].x += enemy["vx"]
                        if enemy["rect"].x <= enemy["min_x"] or enemy["rect"].x >= enemy["max_x"]:
                            enemy["vx"] *= -1
                    elif enemy["type"] == "sheer_heart_attack":
                        if abs(dist_x) < 460:
                            enemy["rect"].x += (1 if dist_x > 0 else -1) * (1.7 * sm)
                    elif enemy["type"] == "stray_cat":
                        if abs(dist_x) < 480:
                            enemy["shoot_timer"] -= 1
                            if enemy["shoot_timer"] <= 0:
                                enemy["shoot_timer"] = int(130 * cm)
                                b_dir = -1 if dist_x < 0 else 1
                                state["projectiles"].append({
                                    "kind": "bubble",
                                    "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].top + 10, 18, 18),
                                    "vx": b_dir * (4.2 * sm), "vy": 0.0, "reflected": False,
                                })
                    elif enemy["type"] == "rhcp":
                        if abs(dist_x) < 520:
                            if abs(dist_x) > 125:
                                enemy["rect"].x += (1 if dist_x > 0 else -1) * (2.9 * sm)
                            enemy["shoot_timer"] -= 1
                            if enemy["shoot_timer"] <= 0:
                                enemy["shoot_timer"] = int(95 * cm)
                                b_dir = -1 if dist_x < 0 else 1
                                state["projectiles"].append({
                                    "kind": "lightning",
                                    "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].centery - 6, 26, 10),
                                    "vx": b_dir * (6.8 * sm), "vy": 0.0, "reflected": False,
                                })
                    elif enemy["type"] == "killer_queen_boss":
                        if abs(dist_x) < 540:
                            if abs(dist_x) > 160:
                                enemy["rect"].x += (1 if dist_x > 0 else -1) * (1.5 * sm)
                            enemy["shoot_timer"] -= 1
                            if enemy["shoot_timer"] <= 0:
                                enemy["shoot_timer"] = int(115 * cm)
                                b_dir = -1 if dist_x < 0 else 1
                                state["projectiles"].append({
                                    "kind": "kq_bomb",
                                    "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].top + 14, 20, 20),
                                    "vx": b_dir * (5.0 * sm), "vy": -4.6, "reflected": False,
                                })

                if barrage_hitbox is not None and barrage_hitbox.colliderect(enemy["rect"]):
                    if hit_enemy(state, enemy, 1 + ts_bonus, state["facing"], "ORA BARRAGE"):
                        continue

                if finger_hitbox is not None and finger_hitbox.colliderect(enemy["rect"]):
                    eid = id(enemy)
                    if eid not in state["star_finger_hit_ids"]:
                        state["star_finger_hit_ids"].add(eid)
                        if hit_enemy(state, enemy, 2 + ts_bonus, state["facing"], "STAR FINGER"):
                            continue

                if player.colliderect(enemy["rect"]):
                    is_stomp = state["vel_y"] > 0 and prev_bottom <= enemy["rect"].top + 18
                    if is_stomp:
                        state["vel_y"] = -10.5
                        if enemy["type"] == "sheer_heart_attack":
                            trigger_status(state, "SHEER HEART ATTACK is armored! Use Stand Attacks!")
                        else:
                            state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 20)
                            hit_enemy(state, enemy, 1, 0, "STOMP")
                    else:
                        damage_player(state, f"Hit by {enemy['type'].replace('_boss', '').replace('_', ' ').title()}")

            for proj in state["projectiles"][:]:
                if state["time_stop_timer"] == 0:
                    proj["rect"].x += proj["vx"]
                    if proj["kind"] == "kq_bomb":
                        proj["vy"] += 0.25
                        proj["rect"].y += proj["vy"]

                if not proj["reflected"] and parry_hitbox is not None and parry_hitbox.colliderect(proj["rect"]):
                    proj["reflected"] = True
                    proj["vx"] = -proj["vx"] * 1.4
                    proj["vy"] = -2.0 if proj["kind"] == "kq_bomb" else 0.0
                    state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 25)
                    state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 12.0)
                    trigger_status(state, "PARRY! Reflected attack! (+25 Energy, +12% Ult)")
                    continue

                if not proj["reflected"] and barrage_hitbox is not None and barrage_hitbox.colliderect(proj["rect"]):
                    state["projectiles"].remove(proj)
                    continue

                if proj["reflected"]:
                    hit_any = False
                    for enemy in state["enemies"][:]:
                        if proj["rect"].colliderect(enemy["rect"]):
                            hit_enemy(state, enemy, 3, 1 if proj["vx"] > 0 else -1, "REFLECT")
                            hit_any = True
                            break
                    if hit_any:
                        state["projectiles"].remove(proj)
                        continue
                else:
                    if player.colliderect(proj["rect"]):
                        if proj["kind"] == "kq_bomb":
                            state["explosion"] = [proj["rect"].center, 12, 16]
                        state["projectiles"].remove(proj)
                        damage_player(state, f"Hit by {proj['kind'].replace('_', ' ')}")
                        continue

                if (proj["kind"] == "kq_bomb" and proj["rect"].bottom >= GROUND_Y) or proj["rect"].right < state["camera_x"] - 120 or proj["rect"].left > state["camera_x"] + WIDTH + 250:
                    if proj["kind"] == "kq_bomb" and proj["rect"].bottom >= GROUND_Y:
                        state["explosion"] = [proj["rect"].center, 10, 14]
                    state["projectiles"].remove(proj)

            for trap in state["sfx_traps"][:]:
                trap["timer"] -= 1
                if trap["timer"] <= 0:
                    state["sfx_traps"].remove(trap)
                    continue
                trap_used = False
                for enemy in state["enemies"][:]:
                    if enemy["rect"].colliderect(trap["rect"]):
                        hit_enemy(state, enemy, 2, 1, f"ECHOES {trap['kind']}")
                        trap_used = True
                        break
                if trap_used:
                    state["sfx_traps"].remove(trap)
                    continue
                if player.colliderect(trap["rect"]):
                    if trap["kind"] == "BOING":
                        state["vel_y"] = -20.0
                        state["on_ground"] = False
                        trigger_status(state, "ECHOES ACT 2: BOING! Launched up!")
                    elif trap["kind"] == "WHOOSH":
                        player.x += 130
                        trigger_status(state, "ECHOES ACT 2: WHOOSH! Boosted forward!")
                    state["sfx_traps"].remove(trap)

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

            for coin in state["coins"][:]:
                if player.colliderect(coin):
                    state["score"] += 10
                    state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 10)
                    state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 3.0)
                    state["coins"].remove(coin)

            for sc in state["stand_coins"][:]:
                if player.colliderect(sc["rect"]):
                    stype = sc["type"]
                    mystery_bonus = 15 if sc["mystery"] else 0
                    if mystery_bonus > 0:
                        state["score"] += mystery_bonus

                    if stype in STORABLE_STANDS:
                        state["stored_stand"] = stype
                        nice = stype.replace("_", " ").upper()
                        trigger_status(state, f"STORED {nice}! Press [Q] to use! (+{mystery_bonus} pts)" if mystery_bonus else f"STORED {nice}! Press [Q] to use!")
                    elif stype == "crazy_diamond":
                        # Josuke's Crazy Diamond heals +1 HP (or +35 pts if full HP!)
                        if state["hp"] < state["max_hp"]:
                            state["hp"] += 1
                            trigger_status(state, f"CRAZY DIAMOND: DORARARA! Healed +1 HP! (+{mystery_bonus} pts)" if mystery_bonus else "CRAZY DIAMOND: DORARARA! Restored +1 HP!")
                        else:
                            state["score"] += 35
                            trigger_status(state, f"CRAZY DIAMOND: Full HP! +{35 + mystery_bonus} bonus pts!")
                    elif stype == "super_fly":
                        state["tower_zone"] = player.inflate(110, 90)
                        state["tower_timer"] = 240
                        trigger_status(state, "SUPER FLY: Stay inside cage 4s for +30 pts!")
                    elif stype == "enigma":
                        state["score"] += 15
                        state["paper_timer"] = 180
                        trigger_status(state, f"ENIGMA: +{15 + mystery_bonus} pts! Paper form for 3s!")
                    elif stype == "cheap_trick":
                        state["score"] += 25
                        state["cheap_trick_timer"] = 240
                        trigger_status(state, f"CHEAP TRICK: +{25 + mystery_bonus} pts! Low jump for 4s!")
                    elif stype == "echoes_act2":
                        state["score"] += 20
                        for idx, kind in enumerate(("BOING", "WHOOSH")):
                            tx = player.centerx + 110 + idx * 140
                            state["sfx_traps"].append({"kind": kind, "rect": pygame.Rect(tx, GROUND_Y - 26, 80, 26), "timer": 420})
                        trigger_status(state, f"ECHOES ACT 2: +{20 + mystery_bonus} pts! Traps hurt enemies too!")
                    elif stype == "the_lock":
                        state["score"] += 25
                        state["lock_timer"] = 240
                        trigger_status(state, f"THE LOCK: +{25 + mystery_bonus} pts! Guilt weight for 4s!")

                    state["stand_coins"].remove(sc)

            if state["reaper_timer"] > 0:
                state["reaper_timer"] -= 1
                for reaper in state["reapers"]:
                    if reaper["bite_cd"] > 0:
                        reaper["bite_cd"] -= 1
                    nearby_enemies = [e for e in state["enemies"] if math.hypot(e["rect"].centerx - reaper["rect"].centerx, e["rect"].centery - reaper["rect"].centery) < 260]
                    if nearby_enemies:
                        target_e = min(nearby_enemies, key=lambda e: math.hypot(e["rect"].centerx - reaper["rect"].centerx, e["rect"].centery - reaper["rect"].centery))
                        dx = target_e["rect"].centerx - reaper["rect"].centerx
                        dy = target_e["rect"].centery - reaper["rect"].centery
                        dist = max(1.0, math.hypot(dx, dy))
                        reaper["rect"].x += round((dx / dist) * 7.0)
                        reaper["rect"].y += round((dy / dist) * 7.0)
                        if reaper["rect"].colliderect(target_e["rect"]) and reaper["bite_cd"] == 0:
                            reaper["bite_cd"] = 35
                            hit_enemy(state, target_e, 1, 0, "HARVEST SWARM")
                    elif state["coins"]:
                        target_c = min(state["coins"], key=lambda c: math.hypot(c.centerx - reaper["rect"].centerx, c.centery - reaper["rect"].centery))
                        dx = target_c.centerx - reaper["rect"].centerx
                        dy = target_c.centery - reaper["rect"].centery
                        dist = max(1.0, math.hypot(dx, dy))
                        reaper["rect"].x += round((dx / dist) * 6.5)
                        reaper["rect"].y += round((dy / dist) * 6.5)
                        if reaper["rect"].colliderect(target_c):
                            state["score"] += 10
                            state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 8)
                            state["coins"].remove(target_c)
                if state["reaper_timer"] == 0:
                    state["reapers"] = []

        # --- DRAWING ---
        cam_x = state["camera_x"]
        screen.fill(TIME_STOP_BG if state["time_stop_timer"] > 0 else LIGHT_BLUE)

        for i in range(6):
            cloud_x = (i * 220 - int(cam_x * 0.3)) % (WIDTH + 220) - 110
            cloud_y = 105 + (i % 3) * 45
            pygame.draw.ellipse(screen, (235, 245, 255), (cloud_x, cloud_y, 90, 32))

        pygame.draw.rect(screen, GREEN, (0, GROUND_Y, WIDTH, GROUND_HEIGHT))
        pygame.draw.line(screen, DARK_GREEN, (0, GROUND_Y), (WIDTH, GROUND_Y), 4)

        if state["freeze_wave"] is not None:
            pygame.draw.rect(screen, ECHOES_GREEN, (0, GROUND_Y - 8, WIDTH, 8))
            state["freeze_wave"] -= 1
            if state["freeze_wave"] <= 0:
                state["freeze_wave"] = None

        for plat in state["platforms"]:
            pr = plat.move(-int(cam_x), 0)
            if pr.right > 0 and pr.left < WIDTH:
                pygame.draw.rect(screen, BROWN, pr, border_radius=4)
                pygame.draw.rect(screen, BLACK, pr, 2, border_radius=4)

        for trap in state["sfx_traps"]:
            tr = trap["rect"].move(-int(cam_x), 0)
            color = ECHOES_GREEN if trap["kind"] == "BOING" else ECHOES_ORANGE
            pygame.draw.rect(screen, color, tr, border_radius=6)
            pygame.draw.rect(screen, BLACK, tr, 2, border_radius=6)
            txt = sfx_font.render(trap["kind"], True, WHITE)
            screen.blit(txt, (tr.centerx - txt.get_width() // 2, tr.centery - txt.get_height() // 2))

        for coin in state["coins"]:
            cr = coin.move(-int(cam_x), 0)
            if cr.right > 0 and cr.left < WIDTH:
                pygame.draw.ellipse(screen, GOLD, cr)
                pygame.draw.ellipse(screen, BLACK, cr, 2)

        for sc in state["stand_coins"]:
            draw_stand_coin(screen, sc, cam_x)

        for enemy in state["enemies"]:
            draw_enemy(screen, enemy, cam_x)

        for proj in state["projectiles"]:
            pr = proj["rect"].move(-int(cam_x), 0)
            if proj["kind"] == "bubble":
                col = GOLD if proj["reflected"] else BUBBLE_CYAN
                pygame.draw.circle(screen, col, pr.center, 9)
                pygame.draw.circle(screen, WHITE, pr.center, 9, 2)
            elif proj["kind"] == "lightning":
                col = SHIELD_CYAN if proj["reflected"] else RHCP_YELLOW
                pygame.draw.rect(screen, col, pr, border_radius=3)
                pygame.draw.rect(screen, WHITE, pr, 1, border_radius=3)
            elif proj["kind"] == "kq_bomb":
                pygame.draw.circle(screen, KQ_PINK, pr.center, 10)
                pygame.draw.circle(screen, BLACK, pr.center, 10, 2)

        for pb in state["player_bombs"]:
            pbr = pb["rect"].move(-int(cam_x), 0)
            pygame.draw.circle(screen, KQ_PINK, pbr.center, 11)
            pygame.draw.circle(screen, GOLD, pbr.center, 11, 2)

        if state["tower_zone"] is not None:
            pygame.draw.rect(screen, SF_GRAY, state["tower_zone"].move(-int(cam_x), 0), 4)

        draw_player_stand(screen, state, cam_x)

        player_screen = state["player"].move(-int(cam_x), 0)
        blink_skip = state["invincible_timer"] > 0 and (state["invincible_timer"] // 5) % 2 == 0
        if not blink_skip:
            player_color = RED
            if state["metal_timer"] > 0:
                player_color = SF_GRAY
            elif state["paper_timer"] > 0:
                player_color = ENIGMA_PAPER
            pygame.draw.rect(screen, player_color, player_screen)
            pygame.draw.rect(screen, BLACK, player_screen, 2)

            if state["cheap_trick_timer"] > 0:
                back_x = player_screen.left - 10 if state["facing"] == 1 else player_screen.right + 10
                pygame.draw.circle(screen, CT_ORANGE, (back_x, player_screen.centery - 4), 11)
                pygame.draw.circle(screen, BLACK, (back_x, player_screen.centery - 4), 11, 2)

            if state["lock_timer"] > 0:
                lock_scale = min(14, 6 + state["score"] // 25)
                lx, ly = player_screen.centerx, player_screen.centery + 8
                pygame.draw.rect(screen, LOCK_GOLD, (lx - lock_scale, ly - lock_scale // 2, lock_scale * 2, int(lock_scale * 1.4)), border_radius=3)

            eye_y = player_screen.top + 18
            eye_x = player_screen.centerx + state["facing"] * (3 if state["paper_timer"] > 0 else 8)
            pygame.draw.circle(screen, WHITE, (eye_x, eye_y), 5)
            pygame.draw.circle(screen, BLACK, (eye_x + state["facing"] * 2, eye_y), 2)

        for reaper in state["reapers"]:
            rr = reaper["rect"].move(-int(cam_x), 0)
            pygame.draw.circle(screen, HARVEST_GREEN, rr.center, 8)
            pygame.draw.circle(screen, GOLD, rr.center, 8, 2)

        for fl in state["impact_flashes"][:]:
            fx, fy, ft = fl
            pygame.draw.circle(screen, GOLD, (int(fx - cam_x), int(fy)), 16 - ft, 3)
            fl[2] -= 1
            if fl[2] <= 0:
                state["impact_flashes"].remove(fl)

        if state["explosion"] is not None:
            pos, rad, timer = state["explosion"]
            ex, ey = int(pos[0] - cam_x), int(pos[1])
            pygame.draw.circle(screen, KQ_PINK, (ex, ey), rad)
            pygame.draw.circle(screen, EXPLOSION_ORANGE, (ex, ey), max(4, rad - 10), 4)
            state["explosion"][1] += 6
            state["explosion"][2] -= 1
            if state["explosion"][2] <= 0:
                state["explosion"] = None

        if state["slash_line"] is not None:
            p1, p2, timer = state["slash_line"]
            pygame.draw.line(screen, TH_BLUE, (int(p1[0] - cam_x), int(p1[1])), (int(p2[0] - cam_x), int(p2[1])), 6)
            pygame.draw.line(screen, WHITE, (int(p1[0] - cam_x), int(p1[1])), (int(p2[0] - cam_x), int(p2[1])), 2)
            state["slash_line"][2] -= 1
            if state["slash_line"][2] <= 0:
                state["slash_line"] = None

        # --- HUD ---
        text_color = WHITE if state["time_stop_timer"] > 0 else BLACK
        diff_lvl = get_difficulty_level(state["player"].x)

        for h in range(state["max_hp"]):
            draw_heart(screen, 26 + h * 28, 20, h < state["hp"])

        # Stand Energy Bar
        pygame.draw.rect(screen, (50, 40, 60), (16, 42, 130, 12), border_radius=4)
        fill_w = int(130 * (state["stand_energy"] / state["max_stand_energy"]))
        pygame.draw.rect(screen, ENERGY_PURPLE, (16, 42, fill_w, 12), border_radius=4)
        pygame.draw.rect(screen, BLACK, (16, 42, 130, 12), 2, border_radius=4)
        screen.blit(sfx_font.render("STAND", True, text_color), (152, 40))

        # Ultimate Time Stop Bar [T]
        pygame.draw.rect(screen, (30, 45, 60), (16, 60, 130, 12), border_radius=4)
        ult_w = int(130 * (state["ult_charge"] / state["max_ult_charge"]))
        ult_col = GOLD if state["ult_charge"] >= 100 else ULT_CYAN
        pygame.draw.rect(screen, ult_col, (16, 60, ult_w, 12), border_radius=4)
        pygame.draw.rect(screen, BLACK, (16, 60, 130, 12), 2, border_radius=4)
        ult_lbl = "ULT [T] READY!" if state["ult_charge"] >= 100 else f"ULT [T] {int(state['ult_charge'])}%"
        screen.blit(sfx_font.render(ult_lbl, True, GOLD if state["ult_charge"] >= 100 else text_color), (152, 58))

        # Stored Stand Slot [Q]
        slot_rect = pygame.Rect(275, 12, 48, 48)
        pygame.draw.rect(screen, (40, 35, 55), slot_rect, border_radius=8)
        pygame.draw.rect(screen, GOLD, slot_rect, 2, border_radius=8)
        if state["stored_stand"] is not None:
            draw_stand_icon(screen, state["stored_stand"], slot_rect.centerx, slot_rect.centery, 17)
        screen.blit(sfx_font.render("[Q]", True, text_color), (289, 62))

        score_text = hud_font.render(f"Points: {state['score']}", True, text_color)
        diff_text = small_font.render(f"LVL {diff_lvl} ({int(state['player'].x // 10)}m)", True, text_color)
        time_text = hud_font.render(f"Time: {math.ceil(state['time_left'])}s", True, text_color)
        screen.blit(score_text, (WIDTH // 2 - 20, 10))
        screen.blit(diff_text, (WIDTH // 2 - 20, 38))
        screen.blit(time_text, (WIDTH - 140, 10))
        if state["combo"] > 0:
            combo_txt = small_font.render(f"COMBO x{state['combo']}", True, GOLD)
            screen.blit(combo_txt, (WIDTH - 140, 38))

        if state["status_timer"] > 0:
            state["status_timer"] -= 1
            msg_surf = small_font.render(state["status_msg"], True, text_color)
            screen.blit(msg_surf, (WIDTH // 2 - msg_surf.get_width() // 2, 86))

        if state["game_over"]:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            screen.blit(overlay, (0, 0))
            go_text = big_font.render(state["game_over_reason"], True, GOLD)
            final_score = font.render(f"Score: {state['score']} | Reached LVL {diff_lvl}", True, WHITE)
            cont_text = small_font.render("Press ENTER or SPACE to continue", True, HIGHLIGHT)
            screen.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, HEIGHT // 2 - 80))
            screen.blit(final_score, (WIDTH // 2 - final_score.get_width() // 2, HEIGHT // 2 - 10))
            screen.blit(cont_text, (WIDTH // 2 - cont_text.get_width() // 2, HEIGHT // 2 + 45))

        pygame.display.flip()


# ---------- UI Screens ----------

def get_player_name():
    name = ""
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    stripped = name.strip()
                    if stripped:
                        return stripped
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key == pygame.K_BACKSPACE:
                    name = name[:-1]
                elif len(name) < 12 and event.unicode and event.unicode.isprintable():
                    name += event.unicode

        screen.fill(DARK_BG)
        title = big_font.render("ENTER YOUR NAME", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 120))

        box = pygame.Rect(WIDTH // 2 - 200, 260, 400, 70)
        pygame.draw.rect(screen, WHITE, box, 2, border_radius=8)

        display = name if name else "_______"
        color = WHITE if name else GRAY
        surf = font.render(display, True, color)
        screen.blit(surf, (box.centerx - surf.get_width() // 2, box.centery - surf.get_height() // 2))

        hint = small_font.render("Type your name. ENTER to confirm, ESC to cancel.", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 380))
        limit = tiny_font.render(f"({len(name)}/12 characters)", True, GRAY)
        screen.blit(limit, (WIDTH // 2 - limit.get_width() // 2, 420))

        pygame.display.flip()
        clock.tick(60)


def draw_menu(selected):
    screen.fill(DARK_BG)
    title = big_font.render("STAND COINS", True, GOLD)
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 90))
    subtitle = small_font.render("Collect coins. Defeat Stands. Unleash Time Stop.", True, WHITE)
    screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 170))

    options = ["Start Game", "How to play", "Exit"]
    for i, opt in enumerate(options):
        y = 290 + i * 65
        color = HIGHLIGHT if i == selected else WHITE
        txt = font.render(opt, True, color)
        x = WIDTH // 2 - txt.get_width() // 2
        if i == selected:
            bar = pygame.Rect(x - 40, y + 2, txt.get_width() + 80, txt.get_height() + 6)
            pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
            arrow = font.render(">", True, GOLD)
            screen.blit(arrow, (x - 35, y))
        screen.blit(txt, (x, y))

    hint = small_font.render("UP/DOWN to select   -   ENTER to confirm", True, WHITE)
    screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 50))


def select_time():
    scores = load_scores()
    selected = 0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(TIME_OPTIONS)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(TIME_OPTIONS)
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return TIME_OPTIONS[selected]

        screen.fill(DARK_BG)
        title = big_font.render("SELECT MATCH LENGTH", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

        for i, t in enumerate(TIME_OPTIONS):
            y = 200 + i * 80
            color = HIGHLIGHT if i == selected else WHITE
            txt = font.render(f"{t} seconds", True, color)
            x = WIDTH // 2 - txt.get_width() // 2

            best = scores.get(str(t), [])
            best_str = (f"Best: {best[0]['name']} - {best[0]['score']}" if best else "No records yet")
            best_surf = small_font.render(best_str, True, GRAY)

            if i == selected:
                bar = pygame.Rect(x - 60, y, txt.get_width() + 120, txt.get_height() + 30)
                pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
                arrow = font.render(">", True, GOLD)
                screen.blit(arrow, (x - 50, y))

            screen.blit(txt, (x, y))
            screen.blit(best_surf, (WIDTH // 2 - best_surf.get_width() // 2, y + 42))

        hint = small_font.render("UP/DOWN to select   -   ENTER to confirm   -   ESC to go back", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 50))

        pygame.display.flip()
        clock.tick(60)


def show_how_to_play():
    content = [
        ("header", "MOVEMENT & COMBAT"),
        ("text",   "Move: A/D or Arrows   |   Jump / Stomp: SPACE, W, or UP"),
        ("text",   "ORA Barrage: Hold E or F (rapid punches + knockback)"),
        ("text",   "Star Finger: C (long-range snipe, costs 30 Stand Energy)"),
        ("text",   "Parry Shield: SHIFT (reflects enemy projectiles for 3 DMG!)"),
        ("text",   "Stored Stand: Q (activate stored offensive Stand ability)"),
        ("text",   "ULTIMATE TIME STOP: T (when charged 100%, freezes world for 3.5s!)"),
        ("spacer", ""),
        ("header", "STAND COINS"),
        ("text",   "Crazy Diamond (Josuke): Heals +1 HP (or +35 pts if full HP)"),
        ("text",   "Killer Queen [Q]: Throw First Bomb for -4 AoE damage"),
        ("text",   "Star Platinum [Q]: 3s Time Stop + Bonus Attack DMG"),
        ("text",   "The Hand [Q]: Pulls & slashes enemy ahead (-3 HP) + grabs coins"),
        ("text",   "Echoes Act 3 [Q]: 3 Freeze - crushes & stuns enemies (-2 HP)"),
        ("text",   "Harvest [Q]: 3 Reapers attack enemies & collect coins for 6s"),
        ("text",   "Super Fly / Enigma / Cheap Trick / Echoes Act 2 / The Lock: Risk = Bonus pts!"),
        ("spacer", ""),
        ("header", "ENEMIES (Difficulty scales with distance!)"),
        ("text",   "Bad Company, Stray Cat, Sheer Heart Attack (armored!), RHCP, Killer Queen"),
    ]

    line_h = 25
    view_top = 105
    view_bottom = HEIGHT - 50
    view_h = view_bottom - view_top
    scroll = 0

    rendered = []
    for kind, text in content:
        if kind == "header":
            rendered.append(small_font.render(text, True, GOLD))
        elif kind == "spacer":
            rendered.append(None)
        else:
            rendered.append(tiny_font.render(text, True, WHITE))

    total_h = len(rendered) * line_h
    max_scroll = max(0, total_h - view_h)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE):
                    return "back"
                elif event.key in (pygame.K_UP, pygame.K_w):
                    scroll = max(0, scroll - line_h)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    scroll = min(max_scroll, scroll + line_h)

        screen.fill(DARK_BG)
        title = big_font.render("HOW TO PLAY", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 30))

        y = view_top - scroll
        for surf in rendered:
            if surf is not None and view_top <= y + line_h and y <= view_bottom:
                screen.blit(surf, (WIDTH // 2 - surf.get_width() // 2, y))
            y += line_h

        if max_scroll > 0:
            bar_h = int(view_h * (view_h / total_h))
            bar_y = view_top + int((view_h - bar_h) * (scroll / max_scroll))
            pygame.draw.rect(screen, GRAY, (WIDTH - 15, view_top, 6, view_h), border_radius=3)
            pygame.draw.rect(screen, WHITE, (WIDTH - 15, bar_y, 6, bar_h), border_radius=3)

        hint = small_font.render("UP/DOWN to scroll   -   ESC/ENTER to go back", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 35))

        pygame.display.flip()
        clock.tick(60)


def show_continue_or_giveup(round_score, best_score, rounds_played):
    options = ["To be continued...", "give up"]
    selected = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "giveup"
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(options)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(options)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "continue" if selected == 0 else "giveup"

        screen.fill(DARK_BG)
        title = big_font.render("ROUND OVER", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

        rnd = font.render(f"Round score:   {round_score}", True, WHITE)
        screen.blit(rnd, (WIDTH // 2 - rnd.get_width() // 2, 165))

        best = small_font.render(f"Best this session:   {best_score}    (rounds played: {rounds_played})", True, GRAY)
        screen.blit(best, (WIDTH // 2 - best.get_width() // 2, 215))

        for i, opt in enumerate(options):
            y = 320 + i * 70
            color = HIGHLIGHT if i == selected else WHITE
            txt = font.render(opt, True, color)
            x = WIDTH // 2 - txt.get_width() // 2
            if i == selected:
                bar = pygame.Rect(x - 40, y, txt.get_width() + 80, txt.get_height() + 10)
                pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
                arrow = font.render(">", True, GOLD)
                screen.blit(arrow, (x - 35, y + 5))
            screen.blit(txt, (x, y + 5))

        hint = small_font.render("UP/DOWN to select   -   ENTER to confirm", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 50))

        pygame.display.flip()
        clock.tick(60)


def show_leaderboard(category, records, new_entry=None):
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                    return

        screen.fill(DARK_BG)
        title = big_font.render(f"HIGH SCORES - {category}s", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 60))

        if not records:
            empty = small_font.render("No records yet.", True, WHITE)
            screen.blit(empty, (WIDTH // 2 - empty.get_width() // 2, 260))
        else:
            y = 170
            header = tiny_font.render("RANK       NAME                 SCORE", True, GRAY)
            screen.blit(header, (WIDTH // 2 - header.get_width() // 2, y))
            y += 30

            for i, entry in enumerate(records[:10]):
                is_new = new_entry is not None and entry == new_entry
                color = GOLD if is_new else WHITE
                prefix = "NEW! " if is_new else "     "
                line = f"{i + 1:>2}.   {prefix}{entry['name']:<14} {entry['score']:>6}"
                surf = small_font.render(line, True, color)
                screen.blit(surf, (WIDTH // 2 - surf.get_width() // 2, y))
                y += 32

        hint = small_font.render("Press ENTER to continue", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 50))

        pygame.display.flip()
        clock.tick(60)


# ---------- Main Application Loop ----------

def main():
    init_ui()
    running = True

    while running:
        selected = 0
        action = None
        while action is None:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    break
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_UP, pygame.K_w):
                        selected = (selected - 1) % 3
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selected = (selected + 1) % 3
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        action = selected
                        break

            if not running or action is not None:
                break

            draw_menu(selected)
            pygame.display.flip()
            clock.tick(60)

        if not running:
            break

        if action == 1:
            if show_how_to_play() == "quit":
                running = False
                break
            continue
        if action == 2:
            break
        if action != 0:
            continue

        match_time = select_time()
        if match_time is None:
            continue

        name = get_player_name()
        if name is None:
            continue

        rounds_played = 0
        best_score = 0

        while True:
            score = run_game(match_time)
            if score is None:
                running = False
                break
            rounds_played += 1
            best_score = max(best_score, score)

            choice = show_continue_or_giveup(score, best_score, rounds_played)
            if choice == "giveup":
                break

        if not running:
            break

        if best_score > 0:
            records = add_score(match_time, name, best_score)
            new_entry = {"name": name, "score": best_score}
            show_leaderboard(match_time, records, new_entry=new_entry)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
