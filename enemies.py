import os
import sys
import json
import math
import array
import random
import pygame

PIXEL_FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pixel.ttf")


def load_pixel_font(size, bold=False):
    """Ładuje pikselową czcionkę; w razie braku pliku – monospace jako fallback."""
    if os.path.isfile(PIXEL_FONT_PATH):
        try:
            f = pygame.font.Font(PIXEL_FONT_PATH, size)
            if bold:
                f.set_bold(True)
            return f
        except Exception:
            pass
    return pygame.font.SysFont("Courier New", size, bold=bold)

# --- Constants ---
WIDTH, HEIGHT = 1024, 720

DARK_BG   = (25, 25, 40)
WHITE     = (255, 255, 255)
BLACK     = (0, 0, 0)
GOLD      = (255, 215, 0)
HIGHLIGHT = (255, 255, 150)
GRAY      = (120, 120, 130)

# Game Colors
LIGHT_BLUE    = (135, 206, 235)
TIME_STOP_BG  = (65, 55, 105)
MIRROR_BG     = (42, 24, 62)
GREEN         = (34, 139, 34)
DARK_GREEN    = (24, 105, 24)
BROWN         = (139, 90, 43)
RED           = (220, 20, 60)
HP_RED        = (225, 45, 55)
HP_GREEN      = (46, 204, 113)
ENERGY_PURPLE = (155, 89, 182)
SHIELD_CYAN   = (100, 230, 255)
ULT_CYAN      = (0, 220, 255)
POSTURE_GOLD  = (245, 190, 45)
ARMOR_ORANGE  = (255, 145, 40)

# Stand & Enemy Colors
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

# Part 3/4/5 Enemy Colors
ANUBIS_STEEL     = (175, 185, 205)
ANUBIS_PURPLE    = (115, 55, 160)
CHARIOT_SILVER   = (215, 225, 235)
CREAM_VOID       = (35, 15, 55)
CREAM_VIOLET     = (140, 40, 180)
DIO_GOLD         = (255, 210, 40)
DIO_GREEN        = (55, 185, 90)
HOL_HORSE_TAN    = (215, 170, 115)
PET_SHOP_BLUE    = (75, 135, 215)
ICE_CYAN         = (170, 245, 255)
GEB_BLUE         = (35, 150, 245)
TEMP_YELLOW      = (240, 215, 45)
HIGHWAY_PURPLE   = (150, 80, 215)
JUSTICE_FOG      = (185, 195, 205)
PRIESTESS_TEAL   = (65, 155, 145)
WHITE_ALBUM_ICE  = (215, 245, 255)
MIRROR_SILVER    = (200, 220, 255)
SAND_GOLD        = (230, 195, 120)
EMERALD_GREEN    = (40, 235, 110)
FIRE_RED         = (255, 80, 30)
HAMON_PURPLE     = (170, 75, 235)

# World & Player Settings
GROUND_HEIGHT      = 80
GROUND_Y           = HEIGHT - GROUND_HEIGHT
CHUNK_WIDTH        = 700
PLAYER_WIDTH       = 40
PLAYER_HEIGHT      = 60
BASE_MOVE_SPEED    = 5.2
BASE_GRAVITY       = 0.6
BASE_JUMP_STRENGTH = -14.2

SCORES_FILE  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "highscores.json")
TIME_OPTIONS = [90, 60, 30, "endless"]

PARTNERS = [
    ("iggy",      "Iggy (The Fool)",          "Unbreakable Sand Block + Gliding Stand Leap"),
    ("polnareff", "Polnareff (Silver Chariot)","Faster/Longer ORA + Easier Parry & Auto-Counter"),
    ("kakyoin",   "Kakyoin (Hierophant Green)","Hold C: Emerald Splash + ULT lays 20m Barrier"),
    ("avdol",     "Avdol (Magician's Red)",   "Fire Heavy ORA (melts armor/burns) + Fire Leap"),
    ("joseph",    "Joseph (Hermit Purple)",   "Vine Dash loots coins + Hamon Whip + Early '!'"),
]

STORABLE_STANDS = {"star_platinum", "the_hand", "echoes_act3", "harvest", "killer_queen"}
STAND_TYPES = [
    "killer_queen", "star_platinum", "the_hand", "super_fly", "enigma",
    "harvest", "cheap_trick", "echoes_act3", "echoes_act2", "the_lock", "crazy_diamond",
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



# ---------- Procedural Audio & Synth BGM Engine ----------

SAMPLE_RATE = 22050


def _clamp16(v):
    iv = int(v)
    if iv > 32767:
        return 32767
    if iv < -32768:
        return -32768
    return iv


def _make_wave(duration, fn):
    n = max(1, int(SAMPLE_RATE * duration))
    buf = array.array("h", [0] * n)
    for i in range(n):
        buf[i] = _clamp16(fn(i, n) * 32767.0)
    return buf


def _make_sweep(f0, f1, dur, vol=0.35, wave="sine"):
    phase = 0.0
    n = max(1, int(SAMPLE_RATE * dur))
    buf = array.array("h", [0] * n)
    for i in range(n):
        t = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * t
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        env = min(1.0, i / max(1.0, SAMPLE_RATE * 0.006)) * (1.0 - t)
        if wave == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
        elif wave == "saw":
            s = 2.0 * ((phase / (2.0 * math.pi)) % 1.0) - 1.0
        elif wave == "triangle":
            p = (phase / (2.0 * math.pi)) % 1.0
            s = 4.0 * abs(p - 0.5) - 1.0
        else:
            s = math.sin(phase)
        buf[i] = _clamp16(s * env * vol * 32767.0)
    return buf


def _make_notes(notes, vol=0.28, wave="square"):
    # notes: list of (freq, duration_sec)
    out = array.array("h")
    for freq, dur in notes:
        n = max(1, int(SAMPLE_RATE * dur))
        phase = 0.0
        for i in range(n):
            t = i / max(1, n - 1)
            env = min(1.0, i / max(1.0, SAMPLE_RATE * 0.008)) * (1.0 - 0.85 * t)
            if freq <= 0:
                out.append(0)
                continue
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            if wave == "square":
                s = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "triangle":
                p = (phase / (2.0 * math.pi)) % 1.0
                s = 4.0 * abs(p - 0.5) - 1.0
            else:
                s = math.sin(phase)
            out.append(_clamp16(s * env * vol * 32767.0))
    return out


def _make_bgm_loop(bass_seq, lead_seq, step_dur=0.145, vol=0.16):
    # Synthesizes a catchy funky retro bass + lead loop
    out = array.array("h")
    steps = len(bass_seq)
    for idx in range(steps):
        bf = bass_seq[idx]
        lf = lead_seq[idx % len(lead_seq)]
        n = int(SAMPLE_RATE * step_dur)
        bp = 0.0
        lp = 0.0
        for i in range(n):
            t = i / max(1, n - 1)
            env_b = min(1.0, i / 120.0) * (1.0 - 0.7 * t)
            env_l = min(1.0, i / 100.0) * (1.0 - 0.85 * t)
            s = 0.0
            if bf > 0:
                bp += 2.0 * math.pi * bf / SAMPLE_RATE
                # Funky triangle/square bass blend
                p = (bp / (2.0 * math.pi)) % 1.0
                tri = 4.0 * abs(p - 0.5) - 1.0
                sq = 1.0 if math.sin(bp) >= 0 else -1.0
                s += (0.7 * tri + 0.3 * sq) * env_b * 0.65
            if lf > 0:
                lp += 2.0 * math.pi * lf / SAMPLE_RATE
                sq_l = 1.0 if math.sin(lp) >= 0 else -1.0
                s += sq_l * env_l * 0.35
            # Light snare/hat tick on offbeats
            if idx % 2 == 1 and i < 450:
                s += random.uniform(-1.0, 1.0) * (1.0 - i / 450.0) * 0.14
            out.append(_clamp16(s * vol * 32767.0))
    return out


class SoundEngine:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sfx = {}
        self.bgm_main = None
        self.bgm_boss = None
        self.bgm_channel = None
        self.using_music_file = False
        self.current_track = None
        self.time_stopped = False

    def init(self):
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
            pygame.mixer.set_num_channels(16)
            self.bgm_channel = pygame.mixer.Channel(0)
            self.enabled = True
        except pygame.error:
            self.enabled = False
            return

        # Generate all procedural SFX
        self.sfx["coin"] = self._buf_to_sound(_make_notes([(988, 0.055), (1319, 0.095)], vol=0.25, wave="square"))
        self.sfx["heart"] = self._buf_to_sound(_make_notes([(523, 0.06), (659, 0.06), (784, 0.11)], vol=0.28, wave="triangle"))
        self.sfx["jump"] = self._buf_to_sound(_make_sweep(240, 560, 0.11, vol=0.24, wave="square"))
        self.sfx["stand_leap"] = self._buf_to_sound(_make_wave(0.24, lambda i, n: (
            (random.uniform(-1.0, 1.0) * (1.0 - i / (n * 0.4)) * 0.45 if i < n * 0.4 else 0.0)
            + math.sin(2.0 * math.pi * (95 + 260 * (i / n)) * (i / SAMPLE_RATE)) * (1.0 - i / n) * 0.42
        )))
        self.sfx["dash"] = self._buf_to_sound(_make_wave(0.11, lambda i, n: random.uniform(-1.0, 1.0) * (1.0 - i / n) * 0.28))
        self.sfx["ora"] = self._buf_to_sound(_make_wave(0.065, lambda i, n: (
            math.sin(2.0 * math.pi * (180 - 110 * (i / n)) * (i / SAMPLE_RATE)) * 0.35
            + random.uniform(-1.0, 1.0) * 0.18
        ) * (1.0 - i / n)))
        self.sfx["heavy_ora"] = self._buf_to_sound(_make_wave(0.25, lambda i, n: (
            math.sin(2.0 * math.pi * (135 - 90 * (i / n)) * (i / SAMPLE_RATE)) * 0.55
            + random.uniform(-1.0, 1.0) * (0.30 if i < n * 0.35 else 0.08)
        ) * (1.0 - i / n)))
        self.sfx["star_finger"] = self._buf_to_sound(_make_sweep(1250, 420, 0.16, vol=0.26, wave="saw"))
        self.sfx["emerald"] = self._buf_to_sound(_make_sweep(1480, 1850, 0.08, vol=0.20, wave="sine"))

        # Crisp metallic PING for Perfect Parry!
        self.sfx["parry"] = self._buf_to_sound(_make_wave(0.30, lambda i, n: (
            (0.45 * math.sin(2.0 * math.pi * 1397 * (i / SAMPLE_RATE))
             + 0.32 * math.sin(2.0 * math.pi * 2794 * (i / SAMPLE_RATE))
             + 0.20 * math.sin(2.0 * math.pi * 4186 * (i / SAMPLE_RATE)))
            * math.exp(-6.5 * (i / n)) * 0.55
        )))

        self.sfx["block"] = self._buf_to_sound(_make_sweep(190, 110, 0.08, vol=0.30, wave="triangle"))
        # Visceral Execution SFX: bone-crack crunch + metallic clang + heavy sub-bass thump
        self.sfx["execution"] = self._buf_to_sound(_make_wave(0.42, lambda i, n: (
            # Two rapid bone-snap crunches
            (random.uniform(-1.0, 1.0) * 0.65 * math.exp(-38.0 * (i / SAMPLE_RATE)) if i < int(0.05 * SAMPLE_RATE) else 0.0)
            + (random.uniform(-1.0, 1.0) * 0.55 * math.exp(-45.0 * ((i - int(0.045 * SAMPLE_RATE)) / SAMPLE_RATE)) if int(0.045 * SAMPLE_RATE) <= i < int(0.11 * SAMPLE_RATE) else 0.0)
            # Inharmonic metallic clang (steel/iron ring)
            + (0.32 * math.sin(2.0 * math.pi * 830 * (i / SAMPLE_RATE))
               + 0.26 * math.sin(2.0 * math.pi * 1340 * (i / SAMPLE_RATE))
               + 0.20 * math.sin(2.0 * math.pi * 2110 * (i / SAMPLE_RATE))) * math.exp(-9.5 * (i / n))
            # Heavy sub-bass impact thud
            + 0.55 * math.sin(2.0 * math.pi * (120.0 - 75.0 * (i / n)) * (i / SAMPLE_RATE)) * math.exp(-5.0 * (i / n))
        )))

        self.sfx["guard_break"] = self._buf_to_sound(_make_wave(0.34, lambda i, n: (
            math.sin(2.0 * math.pi * (120 - 80 * (i / n)) * (i / SAMPLE_RATE)) * 0.45
            + (math.sin(2.0 * math.pi * 2100 * (i / SAMPLE_RATE)) + random.uniform(-1.0, 1.0)) * 0.25
        ) * (1.0 - i / n)))
        self.sfx["hit_player"] = self._buf_to_sound(_make_sweep(210, 75, 0.19, vol=0.36, wave="saw"))
        self.sfx["enemy_ko"] = self._buf_to_sound(_make_notes([(587, 0.05), (440, 0.05), (880, 0.11)], vol=0.25, wave="square"))
        self.sfx["explosion"] = self._buf_to_sound(_make_wave(0.36, lambda i, n: (
            random.uniform(-1.0, 1.0) * 0.40 + math.sin(2.0 * math.pi * 55 * (i / SAMPLE_RATE)) * 0.35
        ) * ((1.0 - i / n) ** 1.4)))

        # Iconic deep bass drop for ZA WARUDO / Time Stop!
        self.sfx["time_stop"] = self._buf_to_sound(_make_wave(0.72, lambda i, n: (
            math.sin(2.0 * math.pi * (220 * ((0.18) ** (i / n))) * (i / SAMPLE_RATE)) * 0.55
            + math.sin(2.0 * math.pi * (110 * ((0.25) ** (i / n))) * (i / SAMPLE_RATE)) * 0.30
        ) * min(1.0, i / 400.0) * (1.0 - 0.65 * (i / n))))
        self.sfx["time_resume"] = self._buf_to_sound(_make_sweep(160, 720, 0.16, vol=0.28, wave="triangle"))

        self.sfx["mirror_enter"] = self._buf_to_sound(_make_wave(0.42, lambda i, n: (
            math.sin(2.0 * math.pi * (600 + 900 * math.sin(i / 600.0)) * (i / SAMPLE_RATE)) * 0.28
            + random.uniform(-1.0, 1.0) * 0.18
        ) * (1.0 - i / n)))
        self.sfx["ult_ready"] = self._buf_to_sound(_make_notes([(523, 0.07), (659, 0.07), (784, 0.07), (1046, 0.16)], vol=0.28, wave="square"))
        self.sfx["menu_move"] = self._buf_to_sound(_make_sweep(440, 520, 0.045, vol=0.16, wave="square"))
        self.sfx["menu_select"] = self._buf_to_sound(_make_notes([(587, 0.05), (880, 0.09)], vol=0.22, wave="square"))

        # Procedural funky BGM loops (zero copyright issues!)
        # Main BGM: upbeat Morioh-inspired funky groove (16 steps)
        main_bass = [146.8, 0, 146.8, 174.6, 196.0, 0, 220.0, 196.0,
                     130.8, 0, 130.8, 164.8, 174.6, 0, 196.0, 164.8]
        main_lead = [587.3, 0, 659.3, 587.3, 0, 523.3, 440.0, 0,
                     523.3, 587.3, 659.3, 0, 784.0, 659.3, 587.3, 0]
        self.bgm_main = self._buf_to_sound(_make_bgm_loop(main_bass, main_lead, step_dur=0.15, vol=0.15))

        # Mirror Boss BGM: tense fast minor groove
        boss_bass = [110.0, 110.0, 130.8, 110.0, 146.8, 110.0, 155.6, 146.8,
                     98.0,  98.0,  110.0, 123.5, 130.8, 123.5, 110.0, 98.0]
        boss_lead = [440.0, 0, 523.3, 493.9, 440.0, 0, 622.3, 587.3,
                     440.0, 523.3, 659.3, 0, 622.3, 523.3, 493.9, 0]
        self.bgm_boss = self._buf_to_sound(_make_bgm_loop(boss_bass, boss_lead, step_dur=0.125, vol=0.17))

    def _buf_to_sound(self, buf):
        try:
            return pygame.mixer.Sound(buffer=buf.tobytes())
        except pygame.error:
            return None

    def play(self, name):
        if not self.enabled or self.muted:
            return
        snd = self.sfx.get(name)
        if snd is not None:
            snd.play()

    def start_bgm(self, track="main"):
        if not self.enabled or self.current_track == track:
            return
        self.stop_bgm()
        self.current_track = track
        base_dir = os.path.dirname(os.path.abspath(__file__))

        # Optional plug-and-play custom music file (bgm.ogg / bgm.mp3 or boss.ogg / boss.mp3)
        candidates = (["boss.ogg", "boss.mp3"] if track == "boss" else ["bgm.ogg", "bgm.mp3"])
        for fname in candidates:
            fpath = os.path.join(base_dir, fname)
            if os.path.isfile(fpath):
                try:
                    pygame.mixer.music.load(fpath)
                    pygame.mixer.music.set_volume(0.0 if self.muted else 0.4)
                    pygame.mixer.music.play(-1)
                    self.using_music_file = True
                    return
                except pygame.error:
                    pass

        self.using_music_file = False
        snd = self.bgm_boss if track == "boss" else self.bgm_main
        if snd is not None and self.bgm_channel is not None:
            self.bgm_channel.set_volume(0.0 if self.muted else 1.0)
            self.bgm_channel.play(snd, loops=-1)

    def stop_bgm(self):
        if not self.enabled:
            return
        if self.using_music_file:
            try:
                pygame.mixer.music.stop()
            except pygame.error:
                pass
        if self.bgm_channel is not None:
            self.bgm_channel.stop()
        self.current_track = None
        self.time_stopped = False

    def set_time_stop(self, active):
        if not self.enabled or self.time_stopped == active:
            return
        self.time_stopped = active
        if active:
            if self.using_music_file:
                pygame.mixer.music.pause()
            elif self.bgm_channel is not None:
                self.bgm_channel.pause()
        else:
            self.play("time_resume")
            if self.using_music_file:
                pygame.mixer.music.unpause()
            elif self.bgm_channel is not None:
                self.bgm_channel.unpause()

    def set_paused(self, paused):
        if not self.enabled or self.time_stopped:
            return
        if paused:
            if self.using_music_file:
                pygame.mixer.music.pause()
            elif self.bgm_channel is not None:
                self.bgm_channel.pause()
        else:
            if self.using_music_file:
                pygame.mixer.music.unpause()
            elif self.bgm_channel is not None:
                self.bgm_channel.unpause()

    def toggle_mute(self):
        self.muted = not self.muted
        if not self.enabled:
            return
        if self.using_music_file:
            pygame.mixer.music.set_volume(0.0 if self.muted else 0.4)
        elif self.bgm_channel is not None:
            self.bgm_channel.set_volume(0.0 if self.muted else 1.0)


audio = SoundEngine()

def init_ui():
    global screen, clock, big_font, font, small_font, tiny_font, hud_font, sfx_font
    try:
        pygame.mixer.pre_init(SAMPLE_RATE, -16, 1, 512)
    except pygame.error:
        pass
    pygame.init()
    audio.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Stand Coins - Complete Edition")
    clock = pygame.time.Clock()
    big_font   = load_pixel_font(34, bold=True)
    font       = load_pixel_font(20, bold=True)
    small_font = load_pixel_font(13, bold=True)
    tiny_font  = load_pixel_font(10)
    hud_font   = load_pixel_font(15, bold=True)
    sfx_font   = load_pixel_font(10, bold=True)
    _ensure_world_theme()   # Hintergruende einmal vorrendern (kein Ruckler im Spiel)


# ---------- Game Helpers ----------

def get_difficulty_level(world_x):
    return 1 + max(0, int(world_x) // 1000)

STYLE_RANKS = [
    (0,   "NORMAL",         GRAY,          1.00),
    (20,  "VERY NICE!",     WHITE,         1.15),
    (40,  "OH MY GOD!",     SHIELD_CYAN,   1.30),
    (60,  "DI MOLTO!",      EMERALD_GREEN, 1.50),
    (80,  "BIZARRE!",       GOLD,          1.75),
    (95,  "GOLDEN WIND!",   KQ_PINK,       2.00),
]


def get_style_info(meter):
    res = STYLE_RANKS[0]
    for thresh, rank, col, mult in STYLE_RANKS:
        if meter >= thresh:
            res = (thresh, rank, col, mult)
    return res  # (thresh, rank_str, color, score_mult)


def add_style(state, amount, move_name=None):
    # Variety bonus: switching moves gives 1.4x style; repeating same move gives 0.45x
    if move_name is not None:
        if state["last_style_move"] == move_name:
            amount *= 0.45
        else:
            amount *= 1.4
            state["last_style_move"] = move_name
    prev_rank = get_style_info(state["style_meter"])[1]
    state["style_meter"] = min(100.0, state["style_meter"] + amount)
    state["style_decay_timer"] = 210  # 3.5 seconds before decay starts
    new_rank = get_style_info(state["style_meter"])[1]
    if new_rank != prev_rank and new_rank in ("DI MOLTO!", "BIZARRE!", "GOLDEN WIND!"):
        add_float_text(state, state["player"].centerx, state["player"].top - 30, f"STYLE {new_rank}!", GOLD)
        audio.play("ult_ready")


def add_points(state, base_pts):
    mult = get_style_info(state["style_meter"])[3]
    state["score"] += int(round(base_pts * mult))



def add_float_text(state, x, y, text, color=WHITE):
    state["floating_texts"].append({"x": float(x), "y": float(y), "text": text, "color": color, "timer": 42})

def blit_text_bg(surface, font_obj, text, pos, color=WHITE,
                 bg=(0, 0, 0, 155), pad=4, center=False):
    """Rysuje napis z półprzezroczystym tłem (czytelność na każdej scenie)."""
    surf = font_obj.render(text, True, color)
    x, y = pos
    if center:
        x -= surf.get_width() // 2
    bg_surf = pygame.Surface(
        (surf.get_width() + pad * 2, surf.get_height() + pad * 2),
        pygame.SRCALPHA,
    )
    bg_surf.fill(bg)
    surface.blit(bg_surf, (x - pad, y - pad))
    surface.blit(surf, (x, y))
    return surf.get_rect(topleft=(x, y))

def add_shake(state, intensity, duration=10):
    state["shake_mag"] = max(state["shake_mag"], intensity)
    state["shake_timer"] = max(state["shake_timer"], duration)


def add_hitstop(state, frames=4):
    state["hitstop_timer"] = max(state["hitstop_timer"], frames)


def spawn_dropped_coins(state, cx, cy, base_count):
    bonus = min(4, state["combo"] // 2)
    count = base_count + bonus
    for i in range(count):
        offset_x = (i - (count - 1) / 2) * 26
        coin_rect = pygame.Rect(int(cx + offset_x - 12), min(GROUND_Y - 28, int(cy - 12)), 24, 24)
        state["coins"].append(coin_rect)


def maybe_drop_heart(state, cx, cy, is_elite=False):
    chance = 0.45 if is_elite else 0.22
    if state["hp"] < state["max_hp"] and random.random() < chance:
        state["hearts"].append(pygame.Rect(int(cx - 10), min(GROUND_Y - 24, int(cy - 10)), 22, 22))

def is_executable(enemy):
    if enemy is None or enemy["hp"] <= 0:
        return False
    if enemy["type"] == "man_in_the_mirror":
        return enemy["hp"] <= 4 and (enemy["stun_timer"] > 10 or enemy["hp"] <= 2)
    low_hp = enemy["max_hp"] >= 2 and enemy["hp"] <= max(2, int(enemy["max_hp"] * 0.4))
    stunned_weak = enemy["stun_timer"] > 15 and enemy["hp"] <= max(4, int(enemy["max_hp"] * 0.65))
    return low_hp or stunned_weak


def find_executable_target(state):
    player = state["player"]
    pool = [state["mirror_boss"]] if (state["in_mirror_dim"] and state["mirror_boss"]) else state["enemies"]
    candidates = []
    for e in pool:
        if is_executable(e):
            dx = abs(e["rect"].centerx - player.centerx)
            dy = abs(e["rect"].centery - player.centery)
            if dx < 135 and dy < 95:
                candidates.append((dx, e))
    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    return candidates[0][1]



def make_enemy(etype, ex, ey, hp, max_guard, speed_mult, cd_mult, vx=0.0):
    sizes = {
        "bad_company": (64, 38), "stray_cat": (36, 40), "sheer_heart_attack": (42, 32),
        "killer_queen_boss": (44, 64), "the_world": (46, 66), "pet_shop": (44, 36),
        "cream": (44, 58), "geb": (38, 22), "yellow_temperance": (48, 60),
        "highway_star": (36, 54), "justice": (54, 42), "zombie": (28, 44),
        "high_priestess": (62, 68), "white_album": (42, 56), "man_in_the_mirror": (46, 64),
    }
    w, h = sizes.get(etype, (40, 56))
    return {
        "type": etype,
        "rect": pygame.Rect(ex, ey, w, h),
        "hp": hp, "max_hp": hp,
        "guard": max_guard, "max_guard": max_guard,
        "vx": vx,
        "speed_mult": speed_mult, "cd_mult": cd_mult,
        "min_x": ex - 130, "max_x": ex + 130,
        "shoot_timer": int(random.randint(60, 110) * cd_mult),
        "attack_cd": int(random.randint(45, 90) * cd_mult),
        "telegraph_timer": 0,
        "telegraph_dir": -1,
        "dash_timer": 0,
        "dash_vx": 0.0,
        "poke_timer": 0,
        "aura_timer": 0,       # White Album Gently Weep aura
        "burn_timer": 0,       # Avdol fire DoT
        "hit_flash": 0,
        "stun_timer": 0,
    }


def generate_chunk(state):
    start_x = state["world_end_x"]
    end_x = start_x + CHUNK_WIDTH
    diff = get_difficulty_level(start_x)

    num_platforms = random.randint(1, 2)
    chunk_platforms = []
    for i in range(num_platforms):
        pw = random.randint(130, 195)
        px = start_x + 70 + i * 300 + random.randint(-20, 40)
        py = GROUND_Y - random.randint(95, 165)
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

    # From LVL 3 onward, occasionally spawn a Mirror Portal for Man in the Mirror 1v1 Boss!
    if diff >= 3 and state["mirror_portal"] is None and random.random() < 0.28:
        state["mirror_portal"] = pygame.Rect(start_x + 360, GROUND_Y - 82, 46, 82)

    if start_x > 0:
        min_enemies = 1 if diff < 3 else 2
        max_enemies = 2 if diff < 4 else 3
        num_enemies = random.randint(min_enemies, max_enemies)

        enemy_pool = [
            "bad_company", "stray_cat", "sheer_heart_attack", "rhcp", "killer_queen_boss",
            "anubis", "silver_chariot", "cream", "the_world", "hol_horse", "pet_shop",
            "geb", "yellow_temperance", "highway_star", "justice", "high_priestess", "white_album"
        ]
        weights = [
            max(5, 14 - diff), max(5, 12 - diff), 9 + diff, 7 + diff, 5 + diff * 2,
            13 + diff * 2, 12 + diff * 2, 9 + diff, 4 + diff * 2, 9 + diff, 8 + diff,
            10 + diff, 9 + diff, 9 + diff, 7 + diff, 7 + diff, 8 + diff * 2,
        ]

        extra_hp = (diff - 1) // 2
        speed_mult = 1.0 + min(0.75, (diff - 1) * 0.1)
        cooldown_mult = max(0.55, 1.0 - (diff - 1) * 0.07)

        spacing = (CHUNK_WIDTH - 180) // max(1, num_enemies)
        for e_idx in range(num_enemies):
            etype = random.choices(enemy_pool, weights=weights)[0]
            ex = start_x + 130 + e_idx * spacing + random.randint(-20, 20)

            if etype == "bad_company":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 38, 3 + extra_hp, 0, speed_mult, cooldown_mult, random.choice([-2.0, 2.0]) * speed_mult))
            elif etype == "stray_cat":
                ey = GROUND_Y - 40
                if chunk_platforms and random.random() < 0.5:
                    p = random.choice(chunk_platforms)
                    ex, ey = p.centerx - 18, p.top - 40
                state["enemies"].append(make_enemy(etype, ex, ey, 3 + extra_hp, 0, speed_mult, cooldown_mult))
            elif etype == "sheer_heart_attack":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 32, 4 + extra_hp, 0, speed_mult, cooldown_mult, -1.6 * speed_mult))
            elif etype == "rhcp":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 56, 6 + extra_hp * 2, 0, speed_mult, cooldown_mult))
            elif etype == "killer_queen_boss":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 64, 8 + extra_hp * 2, 0, speed_mult, cooldown_mult))
            elif etype == "anubis":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 56, 6 + extra_hp * 2, 100, speed_mult, cooldown_mult))
            elif etype == "silver_chariot":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 56, 5 + extra_hp * 2, 80, speed_mult, cooldown_mult))
            elif etype == "cream":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 58, 6 + extra_hp * 2, 0, speed_mult, cooldown_mult))
            elif etype == "the_world":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 66, 10 + extra_hp * 2, 120, speed_mult, cooldown_mult))
            elif etype == "hol_horse":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 56, 4 + extra_hp, 0, speed_mult, cooldown_mult))
            elif etype == "pet_shop":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 195, 4 + extra_hp, 0, speed_mult, cooldown_mult, random.choice([-2.2, 2.2]) * speed_mult))
            elif etype == "geb":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 22, 4 + extra_hp, 0, speed_mult, cooldown_mult))
            elif etype == "yellow_temperance":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 60, 6 + extra_hp * 2, 0, speed_mult, cooldown_mult))
            elif etype == "highway_star":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 54, 4 + extra_hp, 0, speed_mult, cooldown_mult))
            elif etype == "justice":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 205, 5 + extra_hp, 0, speed_mult, cooldown_mult, random.choice([-1.5, 1.5]) * speed_mult))
            elif etype == "high_priestess":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 68, 8 + extra_hp * 2, 110, speed_mult, cooldown_mult))
            elif etype == "white_album":
                state["enemies"].append(make_enemy(etype, ex, GROUND_Y - 56, 7 + extra_hp * 2, 120, speed_mult, cooldown_mult))

    state["world_end_x"] = end_x


