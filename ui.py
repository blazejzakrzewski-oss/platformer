import os
import sys
import json
import math
import pygame

import enemies as game

# --- Constants ---
WIDTH, HEIGHT = 1024, 720

DARK_BG   = (25, 25, 40)
WHITE     = (255, 255, 255)
GOLD      = (255, 215, 0)
HIGHLIGHT = (255, 255, 150)
GRAY      = (120, 120, 130)

GREEN        = (34, 139, 34)
DARK_GREEN   = (24, 105, 24)
RED          = (220, 20, 60)
BLACK        = (0, 0, 0)
ARROW_PURPLE = (90, 30, 140)

SCORES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")

# Zgodne z enemies.py — dodane "endless"
TIME_OPTIONS = [90, 60, 30, "endless"]

# Globals — aliasowane z game.init_ui()
screen = None
clock = None
big_font = None
font = None
small_font = None
tiny_font = None


def init_ui():
    global screen, clock, big_font, font, small_font, tiny_font
    game.init_ui()  # pygame.init + audio.init + display.set_mode + game fonts
    screen = game.screen
    clock = game.clock
    # Większe fonty dla menu (game używa 34/20/13/10)
    big_font   = game.load_pixel_font(40, bold=True)
    font       = game.load_pixel_font(24, bold=True)
    small_font = game.load_pixel_font(16, bold=True)
    tiny_font  = game.load_pixel_font(10)
    pygame.display.set_caption("Stand Coins")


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


