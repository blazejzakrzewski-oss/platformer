import os
import sys
import subprocess
import pygame

# --- Constants ---
WIDTH, HEIGHT = 800, 600

DARK_BG   = (25, 25, 40)
WHITE     = (255, 255, 255)
GOLD      = (255, 215, 0)
HIGHLIGHT = (255, 255, 150)
BLACK     = (0, 0, 0)

# Game file to launch (zawsze w tym samym folderze co ui.py)
GAME_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "enemies.py")

# Globals (set in init_ui)
screen = None
clock = None
big_font = None
font = None
small_font = None


def init_ui():
    """Initialize pygame + UI resources. Safe to call again after pygame.quit()."""
    global screen, clock, big_font, font, small_font
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Stand Coins - Menu")
    clock = pygame.time.Clock()
    big_font   = pygame.font.SysFont("Arial", 60, bold=True)
    font       = pygame.font.SysFont("Arial", 34, bold=True)
    small_font = pygame.font.SysFont("Arial", 22, bold=True)


def draw_menu(selected):
    screen.fill(DARK_BG)

    title = big_font.render("STAND COINS", True, GOLD)
    screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 90))

    subtitle = small_font.render("Collect coins. Unleash your Stand.", True, WHITE)
    screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, 170))

    options = ["Start Game", "Options", "Exit"]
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


def show_options():
    """Draw the Options screen. Returns 'back' or 'quit'."""
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_BACKSPACE):
                    return "back"

        screen.fill(DARK_BG)

        title = big_font.render("OPTIONS", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 80))

        lines = [
            "CONTROLS",
            "",
            "Move left / right:   A / D   or   LEFT / RIGHT arrows",
            "Jump:   SPACE   or   W   or   UP arrow",
            "",
            "Collect gold coins to earn points.",
            "Grab a special Stand coin for a unique power!",
            "The match lasts 60 seconds.",
        ]
        for i, text in enumerate(lines):
            if not text:
                continue
            color = GOLD if i == 0 else WHITE
            surf = font.render(text, True, color)
            screen.blit(surf, (WIDTH // 2 - surf.get_width() // 2, 200 + i * 42))

        back = small_font.render("Press ESC or ENTER to go back", True, WHITE)
        screen.blit(back, (WIDTH // 2 - back.get_width() // 2, HEIGHT - 60))

        pygame.display.flip()
        clock.tick(60)


def run_game():
    """Close menu window, launch the game in a separate Python process, then restore menu."""
    if not os.path.isfile(GAME_FILE):
        print(f"[ui] Game file not found: {GAME_FILE}")
        return

    pygame.quit()                       # release display before launching the game
    subprocess.run([sys.executable, GAME_FILE])
    init_ui()                           # rebuild pygame resources for the menu


def main():
    init_ui()

    selected = 0
    options_count = 3
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                break
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % options_count
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % options_count
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if selected == 0:                # Start Game
                        run_game()
                    elif selected == 1:              # Options
                        if show_options() == "quit":
                            running = False
                            break
                    elif selected == 2:              # Exit
                        running = False
                        break

        if not running:
            break

        draw_menu(selected)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