def reset_game(match_time, partner_id):
    player = pygame.Rect(120, GROUND_Y - PLAYER_HEIGHT, PLAYER_WIDTH, PLAYER_HEIGHT)
    state = {
        "partner": partner_id,
        "player": player,
        "player_y": float(player.y),
        "vel_y": 0.0,
        "on_ground": True,
        "coyote_timer": 0,
        "jump_hold_timer": 0,
        "stand_leap_used": False,
        "stand_leap_fx": None,     # [x, y, timer, is_fire]
        "dash_timer": 0,
        "dash_cd": 0,
        "dash_dir": 1,
        "facing": 1,
        "hp": 5,
        "max_hp": 5,
        "invincible_timer": 0,
        "posture": 100.0,
        "max_posture": 100.0,
        "stagger_timer": 0,
        "blocking": False,
        "parry_window": 0,
        "heavy_charging": False,
        "heavy_charge": 0.0,
        "heavy_release_timer": 0,
        "heavy_hit_ids": set(),
        "exec_anim": None,
        "stand_pos": [player.centerx - 36.0, player.centery - 15.0],
        "stand_energy": 100.0,
        "max_stand_energy": 100.0,
        "ult_charge": 0.0,
        "max_ult_charge": 100.0,
        "barrage_active": False,
        "barrage_tick": 0,
        "star_finger_timer": 0,
        "star_finger_hit_ids": set(),
        "emerald_cd": 0,
        "stored_stand": None,
        "combo": 0,
        "score": 0,
        "endless": (match_time == "endless"),
        "time_left": 0.0 if match_time == "endless" else float(match_time),
        "time_elapsed": 0.0,
        "style_meter": 0.0,
        "style_decay_timer": 0,
        "last_style_move": None,
        "no_dmg_timer": 0.0,
        "game_over": False,
        "game_over_reason": "",
        "camera_x": 0.0,
        "world_end_x": 0,
        "spawn_count": 0,
        "platforms": [],
        "coins": [],
        "hearts": [],
        "stand_coins": [],
        "enemies": [],
        "projectiles": [],
        "player_projectiles": [],  # Emerald Splash, Fire Wave, Player Bombs
        "ice_zones": [],           # White Album slippery ground patches
        "kakyoin_webs": [],        # 20m Emerald Barrier lines
        "fire_rings": [],          # Avdol fire leap rings
        "impact_flashes": [],
        "dash_trails": [],
        "floating_texts": [],
        "hitstop_timer": 0,
        "shake_timer": 0,
        "shake_mag": 0,
        # Mirror Dimension 1v1 Boss state
        "mirror_portal": None,
        "in_mirror_dim": False,
        "saved_world_pos": None,
        "mirror_boss": None,
        "mirror_clone": None,
        # Stand Coin effects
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
        "status_msg": "E/F: ORA | X: Heavy Armor | Shift: Block/Parry | V: Dash | Hold Space: Stand Leap",
        "status_timer": 280,
        "explosion": None,
        "slash_line": None,
        "freeze_wave": None,
    }
    for _ in range(3):
        generate_chunk(state)
    return state


def trigger_status(state, text):
    state["status_msg"] = text
    state["status_timer"] = 140


def active_partner(state):
    # Inside Man in the Mirror 1v1 dimension, your partner is cut off!
    return None if state["in_mirror_dim"] else state["partner"]


def enter_mirror_dimension(state):
    state["in_mirror_dim"] = True
    state["saved_world_pos"] = (state["player"].x, state["camera_x"])
    state["mirror_portal"] = None
    state["player"].x = 180
    state["player"].bottom = GROUND_Y
    state["player_y"] = float(state["player"].y)
    state["camera_x"] = 0.0
    diff = get_difficulty_level(state["saved_world_pos"][0])
    boss_hp = 12 + diff * 2
    state["mirror_boss"] = make_enemy("man_in_the_mirror", 600, GROUND_Y - 64, boss_hp, 100, 1.15, 0.85)
    state["mirror_clone"] = None
    add_shake(state, 10, 18)
    audio.play("mirror_enter")
    audio.start_bgm("boss")
    trigger_status(state, "MAN IN THE MIRROR: 1v1 Mirror World! [Q] & Partner disabled!")


def exit_mirror_dimension(state):
    state["in_mirror_dim"] = False
    px, cx = state["saved_world_pos"]
    state["player"].x = px + 90
    state["camera_x"] = cx
    state["mirror_boss"] = None
    state["mirror_clone"] = None
    state["hp"] = min(state["max_hp"], state["hp"] + 2)
    state["ult_charge"] = 100.0
    state["score"] += 150
    spawn_dropped_coins(state, state["player"].centerx + 60, GROUND_Y - 60, 8)
    add_shake(state, 10, 18)
    audio.play("mirror_enter")
    audio.start_bgm("main")
    add_float_text(state, state["player"].centerx, state["player"].top - 20, "+150 PTS! FULL ULT!", GOLD)
    trigger_status(state, "MIRROR SHATTERED! +150 pts, +2 HP & 100% ULT!")


def damage_player(state, reason="Hit!", posture_dmg=25.0, is_flashing=False):
    if state["invincible_timer"] > 0 or state["dash_timer"] > 0 or state["exec_anim"] is not None:
        return

    partner = active_partner(state)
    has_hyper_armor = state["heavy_charging"] or state["heavy_release_timer"] > 0
    if has_hyper_armor and not is_flashing:
        state["hp"] -= 1
        state["invincible_timer"] = 45
        add_float_text(state, state["player"].centerx, state["player"].top - 10, "ARMOR -1", ARMOR_ORANGE)
        trigger_status(state, f"HYPER ARMOR! Tanked {reason} (-1 HP, No Stagger)")
        if state["hp"] <= 0:
            state["hp"] = 0
            state["game_over"] = True
            state["game_over_reason"] = "YOU WERE DEFEATED!"
        return

    if state["blocking"] and not is_flashing and state["stagger_timer"] == 0:
        if partner == "iggy":
            # Iggy's Sand Block cannot be posture-broken by normal hits!
            state["invincible_timer"] = 20
            audio.play("block")
            add_float_text(state, state["player"].centerx, state["player"].top - 10, "SAND BLOCK!", SAND_GOLD)
            return
        state["posture"] -= posture_dmg
        state["stand_energy"] = max(0.0, state["stand_energy"] - 10.0)
        state["invincible_timer"] = 20
        if state["posture"] <= 0:
            state["posture"] = 0.0
            state["stagger_timer"] = 75
            state["blocking"] = False
            audio.play("guard_break")
            add_float_text(state, state["player"].centerx, state["player"].top - 10, "POSTURE BROKEN!", RED)
            trigger_status(state, "POSTURE BROKEN! Staggered!")
        else:
            audio.play("block")
            add_float_text(state, state["player"].centerx, state["player"].top - 10, "BLOCKED", SHIELD_CYAN)
        return

    state["hp"] -= 1
    state["combo"] = 0
    state["no_dmg_timer"] = 0.0
    state["style_meter"] = max(0.0, state["style_meter"] - 45.0)
    state["invincible_timer"] = 85
    state["posture"] = max(0.0, state["posture"] - posture_dmg)
    audio.play("hit_player")
    add_shake(state, 6, 10)
    add_float_text(state, state["player"].centerx, state["player"].top - 10, "-1 HP", RED)
    if is_flashing:
        state["heavy_charging"] = False
        state["heavy_charge"] = 0.0
        state["stagger_timer"] = 55
        trigger_status(state, f"CRUSHED by {reason}! (-1 HP, Armor/Block Broken!)")
    else:
        if state["posture"] <= 0:
            state["stagger_timer"] = 60
        trigger_status(state, f"OUCH! {reason} (-1 HP)")

    if state["hp"] <= 0:
        state["hp"] = 0
        state["game_over"] = True
        state["game_over_reason"] = "YOU WERE DEFEATED!"


def hit_enemy(state, enemy, dmg, knockback_dir=0, source="ORA", guard_dmg=0, is_heavy=False, is_fire=False):
    etype = enemy["type"]
    if etype == "cream" and enemy["dash_timer"] > 0 and not is_heavy:
        add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 12, "VOID!", CREAM_VIOLET)
        return False

    # Yellow Temperance absorbs normal ORA Barrage!
    if etype == "yellow_temperance" and source == "ORA BARRAGE" and not is_fire:
        add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 12, "ABSORBED!", TEMP_YELLOW)
        trigger_status(state, "YELLOW TEMPERANCE absorbs Barrage! Use Heavy ORA [X], [C], or [Q]!")
        return False

    # Avdol's fire melts White Album's ice armor instantly!
    if is_fire:
        enemy["burn_timer"] = 180
        if etype == "white_album":
            enemy["guard"] = 0
            enemy["aura_timer"] = 0
            add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 24, "ICE MELTED!", FIRE_RED)

    if enemy["max_guard"] > 0 and enemy["guard"] > 0 and enemy["stun_timer"] == 0:
        if is_heavy:
            enemy["guard"] = max(0, enemy["guard"] - guard_dmg)
            enemy["hit_flash"] = 10
            state["impact_flashes"].append([enemy["rect"].centerx, enemy["rect"].centery, 10])
            if enemy["guard"] <= 0:
                enemy["stun_timer"] = 150
                enemy["hp"] -= dmg
                audio.play("guard_break")
                add_hitstop(state, 5)
                add_shake(state, 7, 12)
                add_style(state, 16.0, move_name="GUARD_BREAK")
                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 22, "GUARD BREAK!", GOLD)
                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 6, f"-{dmg}", ARMOR_ORANGE)
                trigger_status(state, f"GUARD BREAK! {etype.upper()} STUNNED!")
            else:
                d = max(1, dmg // 2)
                enemy["hp"] -= d
                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 10, f"-{d} (GUARD)", POSTURE_GOLD)
        else:
            enemy["guard"] = max(0, enemy["guard"] - max(8, guard_dmg))
            enemy["hit_flash"] = 5
            if etype == "anubis" and state["time_stop_timer"] == 0:
                enemy["telegraph_timer"] = 24
                enemy["telegraph_dir"] = 1 if state["player"].centerx > enemy["rect"].centerx else -1
                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 14, "COUNTER!", RED)
                trigger_status(state, "ANUBIS COUNTERS! Perfect Parry [Shift] or Heavy ORA [X]!")
                return False
            if enemy["guard"] <= 0:
                enemy["stun_timer"] = 120
                add_hitstop(state, 4)
                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 20, "GUARD BREAK!", GOLD)
            return False
    else:
        enemy["hp"] -= dmg
        enemy["hit_flash"] = 8
        add_style(state, 9.0 if is_heavy else 4.5, move_name=source)
        add_float_text(state, enemy["rect"].centerx + random.randint(-10, 10), enemy["rect"].top - 10, f"-{dmg}", GOLD if is_heavy else WHITE)
        if is_heavy:
            add_hitstop(state, 3)
            add_shake(state, 5, 8)
        if knockback_dir != 0 and etype != "high_priestess":
            enemy["rect"].x += knockback_dir * (28 if is_heavy else 18)
            enemy["stun_timer"] = max(enemy["stun_timer"], 12)
        state["impact_flashes"].append([enemy["rect"].centerx, enemy["rect"].centery, 8])

    if enemy["hp"] <= 0:
        if etype == "man_in_the_mirror":
            exit_mirror_dimension(state)
            return True
        audio.play("enemy_ko")
        state["combo"] += 1
        add_style(state, 10.0)
        add_points(state, 15)
        state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 14.0)
        elites = {"rhcp", "killer_queen_boss", "anubis", "silver_chariot", "cream", "the_world", "white_album", "high_priestess"}
        drops = {"bad_company": 2, "stray_cat": 2, "zombie": 1, "the_world": 7, "killer_queen_boss": 6, "white_album": 5, "anubis": 5}
        spawn_dropped_coins(state, enemy["rect"].centerx, enemy["rect"].centery, drops.get(etype, 3))
        maybe_drop_heart(state, enemy["rect"].centerx, enemy["rect"].centery, is_elite=(etype in elites))
        if enemy in state["enemies"]:
            state["enemies"].remove(enemy)
        nice_name = etype.replace("_boss", "").replace("_", " ").upper()
        trigger_status(state, f"{source}! Defeated {nice_name}! (Combo x{state['combo']})")
        return True
    return False


def activate_stored_stand(state):
    if state["in_mirror_dim"]:
        trigger_status(state, "MAN IN THE MIRROR: Foreign Stands [Q] are blocked here!")
        return
    stype = state["stored_stand"]
    if stype is None:
        trigger_status(state, "No Stand ability stored! Collect a Stand Coin first.")
        return
    player = state["player"]
    state["stored_stand"] = None

    if stype == "star_platinum":
        state["time_stop_timer"] = 180
        audio.play("time_stop")
        audio.set_time_stop(True)
        add_shake(state, 6, 12)
        trigger_status(state, "STAR PLATINUM [Q]: 3s Time Stop + Bonus DMG!")
    elif stype == "the_hand":
        ahead = [e for e in state["enemies"] if 0 < (e["rect"].centerx - player.centerx) * state["facing"] < 340]
        if ahead:
            target = min(ahead, key=lambda e: abs(e["rect"].centerx - player.centerx))
            old_pos = target["rect"].center
            target["rect"].centerx = player.centerx + state["facing"] * 75
            state["slash_line"] = [old_pos, target["rect"].center, 18]
            hit_enemy(state, target, 3, 0, "THE HAND ERASE", guard_dmg=60, is_heavy=True)
        for coin in state["coins"][:]:
            if abs(coin.centerx - player.centerx) < 260:
                state["score"] += 10
                state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 8)
                state["coins"].remove(coin)
        trigger_status(state, "THE HAND [Q]: Space Erased!")
    elif stype == "echoes_act3":
        for coin in state["coins"]:
            if abs(coin.centerx - player.centerx) < 520:
                coin.bottom = GROUND_Y - 4
        for enemy in state["enemies"][:]:
            if abs(enemy["rect"].centerx - player.centerx) < 400:
                enemy["rect"].bottom = GROUND_Y
                enemy["stun_timer"] = 150
                hit_enemy(state, enemy, 2, 0, "3 FREEZE", guard_dmg=50, is_heavy=True)
        state["freeze_wave"] = 22
        trigger_status(state, "ECHOES ACT 3 [Q]: 3 FREEZE! Crushed & stunned enemies!")
    elif stype == "harvest":
        state["reaper_timer"] = 360
        state["reapers"] = [{"rect": pygame.Rect(player.centerx + o, player.centery - 20, 16, 16), "bite_cd": 0} for o in (-25, 0, 25)]
        trigger_status(state, "HARVEST [Q]: 3 Reapers attacking & looting (6s)!")
    elif stype == "killer_queen":
        state["player_projectiles"].append({"kind": "kq_player_bomb", "rect": pygame.Rect(player.centerx, player.centery - 10, 22, 22), "vx": state["facing"] * 9.5, "vy": -5.5})
        trigger_status(state, "KILLER QUEEN [Q]: First Bomb thrown!")


# ---------- JoJo World Theme: Hintergrund / Boden / Plattformen ----------
# Rein visuell! Hitboxen, Physik, Gegner und Charakter-Design bleiben unveraendert.
# Alles wird einmal vorgerendert und danach nur noch geblittet -> kein FPS-Verlust.

THEME_DAY    = "day"      # Kairo im Abendrot (normales Level)
THEME_STOP   = "stop"     # THE WORLD: Zeit steht still (gruen/gold, Uhr statt Sonne)
THEME_MIRROR = "mirror"   # Man in the Mirror: zersplitterte Spiegelwelt

LAYER_W       = 1600      # Kachelbreite der Parallax-Ebenen (> WIDTH -> nahtlos wiederholbar)
GROUND_TILE_W = 128

_DAY_PAL = {
    "sky": [(0.00, (52, 20, 112)), (0.30, (98, 34, 152)), (0.55, (186, 44, 142)),
            (0.74, (255, 96, 120)), (0.88, (255, 140, 96)), (1.00, (255, 196, 120))],
    "star": (255, 240, 215),
    "sun": (255, 238, 160), "sun_in": (255, 250, 214), "sun_halo": (255, 170, 130),
    "ray": (255, 200, 160, 22),
    "far": (128, 50, 138), "far_lit": (152, 64, 144), "far_line": (168, 84, 154),
    "mid": (94, 34, 122), "mid_win": (255, 214, 90),
    "near": (64, 24, 100),
    "cloud": (255, 134, 146), "cloud_hi": (255, 192, 168),
    "g_lip": (255, 206, 70), "g_lip_dk": (196, 132, 40), "g_out": (36, 12, 60),
    "brick": (196, 138, 86), "brick_hi": (226, 172, 112), "brick_lo": (140, 90, 70),
    "glyph": (118, 68, 76), "frieze": (232, 186, 122),
    "p_body": (36, 168, 184), "p_hi": (126, 230, 236), "p_seam": (22, 108, 134),
    "p_under": (14, 70, 100), "p_trim": (255, 208, 72), "p_key": (255, 232, 140),
    "p_out": (18, 8, 44),
    "m_tile": (62, 38, 92), "m_hi": (86, 58, 124), "m_line": (176, 190, 230),
    "menace": (255, 214, 232),
}
_THEME_PAL = {
    THEME_DAY: _DAY_PAL,
    THEME_STOP: {**_DAY_PAL,
        "sky": [(0.00, (20, 72, 80)), (0.30, (24, 110, 100)), (0.55, (60, 160, 104)),
                (0.74, (130, 200, 96)), (0.88, (214, 214, 88)), (1.00, (250, 240, 150))],
        "star": (220, 255, 232),
        "sun": (246, 242, 205), "sun_in": (255, 252, 230), "sun_halo": (140, 236, 140),
        "ray": (210, 255, 200, 20),
        "far": (62, 132, 102), "far_lit": (80, 152, 112), "far_line": (104, 176, 128),
        "mid": (38, 100, 84), "mid_win": (255, 232, 110),
        "near": (24, 74, 70),
        "cloud": (170, 214, 124), "cloud_hi": (222, 238, 156),
        "g_out": (8, 30, 34),
        "brick": (122, 152, 112), "brick_hi": (152, 184, 134), "brick_lo": (80, 112, 88),
        "glyph": (60, 96, 74), "frieze": (170, 198, 142),
        "p_body": (200, 152, 60), "p_hi": (246, 208, 104), "p_seam": (138, 94, 36),
        "p_under": (86, 58, 24), "p_trim": (255, 242, 156), "p_key": (255, 252, 210),
        "p_out": (24, 20, 10),
        "menace": (236, 255, 176),
    },
    THEME_MIRROR: {**_DAY_PAL,
        "sky": [(0.00, (30, 14, 64)), (0.40, (44, 20, 84)), (0.75, (66, 30, 106)), (1.00, (98, 50, 140))],
        "star": (206, 196, 255),
        "sun": (190, 205, 245), "sun_in": (222, 232, 255), "sun_halo": (150, 130, 230),
        "ray": (190, 170, 255, 16),
    },
}

_THEME_CACHE = {}
_PLAT_CACHE = {}


def _fast(surf, alpha=False):
    try:
        return surf.convert_alpha() if alpha else surf.convert()
    except pygame.error:
        return surf


def _lerp_col(a, b, t):
    return (int(a[0] + (b[0] - a[0]) * t), int(a[1] + (b[1] - a[1]) * t), int(a[2] + (b[2] - a[2]) * t))


def _sky_color(stops, t):
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if t <= p1:
            k = 0.0 if p1 <= p0 else (t - p0) / (p1 - p0)
            return _lerp_col(c0, c1, max(0.0, min(1.0, k)))
    return stops[-1][1]


def _menace_font(size):
    """Katakana 'ゴ' (GOGOGO) wenn das System ein passendes Font hat, sonst 'GO' mit Pixel-Font."""
    names = ("msgothic,meiryo,yugothic,notosanscjkjp,notosansjp,notosanscjk,hiraginosans,"
             "hiraginokakugothicpro,takao,ipagothic,ipaexgothic,unifont,arialunicodems")
    try:
        f = pygame.font.SysFont(names, size, bold=True)
        m = f.metrics("\u30b4")
        if m and m[0] is not None:
            return f, "\u30b4"
    except Exception:
        pass
    return load_pixel_font(size, bold=True), "GO"


# ----- Himmelskoerper -----

def _draw_sun(surf, cx, cy, r, pal):
    pygame.draw.circle(surf, pal["g_out"], (cx, cy), r + 5)
    pygame.draw.circle(surf, pal["sun"], (cx, cy), r)
    pygame.draw.circle(surf, pal["sun_in"], (cx, cy), int(r * 0.72))


