from dataclasses import dataclass
import pyxel
import math
import random

#CORES permitidas: 
#COLOR_BLACK
#COLOR_NAVY
#COLOR_PURPLE
#COLOR_GREEN
#COLOR_BROWN
#COLOR_DARK_BLUE
#COLOR_LIGHT_BLUE
#COLOR_WHITE
#COLOR_RED
#COLOR_ORANGE
#COLOR_YELLOW
#COLOR_LIME
#COLOR_CYAN
#COLOR_GRAY
#COLOR_PINK
#COLOR_PEACH

#Classe que define as mercadorias para pontuação
#Devem ser coletadas pelo jogador
@dataclass
class Merch:
    x:int
    y:int
    points:int

    def get_color(self):
        match self.points:
            case 10:
                return pyxel.COLOR_CYAN
            case 20:
                return pyxel.COLOR_LIME
            case 40:
                return pyxel.COLOR_PINK
            case 80:
                return pyxel.COLOR_PEACH
            case -10:
                return pyxel.COLOR_DARK_BLUE
            case -30:
                return pyxel.COLOR_ORANGE
            case -50:
                return pyxel.COLOR_RED
            case _:
                return "Unknown Status"

# Classe para as informações das naves
@dataclass
class Ship:
    x:int
    y:int
    rotation: float = 0 #angulo de rotação (radianos)
    rotation_dir: int = 0 # -1=esquerda, 0=sem rotação, 1=direita
    acceleration: int = 0
    exploded:bool = False
    points:int = 0
    lives:int = 3
    
##########################
### Definição de constantes para configuração
##########################
#Constantes para configuração do movimento das naves
SCREEN_WIDTH = 300
SCREEN_HEIGHT = 300
SHIP_START_POSITION = { 'x': 50, 'y': 50 }
SHIP_RADIUS = 8
ROTATION_SPEED = 0.03
TOP_SPEED = 10
MAX_ACCELERATION = 2
ACCELERATION_DELTA = 0.02
GRAVITY_STRENGTH = 120
#Constantes para definição da estrela
STAR_POSITION = { 'x': 150, 'y': 150 }
STAR_SCALE = 3
STAR_RADIUS = 8 * STAR_SCALE
STAR_COLOR = '#F5A927'
MERCH_RADIUS = 2

#Definições de pontuação para distribuição aleatória
POINTS = [10,20,-10,40,-30,80,-50]
WEIGHTS = [10,11,20,21,40,41,42]
WEIGHT_BUDGET = 1000

#Mercadorias que podem ser coletadas pelo jogador
MERCHS_IN_PLAY = []

auditoria = { 'dv':{},'np':{} }

#################################
### Funções para o controle da movimentação das naves
#################################
def set_rotation(ship, direction) :
    if ship.rotation_dir == direction :
        return
    if ship.rotation_dir == -direction :
        ship.rotation_dir = 0
    else:
        ship.rotation_dir = direction

def unset_rotation(ship, direction) :
    if ship.rotation_dir == direction :
        ship.rotation_dir = 0
    elif ship.rotation_dir == -direction :
        return
    
def rotate_ship(ship):
    if ship.rotation_dir != 0:
        ship.rotation += ship.rotation_dir*ROTATION_SPEED

def get_gravity_vector(obj):
    dx = STAR_POSITION['x'] - obj.x
    dy = STAR_POSITION['y'] - obj.y
    distance = math.sqrt(dx * dx + dy * dy)
    if distance == 0:
        return { 'x': 0, 'y': 0 }
    gravity = GRAVITY_STRENGTH / (distance * distance)
    return { 'x': (dx / distance) * gravity, 'y': (dy / distance) * gravity }

def move_ship(ship):
    #Propulsores da nave
    # Vetor que determina a direção de movimento da nave
    direction_vec = { 'x': math.cos(ship.rotation), 'y': math.sin(ship.rotation) }
    gravity_vec = get_gravity_vector(ship)
    auditoria['dv']= direction_vec
    ship.x += direction_vec['x'] * ship.acceleration + gravity_vec['x']
    ship.y += direction_vec['y'] * ship.acceleration + gravity_vec['y']

def set_acceleration(ship, magnitude):
    ship.acceleration += magnitude * ACCELERATION_DELTA
    if ship.acceleration > MAX_ACCELERATION :
        ship.acceleration = MAX_ACCELERATION
    elif (ship.acceleration < 0):
        ship.acceleration = 0

#####################
#### Funções de inicialização das Mercadorias (pontos)
#####################
# Seleção aleatória com base em pesos
def select_points():
    total = 0
    for w in WEIGHTS:
        total += w
    # Número aleatório [1, total]
    rd = random.randint(1,total)
    cursor = 0
    for i in range(len(WEIGHTS)):
        cursor += WEIGHTS[i]
        if (cursor >= rd):
            return (POINTS[i],WEIGHTS[i])
    return -10
    
def spawn_scrap():
   budget = WEIGHT_BUDGET
   while budget > 0:
       p,w = select_points()
       # Cria a mercadoria em uma posição aleatória dentro do mapa (entre 0 e 300)
       #TO-DO: criar lógica para evitar que seja criada muito próxima da estrela
       #TO-DO: Criar lógica para espalhar melhor os pontos no mapa
       scrap = Merch(random.randint(0,300),random.randint(0,300),p)
       MERCHS_IN_PLAY.append(scrap)
       budget -= w

