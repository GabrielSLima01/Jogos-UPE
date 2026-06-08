"""
╔══════════════════════════════════════════════════╗
║         ROUBE O TESOURO DA IA                    ║
║  Sobreviva 60s coletando moedas sem ser pego!    ║
╚══════════════════════════════════════════════════╝

Instalação: pip install pygame
Execução:   python roube_o_tesouro.py
"""

import pygame
import math
import random
import sys
import time

# ─── Configurações ─────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 960, 640
TILE = 40
COLS, ROWS = SCREEN_W // TILE, SCREEN_H // TILE
FPS = 60
GAME_DURATION = 60  # segundos

# ─── Paleta de cores ────────────────────────────────────────────────────────────
C_BG          = (15,  17,  26)
C_GRID        = (25,  28,  42)
C_WALL        = (38,  42,  68)
C_WALL_EDGE   = (58,  64, 100)
C_FLOOR       = (20,  23,  35)

C_PLAYER      = (80, 200, 255)
C_PLAYER_DARK = (40, 120, 180)
C_PLAYER_GLOW = (80, 200, 255, 60)

C_AI          = (255,  70,  70)
C_AI_DARK     = (180,  30,  30)
C_AI_GLOW     = (255,  70,  70, 60)

C_COIN        = (255, 210,  50)
C_COIN_INNER  = (255, 240, 120)
C_COIN_GLOW   = (255, 210,  50, 50)

C_HUD_BG      = (10,  12,  20, 200)
C_HUD_TEXT    = (200, 220, 255)
C_HUD_ACCENT  = (80,  200, 255)
C_WIN         = (80,  255, 140)
C_LOSE        = (255,  80,  80)
C_WHITE       = (255, 255, 255)
C_DANGER      = (255, 120,  50)

# ─── Layout do mapa (0 = chão, 1 = parede) ────────────────────────────────────
# 24 colunas x 16 linhas
MAP_LAYOUT = [
    "111111111111111111111111",
    "100000000001000000000001",
    "101110111001011101110101",
    "100010000000000010000101",
    "101011011101110110110101",
    "100000000000000000000001",
    "101110110111011011011101",
    "100000100001000010000001",
    "101110100001000010011101",
    "100000000000000000000001",
    "101011011101110110110101",
    "100010000000000010000101",
    "101110111001011101110101",
    "100000000001000000000001",
    "100000000001000000000001",
    "111111111111111111111111",
]

def build_walls():
    walls = set()
    for r, row in enumerate(MAP_LAYOUT):
        for c, ch in enumerate(row):
            if ch == "1":
                walls.add((c, r))
    return walls

def free_tiles(walls):
    tiles = []
    for r in range(ROWS):
        for c in range(COLS):
            if (c, r) not in walls:
                tiles.append((c, r))
    return tiles

