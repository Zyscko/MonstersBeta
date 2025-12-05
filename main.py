import pygame
import random
import math
import asyncio

# --- 1. CONFIGURACIÓN Y CONSTANTES ---
ANCHO = 800
ALTO = 600
FPS = 60
TITULO = "Monster Mode: Supervivencia Post-Apocalíptica"

# Colores
NEGRO = (0, 0, 0)
BLANCO = (255, 255, 255)
ROJO = (200, 0, 0)
VERDE_BRILLANTE = (0, 150, 0)
AZUL_CLARO = (0, 100, 200)
GRIS_OSCURO = (30, 30, 30)
AMARILLO_OSCURO = (180, 160, 0)
NARANJA = (255, 100, 0)
AMARILLO_ITEM = (255, 255, 0)
VERDE_CLARO = (100, 255, 100)

# Inicializar Pygame
pygame.init()
pantalla = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption(TITULO)
reloj = pygame.time.Clock()

# --- 2. FUNCIONES DE DIBUJO DE SPRITES (Pixel Art Simulado) ---

def crear_pixel_sprite(dimension, color_cuerpo, color_ojos=NEGRO):
    superficie = pygame.Surface((dimension, dimension), pygame.SRCALPHA)
    pygame.draw.rect(superficie, color_cuerpo, (0, 0, dimension, dimension))
    
    ojo_size = dimension // 8
    if ojo_size < 1: ojo_size = 1
    
    pygame.draw.rect(superficie, color_ojos, (dimension // 4, dimension // 4, ojo_size, ojo_size))
    pygame.draw.rect(superficie, color_ojos, (dimension - dimension // 4 - ojo_size, dimension // 4, ojo_size, ojo_size))

    return superficie

def crear_item_sprite(tipo):
    superficie = pygame.Surface((16, 16), pygame.SRCALPHA)
    if tipo == 'municion':
        pygame.draw.circle(superficie, NARANJA, (8, 8), 7)
        pygame.draw.rect(superficie, NEGRO, (6, 4, 4, 8))
    elif tipo == 'botiquin':
        pygame.draw.rect(superficie, ROJO, (0, 0, 16, 16))
        pygame.draw.line(superficie, BLANCO, (4, 8), (12, 8), 3)
        pygame.draw.line(superficie, BLANCO, (8, 4), (8, 12), 3)
    return superficie

# Cargamos los ASSETS dibujando
ASSETS = {
    'jugador': crear_pixel_sprite(32, AZUL_CLARO, BLANCO),
    'zombie': crear_pixel_sprite(32, VERDE_BRILLANTE, NEGRO),
    'vampiro': crear_pixel_sprite(32, ROJO, BLANCO),
    'obstaculo': pygame.Surface((64, 32), pygame.SRCALPHA),
    'municion_item': crear_item_sprite('municion'),
    'botiquin_item': crear_item_sprite('botiquin'),
    'fondo': pygame.Surface((ANCHO, ALTO))
}
# Dibujar el coche obstáculo
pygame.draw.rect(ASSETS['obstaculo'], AMARILLO_OSCURO, (0, 0, 64, 32))
pygame.draw.rect(ASSETS['obstaculo'], NEGRO, (10, 5, 44, 10))
pygame.draw.rect(ASSETS['obstaculo'], NEGRO, (4, 27, 8, 5))
ASSETS['fondo'].fill(GRIS_OSCURO)

# --- 3. CLASES DE JUEGO PRINCIPALES (JUGADOR, BALA, MONSTRUO, ITEM) ---

class Jugador(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        self.original_image = ASSETS['jugador']
        self.image = self.original_image
        self.rect = self.image.get_rect()
        self.rect.center = (ANCHO / 2, ALTO / 2)
        self.velocidad = 5
        self.salud = 100
        self.municion = 50
        self.inventario = {'botiquin': 0}
        self.rotacion = 0
        self.ultimo_disparo = pygame.time.get_ticks()

    def update(self):
        self.movimiento()
        self.apuntar()

    def movimiento(self):
        teclas = pygame.key.get_pressed()
        vx, vy = 0, 0
        if teclas[pygame.K_a]: vx = -self.velocidad
        if teclas[pygame.K_d]: vx = self.velocidad
        if teclas[pygame.K_w]: vy = -self.velocidad
        if teclas[pygame.K_s]: vy = self.velocidad

        if vx != 0 and vy != 0:
            factor = self.velocidad / math.sqrt(vx**2 + vy**2)
            vx *= factor
            vy *= factor

        self.rect.x += vx
        self.rect.y += vy
        self.rect.clamp_ip(pantalla.get_rect())

    def apuntar(self):
        pos_raton = pygame.mouse.get_pos()
        dx = pos_raton[0] - self.rect.centerx
        dy = pos_raton[1] - self.rect.centery
        self.rotacion = (180 / math.pi) * math.atan2(-dy, dx)
        self.image = pygame.transform.rotate(self.original_image, self.rotacion)
        self.rect = self.image.get_rect(center=self.rect.center)

    def disparar(self, todos_los_sprites, balas):
        ahora = pygame.time.get_ticks()
        cadencia = 250

        if self.municion > 0 and ahora - self.ultimo_disparo > cadencia:
            self.ultimo_disparo = ahora
            bala = Bala(self.rect.centerx, self.rect.centery, self.rotacion)
            todos_los_sprites.add(bala)
            balas.add(bala)
            self.municion -= 1

    def usar_botiquin(self):
        if self.inventario['botiquin'] > 0 and self.salud < 100:
            self.salud = min(100, self.salud + 30)
            self.inventario['botiquin'] -= 1

class Bala(pygame.sprite.Sprite):
    def __init__(self, x, y, angulo):
        super().__init__()
        self.image = pygame.Surface((6, 6), pygame.SRCALPHA)
        self.image.fill(NARANJA)
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.velocidad = 10

        angulo_rad = math.radians(angulo)
        self.vx = self.velocidad * math.cos(angulo_rad)
        self.vy = -self.velocidad * math.sin(angulo_rad)

    def update(self):
        self.rect.x += self.vx
        self.rect.y += self.vy
        
        if self.rect.bottom < 0 or self.rect.top > ALTO or \
           self.rect.right < 0 or self.rect.left > ANCHO:
            self.kill()

class Obstaculo(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = ASSETS['obstaculo']
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.fijo = True

class Monstruo(pygame.sprite.Sprite):
    def __init__(self, tipo_monstruo, jugador, todos_los_obstaculos):
        super().__init__()
        self.tipo = tipo_monstruo
        self.jugador = jugador
        self.obstaculos = todos_los_obstaculos

        if self.tipo == 'zombie':
            self.image = ASSETS['zombie']
            self.velocidad = 1.5
            self.salud = 10
        elif self.tipo == 'vampiro':
            self.image = ASSETS['vampiro']
            self.velocidad = 2.5
            self.salud = 5

        self.rect = self.image.get_rect()
        borde = random.choice(['top', 'bottom', 'left', 'right'])
        if borde == 'top':
            self.rect.center = (random.randint(0, ANCHO), -50)
        elif borde == 'bottom':
            self.rect.center = (random.randint(0, ANCHO), ALTO + 50)
        elif borde == 'left':
            self.rect.center = (-50, random.randint(0, ALTO))
        elif borde == 'right':
            self.rect.center = (ANCHO + 50, random.randint(0, ALTO))

        self.direccion_evasion_x = 0
        self.direccion_evasion_y = 0
        self.tiempo_evasion = 0

    def update(self):
        self.ia_mejorada()
        if self.salud <= 0:
            self.kill()

    def ia_mejorada(self):
        vx, vy = 0, 0
        if self.tiempo_evasion > 0:
            vx = self.direccion_evasion_x * self.velocidad * 1.5
            vy = self.direccion_evasion_y * self.velocidad * 1.5
            self.tiempo_evasion -= 1

        if self.tiempo_evasion <= 0:
            dx = self.jugador.rect.centerx - self.rect.centerx
            dy = self.jugador.rect.centery - self.rect.centery
            distancia = math.sqrt(dx**2 + dy**2)

            if distancia > 1:
                vx = (dx / distancia) * self.velocidad
                vy = (dy / distancia) * self.velocidad

        self.rect.x += vx
        self.rect.y += vy

        colisiones_obst = pygame.sprite.spritecollide(self, self.obstaculos, False)

        if colisiones_obst:
            self.rect.x -= vx
            self.rect.y -= vy

            obst = colisiones_obst[0]

            evasion_dx = self.rect.centerx - obst.rect.centerx
            evasion_dy = self.rect.centery - obst.rect.centery

            evasion_dist = math.sqrt(evasion_dx**2 + evasion_dy**2)
            if evasion_dist > 0:
                self.direccion_evasion_x = evasion_dx / evasion_dist
                self.direccion_evasion_y = evasion_dy / evasion_dist

            self.tiempo_evasion = 30

class Item(pygame.sprite.Sprite):
    def __init__(self, tipo, x, y):
        super().__init__()
        self.tipo = tipo
        if tipo == 'municion':
            self.image = ASSETS['municion_item']
        else:
            self.image = ASSETS['botiquin_item']

        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

# --- 4. FUNCIONES DE HUD Y UTILERÍAS ---

def dibujar_texto(surf, texto, tamano, x, y, color=BLANCO):
    fuente = pygame.font.Font(None, tamano)
    text_surface = fuente.render(texto, True, color)
    text_rect = text_surface.get_rect()
    text_rect.midtop = (x, y)
    surf.blit(text_surface, text_rect)

def dibujar_hud(surf, jugador):
    barra_ancho = 150
    barra_alto = 20
    relleno = (jugador.salud / 100) * barra_ancho
    borde_rect = pygame.Rect(10, 10, barra_ancho, barra_alto)
    relleno_rect = pygame.Rect(10, 10, relleno, barra_alto)
    pygame.draw.rect(surf, ROJO, relleno_rect)
    pygame.draw.rect(surf, BLANCO, borde_rect, 2)
    dibujar_texto(surf, f"HP: {int(jugador.salud)}%", 20, 85, 12, BLANCO)
    
    dibujar_texto(surf, f"MUNICIÓN: {jugador.municion}", 30, ANCHO - 100, 10, AMARILLO_ITEM)
    dibujar_texto(surf, f"Botiquines: {jugador.inventario['botiquin']}", 30, ANCHO - 100, 40, VERDE_CLARO)
    dibujar_texto(surf, f"Usar Botiquín: [E] / [Clic Derecho]", 20, ANCHO - 100, 70, VERDE_CLARO)
    dibujar_texto(surf, "Movimiento: [WASD] / Disparar: [Clic Izquierdo]", 20, ANCHO / 2, 580, BLANCO)

def soltar_item(x, y):
    if random.random() < 0.4:
        if random.random() < 0.6:
            nuevo_item = Item('municion', x, y)
        else:
            nuevo_item = Item('botiquin', x, y)
        todos_los_sprites.add(nuevo_item)
        items.add(nuevo_item)

# --- 5. INICIALIZACIÓN DE OBJETOS ---

todos_los_sprites = pygame.sprite.Group()
monstruos = pygame.sprite.Group()
obstaculos = pygame.sprite.Group()
balas = pygame.sprite.Group()
items = pygame.sprite.Group()

obstaculo1 = Obstaculo(ANCHO / 4, ALTO / 2)
obstaculo2 = Obstaculo(ANCHO * 3 / 4, ALTO / 4)
obstaculos.add(obstaculo1, obstaculo2)
todos_los_sprites.add(obstaculo1, obstaculo2)

jugador = Jugador()
todos_los_sprites.add(jugador)

def generar_monstruos(cantidad):
    tipos = ['zombie', 'vampiro']
    for _ in range(cantidad):
        tipo = random.choice(tipos)
        m = Monstruo(tipo, jugador, obstaculos)
        todos_los_sprites.add(m)
        monstruos.add(m)

generar_monstruos(5)

# --- 6. BUCLE PRINCIPAL (ASÍNCRONO para PyScript) ---

async def main_loop():
    ejecutando = True
    while ejecutando:
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT or (evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE):
                ejecutando = False
            
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_e:
                jugador.usar_botiquin()

            if evento.type == pygame.MOUSEBUTTONDOWN:
                if evento.button == 1:
                    jugador.disparar(todos_los_sprites, balas)
                if evento.button == 3:
                    jugador.usar_botiquin()
            if evento.type == pygame.KEYDOWN and evento.key == pygame.K_SPACE:
                jugador.disparar(todos_los_sprites, balas)

        todos_los_sprites.update()

        colisiones_jugador = pygame.sprite.spritecollide(jugador, monstruos, False)
        if colisiones_jugador:
            jugador.salud -= 0.5
            if jugador.salud <= 0:
                ejecutando = False

        colisiones_disparo = pygame.sprite.groupcollide(balas, monstruos, True, False)
        for bala, monstruos_alcanzados in colisiones_disparo.items():
            for monstruo in monstruos_alcanzados:
                monstruo.salud -= 10
                if monstruo.salud <= 0:
                    soltar_item(monstruo.rect.centerx, monstruo.rect.centery)
                    monstruo.kill()

        colisiones_item = pygame.sprite.spritecollide(jugador, items, True)
        for item in colisiones_item:
            if item.tipo == 'municion':
                jugador.municion += random.randint(10, 20)
            elif item.tipo == 'botiquin':
                jugador.inventario['botiquin'] += 1

        if len(monstruos) < 15:
            if random.random() < 0.03:
                generar_monstruos(1)

        pantalla.blit(ASSETS['fondo'], (0, 0))
        todos_los_sprites.draw(pantalla)
        dibujar_hud(pantalla, jugador)

        pygame.display.flip()

        reloj.tick(FPS)
        await asyncio.sleep(0)

# La función principal para PyScript/Pyodide
asyncio.run(main_loop())
[project]
name = "monster-mode"
version = "0.1.0"
description = "A Pygame survival game adapted for PyScript."
authors = ["Your Name <your.email@example.com>"]
license = "MIT"
keywords = ["pyscript", "pygame", "game", "web"]
classifiers = [
    "Development Status :: 3 - Alpha",
    "Programming Language :: Python :: 3",
    "License :: OSI Approved :: MIT License",
    "Operating System :: WASM",
]
packages = [
    "pygame_wasm" # ESTO ES LO ESENCIAL
]
