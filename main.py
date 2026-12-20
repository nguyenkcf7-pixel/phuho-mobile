import json
import math
import os
import random
import sys
import traceback
import pygame

pygame.init()

BASE_W, BASE_H = 1160, 700
TILE = 32
PX320 = 320
STORE_SPACING = 1000
LELE_SPACING = 3200
MAX_PLAYER_HP = 999999999999999999
DAY_PHASE_SECONDS = 360.0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_PATHS = [
    os.path.join(os.environ.get("ANDROID_ARGUMENT", BASE_DIR), "savegame.json"),
    os.path.join(BASE_DIR, "savegame.json"),
]

info = pygame.display.Info()
SCREEN_W = info.current_w if info.current_w > 0 else BASE_W
SCREEN_H = info.current_h if info.current_h > 0 else BASE_H
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
canvas = pygame.Surface((BASE_W, BASE_H))
pygame.display.set_caption("Phu Ho Vuong Quoc - Mobile")
clock = pygame.time.Clock()


def load_font(size):
    fpath = os.path.join(BASE_DIR, "font.ttf")
    if os.path.exists(fpath):
        try:
            return pygame.font.Font(fpath, size)
        except Exception:
            pass
    return pygame.font.SysFont("consolas", size, bold=True)


font_sm = load_font(16)
font_md = load_font(22)


def make_sprite(grid, palette, scale=3):
    h, w = len(grid), len(grid[0])
    surf = pygame.Surface((w * scale, h * scale), pygame.SRCALPHA)
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch in palette:
                pygame.draw.rect(surf, palette[ch], (x * scale, y * scale, scale, scale))
    return surf


def add_outline(surf, color=(8, 9, 14)):
    if not isinstance(surf, pygame.Surface):
        return pygame.Surface((32, 32), pygame.SRCALPHA)
    w, h = surf.get_size()
    out = pygame.Surface((w + 2, h + 2), pygame.SRCALPHA)
    mask = pygame.mask.from_surface(surf)
    ol = mask.to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        out.blit(ol, (dx + 1, dy + 1))
    out.blit(surf, (1, 1))
    return out


def safe_blit(target, surf, pos, area=None):
    if not isinstance(surf, pygame.Surface):
        return
    try:
        if area is None:
            target.blit(surf, pos)
        else:
            target.blit(surf, pos, area)
    except Exception:
        pass