# ---------- Text input ----------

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
                        game.audio.play("menu_select")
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
        screen.blit(surf, (box.centerx - surf.get_width() // 2,
                           box.centery - surf.get_height() // 2))

        hint = small_font.render("Type your name. ENTER to confirm, ESC to cancel.", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, 380))

        limit = tiny_font.render(f"({len(name)}/12 characters)", True, GRAY)
        screen.blit(limit, (WIDTH // 2 - limit.get_width() // 2, 420))

        pygame.display.flip()
        clock.tick(60)


# ---------- Main menu (animowane tło) ----------

_MENU_PANEL = None


def _get_menu_panel():
    """Dunkle, halbtransparente Tafel hinter den Menuepunkten (bessere Lesbarkeit)."""
    global _MENU_PANEL
    if _MENU_PANEL is None:
        w, h = 400, 196
        _MENU_PANEL = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(_MENU_PANEL, (18, 8, 40, 125), (0, 0, w, h), border_radius=18)
        pygame.draw.rect(_MENU_PANEL, (255, 215, 0, 110), (0, 0, w, h), 2, border_radius=18)
    return _MENU_PANEL


def draw_menu(selected):
    t = pygame.time.get_ticks() * 0.001

    # Hintergrund: Kairo im Abendrot - dieselbe Welt wie im Spiel, scrollt langsam
    cam_x = t * 40
    game.draw_world_background(screen, cam_x, game.THEME_DAY)

    # Obracające się, lewitujące monety
    for i in range(14):
        cx = (i * 61 + int(t * 35)) % (WIDTH + 120) - 60
        cy = 50 + (i * 53) % 260
        cy += int(math.sin(t * 1.5 + i * 1.1) * 14)
        wob = math.sin(t * 3 + i * 1.3)
        w = max(3, int(14 * (0.55 + 0.45 * abs(wob))))
        pygame.draw.ellipse(screen, GOLD, (cx - w // 2, cy - 7, w, 14))
        pygame.draw.ellipse(screen, (180, 150, 20), (cx - w // 2, cy - 7, w, 14), 1)
        if w > 7:
            pygame.draw.ellipse(screen, HIGHLIGHT,
                                (cx - w // 4, cy - 5, max(2, w // 3), 4))

    # Lewitujące Stand Coins po bokach
    for j, (sx, sy) in enumerate([(70, 250), (WIDTH - 70, 280)]):
        dy = int(math.sin(t * 2 + j * 1.5) * 10)
        r = 18
        pygame.draw.circle(screen, ARROW_PURPLE, (sx, sy + dy), r)
        pygame.draw.circle(screen, GOLD,         (sx, sy + dy), r, 3)
        q = small_font.render("?", True, GOLD)
        screen.blit(q, (sx - q.get_width() // 2, sy + dy - q.get_height() // 2))

    # Boden (gleicher Sandstein-Boden wie im Spiel)
    game.draw_world_ground(screen, cam_x, game.THEME_DAY)

    # Held-Parade: pro Durchlauf laeuft ein anderer Partner samt Stand ueber den Boden
    PASS = 9.0                                   # Sekunden pro Durchlauf
    n = int(t // PASS)
    tp = t - n * PASS
    pid = game.PARTNERS[n % len(game.PARTNERS)][0]
    hx = int(-90 + (tp / PASS) * (WIDTH + 180))
    foot_y = game.GROUND_Y
    pose, idx, lift = "walk", int(t * 10) % 4, 0
    for js in (1.45, 6.9):                       # zwei Spruenge (am Rand, nicht hinter dem Menue)
        dj = tp - js
        if 0 <= dj < 0.9:
            ph = dj / 0.9
            lift = int(math.sin(math.pi * ph) * 100)
            pose, idx = ("jump" if ph < 0.5 else "fall"), 0
    sh_w = max(36, 100 - lift // 2)              # Schatten wird beim Sprung kleiner
    shadow = pygame.Surface((sh_w, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (20, 8, 36, 120), (0, 0, sh_w, 12))
    screen.blit(shadow, (hx - sh_w // 2, foot_y - 5))
    game.draw_partner_showcase(screen, pid, hx, foot_y - lift, 1, pose, idx, 2)

    # Tytuł z pulsem
    pulse = 1.0 + 0.035 * math.sin(t * 2.8)
    title = big_font.render("STAND COINS", True, GOLD)
    tw, th = int(title.get_width() * pulse), int(title.get_height() * pulse)
    title_s = pygame.transform.scale(title, (tw, th))
    title_sh = pygame.transform.scale(big_font.render("STAND COINS", True, (30, 10, 56)), (tw, th))
    screen.blit(title_sh, (WIDTH // 2 - tw // 2 + 4, 59))
    screen.blit(title_s, (WIDTH // 2 - tw // 2, 55))

    subtitle = small_font.render("Stardust Crusaders Combat Edition", True, WHITE)
    sub_sh = small_font.render("Stardust Crusaders Combat Edition", True, (30, 10, 56))
    screen.blit(sub_sh, (WIDTH // 2 - subtitle.get_width() // 2 + 2, 172))
    screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 170))

    # Opcje menu
    panel = _get_menu_panel()
    screen.blit(panel, (WIDTH // 2 - panel.get_width() // 2, 270))
    options = ["Start Game", "How to play", "Exit"]
    for i, opt in enumerate(options):
        y = 290 + i * 62
        color = HIGHLIGHT if i == selected else WHITE
        txt = font.render(opt, True, color)
        x = WIDTH // 2 - txt.get_width() // 2
        if i == selected:
            bar = pygame.Rect(x - 40, y - 4, txt.get_width() + 80,
                              txt.get_height() + 8)
            pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
            arrow = font.render(">", True, GOLD)
            screen.blit(arrow, (x - 35, y))
        screen.blit(txt, (x, y))

    hint = small_font.render("UP/DOWN to select   -   ENTER to confirm", True, WHITE)
    hx = WIDTH // 2 - hint.get_width() // 2
    hy = HEIGHT - 30
    bg = pygame.Surface((hint.get_width() + 16, hint.get_height() + 6),
                        pygame.SRCALPHA)
    bg.fill((0, 0, 0, 150))
    screen.blit(bg, (hx - 8, hy - 3))
    screen.blit(hint, (hx, hy))


# ---------- Time select (z obsługą endless) ----------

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
                    game.audio.play("menu_move")
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(TIME_OPTIONS)
                    game.audio.play("menu_move")
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    game.audio.play("menu_select")
                    return TIME_OPTIONS[selected]

        screen.fill(DARK_BG)
        title = big_font.render("SELECT MATCH LENGTH", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

        for i, t in enumerate(TIME_OPTIONS):
            y = 200 + i * 80
            color = HIGHLIGHT if i == selected else WHITE
            label = "ENDLESS (Survival)" if t == "endless" else f"{t} seconds"
            txt = font.render(label, True, color)
            x = WIDTH // 2 - txt.get_width() // 2

            best = scores.get(str(t), [])
            best_str = (f"Best: {best[0]['name']} - {best[0]['score']}"
                        if best else "No records yet")
            best_surf = small_font.render(best_str, True, GRAY)

            if i == selected:
                top = y - 6
                bottom = y + 42 + best_surf.get_height() + 6
                bar = pygame.Rect(x - 60, top, txt.get_width() + 120, bottom - top)
                pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
                arrow = font.render(">", True, GOLD)
                screen.blit(arrow, (x - 50, y))

            screen.blit(txt, (x, y))
            screen.blit(best_surf, (WIDTH // 2 - best_surf.get_width() // 2, y + 42))

        hint = small_font.render(
            "UP/DOWN to select   -   ENTER to confirm   -   ESC to go back",
            True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 50))

        pygame.display.flip()
        clock.tick(60)


# ---------- Partner select (nowe!) ----------

def select_partner():
    selected = 0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(game.PARTNERS)
                    game.audio.play("menu_move")
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(game.PARTNERS)
                    game.audio.play("menu_move")
                elif event.key == pygame.K_ESCAPE:
                    return None
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    game.audio.play("menu_select")
                    return game.PARTNERS[selected][0]

        screen.fill(DARK_BG)
        title = big_font.render("CHOOSE CRUSADER PARTNER", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 45))

        for i, (pid, pname, pdesc) in enumerate(game.PARTNERS):
            y = 140 + i * 76
            is_sel = (i == selected)
            bar = pygame.Rect(60, y - 6, WIDTH - 120, 64)
            if is_sel:
                pygame.draw.rect(screen, HIGHLIGHT, bar, 2, border_radius=8)
            name_surf = font.render(("> " if is_sel else "  ") + pname,
                                    True, HIGHLIGHT if is_sel else WHITE)
            desc_surf = tiny_font.render(pdesc, True, GOLD if is_sel else GRAY)
            screen.blit(name_surf, (80, y))
            screen.blit(desc_surf, (105, y + 34))

        hint = small_font.render(
            "UP/DOWN to select   -   ENTER to confirm   -   ESC to go back",
            True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 40))
        pygame.display.flip()
        clock.tick(60)


# ---------- How to play (zaktualizowane o nowe opcje) ----------

def show_how_to_play():
    content = [
        ("header", "MOVEMENT"),
        ("text",   "Move: A/D or Arrows | Jump: SPACE/W/UP | Stand Leap: Hold SPACE"),
        ("text",   "Stand Dash: V (quick dodge) | ORA Barrage: Hold E or F"),
        ("text",   "Heavy Armor ORA: Hold X (Breaks Guard!)"),
        ("text",   "EXECUTE: Tap X on weak/stunned enemy!"),
        ("text",   "  -> Invulnerable head-height hook punch + Guaranteed HEART!"),
        ("text",   "Block / Perfect Parry: Tap SHIFT right before hit = Parry & Stun!"),
        ("text",   "Star Finger: C | Stored Stand: Q | ULT: T | Pause: P/ESC | Mute: M"),
        ("spacer", ""),
        ("header", "STYLE METER"),
        ("text",   "NORMAL -> VERY NICE! -> OH MY GOD! -> DI MOLTO! -> BIZARRE! -> GOLDEN WIND!"),
        ("text",   "Higher style = higher score multiplier. Switch moves for bonus style."),
        ("spacer", ""),
        ("header", "CRUSADER PARTNERS"),
        ("text",   "Iggy:      Unbreakable Sand Block + Gliding Stand Leap"),
        ("text",   "Polnareff: Faster/Longer ORA + Easier Parry & Auto Rapier Counter"),
        ("text",   "Kakyoin:   Hold C = Emerald Splash + ULT lays 20m Barrier Webs"),
        ("text",   "Avdol:     Fire Heavy ORA (burns & melts White Album) + Fire Leap"),
        ("text",   "Joseph:    Vine Dash loots coins/hearts + Hamon Whip + Early '!'"),
        ("spacer", ""),
        ("header", "STAND COINS (Collect to trigger effects)"),
        ("text",   "Killer Queen:    bomb thrown - explodes on contact for big damage"),
        ("text",   "Star Platinum:   Time Stop - freezes all enemies & match timer!"),
        ("text",   "The Hand:        Space Erasure - pulls enemies close & erases coins"),
        ("text",   "3 Freeze:        crushes & stuns all nearby enemies"),
        ("text",   "Harvest:         3 Reapers auto-attack & loot for 6 seconds"),
        ("text",   "Super Fly:       stay in cage for bonus; leaving turns you to METAL"),
        ("text",   "Enigma:          paper form (thin, floaty) for 3 seconds"),
        ("text",   "Cheap Trick:     +25 points but your jump is weakened for 4 seconds"),
        ("text",   "Echoes Act 2:    sound traps placed on the ground"),
        ("text",   "The Lock:        guilt slows you down based on your score"),
        ("text",   "Crazy Diamond:   +1 HP heal (or +35 points at full HP)"),
        ("spacer", ""),
        ("header", "UNIQUE BOSS & ENEMIES"),
        ("text",   "Man in the Mirror (LVL 3+): Enter Mirror for 1v1 Boss (+150 pts!)"),
        ("text",   "White Album, Geb, Yellow Temperance, Highway Star, Justice"),
        ("text",   "High Priestess, Anubis, Silver Chariot, Cream, THE WORLD (DIO)"),
        ("text",   "Hol Horse, Pet Shop, Killer Queen, Red Hot Chili Pepper, etc."),
    ]

    line_h = 24
    view_top = 110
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

        hint = small_font.render(
            "UP/DOWN to scroll   -   ESC/ENTER to go back", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 35))

        pygame.display.flip()
        clock.tick(60)


# ---------- Round over: continue / give up ----------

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
                    game.audio.play("menu_move")
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(options)
                    game.audio.play("menu_move")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    game.audio.play("menu_select")
                    return "continue" if selected == 0 else "giveup"

        screen.fill(DARK_BG)
        title = big_font.render("ROUND OVER", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 70))

        rnd = font.render(f"Round score:   {round_score}", True, WHITE)
        screen.blit(rnd, (WIDTH // 2 - rnd.get_width() // 2, 165))

        best = small_font.render(
            f"Best this session:   {best_score}    (rounds played: {rounds_played})",
            True, GRAY)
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


# ---------- Leaderboard (z obsługą endless) ----------

def show_leaderboard(category, records, new_entry=None):
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                    return

        screen.fill(DARK_BG)
        cat_lbl = "ENDLESS" if category == "endless" else f"{category}s"
        title = big_font.render(f"HIGH SCORES - {cat_lbl}", True, GOLD)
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


# ---------- Main loop (importuje enemies, bez subprocessu!) ----------

def main():
    init_ui()
    running = True

    while running:
        # --- Main menu ---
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
                        game.audio.play("menu_move")
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selected = (selected + 1) % 3
                        game.audio.play("menu_move")
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        game.audio.play("menu_select")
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

        # --- Setup: time -> partner -> name ---
        match_time = select_time()
        if match_time is None:
            continue

        partner_id = select_partner()
        if partner_id is None:
            continue

        name = get_player_name()
        if name is None:
            continue

        # --- Rounds ---
        rounds_played = 0
        best_score = 0

        while True:
            score = game.run_game(match_time, partner_id)
            if score is None:
                # QUIT (okno zamknięte / pause -> quit)
                running = False
                break
            rounds_played += 1
            best_score = max(best_score, score)

            choice = show_continue_or_giveup(score, best_score, rounds_played)
            if choice == "giveup":
                break

        if not running:
            break

        # --- Leaderboard (nawet dla 0 pkt) ---
        if rounds_played > 0:
            records = add_score(match_time, name, best_score)
            new_entry = {"name": name, "score": best_score}
            show_leaderboard(match_time, records, new_entry=new_entry)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