# ─── A* para pathfinding da IA ─────────────────────────────────────────────────
def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def astar(walls, start, goal):
    sx, sy = int(start[0] // TILE), int(start[1] // TILE)
    gx, gy = int(goal[0] // TILE), int(goal[1] // TILE)
    if (sx, sy) == (gx, gy):
        return []

    open_set = {(sx, sy)}
    came_from = {}
    g = {(sx, sy): 0}
    f = {(sx, sy): heuristic((sx, sy), (gx, gy))}

    while open_set:
        current = min(open_set, key=lambda n: f.get(n, 9999))
        if current == (gx, gy):
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path

        open_set.remove(current)
        cx, cy = current
        for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            nb = (cx+dx, cy+dy)
            if nb in walls:
                continue
            if not (0 <= nb[0] < COLS and 0 <= nb[1] < ROWS):
                continue
            tentative = g[current] + 1
            if tentative < g.get(nb, 9999):
                came_from[nb] = current
                g[nb] = tentative
                f[nb] = tentative + heuristic(nb, (gx, gy))
                open_set.add(nb)
    return []

# ─── Partículas ────────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color, speed=None, life=None, size=None):
        self.x = x
        self.y = y
        angle = random.uniform(0, 2 * math.pi)
        spd = speed or random.uniform(0.5, 2.5)
        self.vx = math.cos(angle) * spd
        self.vy = math.sin(angle) * spd
        self.life = life or random.uniform(0.3, 0.8)
        self.max_life = self.life
        self.color = color
        self.size = size or random.uniform(1.5, 4.0)

    def update(self, dt):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.05
        self.life -= dt

    def draw(self, surf):
        if self.life <= 0:
            return
        alpha = max(0, int(255 * (self.life / self.max_life)))
        r, g, b = self.color[:3]
        s = max(1, int(self.size * (self.life / self.max_life)))
        color = (min(r+40,255), min(g+40,255), min(b+40,255))
        pygame.draw.circle(surf, color, (int(self.x), int(self.y)), s)

# ─── Entidade base ──────────────────────────────────────────────────────────────
class Entity:
    def __init__(self, tx, ty, color_main, color_dark, radius=14):
        self.x = tx * TILE + TILE // 2
        self.y = ty * TILE + TILE // 2
        self.color_main = color_main
        self.color_dark = color_dark
        self.radius = radius
        self.angle = 0.0  # rotação visual

    @property
    def tile(self):
        return (int(self.x // TILE), int(self.y // TILE))

    def rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius,
                           self.radius * 2, self.radius * 2)

    def draw_glow(self, surf, glow_color, radius_mult=1.6, alpha=50):
        glow_surf = pygame.Surface((self.radius*4, self.radius*4), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*glow_color[:3], alpha),
                           (self.radius*2, self.radius*2),
                           int(self.radius * radius_mult))
        surf.blit(glow_surf, (int(self.x - self.radius*2), int(self.y - self.radius*2)))

# ─── Jogador ────────────────────────────────────────────────────────────────────
class Player(Entity):
    SPEED = 180  # px/s

    def __init__(self, tx, ty):
        super().__init__(tx, ty, C_PLAYER, C_PLAYER_DARK, radius=13)
        self.score = 0
        self.trail = []
        self.bob = 0.0

    def move(self, dx, dy, walls, dt):
        if dx == 0 and dy == 0:
            return
        # normaliza diagonal
        length = math.hypot(dx, dy)
        nx, ny = dx / length, dy / length
        new_x = self.x + nx * self.SPEED * dt
        new_y = self.y + ny * self.SPEED * dt

        # colisão tiles
        def blocked(px, py):
            for ox, oy in [(-10,-10),(10,-10),(-10,10),(10,10)]:
                tx, ty = int((px+ox) // TILE), int((py+oy) // TILE)
                if (tx, ty) in walls:
                    return True
            return False

        if not blocked(new_x, self.y):
            self.x = new_x
        if not blocked(self.x, new_y):
            self.y = new_y

        self.angle = math.degrees(math.atan2(ny, nx))
        self.trail.append((self.x, self.y))
        if len(self.trail) > 12:
            self.trail.pop(0)

    def draw(self, surf):
        # rastro
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(80 * (i / len(self.trail)))
            r = max(2, int(5 * (i / len(self.trail))))
            s = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*C_PLAYER[:3], alpha), (r, r), r)
            surf.blit(s, (int(tx)-r, int(ty)-r))

        # glow
        self.draw_glow(surf, C_PLAYER, alpha=40)

        bob_offset = math.sin(self.bob) * 2
        cx, cy = int(self.x), int(self.y + bob_offset)

        # sombra
        pygame.draw.circle(surf, (5, 5, 15), (cx+2, cy+2), self.radius)
        # corpo
        pygame.draw.circle(surf, self.color_dark, (cx, cy), self.radius)
        pygame.draw.circle(surf, self.color_main, (cx, cy), self.radius - 3)
        # brilho interno
        pygame.draw.circle(surf, (180, 230, 255), (cx-3, cy-3), 4)

        # visor — "olho"
        eye_x = cx + int(math.cos(math.radians(self.angle)) * 5)
        eye_y = cy + int(math.sin(math.radians(self.angle)) * 5)
        pygame.draw.circle(surf, (10, 10, 30), (eye_x, eye_y), 4)
        pygame.draw.circle(surf, (200, 240, 255), (eye_x, eye_y), 2)

    def update(self, dt):
        self.bob += dt * 6

# ─── IA ─────────────────────────────────────────────────────────────────────────
class AIRobot(Entity):
    BASE_SPEED = 120
    PATH_UPDATE = 0.35  # segundos entre recalcular A*

    def __init__(self, tx, ty):
        super().__init__(tx, ty, C_AI, C_AI_DARK, radius=14)
        self.speed = self.BASE_SPEED
        self.path = []
        self.path_timer = 0.0
        self.alert = 0.0  # 0..1 para animação de alerta
        self.eye_angle = 0.0
        self.particles = []

    def set_difficulty(self, coins_collected):
        # +8 px/s por moeda
        self.speed = self.BASE_SPEED + coins_collected * 8

    def update(self, dt, player_pos, walls):
        self.path_timer -= dt
        if self.path_timer <= 0:
            self.path = astar(walls, (self.x, self.y), player_pos)
            self.path_timer = self.PATH_UPDATE

        if self.path:
            target_tx, target_ty = self.path[0]
            target_x = target_tx * TILE + TILE // 2
            target_y = target_ty * TILE + TILE // 2
            dx = target_x - self.x
            dy = target_y - self.y
            dist = math.hypot(dx, dy)
            if dist < 4:
                self.path.pop(0)
            else:
                self.x += (dx / dist) * self.speed * dt
                self.y += (dy / dist) * self.speed * dt
                self.angle = math.degrees(math.atan2(dy, dx))
                self.eye_angle = self.angle

        # alerta pulsa
        self.alert = (math.sin(time.time() * 8) + 1) / 2

        # emite partículas ocasionais
        if random.random() < 0.15:
            self.particles.append(Particle(self.x, self.y - 5, C_AI, speed=0.8, life=0.4, size=2))

        for p in self.particles[:]:
            p.update(dt)
            if p.life <= 0:
                self.particles.remove(p)

    def draw(self, surf):
        for p in self.particles:
            p.draw(surf)

        self.draw_glow(surf, C_AI, radius_mult=1.8 + self.alert * 0.3, alpha=int(30 + self.alert * 40))

        cx, cy = int(self.x), int(self.y)

        # sombra
        pygame.draw.circle(surf, (10, 3, 3), (cx+2, cy+2), self.radius)
        # corpo
        pygame.draw.circle(surf, self.color_dark, (cx, cy), self.radius)
        pygame.draw.circle(surf, self.color_main, (cx, cy), self.radius - 3)

        # antena
        ax = cx + int(math.sin(time.time()*3) * 2)
        pygame.draw.line(surf, C_AI, (cx, cy - self.radius + 2), (ax, cy - self.radius - 8), 2)
        pygame.draw.circle(surf, C_COIN, (ax, cy - self.radius - 8), 3)

        # olhos — dois pontinhos que "olham" para o jogador
        eye_r = math.radians(self.eye_angle)
        for side in [-1, 1]:
            perp = math.radians(self.eye_angle + 90)
            ex = cx + int(math.cos(eye_r)*5 + math.cos(perp)*side*4)
            ey = cy + int(math.sin(eye_r)*5 + math.sin(perp)*side*4)
            pygame.draw.circle(surf, (10, 5, 5), (ex, ey), 4)
            pygame.draw.circle(surf, (255, 200, 200), (ex, ey), 2)

# ─── Moeda ───────────────────────────────────────────────────────────────────────
class Coin:
    def __init__(self, tx, ty):
        self.x = tx * TILE + TILE // 2
        self.y = ty * TILE + TILE // 2
        self.phase = random.uniform(0, 2 * math.pi)
        self.collected = False

    def draw(self, surf, t):
        if self.collected:
            return
        bob = math.sin(t * 3 + self.phase) * 3
        cx, cy = int(self.x), int(self.y + bob)
        spin = abs(math.cos(t * 2 + self.phase))  # 0..1 simula rotação 3D

        # glow
        glow = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*C_COIN[:3], 60), (14, 14), 12)
        surf.blit(glow, (cx-14, cy-14))

        # corpo achatado (simula perspectiva)
        ew = max(2, int(10 * spin))
        pygame.draw.ellipse(surf, C_COIN, (cx-ew, cy-10, ew*2, 20))
        if ew > 3:
            pygame.draw.ellipse(surf, C_COIN_INNER, (cx-ew+2, cy-8, max(1,(ew-2)*2), 16))
            # símbolo $
            font_small = pygame.font.SysFont("consolas", 10, bold=True)
            lbl = font_small.render("$", True, (200, 140, 0))
            surf.blit(lbl, (cx - lbl.get_width()//2, cy - lbl.get_height()//2))

# ─── Tela de início ──────────────────────────────────────────────────────────────
def draw_start_screen(surf, fonts):
    surf.fill(C_BG)
    t = time.time()

    # título
    title = fonts["title"].render("ROUBE O TESOURO DA IA", True, C_COIN)
    surf.blit(title, (SCREEN_W//2 - title.get_width()//2, 140))

    # subtítulo pulsante
    alpha = int(180 + 75 * math.sin(t * 3))
    sub = fonts["medium"].render("Pressione ENTER para começar", True, (alpha, alpha, alpha))
    surf.blit(sub, (SCREEN_W//2 - sub.get_width()//2, 260))

    # instruções
    lines = [
        ("WASD / Setas", "Mover o personagem"),
        ("Moedas douradas", "Colete para pontuar"),
        ("Robô vermelho", "Foge dele — aumenta de velocidade!"),
        ("60 segundos", "Sobreviva para vencer!"),
    ]
    y = 340
    for key, desc in lines:
        k = fonts["small"].render(f"  {key}:", True, C_HUD_ACCENT)
        d = fonts["small"].render(f"  {desc}", True, C_HUD_TEXT)
        surf.blit(k, (SCREEN_W//2 - 260, y))
        surf.blit(d, (SCREEN_W//2 + 10, y))
        y += 30

    # decoração
    for i in range(6):
        angle = t * 0.5 + i * math.pi / 3
        rx = SCREEN_W//2 + int(math.cos(angle) * 300)
        ry = 80 + int(math.sin(angle) * 30)
        pygame.draw.circle(surf, C_COIN, (rx, ry), 6)
        pygame.draw.circle(surf, C_COIN_INNER, (rx, ry), 3)

# ─── Tela de fim ─────────────────────────────────────────────────────────────────
def draw_end_screen(surf, fonts, won, score, elapsed):
    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    surf.blit(overlay, (0, 0))

    color = C_WIN if won else C_LOSE
    msg = "VOCÊ VENCEU!" if won else "CAPTURADO!"
    title = fonts["title"].render(msg, True, color)
    surf.blit(title, (SCREEN_W//2 - title.get_width()//2, 180))

    s1 = fonts["medium"].render(f"Pontuação: {score} moedas", True, C_COIN)
    s2 = fonts["medium"].render(f"Tempo: {elapsed:.1f}s", True, C_HUD_TEXT)
    surf.blit(s1, (SCREEN_W//2 - s1.get_width()//2, 280))
    surf.blit(s2, (SCREEN_W//2 - s2.get_width()//2, 320))

    t = time.time()
    alpha = int(180 + 75 * math.sin(t * 3))
    again = fonts["small"].render("Pressione ENTER para jogar novamente  |  ESC para sair", True, (alpha, alpha, alpha))
    surf.blit(again, (SCREEN_W//2 - again.get_width()//2, 400))

# ─── HUD ─────────────────────────────────────────────────────────────────────────
def draw_hud(surf, fonts, score, time_left, ai_speed, base_speed):
    # barra de tempo
    bar_w = 300
    bar_x = SCREEN_W//2 - bar_w//2
    bar_y = 10
    ratio = max(0, time_left / GAME_DURATION)

    # cor muda conforme o tempo
    if ratio > 0.5:
        bar_color = C_WIN
    elif ratio > 0.25:
        bar_color = C_COIN
    else:
        bar_color = C_LOSE

    bg = pygame.Surface((bar_w + 4, 20), pygame.SRCALPHA)
    bg.fill((0, 0, 0, 160))
    surf.blit(bg, (bar_x-2, bar_y-2))
    pygame.draw.rect(surf, (40, 40, 60), (bar_x, bar_y, bar_w, 16), border_radius=8)
    pygame.draw.rect(surf, bar_color, (bar_x, bar_y, int(bar_w * ratio), 16), border_radius=8)
    pygame.draw.rect(surf, C_WHITE, (bar_x, bar_y, bar_w, 16), 1, border_radius=8)

    # texto tempo
    time_lbl = fonts["small"].render(f"⏱ {max(0, time_left):.1f}s", True, C_HUD_TEXT)
    surf.blit(time_lbl, (bar_x + bar_w//2 - time_lbl.get_width()//2, bar_y + 1))

    # pontuação
    score_lbl = fonts["medium"].render(f"💰 {score}", True, C_COIN)
    surf.blit(score_lbl, (16, 8))

    # velocidade da IA
    speed_ratio = min(1.0, (ai_speed - base_speed) / (base_speed * 1.5))
    speed_color = (
        int(80 + 175 * speed_ratio),
        int(200 - 130 * speed_ratio),
        int(255 - 185 * speed_ratio)
    )
    speed_lbl = fonts["small"].render(f"🤖 vel: {int(ai_speed)} px/s", True, speed_color)
    surf.blit(speed_lbl, (SCREEN_W - speed_lbl.get_width() - 16, 10))

    # aviso de perigo
    if speed_ratio > 0.6:
        t = time.time()
        alpha = int(128 + 127 * math.sin(t * 6))
        warn = fonts["small"].render("⚠ PERIGO!", True, (255, min(255, 100 + int(alpha*0.5)), 50))
        surf.blit(warn, (SCREEN_W - warn.get_width() - 16, 30))

# ─── Mapa ────────────────────────────────────────────────────────────────────────
def draw_map(surf, walls):
    surf.fill(C_BG)
    # tiles de chão
    for r in range(ROWS):
        for c in range(COLS):
            if (c, r) not in walls:
                pygame.draw.rect(surf, C_FLOOR, (c*TILE, r*TILE, TILE, TILE))
                # grade sutil
                pygame.draw.rect(surf, C_GRID, (c*TILE, r*TILE, TILE, TILE), 1)

    # paredes
    for (c, r) in walls:
        rect = pygame.Rect(c*TILE, r*TILE, TILE, TILE)
        pygame.draw.rect(surf, C_WALL, rect)
        # borda superior/esquerda (highlight)
        if (c, r-1) not in walls:
            pygame.draw.line(surf, C_WALL_EDGE, rect.topleft, rect.topright, 2)
        if (c-1, r) not in walls:
            pygame.draw.line(surf, C_WALL_EDGE, rect.topleft, rect.bottomleft, 2)

# ─── Jogo principal ──────────────────────────────────────────────────────────────
def run_game():
    pygame.init()
    pygame.display.set_caption("Roube o Tesouro da IA")

    # tenta ícone colorido
    icon = pygame.Surface((32, 32), pygame.SRCALPHA)
    pygame.draw.circle(icon, C_COIN, (16, 16), 14)
    pygame.draw.circle(icon, C_COIN_INNER, (16, 16), 8)
    pygame.display.set_icon(icon)

    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    clock = pygame.time.Clock()

    # fontes
    pygame.font.init()
    fonts = {
        "title":  pygame.font.SysFont("consolas", 42, bold=True),
        "medium": pygame.font.SysFont("consolas", 24, bold=True),
        "small":  pygame.font.SysFont("consolas", 17),
    }

    walls = build_walls()
    free = free_tiles(walls)

    # Estado: "start", "playing", "win", "lose"
    state = "start"
    player = None
    ai = None
    coins = []
    particles = []
    start_time = 0.0
    result_time = 0.0

    def new_game():
        nonlocal player, ai, coins, particles, start_time
        # spawn longe das bordas
        safe_free = [(c,r) for (c,r) in free if 1<c<COLS-2 and 1<r<ROWS-2]
        spawn_p = random.choice([t for t in safe_free if t[0] < COLS//3])
        spawn_ai = random.choice([t for t in safe_free if t[0] > COLS*2//3])
        player = Player(*spawn_p)
        ai = AIRobot(*spawn_ai)
        # spawnar 18 moedas em posições aleatórias (não na spawn do player/ai)
        coin_tiles = random.sample(
            [t for t in safe_free if t != spawn_p and t != spawn_ai], 18
        )
        coins.clear()
        for ct in coin_tiles:
            coins.append(Coin(*ct))
        particles.clear()
        start_time = time.time()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)  # trava dt máximo
        t = time.time()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if state in ("start", "win", "lose"):
                        new_game()
                        state = "playing"

        # ─ Tela inicial ─
        if state == "start":
            draw_start_screen(screen, fonts)
            pygame.display.flip()
            continue

        # ─ Tela de fim ─
        if state in ("win", "lose"):
            draw_map(screen, walls)
            for c in coins:
                c.draw(screen, t)
            player.draw(screen)
            ai.draw(screen)
            draw_hud(screen, fonts, player.score,
                     max(0, GAME_DURATION - (result_time - start_time)),
                     ai.speed, AIRobot.BASE_SPEED)
            draw_end_screen(screen, fonts, state == "win", player.score, result_time - start_time)
            pygame.display.flip()
            continue

        # ─ Jogo ativo ─
        elapsed = t - start_time
        time_left = GAME_DURATION - elapsed

        # Input
        keys = pygame.key.get_pressed()
        dx = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        dy = (keys[pygame.K_DOWN]  or keys[pygame.K_s]) - (keys[pygame.K_UP]   or keys[pygame.K_w])
        player.move(dx, dy, walls, dt)
        player.update(dt)

        # IA
        ai.update(dt, (player.x, player.y), walls)

        # Coleta moedas
        for coin in coins:
            if not coin.collected:
                dist = math.hypot(coin.x - player.x, coin.y - player.y)
                if dist < 18:
                    coin.collected = True
                    player.score += 1
                    ai.set_difficulty(player.score)
                    # efeito burst
                    for _ in range(14):
                        particles.append(Particle(coin.x, coin.y, C_COIN, speed=2.5, life=0.6))

        # respawn moedas esgotadas
        remaining = [c for c in coins if not c.collected]
        if len(remaining) < 5:
            occupied = {(int(c.x//TILE), int(c.y//TILE)) for c in remaining}
            occupied.add(player.tile)
            occupied.add(ai.tile)
            new_tiles = random.sample(
                [t for t in free if t not in occupied and
                 1<t[0]<COLS-2 and 1<t[1]<ROWS-2],
                min(8, len(free) - len(occupied))
            )
            for nt in new_tiles:
                coins.append(Coin(*nt))

        # Partículas
        for p in particles[:]:
            p.update(dt)
            if p.life <= 0:
                particles.remove(p)

        # Condições
        dist_ai = math.hypot(ai.x - player.x, ai.y - player.y)
        if dist_ai < 22:
            state = "lose"
            result_time = t
            # explosão ao ser pego
            for _ in range(30):
                particles.append(Particle(player.x, player.y, C_LOSE, speed=3.5, life=1.0))

        if time_left <= 0:
            state = "win"
            result_time = t
            for _ in range(40):
                particles.append(Particle(player.x, player.y, C_WIN, speed=3.0, life=1.2))

        # ─ Render ─
        draw_map(screen, walls)

        for coin in coins:
            coin.draw(screen, t)

        for p in particles:
            p.draw(screen)

        player.draw(screen)
        ai.draw(screen)

        draw_hud(screen, fonts, player.score, time_left, ai.speed, AIRobot.BASE_SPEED)

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    run_game()