def fit_320_canvas(surf):
    c = pygame.Surface((PX320, PX320), pygame.SRCALPHA)
    if isinstance(surf, pygame.Surface):
        ratio = min(
            (PX320 - 48) / max(1, surf.get_width()),
            (PX320 - 48) / max(1, surf.get_height()),
            2.3,
        )
        nw = max(1, int(surf.get_width() * ratio))
        nh = max(1, int(surf.get_height() * ratio))
        c.blit(
            pygame.transform.scale(surf, (nw, nh)),
            ((PX320 - nw) // 2, (PX320 - nh) // 2),
        )
    return c


SPRITE_PLAYER_DAY = add_outline(
    make_sprite(
        [
            ".....YYYYYY.....",
            "....YOOLLOOY....",
            "...YYYYYYYYYY...",
            "...YKKKKKKKKY...",
            "....SSSSSSSS....",
            "....S.K..K.S....",
            "....SSSMMSSS....",
            ".....BBBBBB.....",
            "...BBGGBBGGGB...",
            "..SSBGBBBBGBSS..",
            "....DDDDDDDD....",
            "....DDD..DDD....",
            "....KKK..KKK....",
        ],
        {
            "Y": (245, 205, 48),
            "O": (235, 142, 24),
            "L": (255, 245, 175),
            "S": (232, 184, 142),
            "M": (190, 92, 78),
            "B": (38, 96, 178),
            "G": (175, 235, 85),
            "D": (42, 48, 64),
            "K": (22, 20, 24),
        },
        3,
    )
)

SPRITE_PLAYER_NIGHT = add_outline(
    make_sprite(
        [
            ".....VVVVVV.....",
            "....VRRLLRRV....",
            "...VVVVVVVVVV...",
            "...VKKKKKKKKV...",
            "....SSSSSSSS....",
            "....S.R..R.S....",
            "....SSSMMSSS....",
            ".....KKKKKK.....",
            "...KKRRKKRRKK...",
            "..SSKRKKKKRKSS..",
            "....DDDDDDDD....",
            "....DDD..DDD....",
            "....KKK..KKK....",
        ],
        {
            "V": (92, 34, 128),
            "R": (225, 46, 78),
            "L": (255, 130, 170),
            "S": (122, 118, 136),
            "M": (140, 32, 52),
            "K": (16, 16, 22),
            "D": (34, 36, 52),
        },
        3,
    )
)

SPRITE_LELE_UCS = add_outline(
    make_sprite(
        [
            "....CCCCCCCC....",
            "...CLLLLLLLL....",
            "...CWWWWWWWC....",
            "...CWKWWWWKC....",
            "...CWWMMMMWC....",
            "....GGGGGGGG....",
            "..CCGGGGGGGGCC..",
            "....DDDDDDDD....",
            "....KK....KK....",
        ],
        {
            "C": (64, 210, 235),
            "L": (180, 250, 255),
            "W": (238, 244, 250),
            "K": (20, 24, 34),
            "M": (235, 115, 145),
            "G": (78, 132, 218),
            "D": (42, 52, 74),
        },
        4,
    )
)

SPRITE_STORE = add_outline(
    make_sprite(
        [
            "..GGGGGGGGGGGG..",
            ".RRRRRRRRRRRRRR.",
            ".RWWBBBBBBBBWWR.",
            ".RWWWWWDDWWWWWR.",
            ".GGGGGGGGGGGGGG.",
        ],
        {
            "G": (38, 138, 106),
            "R": (168, 64, 46),
            "B": (78, 154, 198),
            "W": (218, 212, 198),
            "D": (76, 48, 32),
        },
        5,
    )
)


def make_zombie(hat="none", scale=3):
    rows = [
        "....GGGGGG....",
        "...GGLGGGLGG..",
        "...GGKGGKGG...",
        "...GGDDDDGG...",
        "....BBBBBB....",
        "....DD..DD....",
        "...KK....KK...",
    ]
    if hat == "iron":
        rows[0], rows[1] = "...SSSSSSSS...", "..SLLLLLLLLS.."
    elif hat == "helmet":
        rows[0], rows[1] = "...YYYYYYYY...", "..YOOOOOOOOY.."
    return add_outline(
        make_sprite(
            rows,
            {
                "G": (88, 126, 96),
                "L": (128, 168, 130),
                "K": (18, 18, 22),
                "D": (54, 76, 58),
                "B": (56, 64, 80),
                "S": (132, 142, 156),
                "Y": (235, 198, 38),
                "O": (225, 142, 22),
            },
            scale,
        )
    )


ZOMBIE_SPRITES = [
    make_zombie("none", 3),
    make_zombie("iron", 3),
    make_zombie("helmet", 3),
]


def build_hy_pixel_sprite(ultimate=False, scale=6):
    grid = [
        "............................",
        ".........YYYYYYYYYY.........",
        "........YOOYYYYYYOOY........",
        ".......YYYYYYYYYYYYYY.......",
        ".......YKKKKKKKKKKKKY.......",
        "........GGGGGGGGGGGG........",
        ".......GGRRGGGGGGGRRG.......",
        ".......GGGKKGGGGKKGGG.......",
        ".......GGGGGGMMGGGGGG.......",
        ".....GGGGGGGGGGGGGGGGGG.....",
        "...GGGLLGGGGGGGGGGGGLLGGG...",
        "..GGGLLGGGGGTTTTGGGGGLLGGG..",
        "..GGGGGGGGTTGGGGTTGGGGGGGG..",
        "..GGGGGGGGGGGGGGGGGGGGGGGG..",
        "..GGSSGGGGGGGGGGGGGGGGSSGG..",
        "...GGGGGGGGDDDDDDGGGGGGGG...",
        "....GGGGGDDYYYYYYDDGGGGG....",
        ".....GGGGDDDDDDDDDDGGGG.....",
        ".....DDDDDD......DDDDDD.....",
        "....DDDDDDD......DDDDDDD....",
        "....DDDDDD........DDDDDD....",
        "...KKKKKKKK......KKKKKKKK...",
        "...KDDDDDDK......KDDDDDDK...",
    ]
    pal = {
        "Y": (255, 196, 48) if ultimate else (245, 206, 52),
        "O": (255, 86, 32) if ultimate else (228, 134, 24),
        "G": (146, 46, 44) if ultimate else (106, 148, 114),
        "L": (235, 118, 68) if ultimate else (158, 198, 162),
        "T": (255, 212, 92) if ultimate else (196, 224, 198),
        "R": (255, 72, 42) if ultimate else (218, 46, 46),
        "M": (72, 18, 22),
        "S": (182, 188, 198),
        "D": (58, 36, 40) if ultimate else (48, 56, 72),
        "K": (18, 16, 22),
    }
    return add_outline(make_sprite(grid, pal, scale))


def build_arvaragok_sprite(scale=6):
    grid = [
        "....CC................T..T..T.",
        "...CLLC..............TTTTTTTT.",
        "...CBBCC...CCCCCCC...TTTTTTTT.",
        "....CBBCC.CBBBBBBBC....TTTT...",
        ".....CBBCCBWKWWKWBBC....TT....",
        "......CBBCBBBBBBBBBC....TT....",
        "....CCCBBCCWWMMWWCCCC...TT....",
        "...CBBBBBBCCBBBBCCBBC...TT....",
        "..CBBLLBBBBBBBBBBBBBC...TT....",
        "..CBLLBBBBBBWWWWBBBBC...TT....",
        "...CBBBBBBBBWWWWBBBBCCCCCC....",
        "....CBBBBBBBBBBBBBBBC..TT.....",
        ".....CBBBBCCCCCCCCBBC..TT.....",
        "......CBBBBBBBBBBBBC...TT.....",
        ".....CBBBBBBBBBBBBC....TT.....",
        "....CBBBBBCCCCBBBBC...........",
        "...CBBBBBCC..CBBBBCC..........",
        "..CBBBBCC......CCBBBC.........",
        "..CBBCC..........CCBC.........",
    ]
    pal = {
        "C": (48, 226, 245),
        "L": (168, 250, 255),
        "B": (22, 102, 168),
        "W": (220, 248, 255),
        "K": (14, 24, 42),
        "M": (18, 66, 112),
        "T": (255, 224, 88),
    }
    return add_outline(make_sprite(grid, pal, scale))


BOSS_HY = build_hy_pixel_sprite(False, 6)
BOSS_HY_ULTIMATE = build_hy_pixel_sprite(True, 7)
BOSS_ARVARAGOK = build_arvaragok_sprite(6)
STAND_ARVARAGOK = build_arvaragok_sprite(3)
SPRITE_TRIDENT_SHOT = add_outline(
    make_sprite(["....TTTT..", "TTTTTTTTTT", "....TTTT..", ".....TT..."], {"T": (255, 228, 92)}, 4)
)
SPRITE_SOUL_BUBBLE = add_outline(
    make_sprite(
        ["..CCCC..", ".CLLLL.", "CLWWWWC", "CLWCCWC", ".CLLLC.", "..CCCC.."],
        {"C": (85, 232, 255), "L": (172, 248, 255), "W": (245, 255, 255)},
        4,
    )
)
SPRITE_PLAYER_DAY_320 = fit_320_canvas(SPRITE_PLAYER_DAY)

WEAPON_ROWS = [
    ("shovel", "Xeng", False),
    ("pickaxe", "Cuoc", False),
    ("mattock", "Duc", False),
    ("trident", "Chia", False),
    ("sickle", "Liem", False),
    ("scythe", "Hai", False),
    ("whip", "Roi", False),
    ("shuriken", "Phi Tieu", True),
    ("sword", "Dao", False),
    ("spear", "Giao", True),
]
TIER_PALETTES = [
    ("Go Moc", (186, 152, 114), 1.15),
    ("Sat Xam", (168, 162, 154), 1.30),
    ("Thep Ren", (148, 144, 138), 1.45),
    ("Inox Cung", (192, 186, 174), 1.62),
    ("Vang Nong", (245, 182, 48), 1.82),
    ("Hoa Cau", (238, 112, 34), 2.02),
    ("Liet Hoa", (224, 72, 32), 2.24),
    ("Lam Ngoc", (42, 142, 168), 2.48),
    ("Reu Doc", (112, 134, 62), 2.74),
    ("Huyet Kim", (228, 56, 36), 3.05),
]
WEAPONS = []
for r in range(10):
    _, base_name, is_ranged = WEAPON_ROWS[r]
    for c in range(10):
        _, col, mult = TIER_PALETTES[c]
        s = pygame.Surface((64, 24), pygame.SRCALPHA)
        pygame.draw.rect(s, (84, 52, 32), (2, 10, 34, 4))
        pygame.draw.polygon(s, col, [(36, 4), (62, 12), (36, 20)])
        WEAPONS.append(
            {
                "name": f"{base_name} {TIER_PALETTES[c][0]}",
                "ranged": is_ranged,
                "dmg_mult": round(mult + r * 0.08, 2),
                "color": col,
                "sprite": add_outline(s),
            }
        )

BIOMES = [
    {"name": "Rung Tre", "ground": (34, 62, 46), "accent": (118, 224, 142)},
    {"name": "Canh Dong", "ground": (68, 92, 48), "accent": (236, 218, 108)},
    {"name": "Nui Da", "ground": (52, 58, 70), "accent": (162, 214, 248)},
    {"name": "Nui Lua", "ground": (48, 28, 30), "accent": (255, 130, 58)},
    {"name": "Duoi Bien", "ground": (16, 48, 74), "accent": (72, 226, 255)},
    {"name": "Dia Nguc", "ground": (54, 14, 18), "accent": (255, 76, 42)},
]
realm_override = None


def get_biome(m):
    if realm_override == "ocean":
        return BIOMES[4]
    if realm_override == "hell":
        return BIOMES[5]
    return BIOMES[(max(1, int(m)) - 1) % 4]


player = {
    "x": 0.0,
    "y": 0.0,
    "hp": MAX_PLAYER_HP,
    "max_hp": MAX_PLAYER_HP,
    "money": 0,
    "level": 1,
    "atk_cd": 0.0,
    "skill_z_cd": 0.0,
    "mine_cd": 0.0,
    "aim_ang": 0.0,
    "facing": 1,
}
selected_weapon = 0
map_num = 1
is_night = False
day_timer = DAY_PHASE_SECONDS
enemies, projectiles, sword_volleys, mines, explosions, floating_texts = [], [], [], [], [], []
active_quest = None
quest_timer = 0.0
builder_relics = 0
selected_quest_slot = 1
show_quest_menu = False
crit_mult_bonus = skill_mult_bonus = magic_mult_bonus = 1.0
stand_unlocked = False
stand_timer = 0.0
stand_atk_cd = 0.0
game_state = "INTRO"
status_msg = "Mobile ready: cham nut ben trai di chuyen, ben phai danh/skill."


def add_text(txt, x, y, color=(255, 255, 255)):
    floating_texts.append({"txt": txt, "x": float(x), "y": float(y), "color": color, "t": 1.0})


def save_game():
    payload = {
        "map_num": map_num,
        "selected_weapon": selected_weapon,
        "stand_unlocked": stand_unlocked,
        "magic_mult_bonus": magic_mult_bonus,
        "skill_mult_bonus": skill_mult_bonus,
        "crit_mult_bonus": crit_mult_bonus,
    }
    for path in SAVE_PATHS:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f)
            break
        except Exception:
            pass