def _draw_clock(surf, cx, cy, r, pal):
    """Eingefrorene Uhr (DIO's THE WORLD): Zeiger stehen auf 12."""
    pygame.draw.circle(surf, pal["g_out"], (cx, cy), r + 6)
    pygame.draw.circle(surf, pal["g_lip"], (cx, cy), r + 1)
    pygame.draw.circle(surf, pal["sun"], (cx, cy), r - 7)
    for i in range(12):
        a = math.radians(i * 30 - 90)
        major = (i % 3 == 0)
        r1, r2 = r - 11, r - (26 if major else 19)
        pygame.draw.line(surf, pal["g_out"],
                         (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                         (cx + r2 * math.cos(a), cy + r2 * math.sin(a)), 4 if major else 2)
    pygame.draw.line(surf, pal["g_out"], (cx, cy), (cx, cy - int(r * 0.66)), 4)
    a = math.radians(-90 - 12)
    pygame.draw.line(surf, pal["g_out"], (cx, cy), (cx + r * 0.44 * math.cos(a), cy + r * 0.44 * math.sin(a)), 5)
    pygame.draw.circle(surf, pal["g_out"], (cx, cy), 6)


def _draw_mirror_moon(surf, cx, cy, r, pal):
    """Riesiger gesprungener Spiegel."""
    pygame.draw.circle(surf, pal["g_out"], (cx, cy), r + 5)
    pygame.draw.circle(surf, pal["sun"], (cx, cy), r)
    pygame.draw.circle(surf, pal["sun_in"], (cx, cy), int(r * 0.80))
    rnd = random.Random(21)
    ix, iy = cx - 14, cy + 10
    for i in range(9):
        a = math.radians(i * 40 + rnd.randint(-10, 10))
        ln = rnd.randint(30, 60)
        mid = (ix + math.cos(a) * ln * 0.5 + rnd.randint(-4, 4), iy + math.sin(a) * ln * 0.5 + rnd.randint(-4, 4))
        end = (ix + math.cos(a) * ln, iy + math.sin(a) * ln)
        pygame.draw.line(surf, (60, 34, 100), (ix, iy), mid, 2)
        pygame.draw.line(surf, (60, 34, 100), mid, end, 2)


# ----- Himmel -----

def _build_sky(pal, mode):
    h = GROUND_Y + 20
    surf = pygame.Surface((WIDTH, h))
    band = 12                                    # Farbbaender statt weichem Verlauf = Poster-Look
    for y in range(0, h, band):
        pygame.draw.rect(surf, _sky_color(pal["sky"], min(1.0, (y + band / 2) / h)), (0, y, WIDTH, band))
    rnd = random.Random(7)
    for _ in range(80):
        x = rnd.randint(0, WIDTH - 1)
        y = rnd.randint(0, int(h * 0.45))
        pygame.draw.circle(surf, pal["star"], (x, y), 2 if rnd.random() < 0.15 else 1)

    sx, sy = int(WIDTH * 0.72), int(GROUND_Y * 0.40)
    rays = pygame.Surface((WIDTH, h), pygame.SRCALPHA)      # Strahlenkranz / "Aura"
    far = 1500
    for i in range(18):
        a0, a1 = math.radians(i * 20), math.radians(i * 20 + 9)
        pygame.draw.polygon(rays, pal["ray"], [
            (sx, sy),
            (sx + far * math.cos(a0), sy + far * math.sin(a0)),
            (sx + far * math.cos(a1), sy + far * math.sin(a1))])
    surf.blit(rays, (0, 0))

    base = _sky_color(pal["sky"], sy / h)
    for r, k in ((176, 0.10), (140, 0.20), (110, 0.34)):
        pygame.draw.circle(surf, _lerp_col(base, pal["sun_halo"], k), (sx, sy), r)
    if mode == THEME_STOP:
        _draw_clock(surf, sx, sy, 84, pal)
    elif mode == THEME_MIRROR:
        _draw_mirror_moon(surf, sx, sy, 84, pal)
    else:
        _draw_sun(surf, sx, sy, 80, pal)
    return _fast(surf)


def _build_menace(pal):
    """Manga-typisches 'GOGOGO' in zwei Spalten am Bildrand (zittert leicht)."""
    f, glyph = _menace_font(46)
    one = f.render(glyph, True, pal["menace"])
    gw, gh = one.get_size()
    step = max(10, gh - 8)
    out = []
    for side, y in ((-1, 150), (1, 170)):
        stack = pygame.Surface((gw + 14, step * 3 + 8), pygame.SRCALPHA)
        for i in range(3):
            stack.blit(one, (4 + (i % 2) * 6, 2 + i * step))
        stack = pygame.transform.rotate(stack, 9 * -side)
        stack.fill((255, 255, 255, 70), special_flags=pygame.BLEND_RGBA_MULT)
        x = 8 if side < 0 else WIDTH - stack.get_width() - 8
        out.append((stack, (x, y)))
    return out


# ----- Parallax-Ebenen -----

def _draw_palm(s, x, base, h, col, lean, trunk=6):
    top = (x + lean, base - h)
    pygame.draw.line(s, col, (x, base), top, trunk)
    for ang in (-165, -135, -105, -75, -45, -15):
        a = math.radians(ang)
        mid = (top[0] + math.cos(a) * 26, top[1] + math.sin(a) * 18 - 6)
        end = (top[0] + math.cos(a) * 54, top[1] + math.sin(a) * 26 + 14)
        pygame.draw.line(s, col, top, mid, 4)
        pygame.draw.line(s, col, mid, end, 3)


def _build_far_layer(pal, seed):
    """Pyramiden (hell/dunkel zweigeteilt, mit Steinlagen)."""
    rnd = random.Random(seed)
    lh = 300
    s = pygame.Surface((LAYER_W, lh), pygame.SRCALPHA)
    base = lh
    for cx in (190, 590, 1010, 1400):
        w = rnd.randint(300, 400)
        h = min(lh - 4, int(w * rnd.uniform(0.56, 0.66)))
        apex = (cx, base - h)
        pygame.draw.polygon(s, pal["far_lit"], [apex, (cx - w // 2, base), (cx, base)])
        pygame.draw.polygon(s, pal["far"], [apex, (cx + w // 2, base), (cx, base)])
        for k in range(1, 6):
            f = k / 6.0
            y = base - int(h * f)
            half = int(w / 2 * (1 - f))
            pygame.draw.line(s, pal["far_line"], (cx - half, y), (cx, y), 1)
    return _fast(s, True)


def _build_mid_layer(pal, seed):
    """Kairo-Skyline: Haeuser, Minarette, Palmen und eine Villa mit Uhrenturm (DIO-Anwesen-Vibes)."""
    rnd = random.Random(seed)
    lh = 320
    s = pygame.Surface((LAYER_W, lh), pygame.SRCALPHA)
    base = lh
    col, win = pal["mid"], pal["mid_win"]

    x = 0
    while x < LAYER_W:                                   # Haeuserblock-Reihe
        w, h = rnd.randint(46, 100), rnd.randint(34, 84)
        pygame.draw.rect(s, col, (x, base - h, w, h))
        if rnd.random() < 0.5:
            pygame.draw.rect(s, col, (x + 8, base - h - 10, w // 2, 10))
        for _ in range(rnd.randint(0, 2)):
            wx = x + rnd.randint(6, max(7, w - 12))
            wy = base - h + rnd.randint(8, max(9, h - 14))
            pygame.draw.rect(s, win, (wx, wy, 5, 8))
        x += w + rnd.randint(0, 6)

    mx = 150                                             # Villa
    pygame.draw.rect(s, col, (mx, base - 128, 340, 128))
    for i in range(0, 340, 22):
        pygame.draw.rect(s, col, (mx + i, base - 140, 14, 12))
    for tx, th in ((mx - 20, 190), (mx + 308, 170)):     # Seitentuerme mit Spitzdach
        pygame.draw.rect(s, col, (tx, base - th, 52, th))
        pygame.draw.polygon(s, col, [(tx - 6, base - th), (tx + 58, base - th), (tx + 26, base - th - 44)])
    ctx = mx + 135                                       # Mittelturm mit Kuppel + Uhr
    pygame.draw.rect(s, col, (ctx, base - 226, 70, 226))
    pygame.draw.circle(s, col, (ctx + 35, base - 226), 35)
    pygame.draw.line(s, col, (ctx + 35, base - 258), (ctx + 35, base - 284), 3)
    cc = (ctx + 35, base - 190)
    pygame.draw.circle(s, win, cc, 17)
    pygame.draw.circle(s, col, cc, 13)
    pygame.draw.line(s, win, cc, (cc[0], cc[1] - 10), 2)
    pygame.draw.line(s, win, cc, (cc[0] + 6, cc[1] + 2), 2)
    for row_y in (base - 104, base - 64):                # gotische Bogenfenster
        for i in range(8):
            wx = mx + 22 + i * 40
            if ctx - 6 < wx < ctx + 70:
                continue
            pygame.draw.rect(s, win, (wx, row_y, 12, 22))
            pygame.draw.circle(s, win, (wx + 6, row_y), 6)

    for mxm in (720, 1010, 1300):                        # Minarette
        h = rnd.randint(150, 200)
        pygame.draw.rect(s, col, (mxm, base - h, 20, h))
        pygame.draw.rect(s, col, (mxm - 6, base - h + 36, 32, 6))
        pygame.draw.circle(s, col, (mxm + 10, base - h), 14)
        pygame.draw.line(s, col, (mxm + 10, base - h - 12), (mxm + 10, base - h - 34), 3)
        pygame.draw.circle(s, win, (mxm + 10, base - h + 18), 3)

    for px, ph, lean in ((620, 130, 10), (880, 150, -12), (1150, 120, 8), (1520, 140, -8)):
        _draw_palm(s, px, base, ph, col, lean)
    return _fast(s, True)


def _build_near_layer(pal, seed):
    """Vordergrund: Saeulen, Obelisken, Palmen (dunkel, viel Abstand -> stoert das Gameplay nicht)."""
    lh = 230
    s = pygame.Surface((LAYER_W, lh), pygame.SRCALPHA)
    base = lh
    col = pal["near"]
    for kind, x, h in (("col", 140, 190), ("obe", 520, 215), ("col", 900, 170), ("palm", 1190, 190), ("obe", 1420, 200)):
        if kind == "col":
            pygame.draw.rect(s, col, (x, base - h + 22, 30, h - 32))
            pygame.draw.polygon(s, col, [(x - 8, base - h + 22), (x + 38, base - h + 22), (x + 30, base - h), (x, base - h)])
            pygame.draw.rect(s, col, (x - 6, base - 10, 42, 10))
        elif kind == "obe":
            pygame.draw.polygon(s, col, [(x, base), (x + 34, base), (x + 28, base - h + 40), (x + 6, base - h + 40)])
            pygame.draw.polygon(s, col, [(x + 6, base - h + 40), (x + 28, base - h + 40), (x + 17, base - h)])
        else:
            _draw_palm(s, x, base, h, col, 14, trunk=8)
    return _fast(s, True)


def _build_shards(pal, seed, count, size_rng, alpha_rng):
    """Spiegelscherben fuer die Spiegeldimension (nahtlos gewrappt)."""
    rnd = random.Random(seed)
    h = GROUND_Y
    s = pygame.Surface((LAYER_W, h), pygame.SRCALPHA)
    for _ in range(count):
        cx, cy = rnd.randint(0, LAYER_W), rnd.randint(0, h)
        n = rnd.choice((3, 3, 4))
        a0 = rnd.uniform(0, math.tau)
        pts = []
        for i in range(n):
            ang = a0 + i * (math.tau / n) + rnd.uniform(-0.4, 0.4)
            r = rnd.randint(*size_rng)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r * 1.4))
        a = rnd.randint(*alpha_rng)
        for dx in (-LAYER_W, 0, LAYER_W):
            shifted = [(px + dx, py) for px, py in pts]
            pygame.draw.polygon(s, (170, 150, 235, a), shifted)
            pygame.draw.polygon(s, (200, 206, 250, min(255, a + 28)), shifted, 1)
    return _fast(s, True)


# ----- Boden -----

def _build_ground_tile(pal, mode):
    w, h = GROUND_TILE_W, GROUND_HEIGHT + 20
    t = pygame.Surface((w, h))
    if mode == THEME_MIRROR:                             # Spiegelfliesen
        t.fill(pal["m_tile"])
        pygame.draw.rect(t, (20, 8, 40), (0, 0, w, 3))
        pygame.draw.rect(t, pal["m_line"], (0, 3, w, 3))
        for py in (6, 40, 74):
            for px in (0, 64):
                pygame.draw.polygon(t, pal["m_hi"], [(px + 8, py + 30), (px + 24, py + 4), (px + 34, py + 4), (px + 18, py + 30)])
        for px in (0, 64):
            pygame.draw.line(t, (110, 92, 160), (px, 6), (px, h), 2)
        for py in (40, 74):
            pygame.draw.line(t, (110, 92, 160), (0, py), (w, py), 2)
        return _fast(t)

    t.fill(pal["brick"])
    pygame.draw.rect(t, pal["g_out"], (0, 0, w, 3))                 # Goldkante wie bei den Plattformen
    pygame.draw.rect(t, pal["g_lip"], (0, 3, w, 5))
    pygame.draw.rect(t, pal["g_lip_dk"], (0, 8, w, 2))
    for c in range(4):                                              # Steinlagen
        y = 10 + c * 22
        if c == 1:
            pygame.draw.rect(t, pal["frieze"], (0, y, w, 22))
            gl = pal["glyph"]
            pygame.draw.line(t, gl, (0, y + 17), (w, y + 17), 2)    # Maeander-Fries
            pygame.draw.line(t, gl, (0, y + 3), (w, y + 3), 2)
            for x0 in range(0, w, 16):
                pygame.draw.lines(t, gl, False, [(x0 + 1, y + 17), (x0 + 1, y + 6), (x0 + 11, y + 6),
                                                 (x0 + 11, y + 13), (x0 + 6, y + 13), (x0 + 6, y + 9)], 2)
            continue
        pygame.draw.line(t, pal["brick_hi"], (0, y), (w, y), 1)
        pygame.draw.line(t, pal["brick_lo"], (0, y + 21), (w, y + 21), 2)
        for sx in ((0, 64) if c % 2 == 0 else (32, 96)):
            pygame.draw.line(t, pal["brick_lo"], (sx, y), (sx, y + 21), 2)
    gl = pal["glyph"]
    ey = 10 + 2 * 22 + 11                                           # Horus-Auge
    pygame.draw.ellipse(t, gl, (20, ey - 6, 24, 12), 2)
    pygame.draw.circle(t, gl, (32, ey), 4)
    pygame.draw.line(t, gl, (18, ey - 10), (46, ey - 10), 2)
    pygame.draw.line(t, gl, (24, ey + 5), (20, ey + 12), 2)
    ax = 96                                                         # Ankh
    pygame.draw.circle(t, gl, (ax, ey - 7), 5, 2)
    pygame.draw.line(t, gl, (ax, ey - 2), (ax, ey + 10), 2)
    pygame.draw.line(t, gl, (ax - 7, ey + 2), (ax + 7, ey + 2), 2)
    return _fast(t)


# ----- Plattformen -----

def _build_platform(w, h, mode):
    pal = _THEME_PAL.get(mode, _DAY_PAL)
    drop = 12
    s = pygame.Surface((w, h + drop), pygame.SRCALPHA)
    n = max(3, w // 36)                                             # haengende Steinzacken
    for i in range(n):
        x0 = int((i + 0.5) * w / n)
        pygame.draw.polygon(s, pal["p_under"], [(x0 - 8, h - 2), (x0 + 8, h - 2), (x0, h + drop - 2 - (i % 2) * 4)])
    pygame.draw.rect(s, pal["p_body"], (0, 0, w, h), border_radius=4)
    for sx in range(28, w - 10, 32):                                # Steinfugen
        pygame.draw.line(s, pal["p_seam"], (sx, 5), (sx, h - 3), 2)
    pygame.draw.rect(s, pal["p_under"], (2, h - 5, w - 4, 3))
    pts = []                                                        # Maeander-Band
    x = 6
    while x + 8 < w - 6:
        pts += [(x, h - 6), (x, 9), (x + 5, 9), (x + 5, h - 6)]
        x += 10
    if len(pts) > 1:
        pygame.draw.lines(s, pal["p_hi"], False, pts, 1)
    pygame.draw.rect(s, pal["p_trim"], (2, 1, w - 4, 4), border_radius=2)   # Goldkante = begehbare Flaeche
    pygame.draw.line(s, pal["p_key"], (6, 2), (w - 7, 2), 1)
    pygame.draw.rect(s, pal["p_out"], (0, 0, w, h), 2, border_radius=4)
    for cx in (5, w - 6):                                           # Nieten
        pygame.draw.circle(s, pal["p_trim"], (cx, h // 2 + 2), 2)
    return _fast(s, True)


def draw_world_platform(surface, rect, mode):
    key = (rect.w, rect.h, mode)
    surf = _PLAT_CACHE.get(key)
    if surf is None:
        surf = _PLAT_CACHE[key] = _build_platform(rect.w, rect.h, mode)
    surface.blit(surf, (rect.x, rect.y))


# ----- Zusammenbau + Zeichnen -----

def _build_theme(mode):
    pal = _THEME_PAL[mode]
    th = {"sky": _build_sky(pal, mode), "menace": None, "back": [], "front": [],
          "ground": _build_ground_tile(pal, mode)}
    if mode == THEME_MIRROR:
        th["back"] = [(_build_shards(pal, 11, 24, (90, 200), (18, 40)), 0.10)]
        th["front"] = [(_build_shards(pal, 23, 34, (40, 110), (20, 46)), 0.26)]
    else:
        th["menace"] = _build_menace(pal)
        th["back"] = [(_build_far_layer(pal, 3), 0.10)]
        th["front"] = [(_build_mid_layer(pal, 5), 0.26), (_build_near_layer(pal, 9), 0.52)]
    return th


def _ensure_world_theme():
    if not _THEME_CACHE:
        for m in (THEME_DAY, THEME_STOP, THEME_MIRROR):
            _THEME_CACHE[m] = _build_theme(m)


def _blit_layer(surface, surf, factor, cam_x):
    off = -(int(cam_x * factor) % LAYER_W)
    y = GROUND_Y + 4 - surf.get_height() if surf.get_height() < GROUND_Y else 0
    surface.blit(surf, (off, y))
    if off + LAYER_W < WIDTH:
        surface.blit(surf, (off + LAYER_W, y))


def draw_world_background(surface, cam_x, mode):
    """Himmel + Parallax-Ebenen. Wird anstelle von screen.fill(...) + Wolken aufgerufen."""
    _ensure_world_theme()
    th = _THEME_CACHE[mode]
    pal = _THEME_PAL[mode]
    t = pygame.time.get_ticks()
    surface.blit(th["sky"], (0, 0))

    if th["menace"]:
        for surf, (x, y) in th["menace"]:
            jx = 0 if mode == THEME_STOP else int(round(math.sin(t * 0.045 + x) * 2))
            jy = 0 if mode == THEME_STOP else int(round(math.cos(t * 0.060 + y) * 2))
            surface.blit(surf, (x + jx, y + jy))

    for surf, f in th["back"]:
        _blit_layer(surface, surf, f, cam_x)

    if mode != THEME_MIRROR:                       # Wolken (in THE WORLD steht die Zeit -> kein Treiben)
        drift = 0 if mode == THEME_STOP else t * 0.012
        for i in range(6):
            cx = (i * 220 - int(cam_x * 0.3) - int(drift)) % (WIDTH + 260) - 130
            cy = 115 + (i % 3) * 45 + (i % 2) * 18
            w = 120 + (i * 37) % 70
            pygame.draw.ellipse(surface, pal["cloud"], (cx, cy, w, 18))
            pygame.draw.ellipse(surface, pal["cloud_hi"], (cx + 14, cy - 7, int(w * 0.6), 12))

    for surf, f in th["front"]:
        _blit_layer(surface, surf, f, cam_x)


def draw_world_ground(surface, cam_x, mode, ox=0, oy=0):
    """Boden (gleiche Hoehe/Position wie vorher, nur anderes Aussehen)."""
    _ensure_world_theme()
    tile = _THEME_CACHE[mode]["ground"]
    tw = tile.get_width()
    start = -(int(cam_x) % tw)
    for x in range(start - tw, WIDTH + tw, tw):
        surface.blit(tile, (x + ox, GROUND_Y + oy))


# ---------- Game Drawing ----------

def draw_stand_icon(surface, stype, cx, cy, r):
    if stype == "killer_queen":
        pygame.draw.circle(surface, KQ_PINK, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.ellipse(surface, GOLD, (cx - 9, cy - 4, 6, 8))
        pygame.draw.ellipse(surface, GOLD, (cx + 3, cy - 4, 6, 8))
    elif stype == "star_platinum":
        pygame.draw.circle(surface, SP_SKIN, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.rect(surface, GOLD, (cx - r + 3, cy - 7, (r - 3) * 2, 5))
    elif stype == "the_hand":
        pygame.draw.circle(surface, TH_BLUE, (cx, cy), r - 1)
        pygame.draw.circle(surface, BLACK, (cx, cy), r - 1, 2)
        pygame.draw.line(surface, WHITE, (cx - 9, cy - 4), (cx + 9, cy - 4), 3)
    elif stype == "super_fly":
        pygame.draw.circle(surface, LIGHT_BLUE, (cx, cy), r - 1)
        pygame.draw.polygon(surface, SF_GRAY, [(cx, cy - r + 4), (cx - 10, cy + r - 4), (cx + 10, cy + r - 4)], 3)
    elif stype == "enigma":
        pygame.draw.circle(surface, ENIGMA_BLUE, (cx, cy), r - 1)
        pygame.draw.ellipse(surface, ENIGMA_PAPER, (cx - 9, cy - 7, 18, 18))
    elif stype == "harvest":
        pygame.draw.circle(surface, HARVEST_GOLD, (cx, cy), r - 1)
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx - 9, cy - 3, 7, 8))
        pygame.draw.ellipse(surface, HARVEST_GREEN, (cx + 2, cy - 3, 7, 8))
    elif stype == "cheap_trick":
        pygame.draw.circle(surface, CT_ORANGE, (cx, cy), r - 1)
        pygame.draw.circle(surface, WHITE, (cx - 5, cy - 2), 4)
        pygame.draw.circle(surface, WHITE, (cx + 5, cy - 2), 4)
    elif stype == "echoes_act3":
        pygame.draw.circle(surface, ECHOES_GREEN, (cx, cy), r - 1)
        pygame.draw.rect(surface, ECHOES_LIGHT, (cx - 9, cy - 3, 18, 6), border_radius=2)
    elif stype == "echoes_act2":
        pygame.draw.circle(surface, ECHOES_LIGHT, (cx, cy), r - 1)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx - 5, cy), 3)
        pygame.draw.circle(surface, ECHOES_ORANGE, (cx + 5, cy), 3)
    elif stype == "the_lock":
        pygame.draw.arc(surface, SF_GRAY, (cx - 8, cy - r, 16, 16), 0, math.pi, 3)
        pygame.draw.rect(surface, LOCK_GOLD, (cx - 10, cy - 3, 20, 16), border_radius=4)
    elif stype == "crazy_diamond":
        pygame.draw.circle(surface, CD_PINK, (cx, cy), r - 1)
        pygame.draw.arc(surface, CD_BLUE, (cx - r + 2, cy - r + 2, (r - 2) * 2, (r - 2) * 2), 0, math.pi, 5)
        pygame.draw.polygon(surface, GOLD, [(cx - 6, cy - 2), (cx + 6, cy - 2), (cx, cy + 7)])


def draw_stand_coin(surface, stand_coin, cam_x, ox, oy):
    rect = stand_coin["rect"].move(-int(cam_x) + ox, oy)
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


# ---------- Character Design: Partner-Figuren (Laufen / Springen) + Stands ----------
# Rein visuell! Hitbox (PLAYER_WIDTH x PLAYER_HEIGHT), Physik und Faehigkeiten bleiben unveraendert.
# Figuren werden pro Pose einmal vorgerendert (Cache), Stands pro Frame leicht animiert.

CHAR_W, CHAR_H   = 56, 76     # Zeichenflaeche pro Frame (Hitbox 40x60 liegt mittig, Haare/Hut duerfen drueber)
CHAR_CX, CHAR_FOOT = 28, 70   # Mitte (= rect.centerx) und Fusslinie (= rect.bottom)
CHAR_OUT = (22, 12, 34)
_CHAR_CACHE = {}

# (Hauptfarbe, Akzent, hell) des jeweiligen Stands -> ORA-Faeuste, Star Finger
STAND_FX = {
    "iggy":      ((222, 184, 110), (176, 134, 70),  (248, 224, 156)),
    "polnareff": ((205, 215, 232), (96, 140, 225),  (244, 248, 255)),
    "kakyoin":   ((84, 204, 114),  (255, 150, 190), (176, 255, 196)),
    "avdol":     ((232, 62, 44),   (255, 206, 70),  (255, 168, 96)),
    "joseph":    ((152, 72, 212),  (255, 232, 96),  (214, 164, 255)),
}


def stand_fx(pid):
    return STAND_FX.get(pid, ((138, 43, 226), (255, 215, 0), (210, 170, 255)))


# ----- Zeichen-Helfer -----

def _limb(s, col, a, b, w):
    pygame.draw.line(s, col, (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), w)
    pygame.draw.circle(s, col, (int(a[0]), int(a[1])), w // 2)
    pygame.draw.circle(s, col, (int(b[0]), int(b[1])), w // 2)


def _leg(s, col, shoe, hip, foot, w=7):
    hx_, hy_ = hip
    fx_, fy_ = foot
    dx, dy = fx_ - hx_, fy_ - hy_
    d = math.hypot(dx, dy) or 1.0
    half = 10.5
    if d < 2 * half - 0.5:                       # Knie knickt nach vorn ein, wenn das Bein angezogen ist
        bend = math.sqrt(max(0.0, half * half - (d / 2) ** 2))
        px, py = dy / d, -dx / d
        if px < 0:
            px, py = -px, -py
        kx, ky = hx_ + dx / 2 + px * bend, hy_ + dy / 2 + py * bend
    else:
        kx, ky = hx_ + dx / 2, hy_ + dy / 2
    _limb(s, col, hip, (kx, ky), w)
    _limb(s, col, (kx, ky), (fx_ + 1, fy_ - 4), w)
    pygame.draw.ellipse(s, shoe, (int(fx_) - 4, int(fy_) - 6, 12, 6))


def _arm(s, col, a, b, w, hand):
    _limb(s, col, a, b, w)
    pygame.draw.circle(s, hand, (int(b[0]), int(b[1])), 4)


def _eye(s, x, y, big=False):
    r = 3 if big else 2
    pygame.draw.circle(s, (255, 255, 255), (x, y), r)
    pygame.draw.circle(s, (20, 14, 30), (x + 1, y), max(1, r - 1))


# ----- Koepfe -----

def _head_iggy(s, hx, hy, st):
    blk, wht, pink = (38, 34, 44), (244, 244, 248), (240, 150, 170)
    pygame.draw.polygon(s, blk, [(hx - 8, hy - 5), (hx - 12, hy - 18), (hx - 1, hy - 9)])
    pygame.draw.polygon(s, blk, [(hx + 1, hy - 9), (hx + 4, hy - 19), (hx + 10, hy - 6)])
    pygame.draw.polygon(s, pink, [(hx - 8, hy - 8), (hx - 10, hy - 14), (hx - 4, hy - 9)])
    pygame.draw.polygon(s, pink, [(hx + 3, hy - 11), (hx + 4, hy - 16), (hx + 8, hy - 8)])
    pygame.draw.circle(s, blk, (hx, hy), 10)
    pygame.draw.polygon(s, wht, [(hx + 1, hy - 9), (hx + 5, hy - 9), (hx + 6, hy + 1), (hx + 2, hy + 1)])
    pygame.draw.ellipse(s, wht, (hx + 2, hy, 12, 9))
    pygame.draw.circle(s, blk, (hx + 12, hy + 2), 3)
    _eye(s, hx + 3, hy - 3, True)
    pygame.draw.line(s, blk, (hx + 6, hy + 7), (hx + 12, hy + 6), 1)
    pygame.draw.rect(s, (220, 50, 60), (hx - 8, hy + 8, 14, 3))            # rotes Halsband


def _head_polnareff(s, hx, hy, st):
    hair, hair2, hair3 = (196, 206, 228), (138, 152, 188), (240, 245, 255)
    pygame.draw.circle(s, st["skin"], (hx, hy), 9)
    _eye(s, hx + 4, hy)
    pygame.draw.line(s, (150, 90, 80), (hx + 4, hy + 5), (hx + 8, hy + 5), 1)
    pygame.draw.circle(s, (255, 215, 0), (hx - 3, hy + 5), 1)               # Ohrring
    pygame.draw.line(s, (255, 215, 0), (hx - 3, hy + 3), (hx - 3, hy + 6), 1)
    # hohe, spitze silberne Pompadour
    pygame.draw.polygon(s, hair, [(hx - 10, hy + 5), (hx - 11, hy - 6), (hx - 9, hy - 12), (hx - 7, hy - 16), (hx - 3, hy - 13),
                                  (hx, hy - 18), (hx + 4, hy - 14), (hx + 8, hy - 17), (hx + 10, hy - 8), (hx + 9, hy - 3),
                                  (hx + 3, hy - 7), (hx - 3, hy - 6), (hx - 6, hy + 2)])
    pygame.draw.line(s, hair2, (hx - 6, hy - 13), (hx - 7, hy - 6), 2)
    pygame.draw.line(s, hair3, (hx - 1, hy - 15), (hx - 1, hy - 8), 2)
    pygame.draw.line(s, hair3, (hx + 5, hy - 13), (hx + 6, hy - 7), 2)
    pygame.draw.polygon(s, hair, [(hx + 6, hy - 5), (hx + 12, hy + 3), (hx + 7, hy + 1)])   # Seitenlocke


def _head_kakyoin(s, hx, hy, st):
    hair, hair2 = (198, 64, 68), (142, 36, 50)
    pygame.draw.polygon(s, hair2, [(hx - 10, hy - 6), (hx - 12, hy + 9), (hx - 4, hy + 10), (hx, hy)])
    pygame.draw.circle(s, st["skin"], (hx, hy), 9)
    _eye(s, hx + 4, hy)
    pygame.draw.line(s, (150, 90, 80), (hx + 4, hy + 5), (hx + 8, hy + 5), 1)
    pygame.draw.polygon(s, hair, [(hx - 10, hy + 1), (hx - 10, hy - 8), (hx - 4, hy - 13), (hx + 5, hy - 13),
                                  (hx + 10, hy - 7), (hx + 8, hy - 3), (hx + 2, hy - 6), (hx - 3, hy - 4), (hx - 7, hy + 3)])
    pygame.draw.lines(s, hair, False, [(hx + 3, hy - 11), (hx + 8, hy - 9), (hx + 10, hy - 5), (hx + 8, hy - 3)], 2)   # lange Stirnlocke


def _head_avdol(s, hx, hy, st):
    blk = (30, 22, 24)
    pygame.draw.circle(s, st["skin"], (hx, hy), 9)
    _eye(s, hx + 4, hy)
    pygame.draw.line(s, (80, 40, 30), (hx + 4, hy + 5), (hx + 8, hy + 5), 1)
    pygame.draw.polygon(s, blk, [(hx - 10, hy + 3), (hx - 10, hy - 6), (hx - 6, hy - 12), (hx + 4, hy - 12),
                                 (hx + 9, hy - 7), (hx + 9, hy - 4), (hx + 3, hy - 6), (hx - 4, hy - 5), (hx - 7, hy + 2)])
    for ox_ in (-8, -3, 2, 7):                                              # kleine Locken
        pygame.draw.circle(s, blk, (hx + ox_, hy - 11), 3)
    pygame.draw.rect(s, (255, 215, 0), (hx - 10, hy - 8, 20, 3))            # goldenes Stirnband
    pygame.draw.circle(s, (220, 40, 40), (hx + 6, hy - 7), 2)
    pygame.draw.circle(s, (255, 215, 0), (hx - 3, hy + 5), 2)               # Ohrring


def _head_joseph(s, hx, hy, st):
    pygame.draw.circle(s, st["skin"], (hx, hy), 9)
    pygame.draw.polygon(s, (214, 160, 128), [(hx + 8, hy - 1), (hx + 13, hy + 3), (hx + 8, hy + 4)])   # Nase
    _eye(s, hx + 4, hy - 1)
    pygame.draw.line(s, (96, 64, 44), (hx + 4, hy + 6), (hx + 9, hy + 6), 2)
    pygame.draw.polygon(s, (126, 88, 58), [(hx - 10, hy - 3), (hx - 11, hy + 7), (hx - 5, hy + 3), (hx - 4, hy - 3)])
    pygame.draw.rect(s, (138, 100, 62), (hx - 8, hy - 16, 17, 10), border_radius=3)   # Hut
    pygame.draw.rect(s, st["band"], (hx - 8, hy - 9, 17, 3))
    pygame.draw.ellipse(s, (104, 72, 44), (hx - 13, hy - 8, 28, 6))


# ----- Torso-Details / Rueckseite -----

def _tx_iggy(s, sx, sh_y, hip_y, st):
    pygame.draw.ellipse(s, (244, 244, 248), (sx - 6, sh_y + 3, 13, 16))


def _tx_polnareff(s, sx, sh_y, hip_y, st):
    pygame.draw.polygon(s, (70, 100, 200), [(sx - 9, sh_y), (sx - 3, sh_y), (CHAR_CX + 7, hip_y), (CHAR_CX + 2, hip_y)])
    pygame.draw.rect(s, (70, 100, 200), (CHAR_CX - 8, hip_y - 3, 16, 4))
    pygame.draw.rect(s, (255, 215, 0), (CHAR_CX + 1, hip_y - 3, 4, 4))


def _tx_kakyoin(s, sx, sh_y, hip_y, st):
    pygame.draw.rect(s, (28, 98, 58), (sx - 6, sh_y - 2, 12, 5))            # Stehkragen
    for k in range(3):
        pygame.draw.circle(s, (255, 215, 0), (sx + 2, sh_y + 6 + k * 6), 1)
    pygame.draw.line(s, (28, 98, 58), (sx + 1, sh_y + 3), (sx + 1, hip_y), 1)


def _tx_avdol(s, sx, sh_y, hip_y, st):
    pygame.draw.lines(s, (255, 215, 0), False,
                      [(sx - 6, sh_y + 1), (sx - 4, sh_y + 7), (sx, sh_y + 9), (sx + 4, sh_y + 7), (sx + 6, sh_y + 1)], 2)
    pygame.draw.rect(s, (200, 56, 44), (CHAR_CX - 8, hip_y - 3, 16, 4))


def _tx_joseph(s, sx, sh_y, hip_y, st):
    pygame.draw.line(s, (80, 48, 120), (sx + 1, sh_y + 4), (sx + 1, hip_y), 1)
    pygame.draw.rect(s, (60, 40, 30), (CHAR_CX - 8, hip_y - 3, 16, 3))
    pygame.draw.rect(s, (244, 236, 214), (sx - 8, sh_y - 3, 16, 6), border_radius=3)     # Schal


def _back_iggy(s, r, st):
    bob = r["bob"]
    pygame.draw.lines(s, (38, 34, 44), False, [(CHAR_CX - 7, 48 + bob), (CHAR_CX - 13, 44 + bob), (CHAR_CX - 14, 38 + bob)], 3)
    pygame.draw.circle(s, (38, 34, 44), (CHAR_CX - 13, 37 + bob), 3)


def _back_joseph(s, r, st):
    sx, bob = CHAR_CX + r["lean"], r["bob"]
    fl = r["flap"]
    pygame.draw.polygon(s, (244, 236, 214), [(sx - 6, 27 + bob), (sx - 14, 25 + bob + fl), (sx - 21, 28 + bob + fl),
                                              (sx - 16, 31 + bob + fl), (sx - 22, 35 + bob + fl), (sx - 12, 35 + bob), (sx - 5, 33 + bob)])
    pygame.draw.line(s, (200, 190, 168), (sx - 8, 29 + bob), (sx - 17, 30 + bob + fl), 1)


def _noop(*a, **k):
    pass


_CHAR_STYLE = {
    "iggy": dict(skin=(244, 244, 248), top=(38, 34, 44), top2=(24, 22, 30), pants=(38, 34, 44), pants2=(24, 22, 30),
                 shoe=(244, 244, 248), hand=(244, 244, 248), head=_head_iggy, tx=_tx_iggy, back=_back_iggy, head_dy=4),
    "polnareff": dict(skin=(240, 208, 184), top=(236, 238, 248), top2=(176, 182, 206), pants=(86, 116, 206), pants2=(58, 84, 160),
                      shoe=(60, 52, 84), hand=(240, 208, 184), head=_head_polnareff, tx=_tx_polnareff, back=_noop, head_dy=0),
    "kakyoin": dict(skin=(244, 214, 190), top=(40, 142, 82), top2=(26, 100, 58), pants=(40, 142, 82), pants2=(26, 100, 58),
                    shoe=(40, 34, 44), hand=(244, 214, 190), head=_head_kakyoin, tx=_tx_kakyoin, back=_noop, head_dy=0),
    "avdol": dict(skin=(138, 90, 58), top=(240, 234, 220), top2=(184, 176, 160), pants=(150, 56, 44), pants2=(106, 36, 30),
                  shoe=(50, 36, 34), hand=(138, 90, 58), head=_head_avdol, tx=_tx_avdol, back=_noop, head_dy=0),
    "joseph": dict(skin=(238, 194, 158), top=(128, 78, 172), top2=(88, 52, 122), pants=(58, 60, 104), pants2=(38, 40, 76),
                   shoe=(96, 64, 40), hand=(214, 176, 120), band=(150, 90, 200), head=_head_joseph, tx=_tx_joseph, back=_back_joseph, head_dy=0),
}


# ----- Posen -----

def _pose_rig(pose, idx, punch):
    cx, g = CHAR_CX, CHAR_FOOT
    r = {"bob": 0, "lean": 0, "flap": 0}
    if pose == "walk":
        th = idx * math.pi / 2
        r["ff"] = (cx + 8 * math.cos(th), g - max(0.0, math.sin(th)) * 5)
        r["bf"] = (cx - 8 * math.cos(th), g - max(0.0, -math.sin(th)) * 5)
        sw = 7 * math.cos(th)
        r["fh"], r["bh"] = (cx + 3 - sw, 47), (cx - 3 + sw, 47)
        r["bob"] = 1 if idx % 2 == 0 else -1
        r["flap"] = 3 if idx % 2 == 0 else 6
    elif pose == "jump":
        r["ff"], r["bf"] = (cx + 9, g - 13), (cx - 5, g - 4)
        r["fh"], r["bh"] = (cx + 11, 22), (cx - 9, 27)
        r["flap"] = 9
    elif pose == "fall":
        r["ff"], r["bf"] = (cx + 8, g - 3), (cx - 8, g - 1)
        r["fh"], r["bh"] = (cx + 14, 38), (cx - 13, 36)
        r["flap"] = -4
    elif pose == "dash":
        r["lean"], r["bob"] = 5, 3
        r["ff"], r["bf"] = (cx + 15, g - 2), (cx - 12, g - 8)
        r["fh"], r["bh"] = (cx - 7, 41), (cx - 13, 37)
        r["flap"] = 10
    else:                                        # idle (leichtes Atmen)
        r["bob"] = -1 if idx == 1 else 0
        r["ff"], r["bf"] = (cx + 4, g), (cx - 4, g)
        r["fh"], r["bh"] = (cx + 6, 47 + r["bob"]), (cx - 5, 47 + r["bob"])
        r["flap"] = 1 + idx * 2
    if punch:
        r["lean"] = max(r["lean"], 2)
        r["fh"] = (cx + 22, 33 + r["bob"])
    return r


def _build_char_frame(pid, pose, idx, punch):
    st = _CHAR_STYLE[pid]
    r = _pose_rig(pose, idx, punch)
    s = pygame.Surface((CHAR_W, CHAR_H), pygame.SRCALPHA)
    bob, lean = r["bob"], r["lean"]
    sx = CHAR_CX + lean
    hip_y, sh_y = 50 + bob, 30 + bob
    st["back"](s, r, st)
    _arm(s, st["top2"], (sx - 3, sh_y + 2), r["bh"], 6, st["hand"])
    _leg(s, st["pants2"], st["shoe"], (CHAR_CX - 2, hip_y + 3), r["bf"], 7)
    pygame.draw.polygon(s, st["top"], [(sx - 9, sh_y), (sx + 9, sh_y), (CHAR_CX + 7, hip_y + 3), (CHAR_CX - 7, hip_y + 3)])
    pygame.draw.polygon(s, st["top2"], [(sx - 9, sh_y), (sx - 4, sh_y), (CHAR_CX - 3, hip_y + 3), (CHAR_CX - 7, hip_y + 3)])
    pygame.draw.rect(s, st["pants"], (CHAR_CX - 7, hip_y + 1, 14, 6))
    _leg(s, st["pants"], st["shoe"], (CHAR_CX + 2, hip_y + 3), r["ff"], 7)
    st["tx"](s, sx, sh_y, hip_y, st)
    st["head"](s, sx + 1, 18 + bob + st.get("head_dy", 0), st)
    _arm(s, st["top"], (sx + 3, sh_y + 2), r["fh"], 6, st["hand"])
    if pid == "avdol":                                                       # goldene Armreifen
        for hnd in (r["fh"], r["bh"]):
            pygame.draw.circle(s, (255, 215, 0), (int(hnd[0]), int(hnd[1]) - 3), 3, 1)

    out = pygame.Surface((CHAR_W, CHAR_H), pygame.SRCALPHA)                  # dunkle Kontur
    try:
        sil = pygame.mask.from_surface(s).to_surface(setcolor=CHAR_OUT + (255,), unsetcolor=(0, 0, 0, 0))
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            out.blit(sil, (dx, dy))
    except (AttributeError, TypeError, pygame.error):
        pass
    out.blit(s, (0, 0))
    return out


def _get_char_frame(pid, pose, idx, punch, flip):
    key = (pid, pose, idx, punch, flip)
    fr = _CHAR_CACHE.get(key)
    if fr is None:
        base = _CHAR_CACHE.get((pid, pose, idx, punch, False))
        if base is None:
            base = _CHAR_CACHE[(pid, pose, idx, punch, False)] = _build_char_frame(pid, pose, idx, punch)
        fr = base if not flip else pygame.transform.flip(base, True, False)
        _CHAR_CACHE[key] = fr
    return fr


def _char_anim(state):
    p = state["player"]
    a = state.get("_char_anim")
    if a is None:
        a = state["_char_anim"] = {"px": p.x, "phase": 0.0, "moving": False}
    dx = abs(p.x - a["px"])
    a["px"] = p.x
    a["moving"] = dx > 0.5
    if a["moving"]:
        a["phase"] += min(dx, 8) * 0.085
    return a


def draw_partner_character(surface, state, rect):
    """Zeichnet die gewaehlte Figur in die (verschobene) Spieler-Hitbox. Ersetzt das rote Rechteck."""
    pid = state["partner"] if state["partner"] in _CHAR_STYLE else "polnareff"
    a = _char_anim(state)
    if not state["on_ground"]:
        pose, idx = ("jump" if state["vel_y"] < 0 else "fall"), 0
    elif state["dash_timer"] > 0:
        pose, idx = "dash", 0
    elif a["moving"]:
        pose, idx = "walk", int(a["phase"]) % 4
    else:
        pose, idx = "idle", (pygame.time.get_ticks() // 420) % 2
    punch = bool(state["barrage_active"] or state["star_finger_timer"] > 0 or state["heavy_release_timer"] > 0
                 or state["exec_anim"] is not None)
    frame = _get_char_frame(pid, pose, idx, punch, state["facing"] < 0)

    if rect.width != PLAYER_WIDTH:                                           # Papier-Form (Enigma): duenn
        frame = pygame.transform.scale(frame, (max(8, int(CHAR_W * rect.width / PLAYER_WIDTH)), CHAR_H))
    pos = (rect.centerx - frame.get_width() // 2, rect.bottom - CHAR_FOOT)

    if state["heavy_charging"] or state["heavy_release_timer"] > 0:          # oranges Leuchten (wie vorher der Rahmen)
        try:
            glow = pygame.mask.from_surface(frame).to_surface(setcolor=ARMOR_ORANGE + (255,), unsetcolor=(0, 0, 0, 0))
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)):
                surface.blit(glow, (pos[0] + dx, pos[1] + dy))
        except (AttributeError, TypeError, pygame.error):
            pygame.draw.rect(surface, ARMOR_ORANGE, rect, 3)

    if state["stagger_timer"] > 0:
        frame = frame.copy()
        frame.fill((120, 10, 10, 0), special_flags=pygame.BLEND_RGB_ADD)
    elif state["metal_timer"] > 0:
        frame = frame.copy()
        frame.fill((140, 150, 172, 255), special_flags=pygame.BLEND_RGBA_MULT)
        frame.fill((52, 54, 64, 0), special_flags=pygame.BLEND_RGB_ADD)
    elif state["paper_timer"] > 0:
        frame = frame.copy()
        frame.fill((120, 120, 100, 0), special_flags=pygame.BLEND_RGB_ADD)
    surface.blit(frame, pos)


# ----- Stands (70x80, schauen nach rechts, Mittelpunkt (35,40)) -----

def _vine(s, pts, w0, w1, col, dark):
    n = len(pts) - 1
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2))
        for k in range(steps):
            t = (i + k / steps) / n
            w = max(1, int(w0 + (w1 - w0) * t))
            x, y = x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps
            pygame.draw.circle(s, dark, (int(x), int(y)), w // 2 + 1)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        steps = max(1, int(math.hypot(x1 - x0, y1 - y0) / 2))
        for k in range(steps):
            t = (i + k / steps) / n
            w = max(1, int(w0 + (w1 - w0) * t))
            x, y = x0 + (x1 - x0) * k / steps, y0 + (y1 - y0) * k / steps
            pygame.draw.circle(s, col, (int(x), int(y)), max(1, w // 2))


def _stand_fool(s, t):
    """THE FOOL (Iggy): ein Hund aus Sand."""
    sand, dark, lite = (222, 184, 110), (160, 118, 60), (248, 224, 156)
    pygame.draw.polygon(s, sand, [(22, 36), (50, 36), (47, 62), (26, 62)])
    pygame.draw.polygon(s, dark, [(22, 36), (50, 36), (47, 62), (26, 62)], 2)
    for y in (44, 51, 58):
        pygame.draw.line(s, dark, (25, y), (48, y), 1)
    pygame.draw.polygon(s, lite, [(26, 38), (34, 38), (32, 60), (28, 60)])
    for x in (26, 38):                                                     # Beine
        pygame.draw.rect(s, sand, (x, 60, 9, 14))
        pygame.draw.rect(s, dark, (x, 60, 9, 14), 2)
    pygame.draw.polygon(s, sand, [(34, 20), (46, 14), (58, 22), (62, 30), (52, 34), (36, 34)])   # Kopf + Schnauze
    pygame.draw.polygon(s, dark, [(34, 20), (46, 14), (58, 22), (62, 30), (52, 34), (36, 34)], 2)
    pygame.draw.polygon(s, sand, [(35, 18), (33, 3), (43, 13)])
    pygame.draw.polygon(s, dark, [(35, 18), (33, 3), (43, 13)], 2)
    pygame.draw.polygon(s, sand, [(43, 14), (49, 2), (52, 16)])
    pygame.draw.polygon(s, dark, [(43, 14), (49, 2), (52, 16)], 2)
    pygame.draw.circle(s, (255, 250, 220), (47, 23), 3)
    pygame.draw.circle(s, (60, 36, 16), (48, 23), 2)
    pygame.draw.circle(s, (60, 36, 16), (61, 28), 2)
    pygame.draw.polygon(s, sand, [(44, 40), (58, 44), (60, 52), (47, 52)])      # Pfote vorne
    pygame.draw.polygon(s, dark, [(44, 40), (58, 44), (60, 52), (47, 52)], 2)
    for i in range(14):                                                    # wirbelnde Sandkoerner
        a = i * 0.9 + t * 0.003
        gx = 35 + math.cos(a) * (24 + (i % 3) * 3)
        gy = 42 + math.sin(a * 1.3) * (28 + (i % 2) * 3)
        if 0 <= gx < 70 and 0 <= gy < 80:
            pygame.draw.circle(s, lite if i % 2 else dark, (int(gx), int(gy)), 2)


def _stand_chariot(s, t):
    """SILVER CHARIOT (Polnareff): silberner Ritter mit Rapier."""
    ag, ag2, ag3 = (208, 218, 234), (132, 150, 184), (246, 250, 255)
    blue, red = (96, 156, 245), (232, 60, 96)
    wob = int(math.sin(t * 0.012) * 2)
    for x in (28, 38):                                                     # Beine / Beinschienen
        pygame.draw.rect(s, ag, (x, 56, 8, 18))
        pygame.draw.rect(s, ag2, (x, 56, 8, 18), 2)
        pygame.draw.rect(s, ag3, (x - 1, 64, 10, 4))
    pygame.draw.polygon(s, ag, [(23, 32), (51, 32), (46, 58), (28, 58)])   # Brustpanzer
    pygame.draw.polygon(s, ag2, [(23, 32), (51, 32), (46, 58), (28, 58)], 2)
    pygame.draw.line(s, ag2, (37, 34), (37, 57), 2)
    pygame.draw.line(s, ag2, (27, 46), (47, 46), 1)
    for x in (24, 50):                                                     # Schulterplatten
        pygame.draw.circle(s, ag, (x, 36), 7)
        pygame.draw.circle(s, ag2, (x, 36), 7, 2)
    pygame.draw.polygon(s, red, [(30, 14), (22, 4 + wob), (12, 8 + wob), (19, 14), (9, 18 + wob), (24, 20)])   # Federbusch
    pygame.draw.circle(s, ag, (37, 22), 10)                                # Helm
    pygame.draw.circle(s, ag2, (37, 22), 10, 2)
    pygame.draw.rect(s, (28, 36, 70), (36, 19, 14, 5))                     # Visier
    pygame.draw.rect(s, blue, (40, 20, 9, 2))
    pygame.draw.line(s, ag2, (37, 12), (37, 18), 2)
    pygame.draw.line(s, ag, (47, 40), (56, 41), 6)                         # Schwertarm
    pygame.draw.circle(s, ag3, (57, 41), 4)
    pygame.draw.line(s, (240, 244, 252), (58, 41), (69, 34), 2)            # Rapier
    pygame.draw.line(s, (255, 215, 0), (56, 36), (58, 47), 3)              # Parierstange


def _stand_hierophant(s, t):
    """HIEROPHANT GREEN (Kakyoin): gruener Stand mit Smaragden."""
    g, g2, g3 = (84, 204, 114), (30, 120, 70), (176, 255, 196)
    pink = (255, 150, 190)
    sw = math.sin(t * 0.006)
    pts = [(24, 58), (14, 52 + sw * 4), (8, 40), (13, 28 + sw * 3), (6, 18)]          # Tentakel / Fangarm hinten
    _vine(s, pts, 5, 2, g, g2)
    for x in (28, 38):
        pygame.draw.rect(s, g, (x, 56, 8, 18))
        pygame.draw.rect(s, g2, (x, 56, 8, 18), 2)
        pygame.draw.line(s, g2, (x, 62), (x + 8, 62), 2)
        pygame.draw.line(s, g2, (x, 68), (x + 8, 68), 2)
    pygame.draw.polygon(s, g, [(24, 32), (50, 32), (45, 58), (29, 58)])
    for y in range(36, 58, 6):                                             # Streifenmuster
        pygame.draw.line(s, g2, (25 + (y - 32) // 6, y), (49 - (y - 32) // 6, y), 2)
    pygame.draw.polygon(s, g2, [(24, 32), (50, 32), (45, 58), (29, 58)], 2)
    pygame.draw.polygon(s, pink, [(37, 38), (42, 44), (37, 50), (32, 44)])   # Smaragd-Juwel
    pygame.draw.polygon(s, (255, 230, 240), [(37, 40), (39, 44), (37, 47), (35, 44)])
    pygame.draw.circle(s, g, (37, 22), 10)                                 # Kopf / Helm
    pygame.draw.circle(s, g2, (37, 22), 10, 2)
    pygame.draw.polygon(s, g2, [(28, 18), (24, 10), (31, 14)])
    pygame.draw.rect(s, (24, 50, 36), (37, 19, 13, 5))
    pygame.draw.circle(s, (255, 215, 0), (41, 21), 1)
    pygame.draw.circle(s, (255, 215, 0), (46, 21), 1)
    pygame.draw.circle(s, g, (24, 37), 6)
    pygame.draw.line(s, g, (46, 38), (58, 40), 6)                          # Arm vorne
    pygame.draw.circle(s, g3, (60, 40), 4)
    for k in range(3):                                                     # kreisende Smaragd-Splitter
        a = t * 0.005 + k * 2.1
        px_, py_ = 36 + math.cos(a) * 30, 40 + math.sin(a) * 30
        if 3 <= px_ < 67 and 3 <= py_ < 77:
            pygame.draw.polygon(s, g3, [(px_, py_ - 3), (px_ + 3, py_), (px_, py_ + 3), (px_ - 3, py_)])


def _stand_magician(s, t):
    """MAGICIAN'S RED (Avdol): roter Vogel-Stand mit Flammen."""
    red, red2 = (232, 62, 44), (150, 26, 28)
    beak, fl1, fl2 = (255, 214, 70), (255, 150, 40), (255, 220, 90)
    for i, (fx, fy) in enumerate(((20, 44), (14, 30), (22, 18), (12, 54))):             # Flammen hinten
        h = 12 + int(math.sin(t * 0.02 + i * 1.7) * 4)
        pygame.draw.polygon(s, fl1, [(fx - 5, fy + 6), (fx + 5, fy + 6), (fx + 1, fy - h)])
        pygame.draw.polygon(s, fl2, [(fx - 2, fy + 6), (fx + 2, fy + 6), (fx, fy - h // 2)])
    for x in (28, 39):
        pygame.draw.rect(s, red, (x, 56, 9, 18))
        pygame.draw.rect(s, red2, (x, 56, 9, 18), 2)
    pygame.draw.polygon(s, red, [(22, 32), (52, 32), (46, 58), (28, 58)])  # breiter Oberkoerper
    pygame.draw.polygon(s, red2, [(22, 32), (52, 32), (46, 58), (28, 58)], 2)
    pygame.draw.line(s, red2, (37, 36), (37, 56), 2)
    for y in (42, 48, 54):
        pygame.draw.line(s, red2, (30, y), (44, y), 1)
    pygame.draw.circle(s, red, (23, 37), 7)
    pygame.draw.circle(s, red2, (23, 37), 7, 2)
    pygame.draw.polygon(s, red, [(30, 14), (26, 4), (36, 11)])             # Federkamm
    pygame.draw.polygon(s, red2, [(30, 14), (26, 4), (36, 11)], 2)
    pygame.draw.circle(s, red, (38, 21), 10)                               # Vogelkopf
    pygame.draw.circle(s, red2, (38, 21), 10, 2)
    pygame.draw.polygon(s, beak, [(45, 18), (64, 25), (45, 28)])           # Schnabel
    pygame.draw.line(s, (170, 120, 20), (46, 23), (62, 25), 1)
    pygame.draw.circle(s, (255, 240, 160), (42, 18), 3)
    pygame.draw.circle(s, (40, 10, 10), (43, 18), 1)
    pygame.draw.line(s, red, (46, 38), (58, 40), 7)
    pygame.draw.circle(s, red, (60, 40), 5)
    pygame.draw.circle(s, (255, 215, 0), (55, 40), 4, 2)                   # Armreif
    fb = int(math.sin(t * 0.016) * 2)                                      # kleiner Feuerball an der Faust
    pygame.draw.circle(s, fl1, (66, 38 + fb), 4)
    pygame.draw.circle(s, fl2, (66, 38 + fb), 2)


def _stand_hermit(s, t):
    """HERMIT PURPLE (Joseph): Dornenranken."""
    p, p2, p3, spark = (152, 72, 212), (82, 36, 130), (214, 164, 255), (255, 232, 96)
    sw = math.sin(t * 0.007)
    main = [(10, 72), (18, 62 + sw * 2), (24, 52), (34, 46), (44, 42 - sw * 2), (54, 36), (64, 30 + sw * 3)]
    _vine(s, main, 13, 5, p, p2)
    _vine(s, [(18, 74), (30, 66), (28, 56 + sw * 2), (22, 46), (26, 36 - sw * 2), (36, 30)], 9, 4, p, p2)
    _vine(s, [(30, 70), (42, 62), (50, 56 + sw * 2), (60, 58), (66, 66)], 8, 3, p, p2)
    _vine(s, [(22, 40), (16, 32), (18, 22 + sw * 2), (28, 14), (38, 12)], 8, 3, p, p2)
    for (tx, ty, d) in ((22, 54, -1), (32, 47, -1), (44, 43, -1), (54, 37, -1), (28, 62, 1), (36, 28, -1), (18, 24, -1), (50, 57, 1)):
        pygame.draw.polygon(s, p3, [(tx - 2, ty), (tx + 2, ty), (tx, ty + 6 * d)])
    pygame.draw.circle(s, p3, (65, 30 + int(sw * 3)), 6)                   # Knospe an der Spitze
    pygame.draw.circle(s, p, (65, 30 + int(sw * 3)), 6, 2)
    pygame.draw.circle(s, spark, (65, 30 + int(sw * 3)), 3)
    pygame.draw.circle(s, p3, (38, 12), 4)
    for k in range(4):                                                     # Hamon-Funken
        a = t * 0.01 + k * 1.6
        sx_, sy_ = 62 + math.cos(a) * 6, 30 + math.sin(a) * 6
        pygame.draw.circle(s, spark, (int(sx_), int(sy_)), 1)


_STAND_DRAW = {
    "iggy": _stand_fool, "polnareff": _stand_chariot, "kakyoin": _stand_hierophant,
    "avdol": _stand_magician, "joseph": _stand_hermit,
}


def build_partner_stand(pid, t):
    """Stand-Koerper (deckend gezeichnet; die Transparenz setzt draw_player_stand)."""
    body = pygame.Surface((70, 80), pygame.SRCALPHA)
    _STAND_DRAW.get(pid, _stand_chariot)(body, t)
    return body


def draw_partner_showcase(surface, pid, cx, foot_y, facing=1, pose="walk", idx=0, scale=1):
    """Fuer Menues: Partner-Figur samt Stand frei auf den Bildschirm zeichnen (cx = Mitte, foot_y = Fusslinie)."""
    if pid not in _CHAR_STYLE:
        pid = "polnareff"
    st_surf = pygame.Surface((70, 80), pygame.SRCALPHA)
    pygame.draw.ellipse(st_surf, (26, 12, 50, 95), (8, 6, 54, 68))
    pygame.draw.ellipse(st_surf, stand_fx(pid)[0] + (130,), (8, 6, 54, 68), 2)
    body = build_partner_stand(pid, pygame.time.get_ticks())
    body.fill((255, 255, 255, 185), special_flags=pygame.BLEND_RGBA_MULT)
    st_surf.blit(body, (0, 0))
    if facing < 0:
        st_surf = pygame.transform.flip(st_surf, True, False)
    frame = _get_char_frame(pid, pose, idx, False, facing < 0)
    if scale != 1:
        st_surf = pygame.transform.scale(st_surf, (70 * scale, 80 * scale))
        frame = pygame.transform.scale(frame, (CHAR_W * scale, CHAR_H * scale))
    bob = int(math.sin(pygame.time.get_ticks() * 0.008) * 5 * scale)           # Stand schwebt wie im Spiel
    sx = cx - facing * 38 * scale
    sy = foot_y - 44 * scale + bob
    surface.blit(st_surf, (sx - 35 * scale, sy - 40 * scale))
    surface.blit(frame, (cx - CHAR_CX * scale, foot_y - CHAR_FOOT * scale))


def draw_player_stand(surface, state, cam_x, ox, oy):
    sx = int(state["stand_pos"][0] - cam_x) + ox
    sy = int(state["stand_pos"][1] + math.sin(pygame.time.get_ticks() * 0.008) * 5) + oy
    facing = state["facing"]
    partner = active_partner(state)
    st_col, st_acc, st_lite = stand_fx(state["partner"])      # Farben des jeweiligen Stands

    stand_surf = pygame.Surface((70, 80), pygame.SRCALPHA)
    active = state["barrage_active"] or state["star_finger_timer"] > 0 or state["blocking"] or state["heavy_charging"] or state["heavy_release_timer"] > 0
    alpha = 240 if active else 185

    if state["heavy_charging"] or state["heavy_release_timer"] > 0:
        aura_col = (255, 80, 30, 125) if partner == "avdol" else (255, 145, 40, 115)
    elif state["ult_charge"] >= 100:
        aura_col = (0, 220, 255, 95)
    else:
        aura_col = (26, 12, 50, 95)      # dunkler Halo -> Stand davor bleibt gut lesbar

    pygame.draw.ellipse(stand_surf, aura_col, (8, 6, 54, 68))
    ring_col = (st_col + (130,)) if aura_col[3] == 95 else (aura_col[0], aura_col[1], aura_col[2], 200)
    pygame.draw.ellipse(stand_surf, ring_col, (8, 6, 54, 68), 2)
    body = build_partner_stand(state["partner"], pygame.time.get_ticks())
    body.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)   # gleichmaessig durchscheinend
    stand_surf.blit(body, (0, 0))
    if facing < 0:
        stand_surf = pygame.transform.flip(stand_surf, True, False)
    surface.blit(stand_surf, (sx - 35, sy - 40))

    # Barrage fists (+ Polnareff Silver Chariot Rapier thrusts!)
    if state["barrage_active"]:
        for _ in range(4):
            fx = sx + facing * random.randint(25, 95 if partner == "polnareff" else 78)
            fy = sy + random.randint(-24, 20)
            pygame.draw.line(surface, st_lite, (fx - facing * 22, fy), (fx, fy), 3)
            pygame.draw.circle(surface, st_col, (fx, fy), 8)
            pygame.draw.circle(surface, st_acc, (fx, fy), 8, 2)
        if partner == "polnareff":
            for _ in range(3):
                ry = sy + random.randint(-22, 18)
                pygame.draw.line(surface, CHARIOT_SILVER, (sx + facing * 15, ry), (sx + facing * 105, ry), 3)
        surface.blit(small_font.render("ORA HORA!" if partner == "polnareff" else "ORA ORA!", True, GOLD), (sx - 28, sy - 58))

    # Charged Heavy ORA (Avdol = Fire Wave!)
    if state["heavy_charging"]:
        charge_r = int(10 + (state["heavy_charge"] / 100.0) * 16)
        col = FIRE_RED if partner == "avdol" else ARMOR_ORANGE
        pygame.draw.circle(surface, col, (sx + facing * 18, sy + 4), charge_r, 3)
        surface.blit(sfx_font.render("FIRE ARMOR!" if partner == "avdol" else "ARMOR CHARGING!", True, col), (sx - 45, sy - 56))
    elif state["heavy_release_timer"] > 0:
        fx = sx + facing * 75
        col = FIRE_RED if partner == "avdol" else ARMOR_ORANGE
        pygame.draw.line(surface, col, (sx, sy), (fx, sy), 14)
        pygame.draw.circle(surface, GOLD, (fx, sy), 22)
        pygame.draw.circle(surface, RED, (fx, sy), 22, 3)

    # Star Finger / Joseph Hamon Whip
    if state["star_finger_timer"] > 0:
        start_p = (sx + facing * 20, sy - 5)
        end_p = (sx + facing * 195, sy - 5)
        if partner == "joseph":
            pygame.draw.line(surface, HAMON_PURPLE, start_p, end_p, 8)
            pygame.draw.line(surface, GOLD, start_p, end_p, 3)
            surface.blit(sfx_font.render("HAMON WHIP!", True, GOLD), (sx - 30, sy - 55))
        else:
            pygame.draw.line(surface, st_col, start_p, end_p, 10)
            pygame.draw.line(surface, GOLD, start_p, end_p, 4)
            surface.blit(sfx_font.render("STAR FINGER!", True, GOLD), (sx - 30, sy - 55))

    # Execution: Sweeping Head-Height Hook Punch (Cios Sierpowy!)
    if state["exec_anim"] is not None:
        ea = state["exec_anim"]
        t = ea["timer"]
        edir = ea["dir"]
        hx = int(ea["head_pos"][0] - cam_x) + ox
        hy = int(ea["head_pos"][1]) + oy
        if t > 15:
            # Wind-up: Stand draws fist way back with crimson/gold aura
            wx = sx - edir * 28
            wy = hy + 6
            pygame.draw.circle(surface, RED, (wx, wy), 16, 3)
            pygame.draw.circle(surface, GOLD, (wx, wy), 10)
            surface.blit(small_font.render("EXECUTE!!", True, GOLD), (sx - 35, sy - 66))
        else:
            # Sweeping curved haymaker arc right across enemy's head height!
            prog = (15 - t) / 15.0
            arc_w, arc_h = 118, 56
            arc_rect = pygame.Rect(
                (sx - 18 if edir == 1 else hx - 22),
                hy - arc_h // 2,
                arc_w,
                arc_h,
            )
            start_ang = -0.35 if edir == 1 else math.pi - 0.85
            end_ang = 1.25 if edir == 1 else math.pi + 0.45
            pygame.draw.arc(surface, st_col, arc_rect, start_ang, end_ang, 12)
            pygame.draw.arc(surface, GOLD, arc_rect, start_ang, end_ang, 6)
            pygame.draw.arc(surface, WHITE, arc_rect, start_ang, end_ang, 2)
            # Stand fist slamming past head height
            fx = hx + edir * int(10 + prog * 28)
            fy = hy - int(prog * 8)
            pygame.draw.circle(surface, st_col, (fx, fy), 15)
            pygame.draw.circle(surface, GOLD, (fx, fy), 15, 3)
            # Impact starburst & shockwave rings at enemy head
            if t >= 7:
                rad = int((16 - t) * 5.5)
                pygame.draw.circle(surface, WHITE, (hx, hy), rad, 4)
                pygame.draw.circle(surface, RED, (hx, hy), max(4, rad - 8), 3)
                for ang in range(0, 360, 45):
                    ra = math.radians(ang)
                    pygame.draw.line(surface, GOLD, (hx, hy), (hx + int(math.cos(ra) * (rad + 10)), hy + int(math.sin(ra) * (rad + 10))), 2)
            surface.blit(small_font.render("CRUSH!!", True, RED), (hx - 28, hy - 54))

    # Block vs Perfect Parry Shield (Iggy = Sand Dome!)
    if state["blocking"]:
        shield_x = int(state["player"].centerx - cam_x) + facing * 28 + ox
        shield_y = state["player"].centery + oy
        if state["parry_window"] > 0:
            pygame.draw.circle(surface, GOLD, (shield_x, shield_y), 38, 5)
            pygame.draw.circle(surface, WHITE, (shield_x, shield_y), 30, 3)
        elif partner == "iggy":
            pygame.draw.circle(surface, SAND_GOLD, (int(state["player"].centerx - cam_x) + ox, shield_y), 40, 5)
        else:
            pygame.draw.circle(surface, SHIELD_CYAN, (shield_x, shield_y), 32, 3)


def draw_enemy(surface, enemy, cam_x, ox, oy):
    r = enemy["rect"].move(-int(cam_x) + ox, oy)
    if r.right < -90 or r.left > WIDTH + 90:
        return

    etype = enemy["type"]
    flash = enemy["hit_flash"] > 0
    is_flashing_atk = enemy["telegraph_timer"] > 0
    t_ms = pygame.time.get_ticks()
    bob = int(math.sin(t_ms * 0.008 + (id(enemy) % 10)) * 4)
    walk_cyc = int(math.sin(t_ms * 0.018 + (id(enemy) % 7)) * 4)
    edir = enemy.get("telegraph_dir", -1)
    if edir == 0:
        edir = -1

    # Subtle ground shadow for grounded enemies
    if etype not in ("pet_shop", "justice"):
        pygame.draw.ellipse(surface, (0, 0, 0, 70) if surface.get_flags() & pygame.SRCALPHA else (30, 85, 30),
                            (r.left + 4, r.bottom - 5, max(12, r.width - 8), 8))

    if etype == "bad_company":
        # Formation of detailed miniature toy soldiers + animated Apache helicopter overhead!
        soldiers_alive = max(1, min(4, enemy["hp"]))
        for i in range(soldiers_alive):
            step = walk_cyc if i % 2 == 0 else -walk_cyc
            sx = r.left + 8 + i * 15
            sy = r.top + 16
            body = WHITE if flash else DARK_GREEN
            # Legs (marching)
            pygame.draw.line(surface, BLACK, (sx - 2, sy + 14), (sx - 3 + step // 2, sy + 21), 2)
            pygame.draw.line(surface, BLACK, (sx + 2, sy + 14), (sx + 3 - step // 2, sy + 21), 2)
            # Torso + tactical vest
            pygame.draw.rect(surface, body, (sx - 5, sy + 4, 10, 11), border_radius=2)
            pygame.draw.rect(surface, (60, 80, 50), (sx - 4, sy + 6, 8, 5))
            # Head + army helmet
            pygame.draw.circle(surface, (235, 200, 170), (sx, sy + 2), 4)
            pygame.draw.arc(surface, GREEN, (sx - 6, sy - 4, 12, 9), 0, math.pi, 4)
            # Tiny rifle
            gdir = 1 if enemy["vx"] >= 0 else -1
            pygame.draw.line(surface, (40, 40, 45), (sx, sy + 9), (sx + gdir * 9, sy + 7), 2)
        # Animated hovering mini-helicopter with spinning rotor
        hx, hy = r.centerx, r.top + 2 + bob // 2
        pygame.draw.line(surface, DARK_GREEN, (hx - 14, hy + 1), (hx - 2, hy + 1), 3)
        pygame.draw.ellipse(surface, WHITE if flash else DARK_GREEN, (hx - 10, hy - 4, 22, 10))
        pygame.draw.ellipse(surface, BUBBLE_CYAN, (hx + 2, hy - 3, 8, 5))
        rotor_w = 18 if (t_ms // 60) % 2 == 0 else 8
        pygame.draw.line(surface, BLACK, (hx - rotor_w, hy - 6), (hx + rotor_w, hy - 6), 2)

    elif etype == "stray_cat":
        # Potted plant-cat with swaying leaf petals, cat ears, whiskers & glowing eyes
        col = WHITE if flash else (110, 215, 130)
        sway = int(math.sin(t_ms * 0.006) * 2)
        # Terracotta pot with rim
        pygame.draw.polygon(surface, (165, 88, 48), [(r.left + 4, r.bottom - 14), (r.right - 4, r.bottom - 14), (r.right - 7, r.bottom), (r.left + 7, r.bottom)])
        pygame.draw.rect(surface, (190, 105, 60), (r.left + 2, r.bottom - 17, r.width - 4, 5), border_radius=2)
        # Stem & leaves
        pygame.draw.line(surface, DARK_GREEN, (r.centerx, r.bottom - 16), (r.centerx + sway, r.top + 16), 4)
        pygame.draw.ellipse(surface, GREEN, (r.left + 1, r.bottom - 24, 12, 6))
        pygame.draw.ellipse(surface, GREEN, (r.right - 13, r.bottom - 24, 12, 6))
        # Cat-flower head + pointed ears
        hx, hy = r.centerx + sway, r.top + 12
        pygame.draw.polygon(surface, col, [(hx - 12, hy - 4), (hx - 14, hy - 16), (hx - 4, hy - 10)])
        pygame.draw.polygon(surface, col, [(hx + 12, hy - 4), (hx + 14, hy - 16), (hx + 4, hy - 10)])
        pygame.draw.circle(surface, col, (hx, hy), 13)
        pygame.draw.circle(surface, BLACK, (hx, hy), 13, 2)
        # Pink cat eyes + whiskers
        pygame.draw.ellipse(surface, KQ_PINK, (hx - 7, hy - 3, 5, 6))
        pygame.draw.ellipse(surface, KQ_PINK, (hx + 2, hy - 3, 5, 6))
        pygame.draw.circle(surface, BLACK, (hx - 5, hy), 1)
        pygame.draw.circle(surface, BLACK, (hx + 4, hy), 1)
        pygame.draw.line(surface, DARK_GREEN, (hx - 14, hy + 2), (hx - 8, hy + 2), 1)
        pygame.draw.line(surface, DARK_GREEN, (hx + 8, hy + 2), (hx + 14, hy + 2), 1)

    elif etype == "sheer_heart_attack":
        # Detailed armored mini-tank with animated treads, gold trim & Killer Queen skull faceplate
        col = WHITE if flash else (52, 58, 74)
        # Armored treads with animated rollers
        pygame.draw.rect(surface, (25, 25, 32), (r.left - 3, r.bottom - 10, r.width + 6, 10), border_radius=4)
        for ti in range(4):
            tx = r.left + 3 + ti * 11 + ((t_ms // 80) % 3)
            pygame.draw.circle(surface, SF_GRAY, (tx, r.bottom - 5), 3)
        # Domed hull + gold stripes
        pygame.draw.rect(surface, col, (r.left, r.top + 3, r.width, r.height - 10), border_radius=8)
        pygame.draw.rect(surface, GOLD, (r.left, r.top + 3, r.width, r.height - 10), 2, border_radius=8)
        # Cat-eared gold skull crest on front
        sx, sy = r.centerx, r.centery - 2
        pygame.draw.polygon(surface, GOLD, [(sx - 9, sy - 4), (sx - 10, sy - 12), (sx - 3, sy - 7)])
        pygame.draw.polygon(surface, GOLD, [(sx + 9, sy - 4), (sx + 10, sy - 12), (sx + 3, sy - 7)])
        pygame.draw.circle(surface, GOLD, (sx, sy), 9)
        pygame.draw.circle(surface, RED if (t_ms // 220) % 2 == 0 else BLACK, (sx - 3, sy - 1), 2)
        pygame.draw.circle(surface, RED if (t_ms // 220) % 2 == 0 else BLACK, (sx + 3, sy - 1), 2)
        pygame.draw.line(surface, BLACK, (sx - 4, sy + 4), (sx + 4, sy + 4), 2)

    elif etype == "rhcp":
        # Red Hot Chili Pepper: glowing electric aura, head crest, muscular torso, tail & crackling bolts!
        ry = r.top + bob // 2
        cx = r.centerx
        col = WHITE if flash else RHCP_YELLOW
        # Electric crackling aura
        aura = pygame.Surface((76, 80), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (255, 240, 80, 65), (8, 4, 60, 72))
        surface.blit(aura, (cx - 38, ry - 12))
        if (t_ms // 90) % 2 == 0:
            pygame.draw.lines(surface, RHCP_BOLT, False, [(cx - 24, ry + 10), (cx - 16, ry + 24), (cx - 22, ry + 36)], 2)
            pygame.draw.lines(surface, RHCP_BOLT, False, [(cx + 24, ry + 14), (cx + 18, ry + 28), (cx + 24, ry + 42)], 2)
        # Tail
        pygame.draw.lines(surface, col, False, [(cx, ry + 42), (cx - edir * 18, ry + 48), (cx - edir * 22, ry + 36)], 4)
        # Muscular V-torso & shoulder pads
        pygame.draw.polygon(surface, col, [(cx - 15, ry + 18), (cx + 15, ry + 18), (cx + 9, ry + 46), (cx - 9, ry + 46)])
        pygame.draw.polygon(surface, BLACK, [(cx - 15, ry + 18), (cx + 15, ry + 18), (cx + 9, ry + 46), (cx - 9, ry + 46)], 2)
        pygame.draw.circle(surface, EXPLOSION_ORANGE, (cx - 15, ry + 20), 6)
        pygame.draw.circle(surface, EXPLOSION_ORANGE, (cx + 15, ry + 20), 6)
        # Head with tall beak-like crest
        pygame.draw.polygon(surface, col, [(cx, ry - 12), (cx - 10, ry + 6), (cx + 10, ry + 6)])
        pygame.draw.circle(surface, col, (cx, ry + 10), 10)
        pygame.draw.circle(surface, BLACK, (cx, ry + 10), 10, 2)
        pygame.draw.circle(surface, RED, (cx - 4, ry + 9), 2)
        pygame.draw.circle(surface, RED, (cx + 4, ry + 9), 2)
        # Legs
        pygame.draw.line(surface, col, (cx - 5, ry + 46), (cx - 7 + walk_cyc // 2, r.bottom), 5)
        pygame.draw.line(surface, col, (cx + 5, ry + 46), (cx + 7 - walk_cyc // 2, r.bottom), 5)

    elif etype == "killer_queen_boss":
        # Killer Queen: cat ears, pale pink muscular Stand body, skull belt, shoulder pads & golden eyes
        col = WHITE if flash else KQ_PINK
        cx, ty = r.centerx, r.top + bob // 2
        # Soft pink Stand aura
        aura = pygame.Surface((76, 86), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (242, 162, 200, 65), (8, 4, 60, 78))
        surface.blit(aura, (cx - 38, ty - 10))
        # Cat ears + head
        pygame.draw.polygon(surface, col, [(cx - 11, ty + 6), (cx - 14, ty - 10), (cx - 3, ty + 2)])
        pygame.draw.polygon(surface, col, [(cx + 11, ty + 6), (cx + 14, ty - 10), (cx + 3, ty + 2)])
        pygame.draw.circle(surface, col, (cx, ty + 11), 12)
        pygame.draw.circle(surface, BLACK, (cx, ty + 11), 12, 2)
        pygame.draw.ellipse(surface, GOLD, (cx - 8, ty + 7, 5, 7))
        pygame.draw.ellipse(surface, GOLD, (cx + 3, ty + 7, 5, 7))
        # Muscular torso + black leather straps + skull belt
        pygame.draw.polygon(surface, col, [(cx - 16, ty + 23), (cx + 16, ty + 23), (cx + 11, ty + 48), (cx - 11, ty + 48)])
        pygame.draw.polygon(surface, BLACK, [(cx - 16, ty + 23), (cx + 16, ty + 23), (cx + 11, ty + 48), (cx - 11, ty + 48)], 2)
        pygame.draw.rect(surface, BLACK, (cx - 13, ty + 42, 26, 7))
        pygame.draw.circle(surface, GOLD, (cx, ty + 45), 4)
        # Shoulder pads & arms
        pygame.draw.circle(surface, BLACK, (cx - 16, ty + 25), 6)
        pygame.draw.circle(surface, GOLD, (cx - 16, ty + 25), 3)
        pygame.draw.circle(surface, BLACK, (cx + 16, ty + 25), 6)
        pygame.draw.circle(surface, GOLD, (cx + 16, ty + 25), 3)
        # Legs
        pygame.draw.line(surface, col, (cx - 6, ty + 48), (cx - 8 + walk_cyc // 2, r.bottom), 6)
        pygame.draw.line(surface, col, (cx + 6, ty + 48), (cx + 8 - walk_cyc // 2, r.bottom), 6)

    elif etype == "anubis":
        # Anubis Swordsman: Egyptian jackal headdress, gold collar, dark robe & gleaming katana with slash arc
        col = WHITE if flash else ANUBIS_PURPLE
        cx, ty = r.centerx, r.top
        # Jackal ears + hood
        pygame.draw.polygon(surface, col, [(cx - 10, ty + 8), (cx - 13, ty - 12), (cx - 2, ty + 3)])
        pygame.draw.polygon(surface, col, [(cx + 10, ty + 8), (cx + 13, ty - 12), (cx + 2, ty + 3)])
        pygame.draw.circle(surface, (50, 35, 70), (cx, ty + 12), 11)
        pygame.draw.circle(surface, GOLD, (cx, ty + 12), 11, 2)
        # Glowing menacing eyes
        pygame.draw.circle(surface, RED if is_flashing_atk else GOLD, (cx - 4 + edir * 2, ty + 11), 2)
        pygame.draw.circle(surface, RED if is_flashing_atk else GOLD, (cx + 4 + edir * 2, ty + 11), 2)
        # Armored torso + Egyptian gold collar & sash
        pygame.draw.polygon(surface, col, [(cx - 14, ty + 22), (cx + 14, ty + 22), (cx + 11, ty + 46), (cx - 11, ty + 46)])
        pygame.draw.polygon(surface, GOLD, [(cx - 12, ty + 22), (cx + 12, ty + 22), (cx, ty + 30)])
        pygame.draw.line(surface, BLACK, (cx - 6, ty + 46), (cx - 8 + walk_cyc, r.bottom), 5)
        pygame.draw.line(surface, BLACK, (cx + 6, ty + 46), (cx + 8 - walk_cyc, r.bottom), 5)
        # Katana blade (pulled back during telegraph, extended with slash trail during dash!)
        if enemy["dash_timer"] > 0:
            pygame.draw.arc(surface, RED, (cx - 32, ty + 4, 64, 46), -0.6, 1.4, 5)
            pygame.draw.line(surface, WHITE, (cx, ty + 28), (cx + edir * 44, ty + 22), 4)
        else:
            sword_col = RED if is_flashing_atk else ANUBIS_STEEL
            back = -edir * 10 if is_flashing_atk else 0
            pygame.draw.line(surface, GOLD, (cx + back, ty + 30), (cx + back + edir * 8, ty + 28), 4)
            pygame.draw.line(surface, sword_col, (cx + back + edir * 6, ty + 28), (cx + back + edir * 42, ty + 12), 4)
            pygame.draw.line(surface, WHITE, (cx + back + edir * 6, ty + 28), (cx + back + edir * 42, ty + 12), 1)

    elif etype == "silver_chariot":
        # Silver Chariot: French knight crest, visor, armored shoulder pauldrons, sleek limbs & rapier thrust!
        col = WHITE if flash else CHARIOT_SILVER
        cx, ty = r.centerx, r.top
        # Knight helmet with tall silver fin
        pygame.draw.polygon(surface, col, [(cx, ty - 11), (cx - 6, ty + 4), (cx + 6, ty + 4)])
        pygame.draw.circle(surface, col, (cx, ty + 11), 11)
        pygame.draw.circle(surface, BLACK, (cx, ty + 11), 11, 2)
        pygame.draw.line(surface, TH_BLUE, (cx - 7 + edir * 2, ty + 11), (cx + 7 + edir * 2, ty + 11), 4)
        # Sleek armored chest + shoulder pauldrons
        pygame.draw.polygon(surface, col, [(cx - 14, ty + 22), (cx + 14, ty + 22), (cx + 8, ty + 44), (cx - 8, ty + 44)])
        pygame.draw.polygon(surface, BLACK, [(cx - 14, ty + 22), (cx + 14, ty + 22), (cx + 8, ty + 44), (cx - 8, ty + 44)], 2)
        pygame.draw.circle(surface, (170, 185, 200), (cx - 14, ty + 24), 6)
        pygame.draw.circle(surface, (170, 185, 200), (cx + 14, ty + 24), 6)
        # Armored legs
        pygame.draw.line(surface, col, (cx - 5, ty + 44), (cx - 7 + walk_cyc, r.bottom), 5)
        pygame.draw.line(surface, col, (cx + 5, ty + 44), (cx + 7 - walk_cyc, r.bottom), 5)
        # Rapier with basket hilt & multi-thrust motion lines
        r_len = 56 if (enemy["poke_timer"] > 0 or enemy["dash_timer"] > 0) else 34
        pygame.draw.circle(surface, GOLD, (cx + edir * 12, ty + 30), 5, 2)
        pygame.draw.line(surface, RED if is_flashing_atk else WHITE, (cx + edir * 12, ty + 30), (cx + edir * r_len, ty + 30), 3)
        if enemy["poke_timer"] > 0 or enemy["dash_timer"] > 0:
            pygame.draw.line(surface, SHIELD_CYAN, (cx + edir * 16, ty + 24), (cx + edir * (r_len + 6), ty + 24), 2)
            pygame.draw.line(surface, SHIELD_CYAN, (cx + edir * 16, ty + 36), (cx + edir * (r_len + 6), ty + 36), 2)

    elif etype == "cream":
        # Vanilla Ice's Cream: swirling dark Void Sphere on dash, menacing hooded Stand otherwise
        cx, ty = r.centerx, r.top
        if enemy["dash_timer"] > 0:
            # Swirling void vortex
            pygame.draw.circle(surface, CREAM_VOID, r.center, 28)
            pygame.draw.circle(surface, CREAM_VIOLET, r.center, 28, 4)
            ang = (t_ms * 0.02) % (2 * math.pi)
            pygame.draw.arc(surface, WHITE, (r.centerx - 22, r.centery - 22, 44, 44), ang, ang + 2.2, 3)
            pygame.draw.arc(surface, KQ_PINK, (r.centerx - 14, r.centery - 14, 28, 28), -ang, -ang + 2.0, 2)
        else:
            col = WHITE if flash else CREAM_VIOLET
            # Hooded cloak + skull-like inner face
            pygame.draw.polygon(surface, col, [(cx, ty - 6), (cx - 16, ty + 18), (cx + 16, ty + 18)])
            pygame.draw.circle(surface, CREAM_VOID, (cx, ty + 14), 9)
            pygame.draw.circle(surface, RED, (cx - 4, ty + 13), 2)
            pygame.draw.circle(surface, RED, (cx + 4, ty + 13), 2)
            pygame.draw.polygon(surface, col, [(cx - 15, ty + 20), (cx + 15, ty + 20), (cx + 12, r.bottom), (cx - 12, r.bottom)])
            pygame.draw.polygon(surface, BLACK, [(cx - 15, ty + 20), (cx + 15, ty + 20), (cx + 12, r.bottom), (cx - 12, r.bottom)], 2)
            # Claws
            pygame.draw.line(surface, WHITE, (cx + edir * 12, ty + 30), (cx + edir * 24, ty + 26), 3)

    elif etype == "the_world":
        # DIO's THE WORLD: Golden Stand aura, flat-top golden helmet, green heart crests, scuba tanks on back!
        col = WHITE if flash else DIO_GOLD
        cx, ty = r.centerx, r.top + bob // 2
        aura = pygame.Surface((82, 90), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (255, 215, 0, 75), (6, 4, 70, 82))
        surface.blit(aura, (cx - 41, ty - 10))
        # Scuba oxygen tanks on back
        pygame.draw.rect(surface, (200, 205, 215), (cx - edir * 18 - 4, ty + 20, 8, 22), border_radius=4)
        # Helmet (angular flat-top + chin guard)
        pygame.draw.polygon(surface, col, [(cx - 11, ty + 16), (cx - 13, ty + 2), (cx, ty - 5), (cx + 13, ty + 2), (cx + 11, ty + 16)])
        pygame.draw.polygon(surface, BLACK, [(cx - 11, ty + 16), (cx - 13, ty + 2), (cx, ty - 5), (cx + 13, ty + 2), (cx + 11, ty + 16)], 2)
        pygame.draw.circle(surface, RED, (cx - 4 + edir * 2, ty + 10), 2)
        pygame.draw.circle(surface, RED, (cx + 4 + edir * 2, ty + 10), 2)
        # Green heart on forehead
        pygame.draw.circle(surface, DIO_GREEN, (cx, ty + 3), 4)
        # Broad muscular torso + shoulder pads + green hearts
        pygame.draw.polygon(surface, col, [(cx - 18, ty + 19), (cx + 18, ty + 19), (cx + 12, ty + 48), (cx - 12, ty + 48)])
        pygame.draw.polygon(surface, BLACK, [(cx - 18, ty + 19), (cx + 18, ty + 19), (cx + 12, ty + 48), (cx - 12, ty + 48)], 2)
        pygame.draw.circle(surface, DIO_GOLD, (cx - 18, ty + 22), 7)
        pygame.draw.circle(surface, DIO_GOLD, (cx + 18, ty + 22), 7)
        pygame.draw.circle(surface, DIO_GREEN, (cx, ty + 32), 6)
        pygame.draw.rect(surface, BLACK, (cx - 13, ty + 43, 26, 5))
        pygame.draw.circle(surface, DIO_GREEN, (cx, ty + 45), 4)
        # Muscular legs
        pygame.draw.line(surface, col, (cx - 7, ty + 48), (cx - 8 + walk_cyc // 2, r.bottom), 7)
        pygame.draw.line(surface, col, (cx + 7, ty + 48), (cx + 8 - walk_cyc // 2, r.bottom), 7)

    elif etype == "hol_horse":
        # Hol Horse: Cowboy hat, vest, bandana & glowing Emperor revolver!
        col = WHITE if flash else HOL_HORSE_TAN
        cx, ty = r.centerx, r.top
        # Head + Cowboy hat
        pygame.draw.circle(surface, (235, 195, 160), (cx, ty + 13), 10)
        pygame.draw.rect(surface, BROWN, (cx - 18, ty + 3, 36, 5), border_radius=2)
        pygame.draw.rect(surface, BROWN, (cx - 11, ty - 6, 22, 10), border_radius=3)
        pygame.draw.line(surface, GOLD, (cx - 11, ty + 2), (cx + 11, ty + 2), 2)
        # Jacket & bandana
        pygame.draw.rect(surface, col, (cx - 12, ty + 22, 24, 24), border_radius=4)
        pygame.draw.rect(surface, BLACK, (cx - 12, ty + 22, 24, 24), 2, border_radius=4)
        pygame.draw.polygon(surface, RED, [(cx - 8, ty + 22), (cx + 8, ty + 22), (cx, ty + 30)])
        # Legs
        pygame.draw.line(surface, (70, 80, 120), (cx - 5, ty + 46), (cx - 6, r.bottom), 5)
        pygame.draw.line(surface, (70, 80, 120), (cx + 5, ty + 46), (cx + 6, r.bottom), 5)
        # Glowing Emperor revolver
        pygame.draw.line(surface, SHIELD_CYAN, (cx + edir * 10, ty + 30), (cx + edir * 26, ty + 28), 4)
        pygame.draw.line(surface, GOLD, (cx + edir * 10, ty + 30), (cx + edir * 26, ty + 28), 2)

    elif etype == "pet_shop":
        # Pet Shop: Animated flapping falcon wings, Horus ice crest, sharp beak & frost aura
        cx, cy = r.centerx, r.centery + bob
        col = WHITE if flash else PET_SHOP_BLUE
        flap = int(math.sin(t_ms * 0.022) * 14)
        # Flapping wings
        pygame.draw.polygon(surface, col, [(cx - 6, cy), (cx - 32, cy - 10 + flap), (cx - 14, cy + 10)])
        pygame.draw.polygon(surface, col, [(cx + 6, cy), (cx + 32, cy - 10 + flap), (cx + 14, cy + 10)])
        pygame.draw.polygon(surface, ICE_CYAN, [(cx - 6, cy), (cx - 32, cy - 10 + flap), (cx - 14, cy + 10)], 2)
        pygame.draw.polygon(surface, ICE_CYAN, [(cx + 6, cy), (cx + 32, cy - 10 + flap), (cx + 14, cy + 10)], 2)
        # Body + ice crest + sharp beak
        pygame.draw.ellipse(surface, col, (cx - 14, cy - 10, 28, 22))
        pygame.draw.polygon(surface, ICE_CYAN, [(cx - 5, cy - 10), (cx, cy - 20), (cx + 5, cy - 10)])
        pygame.draw.polygon(surface, GOLD, [(cx + edir * 12, cy - 2), (cx + edir * 22, cy + 2), (cx + edir * 12, cy + 5)])
        pygame.draw.circle(surface, RED, (cx + edir * 6, cy - 2), 2)

    elif etype == "geb":
        # Geb: Rippling water wave with reaching clawed liquid fingers!
        col = WHITE if flash else GEB_BLUE
        wave = int(math.sin(t_ms * 0.02) * 3)
        pygame.draw.ellipse(surface, col, (r.left, r.top + 4, r.width, r.height - 2))
        pygame.draw.ellipse(surface, BUBBLE_CYAN, (r.left, r.top + 4, r.width, r.height - 2), 2)
        # Water claws reaching forward
        for fi in (-5, 0, 5):
            pygame.draw.line(surface, BUBBLE_CYAN, (r.centerx + edir * 8, r.centery),
                             (r.centerx + edir * 24, r.top - 4 + fi + wave), 3)
        pygame.draw.circle(surface, WHITE, (r.centerx + edir * 4, r.top + 8), 2)

    elif etype == "yellow_temperance":
        # Yellow Temperance: Bubbling armored gel brute with glowing orange eyes & dripping slime blobs
        col = WHITE if flash else TEMP_YELLOW
        cx, ty = r.centerx, r.top
        pulse = int(math.sin(t_ms * 0.012) * 3)
        pygame.draw.rect(surface, col, (r.left - pulse // 2, ty + 8, r.width + pulse, r.height - 8), border_radius=14)
        pygame.draw.rect(surface, EXPLOSION_ORANGE, (r.left - pulse // 2, ty + 8, r.width + pulse, r.height - 8), 3, border_radius=14)
        # Bubbling slime lumps
        pygame.draw.circle(surface, col, (r.left + 8, ty + 14 + pulse), 8)
        pygame.draw.circle(surface, col, (r.right - 8, ty + 16 - pulse), 8)
        pygame.draw.circle(surface, col, (cx, ty + 6), 11)
        # Menacing eyes & grin
        pygame.draw.circle(surface, RED, (cx - 6, ty + 16), 3)
        pygame.draw.circle(surface, RED, (cx + 6, ty + 16), 3)
        pygame.draw.arc(surface, BLACK, (cx - 10, ty + 20, 20, 10), math.pi, 2 * math.pi, 2)

    elif etype == "highway_star":
        # Highway Star: Sleek purple/white checkered runner with speed lines
        col = WHITE if flash else HIGHWAY_PURPLE
        cx, ty = r.centerx, r.top
        # Speed lines behind
        for ly in (12, 26, 40):
            pygame.draw.line(surface, WHITE, (cx - edir * 14, ty + ly), (cx - edir * 30, ty + ly), 2)
        # Head + visor
        pygame.draw.circle(surface, col, (cx, ty + 10), 10)
        pygame.draw.circle(surface, WHITE, (cx, ty + 10), 10, 2)
        pygame.draw.rect(surface, GOLD, (cx - 6, ty + 8, 12, 4))
        # Checkered torso
        pygame.draw.polygon(surface, col, [(cx - 12, ty + 20), (cx + 12, ty + 20), (cx + 8, ty + 42), (cx - 8, ty + 42)])
        pygame.draw.rect(surface, WHITE, (cx - 8, ty + 24, 7, 7))
        pygame.draw.rect(surface, WHITE, (cx + 1, ty + 31, 7, 7))
        # Fast pumping legs
        pygame.draw.line(surface, WHITE, (cx - 4, ty + 42), (cx - 10 + walk_cyc * 2, r.bottom), 5)
        pygame.draw.line(surface, col, (cx + 4, ty + 42), (cx + 10 - walk_cyc * 2, r.bottom), 5)

    elif etype == "justice":
        # Justice: Billowing ghostly fog skull with golden crown & glowing red eyes
        cx, cy = r.centerx, r.centery + bob
        fog = pygame.Surface((84, 70), pygame.SRCALPHA)
        pygame.draw.circle(fog, (185, 195, 210, 140), (26, 38), 18)
        pygame.draw.circle(fog, (185, 195, 210, 140), (58, 38), 18)
        pygame.draw.circle(fog, (205, 215, 225, 175), (42, 32), 22)
        surface.blit(fog, (cx - 42, cy - 35))
        # Golden crown
        pygame.draw.polygon(surface, GOLD, [(cx - 14, cy - 14), (cx - 10, cy - 28), (cx - 4, cy - 18), (cx, cy - 30), (cx + 4, cy - 18), (cx + 10, cy - 28), (cx + 14, cy - 14)])
        pygame.draw.circle(surface, RED, (cx - 7, cy - 4), 4)
        pygame.draw.circle(surface, RED, (cx + 7, cy - 4), 4)
        pygame.draw.rect(surface, BLACK, (cx - 8, cy + 6, 16, 6), border_radius=2)

    elif etype == "zombie":
        # Justice's fog-puppet zombie
        col = WHITE if flash else (110, 145, 105)
        cx, ty = r.centerx, r.top
        pygame.draw.circle(surface, col, (cx, ty + 9), 8)
        pygame.draw.circle(surface, EMERALD_GREEN, (cx + edir * 3, ty + 8), 2)
        pygame.draw.rect(surface, (75, 95, 75), (cx - 8, ty + 17, 16, 18), border_radius=3)
        pygame.draw.line(surface, col, (cx, ty + 21), (cx + edir * 14, ty + 19), 3)  # Outstretched arm
        pygame.draw.line(surface, (60, 70, 60), (cx - 4, ty + 35), (cx - 5 + walk_cyc // 2, r.bottom), 4)
        pygame.draw.line(surface, (60, 70, 60), (cx + 4, ty + 35), (cx + 5 - walk_cyc // 2, r.bottom), 4)

    elif etype == "high_priestess":
        # High Priestess: Massive mineral tank monster with snapping jagged jaw & glowing eyes
        col = WHITE if flash else PRIESTESS_TEAL
        cx, ty = r.centerx, r.top
        jaw_open = 6 if (is_flashing_atk or enemy["dash_timer"] > 0) else 2
        pygame.draw.rect(surface, col, (r.left, ty + 4, r.width, r.height - 6), border_radius=12)
        pygame.draw.rect(surface, BLACK, (r.left, ty + 4, r.width, r.height - 6), 3, border_radius=12)
        # Mineral forehead ridge & eyes
        pygame.draw.polygon(surface, (45, 115, 105), [(r.left + 6, ty + 6), (cx, ty - 6), (r.right - 6, ty + 6)])
        pygame.draw.ellipse(surface, GOLD, (cx - 16, ty + 16, 10, 8))
        pygame.draw.ellipse(surface, GOLD, (cx + 6, ty + 16, 10, 8))
        pygame.draw.circle(surface, RED, (cx - 11, ty + 20), 3)
        pygame.draw.circle(surface, RED, (cx + 11, ty + 20), 3)
        # Snapping jagged teeth
        pygame.draw.rect(surface, BLACK, (r.left + 8, ty + 36, r.width - 16, 12 + jaw_open), border_radius=3)
        for ti in range(4):
            tx = r.left + 12 + ti * 11
            pygame.draw.polygon(surface, WHITE, [(tx, ty + 36), (tx + 5, ty + 43), (tx + 10, ty + 36)])
            pygame.draw.polygon(surface, WHITE, [(tx, ty + 48 + jaw_open), (tx + 5, ty + 41 + jaw_open), (tx + 10, ty + 48 + jaw_open)])

    elif etype == "white_album":
        # White Album (Ghiaccio): Ice-suit Stand with frosted helmet visor, shoulder spikes, skates & Gently Weep aura
        col = WHITE if flash else WHITE_ALBUM_ICE
        cx, ty = r.centerx, r.top
        if enemy["aura_timer"] > 0:
            # Swirling Gently Weep frost shield
            aura = pygame.Surface((92, 92), pygame.SRCALPHA)
            pygame.draw.circle(aura, (160, 240, 255, 70), (46, 46), 42)
            surface.blit(aura, (cx - 46, r.centery - 46))
            pygame.draw.circle(surface, ICE_CYAN, r.center, 40, 3)
        # Helmet + blue ice visor + twin frosted ears
        pygame.draw.polygon(surface, ICE_CYAN, [(cx - 10, ty + 4), (cx - 13, ty - 8), (cx - 4, ty + 2)])
        pygame.draw.polygon(surface, ICE_CYAN, [(cx + 10, ty + 4), (cx + 13, ty - 8), (cx + 4, ty + 2)])
        pygame.draw.circle(surface, col, (cx, ty + 11), 11)
        pygame.draw.circle(surface, TH_BLUE, (cx, ty + 11), 11, 2)
        pygame.draw.rect(surface, TH_BLUE, (cx - 8 + edir * 2, ty + 8, 14, 5), border_radius=2)
        # Ice-plated torso & shoulder crystals
        pygame.draw.polygon(surface, col, [(cx - 15, ty + 22), (cx + 15, ty + 22), (cx + 10, ty + 45), (cx - 10, ty + 45)])
        pygame.draw.polygon(surface, TH_BLUE, [(cx - 15, ty + 22), (cx + 15, ty + 22), (cx + 10, ty + 45), (cx - 10, ty + 45)], 2)
        pygame.draw.polygon(surface, ICE_CYAN, [(cx - 20, ty + 18), (cx - 12, ty + 24), (cx - 15, ty + 30)])
        pygame.draw.polygon(surface, ICE_CYAN, [(cx + 20, ty + 18), (cx + 12, ty + 24), (cx + 15, ty + 30)])
        # Skating blades
        pygame.draw.line(surface, col, (cx - 6, ty + 45), (cx - 8 + walk_cyc, r.bottom - 3), 5)
        pygame.draw.line(surface, col, (cx + 6, ty + 45), (cx + 8 - walk_cyc, r.bottom - 3), 5)
        pygame.draw.line(surface, TH_BLUE, (cx - 14, r.bottom), (cx + 14, r.bottom), 3)

    elif etype == "man_in_the_mirror":
        # Man in the Mirror (Illuso Boss): Diamond mirror armor, purple aura, golden visor eyes & orbiting mirror shards!
        col = WHITE if flash else MIRROR_SILVER
        cx, ty = r.centerx, r.top + bob // 2
        aura = pygame.Surface((86, 94), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (165, 90, 235, 80), (6, 4, 74, 86))
        surface.blit(aura, (cx - 43, ty - 12))
        # Orbiting reflective mirror shards
        for si in range(3):
            ang = t_ms * 0.005 + si * 2.1
            sx = cx + int(math.cos(ang) * 32)
            sy = r.centery + int(math.sin(ang) * 18)
            pygame.draw.polygon(surface, WHITE, [(sx, sy - 6), (sx + 5, sy), (sx, sy + 6), (sx - 5, sy)])
            pygame.draw.polygon(surface, CREAM_VIOLET, [(sx, sy - 6), (sx + 5, sy), (sx, sy + 6), (sx - 5, sy)], 1)
        # Head with purple crest & golden eyes
        pygame.draw.polygon(surface, CREAM_VIOLET, [(cx - 11, ty + 6), (cx, ty - 9), (cx + 11, ty + 6)])
        pygame.draw.circle(surface, col, (cx, ty + 12), 12)
        pygame.draw.circle(surface, CREAM_VIOLET, (cx, ty + 12), 12, 2)
        pygame.draw.circle(surface, GOLD, (cx - 5, ty + 11), 3)
        pygame.draw.circle(surface, GOLD, (cx + 5, ty + 11), 3)
        # Faceted mirror torso + purple sash
        pygame.draw.polygon(surface, col, [(cx - 17, ty + 24), (cx + 17, ty + 24), (cx + 11, ty + 50), (cx - 11, ty + 50)])
        pygame.draw.polygon(surface, CREAM_VIOLET, [(cx - 17, ty + 24), (cx + 17, ty + 24), (cx + 11, ty + 50), (cx - 11, ty + 50)], 2)
        pygame.draw.line(surface, CREAM_VIOLET, (cx - 12, ty + 26), (cx + 10, ty + 48), 5)
        pygame.draw.line(surface, col, (cx - 6, ty + 50), (cx - 8, r.bottom), 6)
        pygame.draw.line(surface, col, (cx + 6, ty + 50), (cx + 8, r.bottom), 6)

    if enemy["burn_timer"] > 0:
        f_off = (t_ms // 70) % 4
        pygame.draw.circle(surface, FIRE_RED, (r.centerx, r.top - f_off), 8)
        pygame.draw.circle(surface, GOLD, (r.centerx, r.top - f_off), 4)

    if is_flashing_atk:
        flash_col = RED if (enemy["telegraph_timer"] // 4) % 2 == 0 else GOLD
        pygame.draw.circle(surface, flash_col, (r.centerx, r.top - 36), 11)
        bang = small_font.render("!", True, WHITE)
        surface.blit(bang, (r.centerx - bang.get_width() // 2, r.top - 46))

    if enemy["stun_timer"] > 15:
        st_x = int(math.sin(t_ms * 0.015) * 6)
        pygame.draw.circle(surface, GOLD, (r.centerx - 10 + st_x, r.top - 24), 4)
        pygame.draw.circle(surface, GOLD, (r.centerx + 10 - st_x, r.top - 24), 4)

    bar_w = max(38, r.width)
    bar_x = r.centerx - bar_w // 2
    bar_y = r.top - 18
    pygame.draw.rect(surface, HP_RED, (bar_x, bar_y, bar_w, 6))
    pygame.draw.rect(surface, HP_GREEN, (bar_x, bar_y, int(bar_w * max(0.0, enemy["hp"] / enemy["max_hp"])), 6))
    pygame.draw.rect(surface, BLACK, (bar_x, bar_y, bar_w, 6), 1)
    if enemy["max_guard"] > 0:
        pygame.draw.rect(surface, (45, 45, 55), (bar_x, bar_y + 7, bar_w, 4))
        pygame.draw.rect(surface, POSTURE_GOLD, (bar_x, bar_y + 7, int(bar_w * max(0.0, enemy["guard"] / enemy["max_guard"])), 4))
    if is_executable(enemy):
        pulse = (t_ms // 160) % 2 == 0
        p_col = RED if pulse else GOLD
        ex_lbl = sfx_font.render("[X] EXECUTE!", True, p_col)
        surface.blit(ex_lbl, (r.centerx - ex_lbl.get_width() // 2, bar_y - 24))


def draw_heart(surface, x, y, filled):
    col = HP_RED if filled else (120, 120, 130)
    pygame.draw.circle(surface, col, (x - 5, y), 6)
    pygame.draw.circle(surface, col, (x + 5, y), 6)
    pygame.draw.polygon(surface, col, [(x - 11, y + 2), (x + 11, y + 2), (x, y + 14)])


# ---------- Main Gameplay Loop ----------


def show_pause_menu():
    options = ["Resume", "End Run"]
    selected = 0
    audio.set_paused(True)
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                audio.set_paused(False)
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    audio.set_paused(False)
                    return "resume"
                elif event.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(options)
                    audio.play("menu_move")
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(options)
                    audio.play("menu_move")
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    audio.play("menu_select")
                    if selected == 0:
                        audio.set_paused(False)
                        return "resume"
                    else:
                        audio.set_paused(False)
                        return "end"

        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 15, 30, 190))
        screen.blit(overlay, (0, 0))
        title = big_font.render("PAUSED", True, GOLD)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 120))
        for i, opt in enumerate(options):
            y = 240 + i * 65
            txt = font.render(opt, True, HIGHLIGHT if i == selected else WHITE)
            x = WIDTH // 2 - txt.get_width() // 2
            if i == selected:
                pygame.draw.rect(screen, HIGHLIGHT,
                                 (x - 40, y, txt.get_width() + 80,
                                  txt.get_height() + 10), 2, border_radius=8)
                screen.blit(font.render(">", True, GOLD), (x - 35, y + 2))
            screen.blit(txt, (x, y + 2))
        hint = small_font.render("ESC / P to resume   -   ENTER to confirm", True, WHITE)
        screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 55))
        pygame.display.flip()
        clock.tick(60)

def run_game(match_time, partner_id):
    state = reset_game(match_time, partner_id)
    audio.start_bgm("main")
    prev_ult_ready = False

    while True:
        dt = clock.tick(60) / 1000.0
        partner = active_partner(state)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                audio.stop_bgm()
                return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    audio.toggle_mute()
                    trigger_status(state, "AUDIO: MUTED [M]" if audio.muted else "AUDIO: ON [M]")
                if state["game_over"]:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE, pygame.K_r):
                        audio.stop_bgm()
                        return state["score"]
                else:
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        p_act = show_pause_menu()
                        if p_act == "quit":
                            audio.stop_bgm()
                            return None
                        elif p_act == "end":
                            audio.stop_bgm()
                            return state["score"]

                    if state["stagger_timer"] == 0:
                        # Jump with Coyote Time!
                        if event.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w) and (state["on_ground"] or state["coyote_timer"] > 0):
                            jump = BASE_JUMP_STRENGTH
                            if state["metal_timer"] > 0:
                                jump *= 0.65
                            if state["cheap_trick_timer"] > 0:
                                jump *= 0.55
                            state["vel_y"] = jump
                            state["on_ground"] = False
                            state["coyote_timer"] = 0
                            state["jump_hold_timer"] = 1
                            state["stand_leap_used"] = False
                            audio.play("jump")

                        # Stand Dash [V]
                        if event.key == pygame.K_v and state["dash_cd"] == 0 and state["stand_energy"] >= 15:
                            state["stand_energy"] -= 15
                            state["dash_timer"] = 14 if partner == "joseph" else 10
                            state["dash_cd"] = 32
                            state["dash_dir"] = state["facing"]
                            audio.play("dash")
                            if partner == "joseph":
                                # Joseph's Hermit Purple vines pull nearby coins & hearts on Dash!
                                for c in state["coins"][:]:
                                    if abs(c.centerx - state["player"].centerx) < 220:
                                        state["score"] += 10
                                        state["coins"].remove(c)
                                for h in state["hearts"][:]:
                                    if abs(h.centerx - state["player"].centerx) < 220:
                                        state["hp"] = min(state["max_hp"], state["hp"] + 1)
                                        state["hearts"].remove(h)

                        if event.key == pygame.K_q:
                            activate_stored_stand(state)

                        if event.key == pygame.K_t:
                            if state["ult_charge"] >= state["max_ult_charge"]:
                                state["ult_charge"] = 0.0
                                state["time_stop_timer"] = 210
                                add_shake(state, 8, 15)
                                audio.play("time_stop")
                                audio.set_time_stop(True)
                                if partner == "kakyoin":
                                    # Lay 20-Meter Emerald Barrier webs!
                                    cx = state["player"].centerx
                                    state["kakyoin_webs"] = [
                                        {"rect": pygame.Rect(cx + off, GROUND_Y - 120, 40, 120), "timer": 420}
                                        for off in (-180, -60, 60, 180)
                                    ]
                                    trigger_status(state, "ULT [T]: TIME STOP + 20-METER EMERALD BARRIER!")
                                else:
                                    trigger_status(state, "ULTIMATE [T]: ZA WARUDO! 3.5s Time Stop + Bonus DMG!")
                            else:
                                trigger_status(state, f"Ultimate charging... ({int(state['ult_charge'])}%)")

                        if event.key == pygame.K_c and partner != "kakyoin":
                            if state["star_finger_timer"] == 0 and state["stand_energy"] >= 30:
                                state["stand_energy"] -= 30
                                state["star_finger_timer"] = 14
                                state["star_finger_hit_ids"] = set()
                                audio.play("star_finger")
                            elif state["stand_energy"] < 30:
                                trigger_status(state, "Need 30 Stand Energy!")

                        if event.key == pygame.K_x and state["exec_anim"] is None:
                            ex_target = find_executable_target(state)
                            if ex_target is not None:
                                edir = 1 if ex_target["rect"].centerx >= state["player"].centerx else -1
                                state["facing"] = edir
                                state["blocking"] = False
                                state["heavy_charging"] = False
                                state["heavy_charge"] = 0.0
                                state["barrage_active"] = False
                                # Snap cleanly in front of target for head-height hook punch
                                state["player"].centerx = ex_target["rect"].centerx - edir * 56
                                state["player"].bottom = min(GROUND_Y, ex_target["rect"].bottom)
                                state["player_y"] = float(state["player"].y)
                                state["vel_y"] = 0.0
                                state["invincible_timer"] = max(state["invincible_timer"], 45)
                                ex_target["stun_timer"] = max(ex_target["stun_timer"], 30)
                                head_pos = (ex_target["rect"].centerx, ex_target["rect"].top + 12)
                                state["exec_anim"] = {
                                    "target": ex_target,
                                    "timer": 26,
                                    "impact_done": False,
                                    "dir": edir,
                                    "head_pos": head_pos,
                                }
                                audio.play("dash")

                        if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                            if state["stand_energy"] >= 6:
                                state["blocking"] = True
                                state["parry_window"] = 20 if partner == "polnareff" else 14

            if event.type == pygame.KEYUP:
                if event.key == pygame.K_x and state["heavy_charging"]:
                    if state["heavy_charge"] >= 35:
                        state["heavy_release_timer"] = 14
                        state["heavy_hit_ids"] = set()
                        audio.play("heavy_ora")
                        state["stand_energy"] = max(0.0, state["stand_energy"] - 25.0)
                        if partner == "avdol":
                            state["player_projectiles"].append({"kind": "fire_wave", "rect": pygame.Rect(state["player"].centerx, state["player"].top + 10, 32, 42), "vx": state["facing"] * 9.0, "vy": 0.0})
                    state["heavy_charging"] = False
                    state["heavy_charge"] = 0.0

        # Hit-stop freeze frame for juicy combat feel!
        if state["hitstop_timer"] > 0:
            state["hitstop_timer"] -= 1
            continue

        if state["shake_timer"] > 0:
            state["shake_timer"] -= 1
            if state["shake_timer"] == 0:
                state["shake_mag"] = 0

        if not state["game_over"]:
            player = state["player"]
            keys = pygame.key.get_pressed()

            if state["dash_cd"] > 0:
                state["dash_cd"] -= 1
            if state["emerald_cd"] > 0:
                state["emerald_cd"] -= 1

            # Hold Space right after jumping -> Stand Leap (Stand slams ground for super jump!)
            if state["jump_hold_timer"] > 0:
                if keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]:
                    state["jump_hold_timer"] += 1
                    if state["jump_hold_timer"] == 8 and not state["stand_leap_used"] and state["stand_energy"] >= 18:
                        state["stand_leap_used"] = True
                        state["stand_energy"] -= 18
                        state["vel_y"] = -19.8
                        state["stand_leap_fx"] = [player.centerx, GROUND_Y, 16, partner == "avdol"]
                        audio.play("stand_leap")
                        add_shake(state, 4, 7)
                        if partner == "avdol":
                            state["fire_rings"].append({"rect": pygame.Rect(player.centerx - 70, GROUND_Y - 24, 140, 24), "timer": 35})
                        elif partner == "joseph":
                            for c in state["coins"][:]:
                                if abs(c.centerx - player.centerx) < 200:
                                    state["score"] += 10
                                    state["coins"].remove(c)
                else:
                    state["jump_hold_timer"] = 0

            # Active Execution Animation (Player is completely invulnerable!)
            if state["exec_anim"] is not None:
                ea = state["exec_anim"]
                ea["timer"] -= 1
                state["blocking"] = False
                state["heavy_charging"] = False
                state["heavy_charge"] = 0.0
                state["barrage_active"] = False
                target = ea["target"]
                if target is not None and not ea["impact_done"]:
                    target["stun_timer"] = max(target["stun_timer"], 20)
                    ea["head_pos"] = (target["rect"].centerx, target["rect"].top + 12)
                if ea["timer"] == 15 and not ea["impact_done"]:
                    ea["impact_done"] = True
                    audio.play("execution")
                    add_hitstop(state, 7)
                    add_shake(state, 11, 16)
                    if target is not None:
                        tx, ty = target["rect"].centerx, target["rect"].centery
                        state["impact_flashes"].append([tx, target["rect"].top + 12, 12])
                        if target["type"] == "man_in_the_mirror":
                            target["hp"] = 0
                            exit_mirror_dimension(state)
                        else:
                            target["hp"] = 0
                            if target in state["enemies"]:
                                state["enemies"].remove(target)
                            state["combo"] += 1
                            add_style(state, 28.0, move_name="EXECUTION")
                            add_points(state, 35)
                            state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 35.0)
                            state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 22.0)
                            spawn_dropped_coins(state, tx, ty, 5)
                            # Guaranteed Heart reward for Execution!
                            state["hearts"].append(pygame.Rect(int(tx - 10), min(GROUND_Y - 24, int(ty - 10)), 22, 22))
                            add_float_text(state, tx, target["rect"].top - 20, "EXECUTION!!", GOLD)
                            add_float_text(state, tx, target["rect"].top - 4, "+HEART!", HP_GREEN)
                            trigger_status(state, f"EXECUTION! Crushed {target['type'].replace('_boss', '').replace('_', ' ').upper()}! (+Heart, +35 Energy, +22% ULT)")
                if ea["timer"] <= 0:
                    state["exec_anim"] = None
                    state["invincible_timer"] = max(state["invincible_timer"], 20)

            if state["stagger_timer"] > 0 or state["exec_anim"] is not None:
                if state["stagger_timer"] > 0:
                    state["stagger_timer"] -= 1
                state["blocking"] = False
                state["heavy_charging"] = False
                state["barrage_active"] = False
            else:
                # Hold Shift = Continuous Block
                if (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and state["stand_energy"] >= 2:
                    state["blocking"] = True
                    drain = 9.0 if partner == "iggy" else 16.0
                    state["stand_energy"] = max(0.0, state["stand_energy"] - drain * dt)
                else:
                    state["blocking"] = False

                if state["parry_window"] > 0:
                    state["parry_window"] -= 1

                # Kakyoin Hold C = Emerald Splash!
                if partner == "kakyoin" and keys[pygame.K_c] and state["emerald_cd"] == 0 and state["stand_energy"] >= 12:
                    state["stand_energy"] -= 12
                    state["emerald_cd"] = 14
                    audio.play("emerald")
                    for vy in (-3.2, -1.6, 0.0, 1.4):
                        state["player_projectiles"].append({
                            "kind": "emerald",
                            "rect": pygame.Rect(player.centerx, player.centery - 6, 14, 10),
                            "vx": state["facing"] * 9.5, "vy": vy,
                        })

                # Hold X = Charge Heavy Armor ORA
                if keys[pygame.K_x] and not state["blocking"] and state["stand_energy"] >= 15 and state["heavy_release_timer"] == 0:
                    state["heavy_charging"] = True
                    state["heavy_charge"] = min(100.0, state["heavy_charge"] + 135.0 * dt)
                    if state["heavy_charge"] >= 100.0:
                        state["heavy_charging"] = False
                        state["heavy_charge"] = 0.0
                        state["heavy_release_timer"] = 16
                        state["heavy_hit_ids"] = set()
                        audio.play("heavy_ora")
                        state["stand_energy"] = max(0.0, state["stand_energy"] - 25.0)
                        if partner == "avdol":
                            state["player_projectiles"].append({"kind": "fire_wave", "rect": pygame.Rect(player.centerx, player.top + 10, 32, 42), "vx": state["facing"] * 9.0, "vy": 0.0})
                elif not keys[pygame.K_x]:
                    state["heavy_charging"] = False
                    state["heavy_charge"] = 0.0

                # Stand Barrage (Polnareff = faster, longer, cheaper!)
                if (keys[pygame.K_e] or keys[pygame.K_f]) and not state["blocking"] and not state["heavy_charging"] and state["stand_energy"] >= 4:
                    state["barrage_active"] = True
                    drain = 34.0 if partner == "polnareff" else 48.0
                    state["stand_energy"] = max(0.0, state["stand_energy"] - drain * dt)
                    state["barrage_tick"] += 1
                else:
                    state["barrage_active"] = False
                    state["barrage_tick"] = 0

            # Style Meter decay & No-damage streak bonus
            state["no_dmg_timer"] += dt
            if state["no_dmg_timer"] >= 5.0 and state["style_meter"] > 0:
                state["style_meter"] = min(100.0, state["style_meter"] + 1.8 * dt)
            if state["style_decay_timer"] > 0:
                state["style_decay_timer"] -= 1
            elif state["style_meter"] > 0:
                state["style_meter"] = max(0.0, state["style_meter"] - 7.5 * dt)

            style_rank = get_style_info(state["style_meter"])[1]
            regen_bonus = 1.45 if style_rank in ("BIZARRE!", "GOLDEN WIND!") else 1.0
            if not state["barrage_active"] and not state["blocking"]:
                state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 11.0 * regen_bonus * dt)
                state["posture"] = min(state["max_posture"], state["posture"] + 16.0 * regen_bonus * dt)
            if state["time_stop_timer"] == 0 and not state["in_mirror_dim"]:
                state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 4.0 * regen_bonus * dt)
            if state["ult_charge"] >= 100.0 and not prev_ult_ready:
                prev_ult_ready = True
                audio.play("ult_ready")
            elif state["ult_charge"] < 100.0:
                prev_ult_ready = False

            if state["invincible_timer"] > 0:
                state["invincible_timer"] -= 1
            if state["star_finger_timer"] > 0:
                state["star_finger_timer"] -= 1
            if state["heavy_release_timer"] > 0:
                state["heavy_release_timer"] -= 1

            # Match timer pauses during Time Stop OR Mirror Dimension 1v1!
            if state["time_stop_timer"] > 0:
                state["time_stop_timer"] -= 1
                if state["time_stop_timer"] == 0:
                    audio.set_time_stop(False)
            elif not state["in_mirror_dim"]:
                if state["endless"]:
                    state["time_elapsed"] += dt
                else:
                    state["time_left"] -= dt
                    if state["time_left"] <= 0:
                        state["time_left"] = 0
                        state["game_over"] = True
                        state["game_over_reason"] = "TIME'S UP!"

            # Movement & Ice Slip
            move_speed = BASE_MOVE_SPEED
            gravity = BASE_GRAVITY
            player.width = PLAYER_WIDTH

            if partner == "iggy" and state["stand_leap_used"] and state["vel_y"] > 0:
                gravity = 0.25  # Iggy sand gliding!
            if state["blocking"] or state["heavy_charging"]:
                move_speed *= 0.45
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
                move_speed = max(1.6, move_speed - min(2.8, (state["score"] / 100.0) * 1.5))

            on_ice = any(player.colliderect(iz["rect"]) for iz in state["ice_zones"])
            if on_ice:
                move_speed *= 1.35

            if state["dash_timer"] > 0:
                state["dash_timer"] -= 1
                if state["dash_timer"] % 2 == 0:
                    state["dash_trails"].append([player.x, player.y, player.width, player.height, 10])
                player.x += state["dash_dir"] * 12.5
            elif state["stagger_timer"] == 0 and state["exec_anim"] is None:
                if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                    player.x -= move_speed
                    state["facing"] = -1
                if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                    player.x += move_speed
                    state["facing"] = 1

            if state["in_mirror_dim"]:
                player.left = max(20, player.left)
                player.right = min(WIDTH - 20, player.right)
            else:
                min_x = max(0, int(state["camera_x"]))
                if player.left < min_x:
                    player.left = min_x

            prev_bottom = player.bottom
            was_on_ground = state["on_ground"]
            state["vel_y"] += gravity
            state["player_y"] += state["vel_y"]
            player.y = round(state["player_y"])
            state["on_ground"] = False

            if not state["in_mirror_dim"] and state["vel_y"] >= 0:
                for plat in state["platforms"]:
                    if player.colliderect(plat) and prev_bottom <= plat.top + 10:
                        player.bottom = plat.top
                        state["player_y"] = float(player.y)
                        state["vel_y"] = 0.0
                        state["on_ground"] = True
                        state["stand_leap_used"] = False
                        break

            if player.bottom >= GROUND_Y:
                player.bottom = GROUND_Y
                state["player_y"] = float(player.y)
                state["vel_y"] = 0.0
                state["on_ground"] = True
                state["stand_leap_used"] = False

            # Coyote time grace frames
            if state["on_ground"]:
                state["coyote_timer"] = 7
            elif was_on_ground and state["vel_y"] >= 0:
                state["coyote_timer"] = 7
            elif state["coyote_timer"] > 0:
                state["coyote_timer"] -= 1

            lunging = state["barrage_active"] or state["star_finger_timer"] > 0 or state["heavy_release_timer"] > 0 or (state["exec_anim"] is not None and state["exec_anim"]["timer"] <= 15)
            target_sx = player.centerx + (state["facing"] * 28 if lunging else -state["facing"] * 38)
            target_sy = player.centery - 14
            state["stand_pos"][0] += (target_sx - state["stand_pos"][0]) * 0.22
            state["stand_pos"][1] += (target_sy - state["stand_pos"][1]) * 0.22

            if not state["in_mirror_dim"]:
                target_cam_x = max(state["camera_x"], player.centerx - WIDTH // 3)
                state["camera_x"] += (target_cam_x - state["camera_x"]) * 0.15
                while state["world_end_x"] < state["camera_x"] + WIDTH + CHUNK_WIDTH:
                    generate_chunk(state)
                cleanup_x = state["camera_x"] - 320
                state["platforms"] = [p for p in state["platforms"] if p.right > cleanup_x]
                state["coins"] = [c for c in state["coins"] if c.right > cleanup_x]
                state["hearts"] = [h for h in state["hearts"] if h.right > cleanup_x]
                state["stand_coins"] = [sc for sc in state["stand_coins"] if sc["rect"].right > cleanup_x]
                state["enemies"] = [e for e in state["enemies"] if e["rect"].right > cleanup_x]
                if state["mirror_portal"] is not None and state["mirror_portal"].right < cleanup_x:
                    state["mirror_portal"] = None
                if state["mirror_portal"] is not None and player.colliderect(state["mirror_portal"]):
                    enter_mirror_dimension(state)
                    continue

            ts_bonus = 1 if state["time_stop_timer"] > 0 else 0

            # Active Hitboxes
            barrage_hitbox = None
            b_interval = 5 if partner == "polnareff" else 8
            b_reach = 105 if partner == "polnareff" else 82
            if state["barrage_active"] and state["barrage_tick"] % b_interval == 1:
                audio.play("ora")
                barrage_hitbox = pygame.Rect(player.right if state["facing"] == 1 else player.left - b_reach, player.top - 10, b_reach, player.height + 20)

            heavy_hitbox = None
            if state["heavy_release_timer"] > 0:
                heavy_hitbox = pygame.Rect(player.right if state["facing"] == 1 else player.left - 96, player.top - 15, 96, player.height + 30)

            finger_hitbox = None
            if state["star_finger_timer"] > 0:
                finger_hitbox = pygame.Rect(player.right if state["facing"] == 1 else player.left - 195, player.centery - 18, 195, 28)

            shield_hitbox = None
            if state["blocking"]:
                shield_hitbox = pygame.Rect(player.centerx + state["facing"] * 28 - 34, player.centery - 36, 68, 72)

            active_enemies = [state["mirror_boss"]] if (state["in_mirror_dim"] and state["mirror_boss"]) else state["enemies"]

            # Update Fire Rings (Avdol Stand Leap) & Kakyoin Webs
            for fr in state["fire_rings"][:]:
                fr["timer"] -= 1
                if fr["timer"] <= 0:
                    state["fire_rings"].remove(fr)
                    continue
                if fr["timer"] == 30:
                    for enemy in active_enemies[:]:
                        if enemy["rect"].colliderect(fr["rect"]):
                            hit_enemy(state, enemy, 2, 0, "FIRE LEAP", is_fire=True)

            for web in state["kakyoin_webs"][:]:
                if state["time_stop_timer"] == 0:
                    web["timer"] -= 1
                    for enemy in active_enemies[:]:
                        if enemy["rect"].colliderect(web["rect"]) and enemy["stun_timer"] == 0:
                            enemy["stun_timer"] = 90
                            hit_enemy(state, enemy, 2, 0, "20M BARRIER")
                if web["timer"] <= 0:
                    state["kakyoin_webs"].remove(web)

            for iz in state["ice_zones"][:]:
                iz["timer"] -= 1
                if iz["timer"] <= 0:
                    state["ice_zones"].remove(iz)

            # Player Projectiles (Bombs, Emerald Splash, Fire Wave)
            for pp in state["player_projectiles"][:]:
                pp["rect"].x += pp["vx"]
                if pp["kind"] == "kq_player_bomb":
                    pp["vy"] += 0.35
                pp["rect"].y += pp["vy"]

                removed = False
                for enemy in active_enemies[:]:
                    if pp["rect"].colliderect(enemy["rect"]):
                        # White Album Gently Weep reflects ranged projectiles (except Avdol fire!)
                        if enemy["type"] == "white_album" and enemy["aura_timer"] > 0 and pp["kind"] != "fire_wave":
                            pp["vx"] = -pp["vx"]
                            add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 16, "GENTLY WEEP!", ICE_CYAN)
                            continue
                        if pp["kind"] == "kq_player_bomb":
                            bx, by = pp["rect"].center
                            state["explosion"] = [(bx, by), 15, 18]
                            add_shake(state, 7, 12)
                            audio.play("explosion")
                            for e2 in active_enemies[:]:
                                if math.hypot(e2["rect"].centerx - bx, e2["rect"].centery - by) < 130:
                                    hit_enemy(state, e2, 4, state["facing"], "KILLER QUEEN BOMB", guard_dmg=80, is_heavy=True)
                        elif pp["kind"] == "emerald":
                            hit_enemy(state, enemy, 1 + ts_bonus, 0, "EMERALD SPLASH", guard_dmg=15)
                        elif pp["kind"] == "fire_wave":
                            hit_enemy(state, enemy, 3, state["facing"], "CROSSFIRE HURRICANE", guard_dmg=80, is_heavy=True, is_fire=True)
                        state["player_projectiles"].remove(pp)
                        removed = True
                        break
                if removed:
                    continue
                if (pp["kind"] == "kq_player_bomb" and pp["rect"].bottom >= GROUND_Y) or abs(pp["rect"].centerx - player.centerx) > 550:
                    if pp["kind"] == "kq_player_bomb" and pp["rect"].bottom >= GROUND_Y:
                        state["explosion"] = [pp["rect"].center, 15, 18]
                    state["player_projectiles"].remove(pp)

            # Update Enemies & Boss AI
            for enemy in active_enemies[:]:
                if enemy["hit_flash"] > 0:
                    enemy["hit_flash"] -= 1
                if enemy["aura_timer"] > 0:
                    enemy["aura_timer"] -= 1
                if enemy["poke_timer"] > 0:
                    enemy["poke_timer"] -= 1
                if enemy["burn_timer"] > 0:
                    enemy["burn_timer"] -= 1
                    if enemy["burn_timer"] % 55 == 0:
                        if hit_enemy(state, enemy, 1, 0, "BURN"):
                            continue
                if enemy["stun_timer"] > 0:
                    enemy["stun_timer"] -= 1
                    if enemy["stun_timer"] == 0 and enemy["max_guard"] > 0:
                        enemy["guard"] = enemy["max_guard"]

                if state["time_stop_timer"] == 0 and enemy["stun_timer"] == 0:
                    dist_x = player.centerx - enemy["rect"].centerx
                    sm, cm = enemy["speed_mult"], enemy["cd_mult"]
                    etype = enemy["type"]
                    joseph_bonus = 7 if partner == "joseph" else 0

                    if enemy["telegraph_timer"] > 0:
                        enemy["telegraph_timer"] -= 1
                        if enemy["telegraph_timer"] == 0:
                            enemy["dash_timer"] = 26 if etype in ("cream", "white_album") else 18
                            dash_spd = 10.5 if etype in ("cream", "white_album") else 9.0
                            enemy["dash_vx"] = enemy["telegraph_dir"] * dash_spd
                    elif enemy["dash_timer"] > 0:
                        enemy["dash_timer"] -= 1
                        enemy["rect"].x += enemy["dash_vx"]
                        if etype == "white_album" and enemy["dash_timer"] % 6 == 0:
                            state["ice_zones"].append({"rect": pygame.Rect(enemy["rect"].centerx - 20, GROUND_Y - 6, 40, 6), "timer": 240})
                        if shield_hitbox is not None and shield_hitbox.colliderect(enemy["rect"]):
                            if state["parry_window"] > 0:
                                enemy["dash_timer"] = 0
                                enemy["stun_timer"] = 160
                                enemy["guard"] = 0
                                add_hitstop(state, 5)
                                add_shake(state, 6, 10)
                                audio.play("parry")
                                state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 30)
                                state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 20.0)
                                c_dmg = 4 if partner == "polnareff" else 2
                                add_style(state, 22.0, move_name="PERFECT_PARRY")
                                add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 26, "CHARIOT COUNTER!" if partner == "polnareff" else "PARRY!", GOLD)
                                hit_enemy(state, enemy, c_dmg, -enemy["telegraph_dir"], "PERFECT PARRY")
                                continue
                            else:
                                enemy["dash_timer"] = 0
                                damage_player(state, f"{etype.upper()} Flashing Attack", posture_dmg=50.0, is_flashing=True)
                                continue
                    else:
                        if etype in ("bad_company", "pet_shop", "justice"):
                            enemy["rect"].x += enemy["vx"]
                            if enemy["rect"].x <= enemy["min_x"] or enemy["rect"].x >= enemy["max_x"]:
                                enemy["vx"] *= -1
                            if etype == "pet_shop" and abs(dist_x) < 360:
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0:
                                    enemy["shoot_timer"] = int(95 * cm)
                                    state["projectiles"].append({"kind": "icicle", "rect": pygame.Rect(enemy["rect"].centerx - 6, enemy["rect"].bottom, 12, 22), "vx": 0.0, "vy": 5.5 * sm, "reflected": False})
                            elif etype == "justice" and abs(dist_x) < 420:
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0 and len(state["enemies"]) < 10:
                                    enemy["shoot_timer"] = int(190 * cm)
                                    state["enemies"].append(make_enemy("zombie", enemy["rect"].centerx, GROUND_Y - 44, 1, 0, sm, cm))
                        elif etype in ("sheer_heart_attack", "zombie", "yellow_temperance", "highway_star"):
                            if abs(dist_x) < 480:
                                spd = 2.8 if etype == "highway_star" else (1.5 if etype == "yellow_temperance" else 1.7)
                                enemy["rect"].x += (1 if dist_x > 0 else -1) * (spd * sm)
                        elif etype == "stray_cat":
                            if abs(dist_x) < 480:
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0:
                                    enemy["shoot_timer"] = int(130 * cm)
                                    state["projectiles"].append({"kind": "bubble", "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].top + 10, 18, 18), "vx": (1 if dist_x > 0 else -1) * 4.2 * sm, "vy": 0.0, "reflected": False})
                        elif etype == "rhcp":
                            if abs(dist_x) < 520:
                                if abs(dist_x) > 125:
                                    enemy["rect"].x += (1 if dist_x > 0 else -1) * (2.9 * sm)
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0:
                                    enemy["shoot_timer"] = int(95 * cm)
                                    state["projectiles"].append({"kind": "lightning", "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].centery - 6, 26, 10), "vx": (1 if dist_x > 0 else -1) * 6.8 * sm, "vy": 0.0, "reflected": False})
                        elif etype == "killer_queen_boss":
                            if abs(dist_x) < 540:
                                if abs(dist_x) > 160:
                                    enemy["rect"].x += (1 if dist_x > 0 else -1) * (1.5 * sm)
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0:
                                    enemy["shoot_timer"] = int(115 * cm)
                                    state["projectiles"].append({"kind": "kq_bomb", "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].top + 14, 20, 20), "vx": (1 if dist_x > 0 else -1) * 5.0 * sm, "vy": -4.6, "reflected": False})
                        elif etype in ("anubis", "geb", "high_priestess", "white_album"):
                            enemy["telegraph_dir"] = 1 if dist_x > 0 else -1
                            if abs(dist_x) < 480:
                                approach_dist = 130 if etype != "geb" else 90
                                if abs(dist_x) > approach_dist:
                                    spd = 3.2 if etype in ("geb", "white_album") else (1.3 if etype == "high_priestess" else 2.6)
                                    enemy["rect"].x += enemy["telegraph_dir"] * (spd * sm)
                                else:
                                    enemy["attack_cd"] -= 1
                                    if enemy["attack_cd"] <= 0:
                                        if etype == "white_album" and random.random() < 0.35:
                                            enemy["aura_timer"] = 180
                                        enemy["telegraph_timer"] = 28 + joseph_bonus
                                        enemy["attack_cd"] = int(90 * cm)
                        elif etype == "silver_chariot":
                            enemy["telegraph_dir"] = 1 if dist_x > 0 else -1
                            if abs(dist_x) < 480:
                                if abs(dist_x) > 95:
                                    enemy["rect"].x += enemy["telegraph_dir"] * (2.7 * sm)
                                else:
                                    enemy["attack_cd"] -= 1
                                    if enemy["attack_cd"] <= 0:
                                        if random.random() < 0.45:
                                            enemy["telegraph_timer"] = 26 + joseph_bonus
                                            enemy["attack_cd"] = int(85 * cm)
                                        else:
                                            enemy["poke_timer"] = 12
                                            enemy["attack_cd"] = int(55 * cm)
                                            if abs(dist_x) < 88:
                                                damage_player(state, "Silver Chariot Rapier", posture_dmg=22.0, is_flashing=False)
                        elif etype == "cream":
                            enemy["telegraph_dir"] = 1 if dist_x > 0 else -1
                            if abs(dist_x) < 460:
                                enemy["attack_cd"] -= 1
                                if enemy["attack_cd"] <= 0:
                                    enemy["telegraph_timer"] = 30 + joseph_bonus
                                    enemy["attack_cd"] = int(115 * cm)
                        elif etype == "the_world":
                            enemy["telegraph_dir"] = 1 if dist_x > 0 else -1
                            if abs(dist_x) < 540:
                                enemy["attack_cd"] -= 1
                                if enemy["attack_cd"] <= 0:
                                    if random.random() < 0.5:
                                        enemy["rect"].centerx = player.centerx + (95 if dist_x < 0 else -95)
                                        enemy["telegraph_dir"] = 1 if player.centerx > enemy["rect"].centerx else -1
                                        enemy["telegraph_timer"] = 30 + joseph_bonus
                                        enemy["attack_cd"] = int(115 * cm)
                                    else:
                                        b_dir = 1 if dist_x > 0 else -1
                                        for ky in (-10, 8):
                                            state["projectiles"].append({"kind": "knife", "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].centery + ky, 22, 8), "vx": b_dir * 7.2 * sm, "vy": 0.0, "reflected": False})
                                        enemy["attack_cd"] = int(95 * cm)
                        elif etype == "hol_horse":
                            if abs(dist_x) < 520:
                                enemy["shoot_timer"] -= 1
                                if enemy["shoot_timer"] <= 0:
                                    enemy["shoot_timer"] = int(120 * cm)
                                    state["projectiles"].append({"kind": "emperor_bullet", "rect": pygame.Rect(enemy["rect"].centerx, enemy["rect"].centery - 4, 14, 10), "vx": (1 if dist_x > 0 else -1) * 4.8 * sm, "vy": 0.0, "reflected": False})
                        elif etype == "man_in_the_mirror":
                            enemy["attack_cd"] -= 1
                            if enemy["attack_cd"] <= 0:
                                # Teleport to left or right mirror side and lunge with flashing "!"
                                side = random.choice([-1, 1])
                                enemy["rect"].centerx = max(70, min(WIDTH - 70, player.centerx + side * 140))
                                enemy["telegraph_dir"] = 1 if player.centerx > enemy["rect"].centerx else -1
                                enemy["telegraph_timer"] = 28
                                enemy["attack_cd"] = 75

                # Heavy ORA Hit
                if heavy_hitbox is not None and heavy_hitbox.colliderect(enemy["rect"]):
                    eid = id(enemy)
                    if eid not in state["heavy_hit_ids"]:
                        state["heavy_hit_ids"].add(eid)
                        if hit_enemy(state, enemy, 3 + ts_bonus, state["facing"], "HEAVY ORA", guard_dmg=100, is_heavy=True, is_fire=(partner == "avdol")):
                            continue

                # Barrage Hit
                if barrage_hitbox is not None and barrage_hitbox.colliderect(enemy["rect"]):
                    if hit_enemy(state, enemy, 1 + ts_bonus, state["facing"], "ORA BARRAGE", guard_dmg=14, is_heavy=False):
                        continue

                # Star Finger / Joseph Hamon Whip Hit
                if finger_hitbox is not None and finger_hitbox.colliderect(enemy["rect"]):
                    if enemy["type"] == "geb" and state["on_ground"]:
                        pass  # Geb is too low for standing Star Finger!
                    elif enemy["type"] == "white_album" and enemy["aura_timer"] > 0:
                        add_float_text(state, enemy["rect"].centerx, enemy["rect"].top - 16, "REFLECTED!", ICE_CYAN)
                    else:
                        eid = id(enemy)
                        if eid not in state["star_finger_hit_ids"]:
                            state["star_finger_hit_ids"].add(eid)
                            if partner == "joseph":
                                enemy["stun_timer"] = max(enemy["stun_timer"], 45)
                                dmg = 4 if enemy["type"] == "the_world" else 2
                                if hit_enemy(state, enemy, dmg + ts_bonus, state["facing"], "HAMON WHIP", guard_dmg=40):
                                    continue
                            else:
                                if hit_enemy(state, enemy, 2 + ts_bonus, state["facing"], "STAR FINGER", guard_dmg=35):
                                    continue

                # Body collision
                if player.colliderect(enemy["rect"]):
                    is_stomp = state["vel_y"] > 0 and prev_bottom <= enemy["rect"].top + 18 and enemy["dash_timer"] == 0
                    if is_stomp:
                        state["vel_y"] = -10.5
                        if enemy["type"] in ("sheer_heart_attack", "anubis"):
                            trigger_status(state, f"{enemy['type'].upper()} blocks stomps! Use Heavy ORA [X] or Parry!")
                        else:
                            state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 20)
                            hit_enemy(state, enemy, 1, 0, "STOMP", guard_dmg=20)
                    else:
                        if enemy["type"] == "highway_star" and state["invincible_timer"] == 0:
                            enemy["hp"] = min(enemy["max_hp"], enemy["hp"] + 1)
                            state["stand_energy"] = max(0.0, state["stand_energy"] - 20.0)
                        is_flash_hit = enemy["dash_timer"] > 0
                        damage_player(state, f"{enemy['type'].replace('_boss', '').replace('_', ' ').title()}", posture_dmg=40.0 if is_flash_hit else 24.0, is_flashing=is_flash_hit)

            # Update Enemy Projectiles
            for proj in state["projectiles"][:]:
                if state["time_stop_timer"] == 0:
                    proj["rect"].x += proj["vx"]
                    if proj["kind"] == "kq_bomb":
                        proj["vy"] += 0.25
                        proj["rect"].y += proj["vy"]
                    elif proj["kind"] == "icicle":
                        proj["rect"].y += proj["vy"]
                    elif proj["kind"] == "emperor_bullet" and not proj["reflected"]:
                        proj["rect"].y += 1.4 if player.centery > proj["rect"].centery else -1.4

                if not proj["reflected"] and shield_hitbox is not None and shield_hitbox.colliderect(proj["rect"]):
                    if state["parry_window"] > 0:
                        proj["reflected"] = True
                        if proj["kind"] == "icicle":
                            # Reflect Pet Shop's icicle straight UP!
                            proj["vx"] = 0.0
                            proj["vy"] = -9.5
                        else:
                            proj["vx"] = -proj["vx"] * 1.45
                            proj["vy"] = -2.0 if proj["kind"] == "kq_bomb" else 0.0
                        add_hitstop(state, 4)
                        audio.play("parry")
                        state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 25)
                        state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 14.0)
                        add_style(state, 18.0, move_name="REFLECT")
                        add_float_text(state, player.centerx, player.top - 16, "REFLECT!", GOLD)
                        continue
                    else:
                        if partner != "iggy":
                            state["posture"] = max(0.0, state["posture"] - 18.0)
                            if state["posture"] <= 0:
                                state["stagger_timer"] = 60
                        state["projectiles"].remove(proj)
                        continue

                if not proj["reflected"] and barrage_hitbox is not None and barrage_hitbox.colliderect(proj["rect"]):
                    state["projectiles"].remove(proj)
                    continue

                if proj["reflected"]:
                    hit_any = False
                    for enemy in active_enemies[:]:
                        if proj["rect"].colliderect(enemy["rect"]):
                            hit_enemy(state, enemy, 3, 1 if proj["vx"] > 0 else -1, "REFLECT", guard_dmg=60, is_heavy=True)
                            hit_any = True
                            break
                    if hit_any:
                        state["projectiles"].remove(proj)
                        continue
                else:
                    if player.colliderect(proj["rect"]):
                        if proj["kind"] == "kq_bomb":
                            state["explosion"] = [proj["rect"].center, 12, 16]
                            audio.play("explosion")
                        state["projectiles"].remove(proj)
                        damage_player(state, f"{proj['kind'].replace('_', ' ')}", posture_dmg=22.0, is_flashing=False)
                        continue

                hit_ground = proj["kind"] in ("kq_bomb", "icicle") and proj["rect"].bottom >= GROUND_Y
                if hit_ground or proj["rect"].right < state["camera_x"] - 120 or proj["rect"].left > state["camera_x"] + WIDTH + 250 or proj["rect"].top < -120:
                    if proj["kind"] == "kq_bomb" and hit_ground:
                        state["explosion"] = [proj["rect"].center, 10, 14]
                    state["projectiles"].remove(proj)

            # Main-world collectibles & traps (paused in Mirror Dimension)
            if not state["in_mirror_dim"]:
                for trap in state["sfx_traps"][:]:
                    trap["timer"] -= 1
                    if trap["timer"] <= 0:
                        state["sfx_traps"].remove(trap)
                        continue
                    trap_used = False
                    for enemy in state["enemies"][:]:
                        if enemy["rect"].colliderect(trap["rect"]):
                            hit_enemy(state, enemy, 2, 1, f"ECHOES {trap['kind']}", guard_dmg=40, is_heavy=True)
                            trap_used = True
                            break
                    if trap_used:
                        state["sfx_traps"].remove(trap)
                        continue
                    if player.colliderect(trap["rect"]):
                        if trap["kind"] == "BOING":
                            state["vel_y"] = -20.0
                            state["on_ground"] = False
                        elif trap["kind"] == "WHOOSH":
                            player.x += 130
                        state["sfx_traps"].remove(trap)

                if state["tower_timer"] > 0 and state["tower_zone"] is not None:
                    state["tower_timer"] -= 1
                    if not state["tower_zone"].contains(player):
                        state["metal_timer"] = 120
                        state["tower_timer"] = 0
                        state["tower_zone"] = None
                    elif state["tower_timer"] == 0:
                        state["tower_zone"] = None
                        state["score"] += 30

                for coin in state["coins"][:]:
                    if player.colliderect(coin):
                        add_points(state, 10)
                        state["stand_energy"] = min(state["max_stand_energy"], state["stand_energy"] + 10)
                        state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 3.0)
                        state["coins"].remove(coin)
                        audio.play("coin")

                for h_rect in state["hearts"][:]:
                    if player.colliderect(h_rect):
                        if state["hp"] < state["max_hp"]:
                            state["hp"] += 1
                            audio.play("heart")
                            add_float_text(state, player.centerx, player.top - 14, "+1 HP", HP_GREEN)
                        else:
                            state["score"] += 20
                        state["hearts"].remove(h_rect)

                for sc in state["stand_coins"][:]:
                    if player.colliderect(sc["rect"]):
                        stype = sc["type"]
                        mystery_bonus = 15 if sc["mystery"] else 0
                        if mystery_bonus > 0:
                            state["score"] += mystery_bonus
                        if stype in STORABLE_STANDS:
                            state["stored_stand"] = stype
                            trigger_status(state, f"STORED {stype.replace('_', ' ').upper()}! Press [Q]!")
                        elif stype == "crazy_diamond":
                            if state["hp"] < state["max_hp"]:
                                state["hp"] += 1
                                audio.play("heart")
                                add_float_text(state, player.centerx, player.top - 14, "DORA +1 HP", CD_PINK)
                            else:
                                state["score"] += 35
                        else:
                            state["ult_charge"] = min(state["max_ult_charge"], state["ult_charge"] + 22.0)
                            add_float_text(state, player.centerx, player.top - 16, "+22% ULT!", ULT_CYAN)
                            if stype == "super_fly":
                                state["tower_zone"] = player.inflate(110, 90)
                                state["tower_timer"] = 240
                            elif stype == "enigma":
                                state["score"] += 15
                                state["paper_timer"] = 180
                            elif stype == "cheap_trick":
                                state["score"] += 25
                                state["cheap_trick_timer"] = 240
                            elif stype == "echoes_act2":
                                state["score"] += 20
                                for idx, kind in enumerate(("BOING", "WHOOSH")):
                                    state["sfx_traps"].append({"kind": kind, "rect": pygame.Rect(player.centerx + 110 + idx * 140, GROUND_Y - 26, 80, 26), "timer": 420})
                            elif stype == "the_lock":
                                state["score"] += 25
                                state["lock_timer"] = 240
                        state["stand_coins"].remove(sc)

                if state["reaper_timer"] > 0:
                    state["reaper_timer"] -= 1
                    for reaper in state["reapers"]:
                        if reaper["bite_cd"] > 0:
                            reaper["bite_cd"] -= 1
                        nearby = [e for e in state["enemies"] if math.hypot(e["rect"].centerx - reaper["rect"].centerx, e["rect"].centery - reaper["rect"].centery) < 260]
                        if nearby:
                            te = min(nearby, key=lambda e: math.hypot(e["rect"].centerx - reaper["rect"].centerx, e["rect"].centery - reaper["rect"].centery))
                            dx, dy = te["rect"].centerx - reaper["rect"].centerx, te["rect"].centery - reaper["rect"].centery
                            d = max(1.0, math.hypot(dx, dy))
                            reaper["rect"].x += round((dx / d) * 7.0)
                            reaper["rect"].y += round((dy / d) * 7.0)
                            if reaper["rect"].colliderect(te["rect"]) and reaper["bite_cd"] == 0:
                                reaper["bite_cd"] = 35
                                hit_enemy(state, te, 1, 0, "HARVEST", guard_dmg=15)
                        elif state["coins"]:
                            tc = min(state["coins"], key=lambda c: math.hypot(c.centerx - reaper["rect"].centerx, c.centery - reaper["rect"].centery))
                            dx, dy = tc.centerx - reaper["rect"].centerx, tc.centery - reaper["rect"].centery
                            d = max(1.0, math.hypot(dx, dy))
                            reaper["rect"].x += round((dx / d) * 6.5)
                            reaper["rect"].y += round((dy / d) * 6.5)
                            if reaper["rect"].colliderect(tc):
                                state["score"] += 10
                                state["coins"].remove(tc)
                    if state["reaper_timer"] == 0:
                        state["reapers"] = []

        # --- DRAWING ---
        cam_x = state["camera_x"]
        ox = random.randint(-state["shake_mag"], state["shake_mag"]) if state["shake_timer"] > 0 else 0
        oy = random.randint(-state["shake_mag"], state["shake_mag"]) if state["shake_timer"] > 0 else 0

        # JoJo-Welt: Himmel + Parallax + Boden (nur Optik, Hitboxen unveraendert)
        world_mode = THEME_MIRROR if state["in_mirror_dim"] else (THEME_STOP if state["time_stop_timer"] > 0 else THEME_DAY)
        draw_world_background(screen, cam_x, world_mode)
        draw_world_ground(screen, cam_x, world_mode, ox, oy)

        for iz in state["ice_zones"]:
            pygame.draw.rect(screen, ICE_CYAN, iz["rect"].move(-int(cam_x) + ox, oy))
        for fr in state["fire_rings"]:
            pygame.draw.rect(screen, FIRE_RED, fr["rect"].move(-int(cam_x) + ox, oy), border_radius=6)
        for web in state["kakyoin_webs"]:
            wr = web["rect"].move(-int(cam_x) + ox, oy)
            pygame.draw.line(screen, EMERALD_GREEN, (wr.left, wr.top), (wr.right, wr.bottom), 3)
            pygame.draw.line(screen, EMERALD_GREEN, (wr.right, wr.top), (wr.left, wr.bottom), 3)

        if state["stand_leap_fx"] is not None:
            lx, ly, lt, is_f = state["stand_leap_fx"]
            pygame.draw.ellipse(screen, FIRE_RED if is_f else WHITE, (int(lx - cam_x) - (20 - lt) * 3 + ox, ly - 10 + oy, (20 - lt) * 6, 16), 3)
            state["stand_leap_fx"][2] -= 1
            if state["stand_leap_fx"][2] <= 0:
                state["stand_leap_fx"] = None

        if not state["in_mirror_dim"]:
            for plat in state["platforms"]:
                pr = plat.move(-int(cam_x) + ox, oy)
                if pr.right > 0 and pr.left < WIDTH:
                    draw_world_platform(screen, pr, THEME_STOP if state["time_stop_timer"] > 0 else THEME_DAY)
            if state["mirror_portal"] is not None:
                mp = state["mirror_portal"].move(-int(cam_x) + ox, oy)
                pygame.draw.rect(screen, MIRROR_SILVER, mp, border_radius=8)
                pygame.draw.rect(screen, GOLD, mp, 3, border_radius=8)
                screen.blit(sfx_font.render("MIRROR", True, MIRROR_BG), (mp.left + 2, mp.top + 30))
            for trap in state["sfx_traps"]:
                tr = trap["rect"].move(-int(cam_x) + ox, oy)
                pygame.draw.rect(screen, ECHOES_GREEN if trap["kind"] == "BOING" else ECHOES_ORANGE, tr, border_radius=6)
                txt = sfx_font.render(trap["kind"], True, WHITE)
                screen.blit(txt, (tr.centerx - txt.get_width() // 2, tr.centery - txt.get_height() // 2))
            for coin in state["coins"]:
                cr = coin.move(-int(cam_x) + ox, oy)
                if cr.right > 0 and cr.left < WIDTH:
                    pygame.draw.ellipse(screen, GOLD, cr)
                    pygame.draw.ellipse(screen, BLACK, cr, 2)
            for h_rect in state["hearts"]:
                hr = h_rect.move(-int(cam_x) + ox, oy)
                draw_heart(screen, hr.centerx, hr.centery - 4, True)
            for sc in state["stand_coins"]:
                draw_stand_coin(screen, sc, cam_x, ox, oy)

        for enemy in ([state["mirror_boss"]] if (state["in_mirror_dim"] and state["mirror_boss"]) else state["enemies"]):
            draw_enemy(screen, enemy, cam_x, ox, oy)

        for proj in state["projectiles"]:
            pr = proj["rect"].move(-int(cam_x) + ox, oy)
            k = proj["kind"]
            if k == "bubble":
                pygame.draw.circle(screen, GOLD if proj["reflected"] else BUBBLE_CYAN, pr.center, 9)
            elif k == "lightning":
                pygame.draw.rect(screen, SHIELD_CYAN if proj["reflected"] else RHCP_YELLOW, pr, border_radius=3)
            elif k == "kq_bomb":
                pygame.draw.circle(screen, KQ_PINK, pr.center, 10)
            elif k == "knife":
                pygame.draw.polygon(screen, GOLD if proj["reflected"] else CHARIOT_SILVER, [(pr.left, pr.centery), (pr.right, pr.top), (pr.right, pr.bottom)])
            elif k == "emperor_bullet":
                pygame.draw.ellipse(screen, GOLD if proj["reflected"] else RED, pr)
            elif k == "icicle":
                pygame.draw.polygon(screen, GOLD if proj["reflected"] else ICE_CYAN, [(pr.left, pr.top), (pr.right, pr.top), (pr.centerx, pr.bottom)])

        for pp in state["player_projectiles"]:
            ppr = pp["rect"].move(-int(cam_x) + ox, oy)
            if pp["kind"] == "kq_player_bomb":
                pygame.draw.circle(screen, KQ_PINK, ppr.center, 11)
                pygame.draw.circle(screen, GOLD, ppr.center, 11, 2)
            elif pp["kind"] == "emerald":
                pygame.draw.ellipse(screen, EMERALD_GREEN, ppr)
                pygame.draw.ellipse(screen, WHITE, ppr, 1)
            elif pp["kind"] == "fire_wave":
                pygame.draw.ellipse(screen, FIRE_RED, ppr)
                pygame.draw.ellipse(screen, GOLD, ppr, 3)

        if state["tower_zone"] is not None and not state["in_mirror_dim"]:
            pygame.draw.rect(screen, SF_GRAY, state["tower_zone"].move(-int(cam_x) + ox, oy), 4)

        draw_player_stand(screen, state, cam_x, ox, oy)

        # Dash afterimage trails
        for dt_item in state["dash_trails"][:]:
            dx, dy, dw, dh, d_timer = dt_item
            tr_surf = pygame.Surface((dw, dh), pygame.SRCALPHA)
            tr_surf.fill(stand_fx(state["partner"])[0] + (int(14 * d_timer),))
            screen.blit(tr_surf, (int(dx - cam_x) + ox, int(dy) + oy))
            dt_item[4] -= 1
            if dt_item[4] <= 0:
                state["dash_trails"].remove(dt_item)

        player_screen = state["player"].move(-int(cam_x) + ox, oy)
        blink_skip = state["invincible_timer"] > 0 and (state["invincible_timer"] // 5) % 2 == 0
        if not blink_skip:
            draw_partner_character(screen, state, player_screen)

        for reaper in state["reapers"]:
            rr = reaper["rect"].move(-int(cam_x) + ox, oy)
            pygame.draw.circle(screen, HARVEST_GREEN, rr.center, 8)
            pygame.draw.circle(screen, GOLD, rr.center, 8, 2)

        for fl in state["impact_flashes"][:]:
            pygame.draw.circle(screen, GOLD, (int(fl[0] - cam_x) + ox, int(fl[1]) + oy), 16 - fl[2], 3)
            fl[2] -= 1
            if fl[2] <= 0:
                state["impact_flashes"].remove(fl)

        for ft in state["floating_texts"][:]:
            ft["y"] -= 1.0
            ft["timer"] -= 1
            blit_text_bg(screen, small_font, ft["text"],
                 (int(ft["x"] - cam_x), int(ft["y"])),
                 color=ft["color"], pad=3)
            if ft["timer"] <= 0:
                state["floating_texts"].remove(ft)

        if state["explosion"] is not None:
            pos, rad, timer = state["explosion"]
            pygame.draw.circle(screen, KQ_PINK, (int(pos[0] - cam_x) + ox, int(pos[1]) + oy), rad)
            pygame.draw.circle(screen, EXPLOSION_ORANGE, (int(pos[0] - cam_x) + ox, int(pos[1]) + oy), max(4, rad - 10), 4)
            state["explosion"][1] += 6
            state["explosion"][2] -= 1
            if state["explosion"][2] <= 0:
                state["explosion"] = None

        if state["slash_line"] is not None:
            p1, p2, timer = state["slash_line"]
            pygame.draw.line(screen, TH_BLUE, (int(p1[0] - cam_x) + ox, int(p1[1]) + oy), (int(p2[0] - cam_x) + ox, int(p2[1]) + oy), 6)
            state["slash_line"][2] -= 1
            if state["slash_line"][2] <= 0:
                state["slash_line"] = None

        # --- HUD ---
        text_color = WHITE   # Himmel ist jetzt immer dunkel/bunt -> HUD-Schrift immer weiss
        diff_lvl = get_difficulty_level(state["saved_world_pos"][0] if state["in_mirror_dim"] else state["player"].x)

        for h in range(state["max_hp"]):
            draw_heart(screen, 24 + h * 26, 18, h < state["hp"])

        pygame.draw.rect(screen, (50, 40, 60), (14, 38, 125, 11), border_radius=3)
        pygame.draw.rect(screen, ENERGY_PURPLE, (14, 38, int(125 * (state["stand_energy"] / state["max_stand_energy"])), 11), border_radius=3)
        pygame.draw.rect(screen, BLACK, (14, 38, 125, 11), 1, border_radius=3)
        screen.blit(sfx_font.render("STAND", True, text_color), (145, 35))

        pygame.draw.rect(screen, (55, 45, 30), (14, 54, 125, 11), border_radius=3)
        pygame.draw.rect(screen, POSTURE_GOLD, (14, 54, int(125 * (state["posture"] / state["max_posture"])), 11), border_radius=3)
        pygame.draw.rect(screen, BLACK, (14, 54, 125, 11), 1, border_radius=3)
        screen.blit(sfx_font.render("POSTURE", True, text_color), (145, 51))

        pygame.draw.rect(screen, (30, 45, 60), (14, 70, 125, 11), border_radius=3)
        ult_col = GOLD if state["ult_charge"] >= 100 else ULT_CYAN
        pygame.draw.rect(screen, ult_col, (14, 70, int(125 * (state["ult_charge"] / state["max_ult_charge"])), 11), border_radius=3)
        pygame.draw.rect(screen, BLACK, (14, 70, 125, 11), 1, border_radius=3)
        ult_lbl = "ULT [T] READY!" if state["ult_charge"] >= 100 else f"ULT [T] {int(state['ult_charge'])}%"
        screen.blit(sfx_font.render(ult_lbl, True, GOLD if state["ult_charge"] >= 100 else text_color), (145, 67))

        slot_rect = pygame.Rect(275, 14, 48, 48)
        pygame.draw.rect(screen, (40, 35, 55), slot_rect, border_radius=8)
        pygame.draw.rect(screen, GRAY if state["in_mirror_dim"] else GOLD, slot_rect, 2, border_radius=8)
        if state["stored_stand"] is not None and not state["in_mirror_dim"]:
            draw_stand_icon(screen, state["stored_stand"], slot_rect.centerx, slot_rect.centery, 17)
        screen.blit(sfx_font.render("[Q]", True, text_color), (289, 64))

        screen.blit(hud_font.render(f"Points: {state['score']}", True, text_color), (WIDTH // 2 - 20, 10))
        sub_lbl = "MIRROR 1v1 BOSS!" if state["in_mirror_dim"] else f"LVL {diff_lvl} | Partner: {state['partner'].upper()}"
        screen.blit(small_font.render(sub_lbl, True, GOLD if state["in_mirror_dim"] else text_color), (WIDTH // 2 - 20, 38))
        time_str = f"Time: {int(state['time_elapsed'])}s" if state["endless"] else f"Time: {math.ceil(state['time_left'])}s"
        screen.blit(hud_font.render(time_str, True, text_color), (WIDTH - 145, 10))
        mute_lbl = "[P] PAUSE | [M] MUTE" if audio.muted else "[P] PAUSE | [M] SFX"
        screen.blit(sfx_font.render(mute_lbl, True, GRAY if audio.muted else text_color), (WIDTH - 165, 36))

        # Style / Combo Meter HUD (Right side)
        _, s_rank, s_col, s_mult = get_style_info(state["style_meter"])
        if state["style_meter"] > 0 or state["combo"] > 0:
            rank_surf = hud_font.render(f"STYLE: {s_rank} (x{s_mult:.2g})", True, s_col)
            screen.blit(rank_surf, (WIDTH - rank_surf.get_width() - 16, 56))
            pygame.draw.rect(screen, (35, 35, 50), (WIDTH - 165, 82, 148, 8), border_radius=3)
            pygame.draw.rect(screen, s_col, (WIDTH - 165, 82, int(148 * (state["style_meter"] / 100.0)), 8), border_radius=3)
            pygame.draw.rect(screen, BLACK, (WIDTH - 165, 82, 148, 8), 1, border_radius=3)

        if state["status_timer"] > 0:
            state["status_timer"] -= 1
            blit_text_bg(screen, small_font, state["status_msg"],
                 (WIDTH // 2, HEIGHT - 36),
                 color=WHITE, bg=(0, 0, 0, 175), pad=6, center=True)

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

if __name__ == "__main__":
    print("To jest silnik gry (moduł). Uruchom ui.py:")
    print("    python ui.py")
    sys.exit(0)
