import pygame
import sys
import random

# 1. Inicialização do Pygame
pygame.init()
pygame.font.init()

# 2. Configurações da Tela e FPS
LARGURA, ALTURA = 800, 600
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Breakout Clássico")
relogio = pygame.time.Clock()

# Cores (RGB)
PRETO = (10, 10, 10)
BRANCO = (255, 255, 255)
AZUL = (50, 150, 255)
AZUL_ESCURO = (20, 100, 200)
VERMELHO = (255, 50, 50)
AMARELO = (255, 200, 0)
CINZA = (50, 50, 50)

# 3. Configurações dos Objetos
# Barra (Paddle)
largura_barra, altura_barra = 120, 15
barra = pygame.Rect(LARGURA // 2 - largura_barra // 2, ALTURA - 40, largura_barra, altura_barra)
velocidade_barra = 7

# Bola
tamanho_bola = 12
bola = pygame.Rect(LARGURA // 2, ALTURA // 2, tamanho_bola, tamanho_bola)
bola_dx = 5 * random.choice((1, -1))
bola_dy = -5 

# Configuração da Matriz de Blocos (Bricks)
linhas, colunas = 5, 10
largura_bloco = 70
altura_bloco = 20
espacamento = 8
margem_superior = 80
margem_esquerda = (LARGURA - (colunas * (largura_bloco + espacamento) - espacamento)) // 2

# Botão de Reiniciar (Posição e Tamanho)
botao_reiniciar = pygame.Rect(LARGURA // 2 - 100, ALTURA // 2 + 40, 200, 50)

# Função para construir/resetar os blocos na tela
def criar_blocos():
    lista_blocos = []
    for l in range(linhas):
        for c in range(colunas):
            x = margem_esquerda + c * (largura_bloco + espacamento)
            y = margem_superior + l * (altura_bloco + espacamento)
            lista_blocos.append(pygame.Rect(x, y, largura_bloco, altura_bloco))
    return lista_blocos

blocos = criar_blocos()

# 4. Estado Inicial do Jogo
score = 0
vidas = 3
fonte = pygame.font.SysFont("Arial", 24, bold=True)
fonte_fim = pygame.font.SysFont("Arial", 50, bold=True)

game_over = False
vitoria = False

# --- LOOP PRINCIPAL DO JOGO ---
while True:
    posicao_mouse = pygame.mouse.get_pos()

    # Eventos do Jogo
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # Detectar clique no botão de Reiniciar quando o jogo acabar
        if game_over or vitoria:
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if botao_reiniciar.collidepoint(evento.pos):
                    # ---- LÓGICA DE REINICIALIZAÇÃO ----
                    score = 0
                    vidas = 3
                    game_over = False
                    vitoria = False
                    blocos = criar_blocos()
                    # Reseta Barra e Bola
                    barra.x = LARGURA // 2 - largura_barra // 2
                    bola.x = LARGURA // 2
                    bola.y = ALTURA // 2
                    bola_dy = -5
                    bola_dx = 5 * random.choice((1, -1))

    # Se o jogo estiver rodando normalmente, atualiza a física
    if not game_over and not vitoria:
        
        # MOVIMENTO DA BARRA
        teclas = pygame.key.get_pressed()
        if teclas[pygame.K_LEFT]:
            barra.x -= velocidade_barra
        if teclas[pygame.K_RIGHT]:
            barra.x += velocidade_barra

        # Trava a barra nas bordas
        if barra.left < 0:
            barra.left = 0
        if barra.right > LARGURA:
            barra.right = LARGURA

        # MOVIMENTO DA BOLA
        bola.x += bola_dx
        bola.y += bola_dy

        # COLISÃO DA BOLA COM AS PAREDES
        if bola.left <= 0 or bola.right >= LARGURA:
            bola_dx *= -1  
        if bola.top <= 0:
            bola_dy *= -1  

        # COLISÃO DA BOLA COM A BARRA
        if bola.colliderect(barra):
            bola_dy = -abs(bola_dy) 

        # COLISÃO DA BOLA COM OS BLOCOS
        for bloco in blocos[:]:  
            if bola.colliderect(bloco):
                blocos.remove(bloco)
                bola_dy *= -1
                score += 100  # Pontuação limpa e direta
                break  

        # BOLA CAIU NO FUNDO (Perde Vida)
        if bola.bottom > ALTURA:
            vidas -= 1
            if vidas <= 0:
                game_over = True
            else:
                # Reseta apenas a bola para continuar o jogo
                bola.x = LARGURA // 2
                bola.y = ALTURA // 2
                bola_dy = -5  
                bola_dx = 5 * random.choice((1, -1))

        # Checar vitória
        if len(blocos) == 0:
            vitoria = True

    # --- DESENHAR NA TELA ---
    tela.fill(PRETO)

    # Elementos do jogo
    pygame.draw.rect(tela, AZUL, barra)
    pygame.draw.ellipse(tela, BRANCO, bola)

    for bloco in blocos:
        pygame.draw.rect(tela, VERMELHO, bloco)

    # DESENHAR HUD (Pontuação Clara e Vidas no topo)
    texto_score = fonte.render(f"PONTUAÇÃO: {score}", True, BRANCO)
    texto_vidas = fonte.render(f"VIDAS: {vidas}", True, AMARELO)
    tela.blit(texto_score, (20, 20))
    tela.blit(texto_vidas, (LARGURA - 140, 20))

    # TELAS DE FIM DE JOGO E BOTÃO REINICIAR
    if game_over or vitoria:
        # Escurece levemente o fundo do jogo atrás do menu
        superficie_fundo = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        superficie_fundo.fill((0, 0, 0, 150)) # Transparência
        tela.blit(superficie_fundo, (0,0))

        if game_over:
            texto_fim = fonte_fim.render("GAME OVER", True, VERMELHO)
            tela.blit(texto_fim, (LARGURA // 2 - texto_fim.get_width() // 2, ALTURA // 2 - 60))
        elif vitoria:
            texto_fim = fonte_fim.render("VITÓRIA!", True, AMARELO)
            tela.blit(texto_fim, (LARGURA // 2 - texto_fim.get_width() // 2, ALTURA // 2 - 60))

        # Efeito Visual de Hover no Botão (Muda de cor se o mouse estiver em cima)
        if botao_reiniciar.collidepoint(posicao_mouse):
            pygame.draw.rect(tela, AZUL, botao_reiniciar, border_radius=8)
        else:
            pygame.draw.rect(tela, AZUL_ESCURO, botao_reiniciar, border_radius=8)

        # Texto interno do Botão centralizado perfeitamente
        texto_botao = fonte.render("REINICIAR", True, BRANCO)
        rect_texto_botao = texto_botao.get_rect(center=botao_reiniciar.center)
        tela.blit(texto_botao, rect_texto_botao)

    # Atualiza a tela e define FPS
    pygame.display.flip()
    relogio.tick(60)