def spawn_wave(m):
    enemies.clear()
    count = min(5 + m, 14)
    for i in range(count):
        a = i * (math.tau / max(1, count))
        enemies.append(
            {
                "name": "Zombie",
                "x": player["x"] + math.cos(a) * 320,
                "y": player["y"] + math.sin(a) * 320,
                "hp": 60 + m * 20,
                "max_hp": 60 + m * 20,
                "spd": 1.7,
                "dmg": 8 + m,
                "sprite": random.choice(ZOMBIE_SPRITES),
                "is_boss": False,
                "boss_type": "mob",
                "atk_cd": 1.2,
            }
        )


def accept_quest(q_id):
    global active_quest, quest_timer, realm_override, is_night, status_msg
    active_quest = q_id
    enemies.clear()
    projectiles.clear()
    if q_id == 1:
        quest_timer = 0.0
        status_msg = "M1: Danh quai thu 10 vat hoa Builder."
    elif q_id == 2:
        realm_override, is_night, quest_timer = "ocean", True, 300.0
        enemies.append(
            {
                "name": "ARVARAGOK",
                "x": player["x"] + 340,
                "y": player["y"],
                "hp": 150000,
                "max_hp": 150000,
                "spd": 1.35,
                "dmg": 32,
                "sprite": BOSS_ARVARAGOK,
                "is_boss": True,
                "boss_type": "arvaragok",
                "atk_cd": 1.4,
            }
        )
        status_msg = "M2: Tru 5p vs Arvaragok -> mo [6] Stand!"
    elif q_id == 3:
        realm_override, is_night, quest_timer = "hell", True, 180.0
        enemies.append(
            {
                "name": "ULTIMATE HY",
                "x": player["x"] + 360,
                "y": player["y"],
                "hp": 500000,
                "max_hp": 500000,
                "spd": 1.0,
                "dmg": 48,
                "sprite": BOSS_HY_ULTIMATE,
                "is_boss": True,
                "boss_type": "ult_hy",
                "atk_cd": 1.3,
            }
        )
        status_msg = "M3: Solo Ultimate Hy 3p."