def move_scrap(scrap):
    gravity_vec = get_gravity_vector(scrap)
    scrap.x += gravity_vec['x']
    scrap.y += gravity_vec['y']

###########################
#### Funções para verificação de colisões
###########################

def get_position(obj):
    if isinstance(obj, dict):
        return obj['x'], obj['y']
    return obj.x, obj.y

def check_distance_collision(obj_a, obj_b, radius_a, radius_b):
    ax, ay = get_position(obj_a)
    bx, by = get_position(obj_b)
    dx = ax - bx
    dy = ay - by
    return math.sqrt(dx * dx + dy * dy) <= radius_a + radius_b

def reset_ship(ship):
    ship.x = SHIP_START_POSITION['x']
    ship.y = SHIP_START_POSITION['y']
    ship.rotation = 0
    ship.rotation_dir = 0
    ship.acceleration = 0
    ship.exploded = False

#Verifica colisões das mercadorias
def check_scrap_collision(ship):
    collected = []
    swallowed = []
    for scrap in MERCHS_IN_PLAY[:]:
        if check_distance_collision(ship, scrap, SHIP_RADIUS, MERCH_RADIUS):
            ship.points += scrap.points
            MERCHS_IN_PLAY.remove(scrap)
            collected.append(scrap)
        elif check_distance_collision(scrap, STAR_POSITION, MERCH_RADIUS, STAR_RADIUS):
            MERCHS_IN_PLAY.remove(scrap)
            swallowed.append(scrap)
    #RETORNA: Lista de Merchs pegos pela nave, lista de Merchs engolidos pela estrela
    return collected, swallowed
    
# Verifica colisões da nave
def check_collisions(ship):
    if ship.lives <= 0:
        ship.lives = 0
        return
    hit_star = check_distance_collision(ship, STAR_POSITION, SHIP_RADIUS, STAR_RADIUS)
    hit_border = ship.x < 0 or ship.x > SCREEN_WIDTH or ship.y < 0 or ship.y > SCREEN_HEIGHT
    if hit_star or hit_border:
        ship.lives -= 1
        if ship.lives <= 0:
            ship.lives = 0
            ship.acceleration = 0
            ship.rotation_dir = 0
        else:
            reset_ship(ship)

######################
### Classe principal da game engine
######################
class App:
    c_needle = Ship(SHIP_START_POSITION['x'],SHIP_START_POSITION['y'])
    c_wedge = Ship(250,250)

    def __init__(self):
        pyxel.init(SCREEN_WIDTH, SCREEN_HEIGHT)
        pyxel.load("my_resource.pyxres")
        self.x = 0
        spawn_scrap()
        pyxel.run(self.update, self.draw)
        
    # Processa a entrada de teclado do usuário
    def processa_teclado(self):
        if pyxel.btn(pyxel.KEY_W):
            set_acceleration(self.c_needle, 1)
        elif pyxel.btn(pyxel.KEY_S):
            set_acceleration(self.c_needle, -1)
        if pyxel.btn(pyxel.KEY_A):
            set_rotation(self.c_needle, -1)
        elif pyxel.btn(pyxel.KEY_D):
            set_rotation(self.c_needle, 1)

        if not pyxel.btn(pyxel.KEY_A):
            unset_rotation(self.c_needle, -1)
        if not pyxel.btn(pyxel.KEY_D):
            unset_rotation(self.c_needle, 1)

    #Atualiza as informações do jogo ANTES de desenhar cada frame
    # 1. Verifica se há alguma tecla pressionada
    # 2. Aplica rotação na Nave
    # 3. Aplica o movimento da nave
    def update(self):
        if self.c_needle.lives <= 0:
            return
        self.processa_teclado()
        rotate_ship(self.c_needle)
        move_ship(self.c_needle)
        # Mover as caixas
        for scrap in MERCHS_IN_PLAY:
            move_scrap(scrap)
        check_scrap_collision(self.c_needle)
        check_collisions(self.c_needle)

    #Faz o desenho da tela do jogo
    def draw(self):
        pyxel.cls(0)
        needle = self.c_needle
        if needle.lives <= 0:
            pyxel.text(132, 140, "GAME OVER", pyxel.COLOR_RED)
            pyxel.text(118, 152, f"Pontos: {needle.points}", pyxel.COLOR_WHITE)
            return
        wedge = self.c_wedge
        # Estrela no centro da tela
        pyxel.blt(STAR_POSITION['x'], STAR_POSITION['y'], 0, 24, 0, 16, 16, scale=STAR_SCALE)
        # Nave do Jogador 1 (Needle)
        pyxel.blt(needle.x, needle.y, 0, 8, 8, 16, 16, rotate=math.degrees(needle.rotation)+90, colkey=0)
        for scrap in MERCHS_IN_PLAY:
            pyxel.circ(scrap.x, scrap.y, 2, col=scrap.get_color())
        #pyxel.text(48, 100, "Pyxel Code Maker", pyxel.rndi(1, 15))
        pyxel.text(10, 5, f"Vidas: {needle.lives}", pyxel.COLOR_WHITE)
        pyxel.text(10, 12, f"Pontos: {needle.points}", pyxel.COLOR_WHITE)
        # Remover Texto Abaixo. Usado apenas para auxiliar no desenvolvimento
        #pyxel.text(10, 25, f"DV: {auditoria['dv']}", pyxel.COLOR_WHITE)
        #pyxel.text(10, 35, f"Need: x:{needle.x} y:{needle.y} r:{needle.rotation}", pyxel.COLOR_WHITE)
    
App()