def complete_quest(q_id):
    global active_quest, quest_timer, crit_mult_bonus, skill_mult_bonus, magic_mult_bonus, stand_unlocked, realm_override, status_msg
    if q_id == 1:
        crit_mult_bonus = skill_mult_bonus = max(crit_mult_bonus, 10.0)
        status_msg = "Xong M1! +1000% crit/skill DMG."
    elif q_id == 2:
        magic_mult_bonus = max(magic_mult_bonus, 1.5)
        stand_unlocked = True
        realm_override = None
        status_msg = "Xong M2! Da mo [6] Stand Thuy Quai 10s!"
    elif q_id == 3:
        player["money"] += 100_000_000
        crit_mult_bonus = skill_mult_bonus = max(crit_mult_bonus, 100_000.0)
        realm_override = None
        status_msg = "Xong M3! +$100,000,000!"
    active_quest, quest_timer = None, 0.0
    save_game()


def attack_x():
    global builder_relics
    if player["atk_cd"] > 0:
        return
    wp = WEAPONS[selected_weapon]
    dmg = int((35 + player["level"] * 9) * wp["dmg_mult"] * crit_mult_bonus)
    for en in enemies[:]:
        if math.hypot(en["x"] - player["x"], en["y"] - player["y"]) < 170:
            en["hp"] -= dmg
            add_text(f"-{dmg}", en["x"], en["y"] - 26, wp["color"])
            if en["hp"] <= 0:
                enemies.remove(en)
                if active_quest == 1:
                    builder_relics += 1
                    if builder_relics >= 10:
                        complete_quest(1)
    player["atk_cd"] = 0.2


def skill_z():
    if player["skill_z_cd"] > 0:
        return
    wp = WEAPONS[selected_weapon]
    dmg = int((70 + player["level"] * 12) * wp["dmg_mult"] * skill_mult_bonus * magic_mult_bonus)
    for off in (-0.3, -0.15, 0.0, 0.15, 0.3):
        a = player["aim_ang"] + off
        sword_volleys.append(
            {
                "x": player["x"],
                "y": player["y"],
                "vx": math.cos(a) * 16,
                "vy": math.sin(a) * 16,
                "ang": a,
                "dmg": dmg,
                "life": 1.0,
            }
        )
    player["skill_z_cd"] = 1.5


def skill_mine():
    if player["mine_cd"] > 0:
        return
    ex_x = player["x"] + math.cos(player["aim_ang"]) * 110
    ex_y = player["y"] + math.sin(player["aim_ang"]) * 110
    explosions.append({"x": ex_x, "y": ex_y, "r": 24, "life": 0.4})
    dmg = int(220 * skill_mult_bonus * magic_mult_bonus)
    for en in enemies[:]:
        if math.hypot(en["x"] - ex_x, en["y"] - ex_y) < 165:
            en["hp"] -= dmg
            add_text(f"MIN -{dmg}", en["x"], en["y"] - 30, (255, 140, 60))
            if en["hp"] <= 0:
                enemies.remove(en)
    player["mine_cd"] = 1.4


DPAD = {
    "up": pygame.Rect(110, 470, 74, 74),
    "down": pygame.Rect(110, 610, 74, 74),
    "left": pygame.Rect(36, 540, 74, 74),
    "right": pygame.Rect(184, 540, 74, 74),
}
BTN_X = pygame.Rect(995, 535, 92, 92)
BTN_Z = pygame.Rect(895, 560, 82, 82)
BTN_M = pygame.Rect(995, 430, 82, 82)
BTN_Q = pygame.Rect(820, 102, 100, 44)
BTN_6 = pygame.Rect(932, 102, 100, 44)
BTN_F7 = pygame.Rect(1042, 102, 100, 44)


def to_base_pos(pos):
    return pos[0] * BASE_W / max(1, SCREEN_W), pos[1] * BASE_H / max(1, SCREEN_H)


running = True
while running:
    try:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game()
                running = False
            elif event.type == pygame.KEYDOWN:
                if game_state == "INTRO" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    game_state = "PLAYING"
                elif event.key == pygame.K_q:
                    selected_weapon = (selected_weapon + 1) % len(WEAPONS)
                elif event.key == pygame.K_6 and stand_unlocked:
                    stand_timer, stand_atk_cd = 10.0, 0.1
                elif event.key == pygame.K_F7:
                    show_quest_menu = not show_quest_menu
                elif event.key == pygame.K_F8:
                    accept_quest(selected_quest_slot)
                    show_quest_menu = False
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3) and show_quest_menu:
                    selected_quest_slot = int(event.unicode)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                bx, by = to_base_pos(event.pos)
                if game_state == "INTRO":
                    game_state = "PLAYING"
                    continue
                if show_quest_menu:
                    if 180 <= by <= 240:
                        accept_quest(1)
                    elif 250 <= by <= 310:
                        accept_quest(2)
                    elif 320 <= by <= 380:
                        accept_quest(3)
                    show_quest_menu = False
                    continue
                if BTN_Q.collidepoint(bx, by):
                    selected_weapon = (selected_weapon + 1) % len(WEAPONS)
                elif BTN_6.collidepoint(bx, by):
                    if stand_unlocked:
                        stand_timer, stand_atk_cd = 10.0, 0.1
                    else:
                        status_msg = "Xong M2 (Arvaragok) de mo Stand 10s!"
                elif BTN_F7.collidepoint(bx, by):
                    show_quest_menu = not show_quest_menu
                elif BTN_X.collidepoint(bx, by):
                    attack_x()
                elif BTN_Z.collidepoint(bx, by):
                    skill_z()
                elif BTN_M.collidepoint(bx, by):
                    skill_mine()

        if game_state == "INTRO":
            canvas.fill((16, 22, 32))
            safe_blit(canvas, SPRITE_PLAYER_DAY_320, (BASE_W - 410, 150))
            safe_blit(canvas, font_md.render("PHU HO VUONG QUOC - MOBILE", True, (255, 215, 85)), (70, 190))
            safe_blit(canvas, font_sm.render("HP 999999999999999999 | 100 Vu Khi | Stand [6]", True, (220, 240, 255)), (70, 235))
            safe_blit(canvas, font_md.render("CHAM MAN HINH DE BAT DAU", True, (140, 255, 190)), (70, 300))
        else:
            keys = pygame.key.get_pressed()
            mv_x = float(keys[pygame.K_RIGHT] or keys[pygame.K_d]) - float(keys[pygame.K_LEFT] or keys[pygame.K_a])
            mv_y = float(keys[pygame.K_DOWN] or keys[pygame.K_s]) - float(keys[pygame.K_UP] or keys[pygame.K_w])
            active_pts = [to_base_pos(pygame.mouse.get_pos())] if pygame.mouse.get_pressed()[0] else []
            for p in active_pts:
                if DPAD["left"].collidepoint(p):
                    mv_x -= 1
                if DPAD["right"].collidepoint(p):
                    mv_x += 1
                if DPAD["up"].collidepoint(p):
                    mv_y -= 1
                if DPAD["down"].collidepoint(p):
                    mv_y += 1
            if mv_x or mv_y:
                ln = math.hypot(mv_x, mv_y)
                player["x"] += mv_x / ln * 5.2
                player["y"] += mv_y / ln * 5.2
                player["aim_ang"] = math.atan2(mv_y, mv_x)
                if mv_x < 0:
                    player["facing"] = -1
                elif mv_x > 0:
                    player["facing"] = 1

            for k in ("atk_cd", "skill_z_cd", "mine_cd"):
                player[k] = max(0.0, player[k] - dt)

            if stand_timer > 0:
                stand_timer = max(0.0, stand_timer - dt)
                stand_atk_cd = max(0.0, stand_atk_cd - dt)
                if stand_atk_cd <= 0 and enemies:
                    t = min(enemies, key=lambda e: math.hypot(e["x"] - player["x"], e["y"] - player["y"]))
                    a = math.atan2(t["y"] - player["y"], t["x"] - player["x"])
                    projectiles.append(
                        {
                            "x": player["x"],
                            "y": player["y"],
                            "vx": math.cos(a) * 16,
                            "vy": math.sin(a) * 16,
                            "ang": a,
                            "dmg": int(260 * magic_mult_bonus),
                            "kind": "trident",
                            "life": 1.2,
                            "from_enemy": False,
                        }
                    )
                    stand_atk_cd = 0.55

            if not is_night:
                day_timer -= dt
                if day_timer <= 0:
                    is_night = True
                    spawn_wave(map_num)
            else:
                for sw in sword_volleys[:]:
                    sw["x"] += sw["vx"]
                    sw["y"] += sw["vy"]
                    sw["life"] -= dt
                    if sw["life"] <= 0:
                        sword_volleys.remove(sw)
                        continue
                    for en in enemies[:]:
                        if math.hypot(sw["x"] - en["x"], sw["y"] - en["y"]) < 52:
                            en["hp"] -= sw["dmg"]
                            add_text(f"-{sw['dmg']}", en["x"], en["y"] - 22, (120, 245, 255))
                            if en["hp"] <= 0:
                                enemies.remove(en)
                for pr in projectiles[:]:
                    pr["x"] += pr["vx"]
                    pr["y"] += pr["vy"]
                    pr["life"] -= dt
                    if pr["life"] <= 0:
                        projectiles.remove(pr)
                        continue
                    if pr["from_enemy"]:
                        if math.hypot(pr["x"] - player["x"], pr["y"] - player["y"]) < 30:
                            player["hp"] -= pr["dmg"]
                            projectiles.remove(pr)
                    else:
                        for en in enemies[:]:
                            if math.hypot(pr["x"] - en["x"], pr["y"] - en["y"]) < 54:
                                en["hp"] -= pr["dmg"]
                                if en["hp"] <= 0:
                                    enemies.remove(en)
                                break
                for en in enemies[:]:
                    a = math.atan2(player["y"] - en["y"], player["x"] - en["x"])
                    en["x"] += math.cos(a) * en["spd"]
                    en["y"] += math.sin(a) * en["spd"]
                    if en.get("is_boss"):
                        en["atk_cd"] -= dt
                        if en["atk_cd"] <= 0:
                            en["atk_cd"] = 1.4
                            for k in range(3):
                                ak = a + (k - 1) * 0.2
                                projectiles.append(
                                    {
                                        "x": en["x"],
                                        "y": en["y"],
                                        "vx": math.cos(ak) * 10,
                                        "vy": math.sin(ak) * 10,
                                        "ang": ak,
                                        "dmg": 24,
                                        "kind": "trident" if k % 2 == 0 else "bubble",
                                        "life": 1.8,
                                        "from_enemy": True,
                                    }
                                )
                    if math.hypot(player["x"] - en["x"], player["y"] - en["y"]) < 42:
                        player["hp"] -= en["dmg"] * dt * 2.0
                if active_quest in (2, 3):
                    quest_timer = max(0.0, quest_timer - dt)
                    if quest_timer <= 0 or not enemies:
                        complete_quest(active_quest)
                elif not enemies:
                    is_night = False
                    day_timer = DAY_PHASE_SECONDS
                    map_num = min(20, map_num + 1)
                    save_game()

            for ex in explosions[:]:
                ex["r"] += 380 * dt
                ex["life"] -= dt
                if ex["life"] <= 0:
                    explosions.remove(ex)
            for ft in floating_texts[:]:
                ft["y"] -= 26 * dt
                ft["t"] -= dt
                if ft["t"] <= 0:
                    floating_texts.remove(ft)

            biome = get_biome(map_num)
            canvas.fill(biome["ground"])
            cam_x = int(player["x"] - BASE_W // 2)
            cam_y = int(player["y"] - BASE_H // 2)
            for i in range(-2, 3):
                pygame.draw.rect(canvas, (118, 124, 132), (i * TILE * 4 - cam_x, 0, TILE * 4, BASE_H))
                pygame.draw.rect(canvas, (118, 124, 132), (0, i * TILE * 4 - cam_y, BASE_W, TILE * 4))

            lx = round(player["x"] / LELE_SPACING) * LELE_SPACING - cam_x
            ly = round(player["y"] / LELE_SPACING) * LELE_SPACING - cam_y
            safe_blit(canvas, SPRITE_LELE_UCS, (lx - 32, ly - 32))
            sx = round(player["x"] / STORE_SPACING) * STORE_SPACING - cam_x
            sy = round(player["y"] / STORE_SPACING) * STORE_SPACING - cam_y
            safe_blit(canvas, SPRITE_STORE, (sx - 40, sy - 24))

            for en in enemies:
                sp = en["sprite"]
                ex_s = int(en["x"] - cam_x - sp.get_width() // 2)
                ey_s = int(en["y"] - cam_y - sp.get_height() // 2)
                safe_blit(canvas, sp, (ex_s, ey_s))
                pygame.draw.rect(canvas, (20, 22, 26), (ex_s, ey_s - 10, 80, 6))
                pygame.draw.rect(
                    canvas,
                    (235, 58, 66),
                    (ex_s, ey_s - 10, int(80 * max(0.0, en["hp"] / max(1.0, en["max_hp"]))), 6),
                )

            for ex in explosions:
                pygame.draw.circle(canvas, (255, 138, 42), (int(ex["x"] - cam_x), int(ex["y"] - cam_y)), int(ex["r"]), 7)
            for sw in sword_volleys:
                pygame.draw.circle(canvas, (120, 245, 255), (int(sw["x"] - cam_x), int(sw["y"] - cam_y)), 9)
            for pr in projectiles:
                psx, psy = int(pr["x"] - cam_x), int(pr["y"] - cam_y)
                if pr.get("kind") == "bubble":
                    safe_blit(canvas, SPRITE_SOUL_BUBBLE, (psx - 16, psy - 16))
                elif pr.get("kind") == "trident":
                    safe_blit(canvas, SPRITE_TRIDENT_SHOT, (psx - 18, psy - 8))
                else:
                    pygame.draw.circle(canvas, (255, 220, 90), (psx, psy), 7)

            px_s, py_s = BASE_W // 2, BASE_H // 2
            if stand_timer > 0:
                st = pygame.transform.flip(STAND_ARVARAGOK, player["facing"] < 0, False)
                safe_blit(canvas, st, (px_s - 80, py_s - 70))
            hero = pygame.transform.flip(
                SPRITE_PLAYER_NIGHT if is_night else SPRITE_PLAYER_DAY,
                player["facing"] < 0,
                False,
            )
            safe_blit(canvas, hero, (px_s - hero.get_width() // 2, py_s - hero.get_height() // 2))

            for ft in floating_texts:
                safe_blit(canvas, font_sm.render(ft["txt"], True, ft["color"]), (int(ft["x"] - cam_x), int(ft["y"] - cam_y)))

            pygame.draw.rect(canvas, (12, 15, 22), (0, 0, BASE_W, 86))
            wp = WEAPONS[selected_weapon]
            safe_blit(canvas, font_md.render(f"{biome['name']} | HP:{player['hp']:.0f}/{player['max_hp']:.0f} | ${player['money']:,}", True, biome["accent"]), (16, 10))
            safe_blit(canvas, font_sm.render(f"{wp['name']} ({selected_weapon+1}/100) | {status_msg}", True, (226, 232, 240)), (16, 46))

            for rect, lbl, col in [
                (BTN_Q, "Q: DOI", (255, 200, 80)),
                (BTN_6, "6: STAND", (72, 226, 255) if stand_unlocked else (90, 100, 110)),
                (BTN_F7, "MISSION", (140, 240, 180)),
                (BTN_X, "X: DANH", (230, 80, 80)),
                (BTN_Z, "Z: KIEM", (80, 190, 255)),
                (BTN_M, "MIN", (255, 145, 55)),
            ]:
                pygame.draw.rect(canvas, col, rect, border_radius=12)
                safe_blit(canvas, font_sm.render(lbl, True, (15, 18, 24)), (rect.x + 12, rect.y + rect.height // 2 - 9))
            for rect in DPAD.values():
                pygame.draw.rect(canvas, (42, 54, 72), rect, border_radius=12)
                pygame.draw.rect(canvas, (160, 220, 255), rect, 2, border_radius=12)

            if show_quest_menu:
                pygame.draw.rect(canvas, (14, 22, 34), (240, 155, 680, 255), border_radius=12)
                for idx, txt in enumerate(
                    [
                        "1. M1: 10 vat hoa Builder (+1000% DMG)",
                        "2. M2: Arvaragok 5p -> Stand 10s",
                        "3. M3: Ultimate Hy 3p -> $100M",
                    ]
                ):
                    pygame.draw.rect(canvas, (35, 65, 95), (270, 180 + idx * 70, 620, 56), border_radius=8)
                    safe_blit(canvas, font_md.render(txt, True, (240, 250, 255)), (288, 194 + idx * 70))

        scaled = pygame.transform.smoothscale(canvas, (SCREEN_W, SCREEN_H))
        safe_blit(screen, scaled, (0, 0))
        pygame.display.flip()
    except Exception:
        traceback.print_exc()
        break

pygame.quit()
sys.exit()
