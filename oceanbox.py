# -*- coding: utf-8 -*-
"""
OCEANBOX: CIVILIZACIONES DEL ABISMO
===================================
Simulador de dios en 2,5D. Unos peces primitivos (los
"cromañones del mar") empiezan a evolucionar: descubren el fuego en las
fumarolas, construyen cuevas y chozas, cultivan algas, fundan religiones,
inventan la escritura, la electricidad y el transporte... hasta formar
naciones con conflictos: guerras raciales, religiosas y territoriales.

Dos modos de juego:
 - MODO HISTORIA: empiezas con un solo pez y construyes tu ciudad (tú eliges
   qué y dónde) sobreviviendo al frío, al hambre, a otros pueblos y a las
   crisis de una campaña con capítulos. Si tu pueblo muere o pierde la
   esperanza, pierdes.
 - MODO DIOS: controlas el océano entero con poderes divinos.

Requisitos:  python3 -m pip install pygame
Ejecutar:    python3 oceanbox.py

CONTROLES
  Clic izquierdo ....... usar el poder seleccionado (algunos se pueden mantener)
  1-9 .................. elegir poder
  TAB .................. cambiar entre las pestañas MUNDO y GENÉTICA
  ESPACIO .............. pausa
  V .................... velocidad (x1, x2, x5)
  F11 o F .............. pantalla completa
  H .................... ayuda
  G .................... truco: +150 de conocimiento para todas las civilizaciones
  ESC .................. volver al menú principal
"""
import math
import random
import sys

import pygame

# ---------------------------------------------------------------------------
# CONFIGURACIÓN
# ---------------------------------------------------------------------------
ANCHO, ALTO = 1280, 760
PANEL = 280
MW = ANCHO - PANEL          # ancho del mapa
T = 20                      # tamaño de casilla
COLS, FILAS = MW // T, ALTO // T
FPS = 60
PANTALLA_COMPLETA_AL_INICIO = False   # pon True para arrancar en pantalla completa
DIA = 60.0                  # duración de un día completo (segundos)
MAX_PECES = 450
MAX_CIVS = 8
DEPURAR = False
GRID = 60                   # rejilla espacial

ARENA, ROCA, ALGAS, ARRECIFE, ABISMO, FUMAROLA = range(6)
COMIDA_T = (ALGAS, ARRECIFE)
MATERIAL_T = (ROCA, ARRECIFE)

ERAS = ["Prehistoria", "Era Tribal", "Antigüedad", "Era Industrial", "Era Moderna"]
TITULOS = ["Clan", "Tribu", "Reino", "Nación", "República"]


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def mezcla(c1, c2, t):
    t = clamp(t, 0, 1)
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def oscuro(c, f=0.6):
    return tuple(int(v * f) for v in c)


def claro(c, f=0.4):
    return tuple(int(v + (255 - v) * f) for v in c)


def dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


# ---------------------------------------------------------------------------
# RAZAS, TECNOLOGÍAS, EDIFICIOS, RELIGIONES
# ---------------------------------------------------------------------------
RAZAS = {
    "aletarroja": dict(nombre="Aletarrojas", color=(235, 120, 60), aleta=(190, 35, 35),
                       rasgo="Guerreros: +30% fuerza", fuerza=1.3),
    "escamazul": dict(nombre="Escamazules", color=(70, 135, 225), aleta=(35, 75, 165),
                      rasgo="Sabios: +30% conocimiento", saber=1.3),
    "rayado": dict(nombre="Rayados", color=(240, 210, 70), aleta=(70, 60, 30),
                   rasgo="Fértiles: +35% natalidad", fertil=1.35),
    "globito": dict(nombre="Globitos", color=(125, 195, 95), aleta=(70, 130, 50),
                    rasgo="Resistentes: +50% vida", hp=1.5, ancho=0.7),
    "pezluna": dict(nombre="Pecesluna", color=(175, 125, 225), aleta=(110, 70, 170),
                    rasgo="Devotos: +60% conversión", fe=1.6),
    "bigotudo": dict(nombre="Bigotudos", color=(160, 120, 85), aleta=(100, 75, 50),
                     rasgo="Trabajadores: +30% producción", trabajo=1.3),
}
ORDEN_RAZAS = list(RAZAS.keys())


def rasgo(raza, clave):
    return RAZAS[raza].get(clave, 1.0)


# req: None | "fumarola" | "contacto" | "pobN" | id de otra tecnología
TECHS = [
    dict(id="fuego", nombre="Descubrir el fuego", era=0, coste=40, req="fumarola",
         req_txt="Un explorador debe encontrar una fumarola", desc="Hogueras en las fumarolas termales"),
    dict(id="herramientas", nombre="Herramientas de concha", era=0, coste=50, req=None,
         req_txt="", desc="+50% en recolección y construcción"),
    dict(id="refugios", nombre="Refugios", era=0, coste=60, req="pob10",
         req_txt="Población de 10 peces", desc="Cada pez tendrá su casa"),
    dict(id="agricultura", nombre="Cultivo de algas", era=1, coste=100, req=None,
         req_txt="", desc="Granjas de algas"),
    dict(id="espiritualidad", nombre="Espiritualidad", era=1, coste=100, req=None,
         req_txt="", desc="Religiones y templos"),
    dict(id="lanzas", nombre="Lanzas de espina", era=1, coste=120, req=None,
         req_txt="", desc="Guerreros y guerras"),
    dict(id="escritura", nombre="Escritura", era=2, coste=180, req=None,
         req_txt="", desc="+25% conocimiento"),
    dict(id="educacion", nombre="Educación", era=2, coste=200, req="escritura",
         req_txt="Requiere Escritura", desc="Escuelas"),
    dict(id="comercio", nombre="Comercio", era=2, coste=200, req="contacto",
         req_txt="Contactar con otra civilización", desc="Rutas comerciales"),
    dict(id="electricidad", nombre="Electricidad", era=3, coste=320, req=None,
         req_txt="", desc="Centrales de anguilas eléctricas"),
    dict(id="transporte", nombre="Transporte", era=3, coste=350, req="electricidad",
         req_txt="Requiere Electricidad", desc="Submarinos de burbujas"),
    dict(id="fabricas", nombre="Fábricas", era=3, coste=380, req=None,
         req_txt="", desc="Producción industrial de materiales"),
    dict(id="medicina", nombre="Medicina", era=4, coste=500, req=None,
         req_txt="", desc="Hospitales: viven más"),
    dict(id="comunicaciones", nombre="Red de coral", era=4, coste=550, req="pob50",
         req_txt="Población de 50 peces", desc="Antenas: +30% conocimiento"),
    dict(id="torpedos", nombre="Torpedos", era=4, coste=600, req=None,
         req_txt="", desc="Armas de largo alcance"),
]
TECH = {t["id"]: t for t in TECHS}

# tipo: (coste materiales, trabajo, vida, tamaño, tecnología necesaria)
EDIF = {
    "centro": (0, 1, 250, 14, None),
    "casa": (12, 7, 40, 8, "refugios"),
    "granja": (20, 10, 40, 11, "agricultura"),
    "templo": (35, 18, 80, 11, "espiritualidad"),
    "cuartel": (35, 14, 80, 10, "lanzas"),
    "escuela": (45, 18, 60, 11, "educacion"),
    "central": (70, 25, 80, 12, "electricidad"),
    "estacion": (55, 18, 60, 10, "transporte"),
    "fabrica": (80, 25, 90, 13, "fabricas"),
    "hospital": (65, 22, 60, 11, "medicina"),
    "antena": (60, 20, 50, 8, "comunicaciones"),
    "brasero": (15, 6, 30, 7, "fuego"),
    "enfermeria": (25, 10, 40, 9, "herramientas"),
}
NOMBRES_EDIF = {
    "centro": ["Cueva del clan", "Gran hoguera", "Palacio", "Ayuntamiento", "Rascacielos de gobierno"],
    "casa": ["Cueva", "Choza de algas", "Casa de coral", "Edificio de viviendas", "Torre de cristal"],
    "granja": ["Granja de algas"] * 5, "templo": ["Templo"] * 5, "cuartel": ["Cuartel"] * 5,
    "escuela": ["Escuela"] * 5, "central": ["Central de anguilas"] * 5, "estacion": ["Estación de submarinos"] * 5,
    "fabrica": ["Fábrica"] * 5, "hospital": ["Hospital"] * 5, "antena": ["Antena de coral"] * 5,
    "brasero": ["Brasero termal"] * 5, "enfermeria": ["Enfermería"] * 5,
}

# Mutaciones aleatorias: (nombre, descripción, peso relativo)
MUTACIONES = {
    "down": ("Síndrome de Down", "Aprende a su ritmo y une a su comunidad: calma las tensiones internas", 3),
    "genio": ("Superinteligencia", "x4 sabiduría y a veces hace grandes descubrimientos", 2),
    "seis_aletas": ("Seis aletas", "Nada un 50% más rápido y es más fuerte", 3),
    "gigante": ("Gigantismo", "El doble de grande y fuerte, pero come el doble", 2),
    "albino": ("Albino", "Escamas blancas; predica con el doble de fervor", 3),
    "luminoso": ("Bioluminiscente", "Brilla en la oscuridad", 3),
    "longevo": ("Longevidad extrema", "Vive el doble", 2),
    "dos_cabezas": ("Dos cabezas", "Piensa por dos: +50% sabiduría", 2),
}
ORDEN_MUT = list(MUTACIONES.keys())
MULTIPLICADORES = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
PORCENTAJES_MUT = [0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5]
ECONOMIAS = ["pobre", "normal", "rica"]

PREFIJOS_REL = ["Culto de", "Iglesia de", "Orden de", "Hermandad de", "Los Hijos de", "Secta de"]
DEIDADES = ["la Gran Perla", "la Marea Eterna", "el Tridente Sagrado", "la Ballena Madre",
            "la Luz del Abismo", "la Corriente Santa", "el Coral Primordial", "la Espiral Dorada",
            "la Anguila Divina", "el Ojo de la Fosa"]
COLORES_REL = [(255, 215, 90), (240, 90, 120), (120, 230, 230), (200, 140, 255),
               (255, 150, 60), (150, 255, 140), (255, 255, 255), (90, 160, 255)]

SILABAS = ["bur", "bu", "ja", "es", "ca", "mon", "a", "le", "ti", "na", "pe", "ce", "ri", "co",
           "ral", "ma", "re", "lo", "fi", "no", "gu", "pi", "to", "sal", "mo", "ne", "ta", "la"]
LUGARES_A = ["Cora", "Mare", "Abi", "Burbu", "Arre", "Espu", "Neri", "Alga", "Perla", "Ostra",
             "Ondi", "Salo", "Turque", "Abri", "Escol", "Fonda"]
LUGARES_B = ["lia", "nia", "sal", "jon", "cifa", "mar", "tea", "dora", "luna", "via", "rena", "zul"]


def nombre_pez(rnd=random):
    n = "".join(rnd.choice(SILABAS) for _ in range(rnd.randint(2, 3)))
    return n.capitalize()


def nombre_lugar(usados):
    for _ in range(50):
        n = random.choice(LUGARES_A) + random.choice(LUGARES_B)
        if n not in usados:
            return n
    return n + str(len(usados))


class Religion:
    contador = 0

    def __init__(self, usadas):
        Religion.contador += 1
        self.id = Religion.contador
        libres = [d for d in DEIDADES if d not in usadas] or DEIDADES
        self.deidad = random.choice(libres)
        self.nombre = (random.choice(PREFIJOS_REL) + " " + self.deidad).replace(" de el ", " del ")
        self.color = COLORES_REL[(self.id - 1) % len(COLORES_REL)]
        self.simbolo = (self.id - 1) % 4
        self.belicosa = random.random() < 0.4


# ---------------------------------------------------------------------------
# PEZ
# ---------------------------------------------------------------------------
SUELDOS = {"sabio": 0.13, "sacerdote": 0.09, "constructor": 0.06, "guerrero": 0.06, "obrero": 0.045,
           "granjero": 0.045, "recolector": 0.035, "profeta": 0.02}
PERSISTENTES = ("ir_recurso", "recolectando", "volviendo", "explorando")


class Pez:
    def __init__(self, civ, raza, x, y, edad=None, padre=None):
        self.civ = civ
        self.raza = raza
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.ang = random.uniform(0, math.tau)
        self.edad = edad if edad is not None else random.uniform(18, 60)
        self.vida_max = random.uniform(170, 240)
        self.hambre = random.uniform(0, 40)
        self.hpmax = 10 * rasgo(raza, "hp")
        self.hp = self.hpmax
        self.rol = "recolector"
        self.estado = "nadando"
        self.obj = None
        self.obj_ed = None
        self.obj_pez = None
        self.t_acc = 0.0
        self.carga = None
        self.recurso = "comida"
        self.casa = None
        self.religion = civ.religion_oficial if civ else None
        self.profeta = False
        self.nombre = nombre_pez()
        self.tp = random.uniform(0, 0.3)
        self.fase = random.uniform(0, 10)
        self.vivo = True
        self.bajas = 0
        self.puesto = (random.uniform(-14, 14), random.uniform(-14, 14))
        self.t_disparo = 0.0
        # genética elegida por el jugador en la pestaña "Genética"
        g = civ.mundo.gen
        self.fuerza = MULTIPLICADORES[g["fuerza"]] * random.uniform(0.85, 1.15)
        self.sabiduria = MULTIPLICADORES[g["sabiduria"]] * random.uniform(0.85, 1.15)
        self.vida_max *= MULTIPLICADORES[g["longevidad"]]
        self.vel_mult = 1.0
        self.tam_mult = 1.0
        self.hambre_mult = 1.0
        self.fe_mult = 1.0
        # economía de nacimiento
        base = padre.riqueza * 0.7 + random.uniform(0, 20) if padre is not None else random.uniform(15, 60)
        eco = ECONOMIAS[g["economia"]]
        if eco == "pobre":
            base = min(base, random.uniform(0, 18))
        elif eco == "rica":
            base = max(base, random.uniform(70, 100))
        self.riqueza = clamp(base, 0, 100)
        # mutaciones
        self.mutacion = None
        if random.random() < PORCENTAJES_MUT[g["mutacion"]]:
            self.mutacion = random.choices(ORDEN_MUT, weights=[MUTACIONES[k][2] for k in ORDEN_MUT])[0]
            self.aplicar_mutacion()
        self.t_genio = random.uniform(30, 60)
        self.frio = 0.0
        self.enfermo = False
        self.fundador = False

    def aplicar_mutacion(self):
        m = self.mutacion
        if m == "down":
            self.sabiduria *= 0.7
        elif m == "genio":
            self.sabiduria *= 4
        elif m == "seis_aletas":
            self.vel_mult = 1.5
            self.fuerza *= 1.3
        elif m == "gigante":
            self.fuerza *= 2
            self.tam_mult = 1.6
            self.hambre_mult = 2.0
            self.hpmax *= 2
            self.hp = self.hpmax
        elif m == "albino":
            self.fe_mult = 2.0
        elif m == "longevo":
            self.vida_max *= 2
        elif m == "dos_cabezas":
            self.sabiduria *= 1.5

    @property
    def clase(self):
        return "rico" if self.riqueza >= 70 else ("pobre" if self.riqueza < 25 else "media")

    @property
    def adulto(self):
        return self.edad >= 15

    # -- movimiento --
    def mover_hacia(self, mundo, tx, ty, dt, vel):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 3:
            self.vx *= 0.8
            self.vy *= 0.8
            return True
        dvx, dvy = dx / d * vel, dy / d * vel
        k = min(1.0, dt * 4)
        self.vx += (dvx - self.vx) * k
        self.vy += (dvy - self.vy) * k
        nx, ny = self.x + self.vx * dt, self.y + self.vy * dt
        if mundo.transitable(nx, ny):
            self.x, self.y = nx, ny
        elif mundo.transitable(nx, self.y):
            self.x = nx
        elif mundo.transitable(self.x, ny):
            self.y = ny
        else:
            self.obj = None
            self.vx, self.vy = -self.vx, -self.vy
        if abs(self.vx) + abs(self.vy) > 2:
            obj_ang = math.atan2(self.vy, self.vx)
            dif = (obj_ang - self.ang + math.pi) % math.tau - math.pi
            self.ang += dif * min(1.0, dt * 8)
        return d < 4

    def vagar(self, mundo, radio_f=0.7):
        civ = self.civ
        for _ in range(6):
            a = random.uniform(0, math.tau)
            r = random.uniform(0, civ.radio * radio_f)
            x, y = civ.cx + math.cos(a) * r, civ.cy + math.sin(a) * r
            if mundo.transitable(x, y):
                self.obj = (x, y)
                break
        self.estado = "nadando"

    # -- ciclo --
    def actualizar(self, mundo, dt):
        civ = self.civ
        self.edad += dt
        self.hambre += dt * 1.1 * self.hambre_mult
        # economía: sueldo según el oficio + intereses del capital - gastos
        if self.adulto:
            sueldo = SUELDOS.get("profeta" if self.profeta else self.rol, 0.03)
            if civ.era >= 2:
                sueldo *= 1.2
            self.riqueza += dt * (sueldo + self.riqueza * 0.0005 - 0.065)
            self.riqueza = 0.0 if self.riqueza < 0 else (100.0 if self.riqueza > 100 else self.riqueza)
        if self.mutacion == "genio" and self.adulto:
            self.t_genio -= dt
            if self.t_genio <= 0:
                self.t_genio = random.uniform(50, 90)
                civ.reserva += 25 + 25 * civ.era
                mundo.mensaje("¡Eureka! El genio %s de %s hace un gran descubrimiento." % (self.nombre, civ.lugar), (255, 250, 170))
        if self.hambre >= 100:
            self.hp -= dt * 1.5
        if self.hp <= 0:
            mundo.matar(self, "hambre" if self.hambre >= 100 else "heridas")
            return
        vida = self.vida_max * (1.4 if civ.tiene("hospital") else 1.0)
        if self.edad > vida:
            mundo.matar(self, "vejez")
            return
        self.tp -= dt
        if self.tp <= 0:
            self.tp = 0.3 + random.random() * 0.1
            self.pensar(mundo)
        self.actuar(mundo, dt)

    def pensar(self, mundo):
        civ = self.civ
        # contacto con otras civilizaciones
        for o in mundo.civs:
            if o is not civ and o.viva and o.id not in civ.contactos:
                if dist(self.x, self.y, o.cx, o.cy) < o.radio:
                    mundo.contactar(civ, o)
        # comer
        if self.hambre > 65:
            dc = dist(self.x, self.y, civ.cx, civ.cy)
            escasez = civ.comida < civ.poblacion * 0.5 and self.riqueza < 25
            racion = 2 if civ.jugador else 1
            cerca = dc < civ.radio or self.fundador or civ.poblacion <= 2
            if civ.comida >= racion and cerca and not escasez:
                civ.comida -= racion
                self.hambre = max(0.0, self.hambre - 60)
            elif civ.comida >= 1 and not escasez:
                self.estado, self.obj = "a_comer", (civ.cx, civ.cy)
                return
            else:
                t = mundo.buscar_recurso(self.x, self.y, 160, COMIDA_T, 0.25, (self.x, self.y))
                if t:
                    self.estado, self.obj = "forrajear", t
                    return
        # peligro
        if civ.guerras and self.rol != "guerrero" and self.estado != "durmiendo":
            e = mundo.enemigo_cercano(self, 70, solo_guerreros=True)
            if e is not None:
                dx, dy = self.x - e.x, self.y - e.y
                d = math.hypot(dx, dy) or 1
                self.estado = "huyendo"
                self.obj = (self.x + dx / d * 80, self.y + dy / d * 80)
                return
        # modo historia: enfermos y peces congelados
        if civ.jugador and mundo.historia is not None:
            if self.enfermo:
                curas = civ.de_tipo("enfermeria") + civ.de_tipo("hospital")
                if curas:
                    dest = min(curas, key=lambda e: dist(e.x, e.y, self.x, self.y))
                elif self.casa is not None and self.casa.completo:
                    dest = self.casa
                else:
                    dest = civ.centro
                if dest is not None and dest.vivo:
                    self.estado = "enfermo"
                    self.obj = (dest.x + self.puesto[0] * 0.7, dest.y + self.puesto[1] * 0.7)
                    return
            elif self.frio > 45 and self.estado != "durmiendo":
                fuente = mundo.historia.fuente_cercana(self.x, self.y)
                if fuente is not None:
                    a = random.uniform(0, math.tau)
                    r = random.uniform(0, fuente[2] * 0.6)
                    self.estado = "calentandose"
                    self.obj = (fuente[0] + math.cos(a) * r, fuente[1] + math.sin(a) * r)
                    return
            elif self.estado == "calentandose" and self.frio > 10:
                return
        # noche: a casa
        if self.estado == "durmiendo":
            return
        if mundo.es_noche() and self.casa is not None and self.casa.completo and self.adulto \
                and not (self.rol == "guerrero" and civ.guerras):
            self.estado = "a_casa"
            self.obj = (self.casa.x, self.casa.y)
            return
        if self.estado in PERSISTENTES and self.obj is not None:
            if self.estado == "explorando":
                mundo.revisar_fumarola(self)
            return
        if self.profeta:
            self.estado = "predicando"
            if self.obj is None or random.random() < 0.05:
                self.vagar(mundo, 1.0)
                self.estado = "predicando"
            return
        if not self.adulto:
            self.rol_nino(mundo)
            return
        getattr(self, "rol_" + self.rol)(mundo)

    # -- roles --
    def rol_recolector(self, mundo):
        civ = self.civ
        if self.carga:
            self.estado, self.obj = "volviendo", (civ.cx, civ.cy)
            return
        sobra = civ.comida > civ.poblacion * 8
        prob_mat = {"comida": 0.15, "materiales": 0.85}.get(civ.prioridad, 0.55)
        quiere_mat = civ.necesita_materiales() and (sobra or random.random() < prob_mat)
        if quiere_mat:
            t = mundo.buscar_recurso(civ.cx, civ.cy, civ.radio + 120, MATERIAL_T, 0.0, (self.x, self.y))
            if t is None:   # sin rocas cerca: recogen conchas de la arena
                t = mundo.buscar_recurso(civ.cx, civ.cy, civ.radio, (ARENA, ALGAS), 0.0, (self.x, self.y))
        else:
            t = mundo.buscar_recurso(civ.cx, civ.cy, civ.radio + 120, COMIDA_T, 0.3, (self.x, self.y))
        if t:
            self.estado, self.obj = "ir_recurso", t
            self.recurso = "mat" if quiere_mat else "comida"
        else:
            self.vagar(mundo)

    def rol_constructor(self, mundo):
        obra = self.civ.obra_pendiente(hash(self.nombre))
        if obra is not None:
            self.estado = "construyendo"
            self.obj_ed = obra
            self.obj = (obra.x + self.puesto[0], obra.y + self.puesto[1])
        else:
            self.rol_recolector(mundo)

    def rol_sabio(self, mundo):
        civ = self.civ
        explorar = not civ.vio_fumarola and "fuego" not in civ.techs
        if not explorar and not civ.contactos and random.random() < 0.25:
            explorar = True
        if explorar and civ.jugador and not civ.vio_fumarola and mundo.fumarolas and random.random() < 0.6:
            fx, fy = min(mundo.fumarolas, key=lambda f: dist(f[0], f[1], civ.cx, civ.cy))
            self.estado, self.obj = "explorando", (fx + random.uniform(-30, 30), fy + random.uniform(-30, 30))
            return
        if explorar:
            for _ in range(8):
                a = random.uniform(0, math.tau)
                r = random.uniform(100, 420 if not civ.vio_fumarola else 650)
                x, y = civ.cx + math.cos(a) * r, civ.cy + math.sin(a) * r
                if mundo.transitable(x, y):
                    self.estado, self.obj = "explorando", (x, y)
                    return
        escuelas = civ.de_tipo("escuela")
        sitio = escuelas[hash(self.nombre) % len(escuelas)] if escuelas else civ.centro
        if sitio is None:
            self.vagar(mundo)
            return
        self.estado = "estudiando"
        self.obj_ed = sitio
        self.obj = (sitio.x + self.puesto[0], sitio.y + self.puesto[1])

    def _ir_a_edificio(self, tipo, estado):
        lista = self.civ.de_tipo(tipo)
        if not lista:
            self.rol_recolector(self.civ.mundo)
            return
        e = lista[hash(self.nombre) % len(lista)]
        self.estado = estado
        self.obj_ed = e
        self.obj = (e.x + self.puesto[0] * 0.8, e.y + self.puesto[1] * 0.8)

    def rol_sacerdote(self, mundo):
        self._ir_a_edificio("templo", "rezando")

    def rol_granjero(self, mundo):
        self._ir_a_edificio("granja", "cultivando")

    def rol_obrero(self, mundo):
        self._ir_a_edificio("fabrica", "fabricando")

    def rol_guerrero(self, mundo):
        civ = self.civ
        if civ.guerras:
            e = mundo.enemigo_cercano(self, 260)
            if e is not None:
                self.estado, self.obj_pez, self.obj_ed = "atacando", e, None
                return
            ed = mundo.edificio_enemigo_cercano(self)
            if ed is not None:
                self.estado, self.obj_ed, self.obj_pez = "atacando", ed, None
                self.obj = (ed.x, ed.y)
                return
        self.obj_pez = None
        cuarteles = civ.de_tipo("cuartel")
        if cuarteles and random.random() < 0.5:
            c = cuarteles[0]
            self.obj = (c.x + self.puesto[0] * 1.5, c.y + self.puesto[1] * 1.5)
            self.estado = "patrulla"
        else:
            self.vagar(mundo, 0.95)
            self.estado = "patrulla"

    def rol_nino(self, mundo):
        escuelas = self.civ.de_tipo("escuela")
        if escuelas:
            e = escuelas[hash(self.nombre) % len(escuelas)]
            self.estado, self.obj_ed = "aprendiendo", e
            self.obj = (e.x + self.puesto[0], e.y + self.puesto[1])
        elif self.obj is None or random.random() < 0.1:
            base = self.casa if self.casa else self.civ.centro
            if base is not None:
                self.obj = (base.x + random.uniform(-30, 30), base.y + random.uniform(-30, 30))
            self.estado = "jugando"

    # -- acciones --
    def actuar(self, mundo, dt):
        civ = self.civ
        e = self.estado
        if e == "durmiendo":
            if self.casa is None or not self.casa.vivo or not mundo.es_noche():
                self.estado = "nadando"
                self.obj = None
            return
        if e == "recolectando":
            self.t_acc -= dt
            if self.t_acc <= 0:
                f = 1.5 if "herramientas" in civ.techs else 1.0
                f *= rasgo(self.raza, "trabajo")
                if self.recurso == "comida":
                    tomado = mundo.tomar_comida(self.x, self.y, 0.5)
                    self.carga = ("comida", tomado * 5 * f) if tomado > 0 else None
                else:
                    rico = mundo.tipo_en(self.x, self.y) in MATERIAL_T
                    self.carga = ("mat", (3.0 if rico else 1.5) * f)
                self.estado = "volviendo"
                self.obj = (civ.cx + self.puesto[0], civ.cy + self.puesto[1])
            return
        if e == "atacando":
            self.combatir(mundo, dt)
            return
        vel = 45.0
        if self.rol == "guerrero":
            vel = 55.0
        if not self.adulto:
            vel = 35.0
        if e == "huyendo":
            vel = 60.0
        if e == "explorando":
            vel = 55.0
        vel *= self.vel_mult
        if self.obj is None:
            self.vx *= 0.95
            self.vy *= 0.95
            self.x += self.vx * dt
            self.y += self.vy * dt
            return
        llegado = self.mover_hacia(mundo, self.obj[0], self.obj[1], dt, vel)
        if llegado:
            self.al_llegar(mundo, dt)

    def al_llegar(self, mundo, dt):
        civ = self.civ
        e = self.estado
        prod = civ.bono_produccion() * rasgo(self.raza, "trabajo")
        if e == "a_comer":
            if civ.comida >= 1:
                civ.comida -= 1
                self.hambre = max(0.0, self.hambre - 60)
            self.estado, self.obj = "nadando", None
        elif e == "forrajear":
            tomado = mundo.tomar_comida(self.x, self.y, 0.4)
            self.hambre = max(0.0, self.hambre - tomado * 100)
            self.estado, self.obj = "nadando", None
        elif e == "a_casa":
            self.estado = "durmiendo"
        elif e == "ir_recurso":
            self.estado = "recolectando"
            self.t_acc = 1.5
        elif e == "volviendo":
            if self.carga:
                tipo, cant = self.carga
                if tipo == "comida":
                    civ.comida += cant
                else:
                    civ.materiales += cant
            self.carga = None
            self.estado, self.obj = "nadando", None
        elif e == "construyendo":
            obra = self.obj_ed
            if obra is None or not obra.vivo or obra.completo:
                self.estado, self.obj = "nadando", None
                return
            f = (1.5 if "herramientas" in civ.techs else 1.0) * prod
            obra.progreso += dt * f
            if obra.progreso >= obra.trabajo:
                mundo.completar(obra)
                self.estado, self.obj = "nadando", None
        elif e == "estudiando":
            f = 0.22 * self.sabiduria
            if self.obj_ed is not None and self.obj_ed.tipo == "escuela":
                f *= 1.8
            civ.conoc_frame += dt * f
        elif e == "aprendiendo":
            civ.conoc_frame += dt * 0.03 * self.sabiduria
        elif e == "rezando":
            self.t_acc -= dt
            if self.t_acc <= 0:
                self.t_acc = 1.0
                ed = self.obj_ed
                if ed is not None and ed.vivo and ed.religion is not None:
                    mundo.convertir(ed.x, ed.y, 110, ed.religion, 0.06 * rasgo(self.raza, "fe") * self.fe_mult)
        elif e == "cultivando":
            civ.comida += dt * 0.3 * prod
        elif e == "fabricando":
            civ.materiales += dt * 0.35 * prod
            if random.random() < dt * 0.5 and self.obj_ed is not None:
                cx, cy = getattr(self.obj_ed, "chimenea", (self.obj_ed.x + 6, self.obj_ed.y - 20))
                mundo.particula(cx, cy + 4, random.uniform(-4, 4), -14, 2.0, (180, 180, 190), 3)
        elif e in ("nadando", "patrulla", "huyendo", "explorando", "jugando"):
            if e == "explorando":
                mundo.revisar_fumarola(self)
            self.obj = None
            self.estado = "nadando" if e != "patrulla" else "patrulla"
        elif e == "predicando":
            self.obj = None
        if self.profeta:
            self.t_acc -= dt
            if self.t_acc <= 0:
                self.t_acc = 1.0
                mundo.convertir(self.x, self.y, 90, self.religion, 0.2 * self.fe_mult)

    def combatir(self, mundo, dt):
        civ = self.civ
        era = civ.era
        rango = 12 if era < 3 else (45 if era == 3 else (80 if "torpedos" in civ.techs else 50))
        objetivo = None
        if self.obj_pez is not None:
            if self.obj_pez.vivo and self.obj_pez.civ.id in civ.guerras:
                objetivo = self.obj_pez
            else:
                self.obj_pez = None
        if objetivo is None and self.obj_ed is not None:
            if self.obj_ed.vivo and self.obj_ed.civ.id in civ.guerras:
                objetivo = self.obj_ed
            else:
                self.obj_ed = None
        if objetivo is None:
            self.estado, self.obj = "patrulla", None
            return
        d = dist(self.x, self.y, objetivo.x, objetivo.y)
        alcance = rango + (objetivo.tam if isinstance(objetivo, Edificio) else 0)
        if d > alcance * 0.85:
            self.mover_hacia(mundo, objetivo.x, objetivo.y, dt, 55 * self.vel_mult)
        else:
            self.ang = math.atan2(objetivo.y - self.y, objetivo.x - self.x)
        if d <= alcance:
            fuerza = (1 + era * 0.6) * rasgo(self.raza, "fuerza") * self.fuerza * (1.3 if civ.tiene("cuartel") else 1.0)
            if "lanzas" in civ.techs:
                fuerza *= 1.4
            dmg = fuerza * dt * 4
            self.t_disparo -= dt
            if era >= 3 and self.t_disparo <= 0:
                self.t_disparo = 0.6
                grande = "torpedos" in civ.techs
                mundo.trazadoras.append([self.x, self.y, objetivo.x, objetivo.y, 0.25, grande])
            if isinstance(objetivo, Pez):
                if objetivo.rol == "guerrero":
                    dmg *= 0.6
                if objetivo.civ.jugador:
                    dmg *= 0.6
                objetivo.hp -= dmg
                if objetivo.hp <= 0 and objetivo.vivo:
                    self.bajas += 1
                    self.riqueza = min(100, self.riqueza + 3)
                    civ.muertes_enemigas += 1
                    objetivo.civ.bajas += 1
                    mundo.matar(objetivo, "guerra")
                    self.obj_pez = None
            else:
                objetivo.hp -= dmg * 1.5
                objetivo.atacante = civ
                if objetivo.hp <= 0:
                    mundo.destruir(objetivo)
                    self.obj_ed = None


# ---------------------------------------------------------------------------
# EDIFICIO
# ---------------------------------------------------------------------------
class Edificio:
    def __init__(self, civ, tipo, x, y):
        coste, trabajo, hp, tam, _ = EDIF[tipo]
        self.civ = civ
        self.tipo = tipo
        self.x, self.y = x, y
        self.trabajo = trabajo
        self.progreso = trabajo if tipo == "centro" else 0.0
        self.hpmax = hp
        self.hp = hp
        self.tam = tam
        self.ocupantes = []
        self.religion = None
        self.vivo = True
        self.atacante = None
        self.fase = random.uniform(0, 10)

    @property
    def completo(self):
        return self.progreso >= self.trabajo

    def nombre(self):
        return NOMBRES_EDIF[self.tipo][min(4, self.civ.era)]


# ---------------------------------------------------------------------------
# CIVILIZACIÓN
# ---------------------------------------------------------------------------
class Civ:
    contador = 0

    def __init__(self, mundo, raza, x, y):
        Civ.contador += 1
        self.id = Civ.contador
        self.mundo = mundo
        self.raza_fund = raza
        self.raza_dom = raza
        self.razas = {raza: 0}
        self.color = RAZAS[raza]["color"]
        self.cx, self.cy = x, y
        self.lugar = nombre_lugar({c.lugar for c in mundo.civs})
        self.comida = 25.0
        self.materiales = 10.0
        self.techs = set()
        self.progreso = {}
        self.reserva = 0.0
        self.conoc_frame = 0.0
        self.edificios = []
        self.peces = []
        self.religion_oficial = None
        self.religiones = {}
        self.vio_fumarola = False
        self.contactos = set()
        self.relaciones = {}
        self.guerras = set()
        self.aliados = set()
        self.saber_base = 0.0
        self.pct_ricos = 0.0
        self.pct_pobres = 0.0
        self.tension_social = 0.0
        self.mutantes = 0
        self.jugador = False
        self.calma = {}          # tipo de tensión -> instante hasta el que no crece
        self.prioridad = "equilibrio"
        self.tech_preferida = None
        self.mult_extra = 1.0
        self.viva = True
        self.tension_racial = 0.0
        self.tension_rel = 0.0
        self.t_trabajos = random.uniform(0, 2)
        self.t_construir = random.uniform(0, 3)
        self.t_stats = 0.0
        self.t_repro = 0.0
        self.bajas = 0
        self.muertes_enemigas = 0
        self.radio = 80.0
        self.adultos = 0
        self.capacidad = 0
        self.investigando = None
        self.centro = Edificio(self, "centro", x, y)
        self.edificios.append(self.centro)

    # -- consultas --
    @property
    def poblacion(self):
        return len(self.peces)

    @property
    def era(self):
        e = 0
        for era in range(5):
            if all(t["id"] in self.techs for t in TECHS if t["era"] == era):
                e = era + 1
            else:
                break
        return min(e, 4)

    def era_completa(self):
        return all(t["id"] in self.techs for t in TECHS)

    @property
    def nombre(self):
        return TITULOS[self.era] + " de " + self.lugar

    def tiene(self, tipo):
        for e in self.edificios:
            if e.tipo == tipo and e.completo and e.vivo:
                return True
        return False

    def de_tipo(self, tipo):
        return [e for e in self.edificios if e.tipo == tipo and e.completo and e.vivo]

    def obras(self):
        return [e for e in self.edificios if not e.completo and e.vivo]

    def obra_pendiente(self, clave=0):
        obras = self.obras()
        return obras[clave % len(obras)] if obras else None

    def necesita_materiales(self):
        if self.jugador:
            return self.materiales < 500
        return ("refugios" in self.techs) and self.materiales < 60 + 30 * self.era

    def bono_produccion(self):
        return (1.4 if self.tiene("central") else 1.0) * self.mult_extra

    def req_ok(self, tech):
        r = tech["req"]
        if not r:
            return True
        if r == "fumarola":
            return self.vio_fumarola
        if r == "contacto":
            return bool(self.contactos)
        if r.startswith("pob"):
            n = int(r[3:])
            return self.poblacion >= (n // 2 if self.jugador else n)
        return r in self.techs

    def tech_disponible(self, t):
        return t["era"] == self.era and t["id"] not in self.techs and self.req_ok(t)

    def siguiente_tech(self):
        era = self.era
        if self.tech_preferida:
            t = TECH.get(self.tech_preferida)
            if t is not None and self.tech_disponible(t):
                return t
            self.tech_preferida = None
        for t in TECHS:
            if t["era"] == era and t["id"] not in self.techs and self.req_ok(t):
                return t
        return None

    # -- actualización --
    def actualizar(self, dt):
        m = self.mundo
        # conocimiento
        saber = rasgo(self.raza_dom, "saber") * self.bono_produccion()
        if "escritura" in self.techs:
            saber *= 1.25
        if self.tiene("antena"):
            saber *= 1.3
        k = (self.conoc_frame + self.saber_base * 0.04 * dt) * saber
        if m.historia is not None and not self.jugador:
            k *= 0.35
        self.conoc_frame = 0.0
        self.investigar(k)

        self.t_stats -= dt
        if self.t_stats <= 0:
            self.t_stats = 1.0
            self.estadisticas()
        self.t_trabajos -= dt
        if self.t_trabajos <= 0:
            self.t_trabajos = 2.0
            self.asignar_trabajos()
            self.asignar_casas()
        self.t_construir -= dt
        if self.t_construir <= 0:
            self.t_construir = 3.0
            self.planificar()
        self.t_repro -= dt
        if self.t_repro <= 0:
            self.t_repro = 1.0
            self.reproducir()
            self.migrar()

    def investigar(self, k):
        t = self.siguiente_tech()
        if t is None:
            self.reserva = min(self.reserva + k, 3000)
            self.investigando = None
            return
        self.investigando = t["id"]
        k += self.reserva
        self.reserva = 0
        p = self.progreso.get(t["id"], 0.0) + k
        if p >= t["coste"]:
            era_antes = self.era
            self.techs.add(t["id"])
            self.progreso[t["id"]] = t["coste"]
            self.reserva = p - t["coste"]
            self.mundo.mensaje("%s ha conseguido: %s." % (self.nombre, t["nombre"]), claro(self.color, 0.3))
            self.al_descubrir(t["id"])
            if self.era != era_antes:
                self.mundo.mensaje("¡%s entra en la %s!" % (self.nombre, ERAS[self.era]), (255, 230, 120))
                self.mundo.banner = [ERAS[self.era], self.nombre, 4.0, self.color]
        else:
            self.progreso[t["id"]] = p

    def al_descubrir(self, tid):
        m = self.mundo
        if tid == "espiritualidad":
            if self.religion_oficial is None:
                r = m.nueva_religion()
                self.religion_oficial = r
                for p in self.peces:
                    p.religion = r
                m.mensaje("%s funda una religión: %s." % (self.nombre, r.nombre), r.color)

    def estadisticas(self):
        adultos = [p for p in self.peces if p.adulto]
        self.adultos = len(adultos)
        self.saber_base = sum(p.sabiduria for p in adultos)
        n = max(1, len(self.peces))
        self.pct_ricos = sum(1 for p in self.peces if p.riqueza >= 70) / n
        self.pct_pobres = sum(1 for p in self.peces if p.riqueza < 25) / n
        self.mutantes = sum(1 for p in self.peces if p.mutacion)
        # impuestos: la riqueza de los ciudadanos financia materiales
        self.materiales += sum(p.riqueza for p in self.peces) * 0.0003
        razas = {}
        rels = {}
        for p in self.peces:
            razas[p.raza] = razas.get(p.raza, 0) + 1
            if p.religion is not None:
                rels[p.religion] = rels.get(p.religion, 0) + 1
        self.razas = razas
        self.religiones = rels
        if razas:
            self.raza_dom = max(razas, key=razas.get)
            self.color = RAZAS[self.raza_dom]["color"] if self.raza_dom == self.raza_fund else self.color
        if rels:
            self.religion_oficial = max(rels, key=rels.get)
        cap = 3 + self.era
        self.capacidad = sum(cap for e in self.edificios if e.tipo == "casa" and e.completo and e.vivo)
        self.radio = min(240.0, 60 + 9 * math.sqrt(max(1, self.poblacion)) + 10 * self.era)

    def asignar_trabajos(self):
        adultos = [p for p in self.peces if p.adulto and not p.profeta]
        n = len(adultos)
        if n == 0:
            return
        cuotas = {}

        def add(rol, k):
            cuotas[rol] = cuotas.get(rol, 0) + k

        if self.guerras:
            add("guerrero", int(n * 0.3) + 1)
        elif "lanzas" in self.techs:
            add("guerrero", max(1, int(n * 0.08)))
        add("sacerdote", len(self.de_tipo("templo")))
        add("granjero", 2 * len(self.de_tipo("granja")))
        add("obrero", 3 * len(self.de_tipo("fabrica")))
        add("sabio", max(1, int(n * (0.3 if self.prioridad == "ciencia" else 0.12))) + 2 * len(self.de_tipo("escuela")))
        if "refugios" in self.techs or self.obra_pendiente():
            add("constructor", max(1, int(n * 0.15)))
        total = sum(cuotas.values())
        limite = n * 0.65
        if total > limite:
            f = limite / total
            for r in cuotas:
                cuotas[r] = int(cuotas[r] * f) if r != "guerrero" or not self.guerras else cuotas[r]
        if n >= 1:
            cuotas["sabio"] = max(1, cuotas.get("sabio", 0))
        restantes = []
        usados = {}
        for p in adultos:
            if p.rol != "recolector" and usados.get(p.rol, 0) < cuotas.get(p.rol, 0):
                usados[p.rol] = usados.get(p.rol, 0) + 1
            else:
                restantes.append(p)
        random.shuffle(restantes)
        restantes.sort(key=lambda p: -p.riqueza)
        orden = sorted(cuotas.items(), key=lambda kv: ["sabio", "sacerdote", "constructor", "granjero", "obrero", "guerrero"].index(kv[0])
                       if kv[0] in ("sabio", "sacerdote", "constructor", "granjero", "obrero", "guerrero") else 9)
        for p in restantes:
            nuevo = "recolector"
            for r, c in orden:
                if usados.get(r, 0) < c:
                    nuevo = r
                    usados[r] = usados.get(r, 0) + 1
                    break
            if nuevo != p.rol:
                p.rol = nuevo
                if p.estado not in ("durmiendo",):
                    p.estado, p.obj, p.obj_ed, p.obj_pez = "nadando", None, None, None

    def asignar_casas(self):
        cap = 3 + self.era
        casas = [e for e in self.edificios if e.tipo == "casa" and e.completo and e.vivo]
        for c in casas:
            c.ocupantes = [p for p in c.ocupantes if p.vivo and p.civ is self]
        libres = [c for c in casas if len(c.ocupantes) < cap]
        for p in self.peces:
            if p.casa is not None and (not p.casa.vivo or p.casa.civ is not self):
                p.casa = None
            if p.casa is None and libres:
                c = libres[0]
                c.ocupantes.append(p)
                p.casa = c
                if len(c.ocupantes) >= cap:
                    libres.pop(0)

    def planificar(self):
        if self.jugador:
            return   # en el modo historia construye el jugador
        if len(self.obras()) >= 1 + self.poblacion // 35:
            return
        n = self.poblacion
        cuenta = {}
        for e in self.edificios:
            cuenta[e.tipo] = cuenta.get(e.tipo, 0) + 1
        deseos = []
        if "refugios" in self.techs and self.capacidad < n + 2:
            deseos.append("casa")
        if "agricultura" in self.techs and cuenta.get("granja", 0) < 1 + n // 12:
            deseos.append("granja")
        if "espiritualidad" in self.techs and cuenta.get("templo", 0) < 1 + n // 45:
            deseos.append("templo")
        if "lanzas" in self.techs and cuenta.get("cuartel", 0) < (2 if self.guerras else 1):
            deseos.append("cuartel")
        if "educacion" in self.techs and cuenta.get("escuela", 0) < 1 + n // 40:
            deseos.append("escuela")
        if "electricidad" in self.techs and cuenta.get("central", 0) < 1:
            deseos.append("central")
        if "transporte" in self.techs and cuenta.get("estacion", 0) < 1:
            deseos.append("estacion")
        if "fabricas" in self.techs and cuenta.get("fabrica", 0) < 1 + n // 35:
            deseos.append("fabrica")
        if "medicina" in self.techs and cuenta.get("hospital", 0) < 1:
            deseos.append("hospital")
        if "comunicaciones" in self.techs and cuenta.get("antena", 0) < 1:
            deseos.append("antena")
        deseos.sort(key=lambda tp: 0 if cuenta.get(tp, 0) == 0 and tp != "casa" else 1)
        for tipo in deseos:
            if any(o.tipo == tipo for o in self.obras()):
                continue
            coste = EDIF[tipo][0]
            if self.materiales >= coste:
                pos = self.mundo.buscar_solar(self, EDIF[tipo][3])
                if pos:
                    self.materiales -= coste
                    e = Edificio(self, tipo, pos[0], pos[1])
                    if tipo == "templo":
                        e.religion = self.religion_oficial
                    self.edificios.append(e)
                return

    def reproducir(self):
        m = self.mundo
        n = self.poblacion
        if n == 0 or len(m.peces) >= MAX_PECES:
            return
        limite = max(self.capacidad + 4, 14) if "refugios" in self.techs else 16
        if m.historia is not None and not self.jugador:
            limite = min(limite, max(25, int(m.historia.civ.poblacion * 1.3)))
        if n >= limite or self.comida < n * 0.3 + 2:
            return
        adultos = [p for p in self.peces if p.adulto]
        if not adultos:
            return
        prob = 0.012 * len(adultos) * (1.4 if self.tiene("hospital") else 1.0) * MULTIPLICADORES[m.gen["fertilidad"]]
        if self.jugador:
            prob *= 0.6
        padre = random.choice(adultos)
        prob *= rasgo(padre.raza, "fertil")
        if random.random() < prob:
            hijo = Pez(self, padre.raza, padre.x, padre.y, edad=0.0, padre=padre)
            hijo.religion = padre.religion
            m.nuevos.append(hijo)
            if hijo.mutacion == "genio":
                m.mensaje("Nace en %s un pez con %s: %s." % (self.lugar, MUTACIONES[hijo.mutacion][0].lower(), hijo.nombre),
                          (230, 200, 255))
            self.comida -= 2

    def migrar(self):
        if self.comida >= 1 or self.poblacion < 3 or random.random() > 0.15:
            return
        destinos = [c for c in self.mundo.civs if c is not self and c.viva and c.comida > 20
                    and c.id not in self.guerras and dist(c.cx, c.cy, self.cx, self.cy) < 500]
        if destinos:
            d = random.choice(destinos)
            p = random.choice(self.peces)
            p.civ = d
            p.casa = None
            p.rol = "recolector"
            p.estado, p.obj = "nadando", (d.cx, d.cy)
            self.mundo.mensaje("Un %s hambriento emigra de %s a %s." % (RAZAS[p.raza]["nombre"][:-1].lower(), self.lugar, d.lugar),
                               (190, 190, 200))


# ---------------------------------------------------------------------------
# MUNDO
# ---------------------------------------------------------------------------
def ruido(rnd, paso):
    gc, gf = COLS // paso + 2, FILAS // paso + 2
    g = [[rnd.random() for _ in range(gc)] for _ in range(gf)]
    out = [[0.0] * COLS for _ in range(FILAS)]
    for f in range(FILAS):
        for c in range(COLS):
            fx, fy = c / paso, f / paso
            ix, iy = int(fx), int(fy)
            tx, ty = fx - ix, fy - iy
            tx = tx * tx * (3 - 2 * tx)
            ty = ty * ty * (3 - 2 * ty)
            a, b = g[iy][ix], g[iy][ix + 1]
            c2, d = g[iy + 1][ix], g[iy + 1][ix + 1]
            out[f][c] = a + (b - a) * tx + (c2 - a) * ty + (a - b - c2 + d) * tx * ty
    return out


class Mundo:
    def __init__(self, semilla=None, modo="dios", raza=None):
        self.rnd = random.Random(semilla)
        self.modo = modo
        self.historia = None
        self.tiempo = DIA * 0.15
        self.civs = []
        self.civ_id = {}
        self.peces = []
        self.nuevos = []
        self.religiones = []
        self.particulas = []
        self.mensajes = []
        self.trazadoras = []
        self.vehiculos = []
        self.destellos = []
        self.rayos = []
        self.banner = None
        self.grid = {}
        self.t_diplo = 0.0
        self.t_rec = 0.0
        self.t_vehic = 0.0
        self.t_tension = 0.0
        self.t_clan = 120.0
        self.tiles_sucios = set()
        self.rehacer_terreno = False
        # índices en MULTIPLICADORES / ECONOMIAS / PORCENTAJES_MUT
        self.gen = dict(fuerza=2, sabiduria=2, longevidad=2, fertilidad=2, economia=1, mutacion=3)
        self.generar_mapa()
        if modo == "historia":
            pos = None
            fums = list(self.fumarolas)
            random.shuffle(fums)
            for fx, fy in fums:
                for _ in range(40):
                    a = random.uniform(0, math.tau)
                    d = random.uniform(100, 150)
                    x, y = fx + math.cos(a) * d, fy + math.sin(a) * d
                    if 80 < x < MW - 80 and 80 < y < ALTO - 80 and self.tipo_en(x, y) in (ARENA, ALGAS):
                        pos = (x, y)
                        break
                if pos:
                    break
            if pos is None:
                pos = self.lugar_inicio(random.choice([0.3, 0.5, 0.7]))
            civ = self.civ_nueva(raza, *pos)
            civ.jugador = True
            civ.comida, civ.materiales = 30.0, 15.0
            fundador = Pez(civ, raza, pos[0], pos[1], edad=25.0)
            fundador.fundador = True
            fundador.vida_max = 2400
            fundador.mutacion = None
            self.nuevos.append(fundador)
            self.historia = Historia(self, civ, fundador)
            return
        a = self.civ_nueva("aletarroja", *self.lugar_inicio(0.2))
        b = self.civ_nueva("escamazul", *self.lugar_inicio(0.8))
        for civ in (a, b):
            self.poblar(civ, 10)
        self.mensaje("Los primeros peces cromañones despiertan en el fondo del mar...", (180, 230, 255))

    # -- mapa --
    def generar_mapa(self):
        rnd = self.rnd
        n1, n2, n3 = ruido(rnd, 9), ruido(rnd, 4), ruido(rnd, 5)
        self.altura = [[0.0] * COLS for _ in range(FILAS)]
        self.tipo = [[ARENA] * COLS for _ in range(FILAS)]
        self.comida = [[0.0] * COLS for _ in range(FILAS)]
        for f in range(FILAS):
            for c in range(COLS):
                h = 0.65 * n1[f][c] + 0.35 * n2[f][c]
                e = min(c, COLS - 1 - c, f, FILAS - 1 - f) / 5.0
                if e < 1:
                    h -= (1 - e) * 0.35
                self.altura[f][c] = h
                if h < 0.3:
                    t = ABISMO
                elif h > 0.7:
                    t = ROCA
                else:
                    t = ARENA
                    v = n3[f][c]
                    if v > 0.6:
                        t = ALGAS
                    elif v < 0.27 and h > 0.42:
                        t = ARRECIFE
                self.tipo[f][c] = t
                if t in COMIDA_T:
                    self.comida[f][c] = rnd.uniform(0.5, 1.0)
        # fumarolas repartidas
        puestas = []
        intentos = 0
        while len(puestas) < 9 and intentos < 2000:
            intentos += 1
            c, f = rnd.randint(3, COLS - 4), rnd.randint(3, FILAS - 4)
            if self.tipo[f][c] in (ARENA, ROCA) and 0.33 < self.altura[f][c] < 0.68:
                if all(abs(c - pc) + abs(f - pf) > 8 for pc, pf in puestas):
                    self.tipo[f][c] = FUMAROLA
                    puestas.append((c, f))
        self.fumarolas = [(c * T + T / 2, f * T + T / 2) for c, f in puestas]

    def lugar_inicio(self, fx):
        mejor, mv = None, -1
        for _ in range(400):
            c = int(COLS * fx + self.rnd.uniform(-6, 6))
            f = self.rnd.randint(6, FILAS - 7)
            c = clamp(c, 4, COLS - 5)
            v = 0
            for df in range(-3, 4):
                for dc in range(-3, 4):
                    if self.tipo[f + df][c + dc] != ABISMO:
                        v += 1
                    if self.tipo[f + df][c + dc] in COMIDA_T:
                        v += 0.5
            if self.tipo[f][c] in (ARENA, ALGAS) and v > mv:
                mejor, mv = (c * T + T / 2, f * T + T / 2), v
        if mejor is None:
            mejor = (MW * fx, ALTO / 2)
            self.forzar_suelo(mejor[0], mejor[1], 60)
        return mejor

    def forzar_suelo(self, x, y, r):
        for f in range(FILAS):
            for c in range(COLS):
                if dist(c * T + T / 2, f * T + T / 2, x, y) < r and self.tipo[f][c] == ABISMO:
                    self.tipo[f][c] = ARENA
                    self.rehacer_terreno = True

    def lugar_libre(self):
        mejor, md = None, 0
        for _ in range(200):
            x, y = random.uniform(60, MW - 60), random.uniform(60, ALTO - 60)
            if self.tipo_en(x, y) in (ABISMO, FUMAROLA):
                continue
            d = min([dist(x, y, c.cx, c.cy) - c.radio for c in self.civs] or [999])
            if d > md:
                mejor, md = (x, y), d
        return mejor if md > 60 else None

    def celda(self, x, y):
        return clamp(int(y // T), 0, FILAS - 1), clamp(int(x // T), 0, COLS - 1)

    def tipo_en(self, x, y):
        f, c = self.celda(x, y)
        return self.tipo[f][c]

    def transitable(self, x, y):
        if x < 4 or y < 4 or x > MW - 4 or y > ALTO - 4:
            return False
        return self.tipo_en(x, y) != ABISMO

    def buscar_recurso(self, cx, cy, radio, tipos, minimo, desde):
        mejor, md = None, 1e18
        for _ in range(28):
            a = random.uniform(0, math.tau)
            r = random.uniform(0, radio)
            x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
            if not (0 <= x < MW and 0 <= y < ALTO):
                continue
            f, c = self.celda(x, y)
            if self.tipo[f][c] in tipos and (minimo <= 0 or self.comida[f][c] >= minimo):
                px, py = c * T + T / 2, f * T + T / 2
                d = (px - desde[0]) ** 2 + (py - desde[1]) ** 2
                if d < md:
                    mejor, md = (px + random.uniform(-5, 5), py + random.uniform(-5, 5)), d
        return mejor

    def tomar_comida(self, x, y, cant):
        f, c = self.celda(x, y)
        if self.tipo[f][c] not in COMIDA_T:
            return 0.0
        v = self.comida[f][c]
        t = min(v, cant)
        self.comida[f][c] = v - t
        return t

    def solar_valido(self, x, y, tam):
        if not (20 < x < MW - 20 and 20 < y < ALTO - 20):
            return False
        for dx in (-tam, 0, tam):
            for dy in (-tam, 0, tam):
                if self.tipo_en(x + dx, y + dy) in (ABISMO, FUMAROLA):
                    return False
        for o in self.civs:
            if o.viva:
                for e in o.edificios:
                    if e.vivo and dist(e.x, e.y, x, y) < e.tam + tam + 6:
                        return False
        return True

    def crear_civ_ia(self, raza, era, n):
        """Crea una civilización controlada por el ordenador (eventos de la historia)."""
        pos = self.lugar_libre()
        if pos is None:
            for _ in range(100):
                x, y = random.uniform(60, MW - 60), random.uniform(60, ALTO - 60)
                if self.transitable(x, y):
                    pos = (x, y)
                    break
        if pos is None:
            return None
        civ = self.civ_nueva(raza, pos[0], pos[1])
        for t in TECHS:
            if t["era"] < era:
                civ.techs.add(t["id"])
                civ.progreso[t["id"]] = t["coste"]
        civ.vio_fumarola = True
        civ.comida = 60.0 + 20 * era
        civ.materiales = 40.0 + 40 * era
        if "espiritualidad" in civ.techs:
            civ.religion_oficial = self.nueva_religion()
        self.poblar(civ, n)
        for p in self.nuevos:
            if p.civ is civ:
                p.religion = civ.religion_oficial
        civ.peces = [p for p in self.nuevos if p.civ is civ]
        civ.estadisticas()
        if "refugios" in civ.techs:
            for _ in range(max(1, n // (3 + era))):
                sitio = self.buscar_solar(civ, 8)
                if sitio:
                    e = Edificio(civ, "casa", sitio[0], sitio[1])
                    e.progreso = e.trabajo
                    civ.edificios.append(e)
        civ.peces = []
        return civ

    def buscar_solar(self, civ, tam):
        for intento in range(50):
            a = random.uniform(0, math.tau)
            r = random.uniform(25, max(30, civ.radio * 0.85))
            x, y = civ.cx + math.cos(a) * r, civ.cy + math.sin(a) * r
            if not (20 < x < MW - 20 and 20 < y < ALTO - 20):
                continue
            ok = True
            for dx in (-tam, 0, tam):
                for dy in (-tam, 0, tam):
                    if self.tipo_en(x + dx, y + dy) in (ABISMO, FUMAROLA):
                        ok = False
            if not ok:
                continue
            for o in self.civs:
                if not o.viva:
                    continue
                for e in o.edificios:
                    if dist(e.x, e.y, x, y) < e.tam + tam + 6:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                return (x, y)
        return None

    # -- civilizaciones --
    def civ_nueva(self, raza, x, y):
        civ = Civ(self, raza, x, y)
        self.civs.append(civ)
        self.civ_id[civ.id] = civ
        self.forzar_suelo(x, y, 30)
        return civ

    def poblar(self, civ, n, raza=None, jovenes=False):
        for _ in range(n):
            if len(self.peces) + len(self.nuevos) >= MAX_PECES:
                break
            p = Pez(civ, raza or civ.raza_fund, civ.cx + random.uniform(-25, 25), civ.cy + random.uniform(-25, 25),
                    edad=random.uniform(15, 35) if jovenes else None)
            if not self.transitable(p.x, p.y):
                p.x, p.y = civ.cx, civ.cy
            self.nuevos.append(p)

    def nueva_religion(self):
        r = Religion({x.deidad for x in self.religiones})
        self.religiones.append(r)
        return r

    def contactar(self, a, b):
        if b.id in a.contactos:
            return
        a.contactos.add(b.id)
        b.contactos.add(a.id)
        a.relaciones.setdefault(b.id, 0.0)
        b.relaciones.setdefault(a.id, 0.0)
        self.mensaje("Primer contacto: %s y %s se han encontrado." % (a.nombre, b.nombre), (200, 220, 255))

    def revisar_fumarola(self, p):
        civ = p.civ
        if not civ.vio_fumarola and self.tipo_en(p.x, p.y) == FUMAROLA:
            civ.vio_fumarola = True
            self.mensaje("Un explorador de %s ha encontrado una fumarola. ¡Pueden descubrir el fuego!" % civ.nombre,
                         (255, 170, 90))
        elif not civ.vio_fumarola:
            for fx, fy in self.fumarolas:
                if dist(fx, fy, p.x, p.y) < 70:
                    p.obj = (fx, fy)
                    break

    def convertir(self, x, y, radio, religion, prob):
        if religion is None:
            return
        for p in self.vecinos(x, y, radio):
            if p.religion is not religion and not p.profeta:
                pr = prob if p.civ.religion_oficial is religion or p.religion is None else prob * 0.5
                if random.random() < pr:
                    p.religion = religion
                    self.particula(p.x, p.y, 0, -15, 0.8, religion.color, 2)

    # -- guerra y diplomacia --
    def aliar(self, a, b, forzada=False):
        if b.id in a.aliados or a is b:
            return
        if b.id in a.guerras:
            self.hacer_paz(a, b)
        a.aliados.add(b.id)
        b.aliados.add(a.id)
        a.contactos.add(b.id)
        b.contactos.add(a.id)
        a.relaciones[b.id] = b.relaciones[a.id] = max(a.relaciones.get(b.id, 0), 80.0)
        txt = "Por voluntad divina, %s y %s firman una alianza." if forzada else "%s y %s firman una alianza."
        self.mensaje(txt % (a.nombre, b.nombre), (120, 190, 255))

    def romper_alianza(self, a, b, motivo="se rompe la alianza"):
        if b.id not in a.aliados:
            return
        a.aliados.discard(b.id)
        b.aliados.discard(a.id)
        self.mensaje("%s y %s: %s." % (a.lugar, b.lugar, motivo), (170, 170, 210))

    def declarar_guerra(self, a, b, motivo, cascada=True):
        if b.id in a.guerras or a is b:
            return
        if DEPURAR:
            print("  >> guerra %s(p%d e%d) vs %s(p%d e%d)" % (a.lugar, a.poblacion, a.era, b.lugar, b.poblacion, b.era))
        if b.id in a.aliados:
            self.romper_alianza(a, b, "traición, se rompe la alianza")
        a.guerras.add(b.id)
        b.guerras.add(a.id)
        a.relaciones[b.id] = b.relaciones[a.id] = -100.0
        a.contactos.add(b.id)
        b.contactos.add(a.id)
        self.mensaje("¡GUERRA! %s contra %s (%s)." % (a.nombre, b.nombre, motivo), (255, 90, 80))
        self.banner = ["¡GUERRA!", "%s contra %s" % (a.lugar, b.lugar), 3.5, (255, 90, 80)]
        if cascada:
            for defensor, atacante in ((b, a), (a, b)):
                for aid in list(defensor.aliados):
                    al = self.civ_id.get(aid)
                    if al is not None and al.viva and al is not atacante and atacante.id not in al.aliados \
                            and atacante.id not in al.guerras:
                        self.mensaje("%s acude en ayuda de su aliado %s." % (al.nombre, defensor.lugar), (120, 190, 255))
                        self.declarar_guerra(al, atacante, "alianza", cascada=False)

    def hacer_paz(self, a, b):
        if b.id not in a.guerras:
            return
        a.guerras.discard(b.id)
        b.guerras.discard(a.id)
        a.relaciones[b.id] = b.relaciones[a.id] = 0.0
        self.mensaje("Tratado de paz entre %s y %s." % (a.nombre, b.nombre), (150, 255, 170))

    def diplomacia(self):
        vivas = [c for c in self.civs if c.viva]
        for i, a in enumerate(vivas):
            for b in vivas[i + 1:]:
                if b.id not in a.contactos:
                    if dist(a.cx, a.cy, b.cx, b.cy) < a.radio + b.radio + 120 * min(a.era, b.era):
                        self.contactar(a, b)
                    continue
                r = a.relaciones.get(b.id, 0.0)
                delta = 0.0
                motivos = []
                if a.raza_dom != b.raza_dom:
                    delta -= 0.7
                    motivos.append("odio racial")
                else:
                    delta += 1.2   # pueblos hermanos
                ra, rb = a.religion_oficial, b.religion_oficial
                if ra is not None and rb is not None:
                    if ra is rb:
                        delta += 0.6
                    else:
                        delta -= 0.8 + (0.9 if (ra.belicosa or rb.belicosa) else 0)
                        motivos.append("guerra santa")
                if dist(a.cx, a.cy, b.cx, b.cy) < (a.radio + b.radio) * 0.9:
                    delta -= 1.0
                    motivos.append("disputa territorial")
                guerra = b.id in a.guerras
                for o in vivas:   # el enemigo de mi enemigo es mi amigo
                    if o is not a and o is not b and a.relaciones.get(o.id, 0) < -25 and b.relaciones.get(o.id, 0) < -25:
                        delta += 3.5
                        break
                if "comercio" in a.techs and "comercio" in b.techs and not guerra:
                    delta += 1.5
                    if r > 0:
                        bonus = 1.5 + a.era * 0.5
                        a.comida += bonus
                        b.comida += bonus
                        a.materiales += bonus * 0.5
                        b.materiales += bonus * 0.5
                if "comunicaciones" in a.techs and "comunicaciones" in b.techs:
                    delta += 0.4
                if guerra:
                    delta += 1.2 + 0.05 * (a.bajas + b.bajas)
                    for perd, gan in ((a, b), (b, a)):
                        if perd.bajas >= 4 and not perd.jugador and perd.poblacion < gan.poblacion * 0.45 and random.random() < 0.35:
                            self.mensaje("%s se rinde ante %s." % (perd.nombre, gan.nombre), (255, 200, 120))
                            self.caer(perd, gan)
                            break
                    if not a.viva or not b.viva:
                        continue
                r = clamp(r + delta - r * 0.01, -100, 100)
                a.relaciones[b.id] = b.relaciones[a.id] = r
                aliados = b.id in a.aliados
                if aliados:
                    r = min(100, r + 0.5)
                    a.relaciones[b.id] = b.relaciones[a.id] = r
                    if r < 15:
                        self.romper_alianza(a, b, "las relaciones se enfrían y se rompe la alianza")
                elif not guerra and r > 40 and a.era >= 1 and b.era >= 1:
                    self.aliar(a, b)
                if not guerra and not (b.id in a.aliados) and r < -60 and ("lanzas" in a.techs or "lanzas" in b.techs):
                    motivo = " y ".join(motivos[:2]) if motivos else "rivalidad"
                    if self.historia is not None and (a.jugador or b.jugador):
                        otra = b if a.jugador else a
                        self.historia.ultimatum(otra, motivo)
                    else:
                        self.declarar_guerra(a, b, motivo)
                elif guerra and r > -20:
                    self.hacer_paz(a, b)

    def tensiones_internas(self):
        for civ in list(self.civs):
            if civ.viva and civ.era >= 2 and civ.poblacion > 40 and len(self.religiones) < 10 \
                    and not any(p.profeta for p in civ.peces) and random.random() < 0.025 + 0.0004 * civ.poblacion:
                cand = [p for p in civ.peces if p.adulto and p.edad < 70 and p.rol != "guerrero"]
                if cand:
                    p = random.choice(cand)
                    r = self.nueva_religion()
                    p.profeta, p.religion, p.rol, p.t_acc = True, r, "profeta", 1.0
                    self.mensaje("Herejía en %s: el profeta %s predica %s." % (civ.lugar, p.nombre, r.nombre), r.color)
        # los creyentes difunden su fe de boca en boca
        for civ in self.civs:
            if civ.viva and len(civ.religiones) > 1:
                for r, k in list(civ.religiones.items()):
                    if r is civ.religion_oficial:
                        continue
                    for _ in range(int(k * 0.12 * random.uniform(0.5, 1.5))):
                        p = random.choice(civ.peces)
                        if p.religion is not r and not p.profeta:
                            p.religion = r
        # si quedan pocas civilizaciones, despierta un clan nuevo
        self.t_clan -= 5
        if len(self.civs) < 3 and self.t_clan <= 0 and self.modo == "dios":
            self.t_clan = random.uniform(90, 160)
            pos = self.lugar_libre()
            if pos:
                raza = random.choice(ORDEN_RAZAS)
                nueva = self.civ_nueva(raza, pos[0], pos[1])
                self.poblar(nueva, 8)
                self.mensaje("Un clan de %s cromañones emerge de una cueva lejana: %s." % (RAZAS[raza]["nombre"].lower(), nueva.lugar),
                             RAZAS[raza]["color"])
        for civ in list(self.civs):
            if not civ.viva or civ.poblacion < 16 or len(self.civs) >= MAX_CIVS + 4:
                continue
            n = civ.poblacion
            calma = sum(1 for p in civ.peces if p.mutacion == "down") * 2.0
            civ.tension_racial = max(0, civ.tension_racial - calma)
            civ.tension_rel = max(0, civ.tension_rel - calma)
            civ.tension_social = max(0, civ.tension_social - calma)
            # tensión social (desigualdad entre ricos y pobres)
            if civ.era >= 3 and civ.pct_pobres >= 0.4 and civ.pct_ricos >= 0.12 and civ.calma.get("social", 0) < self.tiempo:
                civ.tension_social += 6 * civ.pct_pobres
                if civ.tension_social >= 100:
                    civ.tension_social = 0
                    rebeldes = [p for p in civ.peces if p.riqueza < 25]
                    if civ.jugador and self.historia is not None:
                        self.historia.crisis("social", rebeldes)
                        continue
                    nueva = self.escision(civ, rebeldes, "Revolución social: los pobres de %s se alzan contra los ricos" % civ.lugar)
                    if nueva:
                        for p in nueva.peces:
                            p.riqueza = min(100, p.riqueza + 25)
                    continue
            else:
                civ.tension_social = max(0, civ.tension_social - 4)
            # tensión racial
            if len(civ.razas) > 1:
                otras = {r: k for r, k in civ.razas.items() if r != civ.raza_dom}
                minoria = max(otras, key=otras.get)
                s = sum(otras.values()) / n
                if s >= 0.22 and civ.calma.get("racial", 0) < self.tiempo:
                    civ.tension_racial += 10 * s * (0.5 if civ.jugador else 1.0)
                    if civ.tension_racial >= 100:
                        civ.tension_racial = 0
                        rebeldes = [p for p in civ.peces if p.raza != civ.raza_dom]
                        if civ.jugador and self.historia is not None:
                            self.historia.crisis("racial", rebeldes)
                            continue
                        quien = RAZAS[minoria]["nombre"] if len(otras) == 1 else "los pueblos sometidos"
                        self.escision(civ, rebeldes, "Guerra racial: %s se rebelan en %s" % (
                            ("los " + quien) if len(otras) == 1 else quien, civ.lugar))
                        continue
                else:
                    civ.tension_racial = max(0, civ.tension_racial - 5)
            # tensión religiosa
            if len(civ.religiones) > 1:
                ofi = civ.religion_oficial
                otras = {r: k for r, k in civ.religiones.items() if r is not ofi}
                minr = max(otras, key=otras.get)
                s = otras[minr] / n
                if s >= 0.33 and civ.calma.get("religiosa", 0) < self.tiempo:
                    civ.tension_rel += 10 * s * (1.5 if (minr.belicosa or (ofi and ofi.belicosa)) else 1) * (0.5 if civ.jugador else 1.0)
                    if civ.tension_rel >= 100:
                        civ.tension_rel = 0
                        rebeldes = [p for p in civ.peces if p.religion is minr]
                        if civ.jugador and self.historia is not None:
                            self.historia.crisis("religiosa", rebeldes)
                            continue
                        self.escision(civ, rebeldes, ("Guerra religiosa en %s: los fieles de %s se separan" % (civ.lugar, minr.deidad)).replace(" de el ", " del "))
                else:
                    civ.tension_rel = max(0, civ.tension_rel - 5)

    def escision(self, civ, rebeldes, motivo, x=None, y=None, guerra=True):
        if len(rebeldes) < 3:
            return None
        if x is None:
            x = sum(p.x for p in rebeldes) / len(rebeldes)
            y = sum(p.y for p in rebeldes) / len(rebeldes)
            dx, dy = x - civ.cx, y - civ.cy
            d = math.hypot(dx, dy) or 1
            x, y = civ.cx + dx / d * (civ.radio + 50), civ.cy + dy / d * (civ.radio + 50)
            x, y = clamp(x, 40, MW - 40), clamp(y, 40, ALTO - 40)
        razas = {}
        for p in rebeldes:
            razas[p.raza] = razas.get(p.raza, 0) + 1
        raza = max(razas, key=razas.get)
        nueva = self.civ_nueva(raza, x, y)
        nueva.techs = set(civ.techs)
        nueva.progreso = dict(civ.progreso)
        nueva.vio_fumarola = civ.vio_fumarola
        parte = len(rebeldes) / max(1, civ.poblacion)
        nueva.comida = civ.comida * parte + 10
        nueva.materiales = civ.materiales * parte + 30
        civ.comida *= (1 - parte)
        civ.materiales *= (1 - parte)
        for p in rebeldes:
            p.civ = nueva
            if p.casa is not None and p in p.casa.ocupantes:
                p.casa.ocupantes.remove(p)
            p.casa = None
            p.rol = "recolector"
            p.estado, p.obj = "nadando", (x, y)
        nueva.peces = list(rebeldes)
        civ.peces = [p for p in civ.peces if p.civ is civ]
        nueva.estadisticas()
        civ.estadisticas()
        self.mensaje(motivo + ". Nace %s." % nueva.nombre, (255, 140, 100))
        if guerra:
            self.declarar_guerra(civ, nueva, "guerra civil")
        else:
            self.contactar(civ, nueva)
        return nueva

    def caer(self, civ, ganador):
        if not civ.viva:
            return
        civ.viva = False
        for e in civ.edificios:
            if e.vivo:
                e.vivo = False
                self.escombros(e.x, e.y, e.tam)
        civ.edificios = []
        for o in self.civs:
            o.guerras.discard(civ.id)
            o.aliados.discard(civ.id)
        if ganador is not None and ganador.viva and civ.peces:
            for p in civ.peces:
                p.civ = ganador
                p.casa = None
                p.rol = "recolector"
                p.estado, p.obj = "nadando", (ganador.cx, ganador.cy)
            ganador.comida += civ.comida
            self.mensaje("¡%s ha caído! Sus habitantes son ahora súbditos de %s." % (civ.nombre, ganador.nombre), (255, 120, 100))
        elif civ.peces:
            otras = [o for o in self.civs if o.viva]
            for p in civ.peces:
                if otras:
                    d = min(otras, key=lambda o: dist(o.cx, o.cy, p.x, p.y))
                    p.civ = d
                    p.casa = None
                    p.estado, p.obj = "nadando", (d.cx, d.cy)
                else:
                    p.vivo = False
            self.mensaje("%s ha sido destruida. Los supervivientes huyen." % civ.nombre, (255, 120, 100))
        else:
            self.mensaje("%s se ha extinguido." % civ.nombre, (200, 160, 160))
        civ.peces = []

    # -- vida y muerte --
    def matar(self, p, causa):
        if not p.vivo:
            return
        p.vivo = False
        if self.historia is not None and p.civ.jugador:
            self.historia.al_morir(p, causa)
        if p.casa is not None and p in p.casa.ocupantes:
            p.casa.ocupantes.remove(p)
        col = (170, 40, 40) if causa in ("guerra", "rayo", "meteorito") else (200, 200, 210)
        for _ in range(4):
            self.particula(p.x, p.y, random.uniform(-20, 20), random.uniform(-20, 20), 0.6, col, 2)
        if p.profeta:
            self.mensaje("El profeta %s ha muerto (%s)." % (p.nombre, causa), (220, 200, 160))

    def completar(self, e):
        e.progreso = e.trabajo
        civ = e.civ
        if e.tipo != "casa" and sum(1 for o in civ.edificios if o.tipo == e.tipo and o.completo) == 1:
            art = "su primera" if e.tipo in ("granja", "escuela", "central", "estacion", "fabrica", "antena") else "su primer"
            self.mensaje("%s construye %s %s." % (civ.nombre, art, e.nombre().lower()), claro(civ.color, 0.4))
        if e.tipo == "templo" and e.religion is None:
            e.religion = civ.religion_oficial

    def destruir(self, e):
        if not e.vivo:
            return
        e.vivo = False
        e.hp = 0
        civ = e.civ
        if e in civ.edificios:
            civ.edificios.remove(e)
        for p in e.ocupantes:
            p.casa = None
        e.ocupantes = []
        self.escombros(e.x, e.y, e.tam)
        if e.tipo == "centro":
            self.caer(civ, e.atacante)

    def escombros(self, x, y, tam):
        for _ in range(int(tam * 1.5)):
            a = random.uniform(0, math.tau)
            v = random.uniform(10, 50)
            self.particula(x, y, math.cos(a) * v, math.sin(a) * v, random.uniform(0.5, 1.2),
                           random.choice([(120, 110, 100), (90, 85, 80), (160, 140, 110)]), random.randint(2, 4))

    # -- utilidades --
    def mensaje(self, texto, color=(230, 230, 230)):
        self.mensajes.append([texto, 9.0, color])
        del self.mensajes[:-8]

    def particula(self, x, y, vx, vy, vida, color, tam):
        if len(self.particulas) < 1500:
            self.particulas.append([x, y, vx, vy, vida, vida, color, tam])

    def es_noche(self):
        return self.luz() < 0.3

    def luz(self):
        fase = (self.tiempo % DIA) / DIA
        return 0.5 + 0.5 * math.cos(fase * math.tau)

    def construir_grid(self):
        g = {}
        for p in self.peces:
            if p.vivo:
                g.setdefault((int(p.x // GRID), int(p.y // GRID)), []).append(p)
        self.grid = g

    def vecinos(self, x, y, r):
        c0, c1 = int((x - r) // GRID), int((x + r) // GRID)
        f0, f1 = int((y - r) // GRID), int((y + r) // GRID)
        r2 = r * r
        g = self.grid
        for cx in range(c0, c1 + 1):
            for cy in range(f0, f1 + 1):
                lst = g.get((cx, cy))
                if lst:
                    for p in lst:
                        if p.vivo and (p.x - x) ** 2 + (p.y - y) ** 2 <= r2:
                            yield p

    def enemigo_cercano(self, p, r, solo_guerreros=False):
        mejor, md = None, 1e18
        guerras = p.civ.guerras
        for o in self.vecinos(p.x, p.y, r):
            if o.civ.id in guerras and (not solo_guerreros or o.rol == "guerrero"):
                d = (o.x - p.x) ** 2 + (o.y - p.y) ** 2
                if not solo_guerreros and o.rol == "guerrero":
                    d *= 0.5
                if d < md:
                    mejor, md = o, d
        return mejor

    def edificio_enemigo_cercano(self, p):
        mejor, md = None, 1e18
        for cid in p.civ.guerras:
            o = self.civ_id.get(cid)
            if o is None or not o.viva:
                continue
            for e in o.edificios:
                if e.vivo:
                    d = dist(e.x, e.y, p.x, p.y) * (0.7 if e.tipo == "centro" else 1.0)
                    if d < md:
                        mejor, md = e, d
        return mejor

    def civ_en(self, x, y):
        mejor, md = None, 1e18
        for c in self.civs:
            if c.viva:
                d = dist(c.cx, c.cy, x, y)
                if d < c.radio and d < md:
                    mejor, md = c, d
        return mejor

    def era_global(self):
        vivas = [c.era for c in self.civs if c.viva]
        return max(vivas) if vivas else 0

    # -- poderes --
    def rayo(self, x, y, radio=25):
        pts = [(x + random.uniform(-30, 30), y - 160)]
        yy = y - 160
        while yy < y:
            yy = min(y, yy + random.uniform(12, 25))
            pts.append((x + random.uniform(-14, 14) * (1 - (yy - (y - 160)) / 160), yy))
        pts[-1] = (x, y)
        self.rayos.append([pts, 0.3])
        self.destellos.append([x, y, radio * 3, 0.35, (255, 255, 210)])
        for p in list(self.vecinos(x, y, radio)):
            self.matar(p, "rayo")
        for c in self.civs:
            for e in list(c.edificios):
                if dist(e.x, e.y, x, y) < radio + e.tam:
                    e.hp -= 40
                    if e.hp <= 0:
                        self.destruir(e)

    def maremoto(self, x, y):
        self.destellos.append([x, y, 160, 0.8, (150, 210, 255)])
        for i in range(40):
            a = i / 40 * math.tau
            self.particula(x, y, math.cos(a) * 140, math.sin(a) * 140, 0.8, (200, 230, 255), 3)
        for p in list(self.vecinos(x, y, 100)):
            dx, dy = p.x - x, p.y - y
            d = math.hypot(dx, dy) or 1
            p.vx, p.vy = dx / d * 200, dy / d * 200
            if random.random() < 0.25:
                self.matar(p, "maremoto")
        for c in self.civs:
            for e in list(c.edificios):
                if dist(e.x, e.y, x, y) < 100:
                    e.hp -= 70 if e.tipo != "centro" else 50
                    if e.hp <= 0:
                        self.destruir(e)

    def meteorito(self, x, y):
        self.destellos.append([x, y, 300, 1.2, (255, 160, 60)])
        for _ in range(200):
            a = random.uniform(0, math.tau)
            v = random.uniform(40, 260)
            self.particula(x, y, math.cos(a) * v, math.sin(a) * v, random.uniform(0.6, 2.0),
                           random.choice([(255, 120, 30), (255, 200, 60), (120, 100, 90), (60, 50, 50)]), random.randint(2, 6))
        for p in list(self.vecinos(x, y, 130)):
            self.matar(p, "meteorito")
        for c in self.civs:
            for e in list(c.edificios):
                if dist(e.x, e.y, x, y) < 130 + e.tam:
                    e.atacante = None
                    self.destruir(e)
        for f in range(FILAS):
            for c in range(COLS):
                d = dist(c * T + T / 2, f * T + T / 2, x, y)
                if d < 110 and self.tipo[f][c] != ABISMO:
                    self.tipo[f][c] = ROCA if d > 70 else ARENA
                    self.comida[f][c] = 0
        self.rehacer_terreno = True
        self.mensaje("¡Un meteorito ha caído al océano!", (255, 160, 80))

    def sembrar_algas(self, x, y, r=40):
        for f in range(FILAS):
            for c in range(COLS):
                if dist(c * T + T / 2, f * T + T / 2, x, y) < r:
                    t = self.tipo[f][c]
                    if t == ARENA:
                        self.tipo[f][c] = ALGAS
                        self.comida[f][c] = 1.0
                        self.tiles_sucios.add((f, c))
                    elif t in COMIDA_T:
                        self.comida[f][c] = 1.0

    # -- bucle --
    def paso(self, dt):
        self.tiempo += dt
        if self.nuevos:
            self.peces.extend(self.nuevos)
            self.nuevos = []
        self.construir_grid()
        for c in self.civs:
            c.peces = []
        for p in self.peces:
            if p.vivo:
                p.civ.peces.append(p)
        for p in self.peces:
            if p.vivo:
                p.actualizar(self, dt)
        self.peces = [p for p in self.peces if p.vivo]
        for c in self.civs:
            if c.viva:
                c.peces = [p for p in c.peces if p.vivo and p.civ is c]
                c.actualizar(dt)
                if not c.peces and not any(p.civ is c for p in self.nuevos):
                    self.caer(c, None)
        self.civs = [c for c in self.civs if c.viva]

        self.t_diplo -= dt
        if self.t_diplo <= 0:
            self.t_diplo = 2.0
            self.diplomacia()
        self.t_tension -= dt
        if self.t_tension <= 0:
            self.t_tension = 5.0
            self.tensiones_internas()

        if self.historia is not None:
            self.historia.actualizar(dt)

        # regeneración de recursos
        self.t_rec += dt
        if self.t_rec >= 0.5:
            a = self.t_rec
            self.t_rec = 0
            if self.historia is not None:
                a *= 0.0 if self.historia.frio else 0.5   # en la historia la comida escasea más
            for f in range(FILAS):
                fila_t, fila_c = self.tipo[f], self.comida[f]
                for c in range(COLS):
                    t = fila_t[c]
                    if t == ALGAS:
                        v = fila_c[c] + 0.03 * a
                        fila_c[c] = 1.0 if v > 1 else v
                    elif t == ARRECIFE:
                        v = fila_c[c] + 0.02 * a
                        fila_c[c] = 1.0 if v > 1 else v

        # submarinos (transporte)
        self.t_vehic -= dt
        if self.t_vehic <= 0:
            self.t_vehic = 2.5
            for c in self.civs:
                est = c.de_tipo("estacion")
                if est and random.random() < 0.6:
                    e = est[0]
                    destinos = [o.centro for o in self.civs if o is not c and o.id in c.contactos
                                and o.id not in c.guerras and c.relaciones.get(o.id, 0) > 0 and o.centro.vivo]
                    destinos += [x for x in c.edificios if x.completo and x is not e]
                    if destinos:
                        d = random.choice(destinos)
                        self.vehiculos.append([e.x, e.y, d.x, d.y, c.color, d.civ is not c, c.id, d.civ.id])
        for v in self.vehiculos:
            dx, dy = v[2] - v[0], v[3] - v[1]
            d = math.hypot(dx, dy)
            if d < 4:
                v[0] = None
                if v[5]:
                    a, b = self.civ_id.get(v[6]), self.civ_id.get(v[7])
                    if a and b and a.viva and b.viva:
                        a.comida += 3
                        b.materiales += 3
                continue
            sp = 90 * dt
            v[0] += dx / d * sp
            v[1] += dy / d * sp
            if random.random() < dt * 6:
                self.particula(v[0], v[1], random.uniform(-5, 5), random.uniform(-5, 5), 0.8, (210, 235, 255), 1)
        self.vehiculos = [v for v in self.vehiculos if v[0] is not None]

        # burbujas de fumarolas
        for fx, fy in self.fumarolas:
            if random.random() < dt * 2:
                self.particula(fx + random.uniform(-3, 3), fy + random.uniform(-3, 3), random.uniform(-6, 6),
                               random.uniform(-6, 6), 1.5, (255, 190, 120), 2)

    def efectos(self, dt):
        for p in self.particulas:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[2] *= 0.97
            p[3] *= 0.97
            p[4] -= dt
        self.particulas = [p for p in self.particulas if p[4] > 0]
        for lst in (self.trazadoras,):
            for x in lst:
                x[4] -= dt
        self.trazadoras = [x for x in self.trazadoras if x[4] > 0]
        for r in self.rayos:
            r[1] -= dt
        self.rayos = [r for r in self.rayos if r[1] > 0]
        for d in self.destellos:
            d[3] -= dt
        self.destellos = [d for d in self.destellos if d[3] > 0]
        for m in self.mensajes:
            m[1] -= dt
        self.mensajes = [m for m in self.mensajes if m[1] > 0]
        if self.banner:
            self.banner[2] -= dt
            if self.banner[2] <= 0:
                self.banner = None


# ---------------------------------------------------------------------------
# MODO HISTORIA
# ---------------------------------------------------------------------------
NIVELES_FRIO = ["Agua templada", "Fría", "Gélida", "Glacial"]


class Historia:
    """Campaña de supervivencia: capítulos con objetivos, eventos con decisiones,
    oleadas de frío, esperanza y descontento."""

    def __init__(self, mundo, civ, fundador):
        self.m = mundo
        self.civ = civ
        self.fundador = fundador
        self.esperanza = 60.0
        self.descontento = 5.0
        self.cap = -1
        self.t_cap = 0.0
        self.hechos = set()
        self.decisiones = []
        self.frio = 0
        self.t_frio = 0.0
        self.nombre_frio = ""
        self.aviso = None            # [segundos, nivel, duración, nombre]
        self.heladas = 0
        self.gran_superada = False
        self.turnos_extra = False
        self.fin = None              # ("victoria" | "derrota", texto)
        self.muertes = 0
        self.muertes_frio = 0
        self.pob_max = 1
        self.t_acc = 0.0
        self.t_seg = 0.0
        self.fuentes = []
        self.avisos = set()
        self.rival = None
        self.guerras_pendientes = []   # [segundos, civ, motivo]
        self.hermano = None
        self.imperio = None
        self.capitulos = self.definir_capitulos()
        self.entrar(0)

    # -- utilidades --
    def tech(self, tid):
        return tid in self.civ.techs

    def n_edif(self, *tipos):
        return sum(1 for e in self.civ.edificios if e.tipo in tipos and e.completo and e.vivo)

    def decision(self, titulo, texto, opciones):
        self.decisiones.append(dict(titulo=titulo, texto=texto, opciones=opciones))

    def nota(self, titulo, texto):
        self.decision(titulo, texto, [("Continuar", None)])

    def programar_frio(self, segundos, nivel, duracion, nombre):
        self.aviso = [segundos, nivel, duracion, nombre]
        self.m.mensaje("Los sabios avisan: «%s» llegará en %d segundos." % (nombre, segundos), (170, 220, 255))

    def otra_raza(self, excluir=()):
        opciones = [r for r in ORDEN_RAZAS if r != self.civ.raza_fund and r not in excluir]
        return random.choice(opciones or ORDEN_RAZAS)

    def sumar_peces(self, n, raza=None):
        self.m.poblar(self.civ, n, raza, jovenes=True)

    # -- capítulos --
    def definir_capitulos(self):
        return [
            dict(titulo="Cap. 1: El despertar",
                 intro="Abres los ojos en un fondo marino oscuro. El agua está cada día más fría y no ves a nadie "
                       "de tu especie. Cuentan las leyendas que en las fumarolas del fondo nace un calor que no se apaga. "
                       "Explora, encuentra una fumarola y aprende a dominar su fuego.",
                 objetivos=[("Encontrar una fumarola", lambda h: h.civ.vio_fumarola),
                            ("Descubrir el fuego", lambda h: h.tech("fuego"))],
                 eventos=[], fin=self.ev_supervivientes),
            dict(titulo="Cap. 2: La primera helada",
                 intro="Las corrientes del norte traen agua helada. Pronto llegará la primera helada y, sin refugio ni calor, "
                       "tu pueblo no sobrevivirá. Construye braseros termales cerca de donde trabajan tus peces y "
                       "levanta casas para que pasen la noche.",
                 objetivos=[("Investigar Refugios", lambda h: h.tech("refugios")),
                            ("Construir 3 casas", lambda h: h.n_edif("casa") >= 3),
                            ("Construir 1 brasero termal", lambda h: h.n_edif("brasero") >= 1),
                            ("Sobrevivir a la primera helada", lambda h: h.heladas >= 1)],
                 al_entrar=lambda h: h.programar_frio(240, 1, 80, "La primera helada"),
                 eventos=[(110, self.ev_exiliados)]),
            dict(titulo="Cap. 3: Fe en la oscuridad",
                 intro="La helada ha pasado, pero ha dejado miedo. Tu pueblo busca respuestas en algo más grande que ellos, "
                       "y también necesita comida estable. Aprended a cultivar algas y a rezar.",
                 objetivos=[("Investigar Cultivo de algas", lambda h: h.tech("agricultura")),
                            ("Construir 1 granja", lambda h: h.n_edif("granja") >= 1),
                            ("Investigar Espiritualidad", lambda h: h.tech("espiritualidad")),
                            ("Construir un templo", lambda h: h.n_edif("templo") >= 1)],
                 eventos=[(40, self.ev_vecinos), (170, self.ev_profeta)]),
            dict(titulo="Cap. 4: La marea roja",
                 intro="Una marea roja ha envenenado los bosques de algas. El hambre se extiende por todo el fondo marino, "
                       "y los pueblos hambrientos se vuelven peligrosos. Asegura la comida y prepara la defensa.",
                 objetivos=[("Tener 3 granjas", lambda h: h.n_edif("granja") >= 3),
                            ("Acumular 150 de comida", lambda h: h.civ.comida >= 150),
                            ("Investigar Lanzas de espina", lambda h: h.tech("lanzas")),
                            ("Construir un cuartel", lambda h: h.n_edif("cuartel") >= 1)],
                 al_entrar=lambda h: h.marea_roja(),
                 eventos=[(120, self.ev_hambre_rival), (200, lambda: self.programar_frio(45, 1, 45, "Una ola de frío"))]),
            dict(titulo="Cap. 5: El saber de los antiguos",
                 intro="Sobrevivir ya no basta: tu pueblo quiere entender el mundo. Inventad la escritura, abrid escuelas "
                       "y haced crecer la ciudad.",
                 objetivos=[("Investigar Escritura", lambda h: h.tech("escritura")),
                            ("Investigar Educación", lambda h: h.tech("educacion")),
                            ("Construir una escuela", lambda h: h.n_edif("escuela") >= 1),
                            ("Llegar a 25 habitantes", lambda h: h.civ.poblacion >= 25)],
                 eventos=[(50, self.ev_pueblo_hermano), (160, self.ev_privilegios)]),
            dict(titulo="Cap. 6: La Gran Corriente Fría",
                 intro="Los sabios lo han confirmado: una corriente glacial nunca vista avanza hacia la ciudad. Llegará en "
                       "diez minutos. Los braseros no bastarán: solo la energía de las anguilas eléctricas podrá calentar "
                       "la ciudad entera. Preparad también enfermerías para los que caigan enfermos.",
                 objetivos=[("Investigar Electricidad", lambda h: h.tech("electricidad")),
                            ("Construir una central eléctrica", lambda h: h.n_edif("central") >= 1),
                            ("Tener una enfermería u hospital", lambda h: h.n_edif("enfermeria", "hospital") >= 1),
                            ("Sobrevivir a la Gran Corriente Fría", lambda h: h.gran_superada)],
                 al_entrar=lambda h: h.programar_frio(600, 3, 150, "La Gran Corriente Fría"),
                 eventos=[(220, self.ev_refugiados)]),
            dict(titulo="Cap. 7: Un nuevo amanecer",
                 intro="Habéis sobrevivido a lo peor. Ahora tu pueblo puede mirar al futuro... pero otros pueblos también "
                       "han crecido, y no todos quieren compartir el océano. Lleva tu civilización a la Era Moderna.",
                 objetivos=[("Alcanzar la Era Moderna", lambda h: h.civ.era >= 4),
                            ("Llegar a 50 habitantes", lambda h: h.civ.poblacion >= 50),
                            ("Esperanza de 50 o más", lambda h: h.esperanza >= 50)],
                 eventos=[(60, self.ev_imperio)]),
        ]

    def entrar(self, i):
        self.cap = i
        self.t_cap = 0.0
        c = self.capitulos[i]
        self.nota(c["titulo"], c["intro"])
        if "al_entrar" in c:
            c["al_entrar"](self)

    def objetivos(self):
        return [(txt, bool(fn(self))) for txt, fn in self.capitulos[self.cap]["objetivos"]]

    def completar_capitulo(self):
        c = self.capitulos[self.cap]
        self.esperanza = min(100, self.esperanza + 8)
        self.m.mensaje("¡%s completado!" % c["titulo"], (255, 230, 120))
        self.m.banner = ["¡Capítulo completado!", c["titulo"], 3.5, (255, 220, 120)]
        if c.get("fin"):
            c["fin"]()
        if self.cap + 1 < len(self.capitulos):
            self.entrar(self.cap + 1)
        else:
            dias = int(self.m.tiempo / DIA) + 1
            self.fin = ("victoria", "Tu pueblo ha sobrevivido a las corrientes heladas, al hambre y a la guerra, y hoy es una "
                                    "civilización moderna. Las generaciones futuras contarán la historia de su fundador.\n\n"
                                    "Días: %d   Habitantes: %d   Máximo: %d   Muertes: %d (%d por el frío)"
                        % (dias, self.civ.poblacion, self.pob_max, self.muertes, self.muertes_frio))

    # -- eventos --
    def ev_supervivientes(self):
        def todos():
            self.sumar_peces(5)
            self.esperanza = min(100, self.esperanza + 10)
            self.civ.comida = max(0, self.civ.comida - 5)

        def fuertes():
            self.sumar_peces(3)
            for p in self.m.nuevos[-3:]:
                p.fuerza *= 1.5
            self.descontento += 5

        self.decision("Supervivientes",
                      "Atraídos por el resplandor del fuego, cinco peces de tu raza salen de la oscuridad. "
                      "Están agotados y hambrientos. No estabas solo.",
                      [("Acogerlos a todos (+5 peces, +esperanza)", todos),
                       ("Acoger solo a los más fuertes (+3 peces fuertes)", fuertes)])

    def ev_exiliados(self):
        raza = self.otra_raza()
        nombre = RAZAS[raza]["nombre"].lower()

        def acoger():
            self.sumar_peces(6, raza)
            self.esperanza = min(100, self.esperanza + 5)
            self.descontento += 6

        def rechazar():
            self.esperanza -= 6

        self.decision("Los exiliados",
                      "Seis %s expulsados de su hogar piden refugio junto a vuestro fuego. Son de otra raza, y algunos "
                      "de los tuyos desconfían de ellos." % nombre,
                      [("Acogerlos (+6 peces de otra raza)", acoger), ("Rechazarlos (−esperanza)", rechazar)])

    def ev_vecinos(self):
        raza = self.otra_raza()
        rival = self.m.crear_civ_ia(raza, max(1, self.civ.era), 12)
        if rival is None:
            return
        self.rival = rival
        self.m.contactar(self.civ, rival)

        def regalo():
            if self.civ.comida >= 20:
                self.civ.comida -= 20
                self.cambiar_relacion(rival, 40)
                self.m.mensaje("Los %s agradecen vuestro regalo." % RAZAS[raza]["nombre"].lower(), (150, 255, 170))
            else:
                self.m.mensaje("No tenéis suficiente comida para regalar.", (255, 170, 130))

        def exigir():
            self.cambiar_relacion(rival, -40)
            self.descontento = max(0, self.descontento - 3)

        self.decision("Vecinos",
                      "Tus exploradores han encontrado un asentamiento de %s a poca distancia: %s. Parecen tan desesperados "
                      "como vosotros." % (RAZAS[raza]["nombre"].lower(), rival.nombre),
                      [("Enviarles algas como regalo (−20 comida)", regalo), ("Vigilarlos de lejos", None),
                       ("Exigir que se marchen (−relaciones)", exigir)])

    def ev_profeta(self):
        cand = [p for p in self.civ.peces if p.adulto and not p.fundador and not p.profeta]
        if len(cand) < 3:
            return
        p = random.choice(cand)

        def tolerar():
            r = self.m.nueva_religion()
            p.profeta, p.religion, p.rol, p.t_acc = True, r, "profeta", 1.0
            self.m.mensaje("El profeta %s predica %s." % (p.nombre, r.nombre), r.color)
            self.esperanza = min(100, self.esperanza + 4)

        def desterrar():
            destino = self.rival if (self.rival is not None and self.rival.viva) else None
            if destino is not None:
                p.civ, p.casa, p.rol = destino, None, "recolector"
                p.estado, p.obj = "nadando", (destino.cx, destino.cy)
            else:
                p.vivo = False
            self.descontento += 8
            self.esperanza -= 3

        self.decision("Una voz en el abismo",
                      "%s asegura que una luz le habló desde el fondo del abismo y ya tiene seguidores. Predica una fe "
                      "distinta a la vuestra." % p.nombre,
                      [("Tolerar su fe (nace una religión nueva)", tolerar), ("Desterrarlo (+descontento)", desterrar)])

    def marea_roja(self):
        m = self.m
        for f in range(FILAS):
            for c in range(COLS):
                if m.tipo[f][c] in COMIDA_T:
                    m.comida[f][c] *= 0.2
        m.mensaje("La marea roja ha arrasado las algas.", (255, 110, 100))

    def ev_hambre_rival(self):
        rival = self.rival
        if rival is None or not rival.viva:
            return
        def dar():
            if self.civ.comida >= 30:
                self.civ.comida -= 30
                self.cambiar_relacion(rival, 30)
                self.esperanza = min(100, self.esperanza + 3)
            else:
                self.m.mensaje("No tenéis 30 de comida.", (255, 170, 130))
                negarse()

        def negarse():
            self.cambiar_relacion(rival, -40)
            if self.civ.relaciones.get(rival.id, 0) < 0:
                self.amenaza(rival, 120, "hambre")

        hostil = self.civ.relaciones.get(rival.id, 0) < 20
        self.decision("Petición de ayuda" if not hostil else "Ultimátum",
                      ("%s os pide 30 de comida para sobrevivir a la marea roja. Si se la negáis, puede que vengan a "
                       "buscarla por la fuerza." if not hostil else
                       "%s, desesperados por la marea roja y sin ningún aprecio por vosotros, exigen 30 de comida. "
                       "Si no se la dais, os atacarán.") % rival.nombre,
                      [("Darles la comida (−30 comida)", dar), ("Negarse (posible guerra en 2 minutos)", negarse)])

    def ev_pueblo_hermano(self):
        hermano = self.m.crear_civ_ia(self.civ.raza_fund, max(2, self.civ.era), 18)
        if hermano is None:
            return
        self.hermano = hermano
        self.m.contactar(self.civ, hermano)

        def tributo():
            self.civ.materiales += 40
            self.cambiar_relacion(hermano, -50)

        self.decision("Un pueblo hermano",
                      "Al otro lado del arrecife ha prosperado otro pueblo de %s: %s. Su líder propone unir fuerzas."
                      % (RAZAS[self.civ.raza_fund]["nombre"].lower(), hermano.nombre),
                      [("Firmar una alianza", lambda: self.m.aliar(self.civ, hermano)),
                       ("Exigirles tributo (+40 materiales)", tributo), ("Ignorarlos", None)])

    def ev_privilegios(self):
        def aceptar():
            self.civ.materiales += 50
            self.descontento += 10

        def igualdad():
            self.esperanza = min(100, self.esperanza + 6)
            for p in self.civ.peces:
                p.riqueza = p.riqueza * 0.7 + 15

        self.decision("Los ricos piden privilegios",
                      "Los peces más ricos ofrecen financiar nuevas obras a cambio de raciones dobles y de no trabajar "
                      "en los turnos de noche.",
                      [("Aceptar (+50 materiales, +descontento)", aceptar),
                       ("Igualdad para todos (reparte la riqueza, +esperanza)", igualdad)])

    def ev_refugiados(self):
        def acoger():
            for _ in range(2):
                self.sumar_peces(4, self.otra_raza())
            self.civ.comida = max(0, self.civ.comida - 10)
            self.esperanza = min(100, self.esperanza + 8)

        self.decision("Refugiados del frío",
                      "Ocho peces de distintas razas huyen de la Gran Corriente Fría y piden entrar en la ciudad. "
                      "Son más bocas que alimentar justo antes de la helada.",
                      [("Abrir las puertas (+8 peces, +esperanza)", acoger),
                       ("Cerrar las puertas (−esperanza)", lambda: setattr(self, "esperanza", self.esperanza - 10))])

    def ev_imperio(self):
        imperio = self.m.crear_civ_ia(self.otra_raza(), 3, 35)
        if imperio is None:
            return
        self.imperio = imperio
        self.m.contactar(self.civ, imperio)

        def pagar():
            if self.civ.materiales >= 80:
                self.civ.materiales -= 80
                self.cambiar_relacion(imperio, 40)
                self.descontento += 6
            else:
                self.m.mensaje("No tenéis 80 materiales.", (255, 120, 100))
                self.amenaza(imperio, 150, "conquista")

        def resistir():
            self.esperanza = min(100, self.esperanza + 5)
            self.amenaza(imperio, 150, "conquista")

        self.decision("El ultimátum del imperio",
                      "Un imperio poderoso, %s, ha llegado a vuestras aguas. Su embajador exige 80 de materiales como "
                      "tributo... o la guerra." % imperio.nombre,
                      [("Pagar el tributo (−80 materiales)", pagar), ("Resistir (guerra)", resistir)])

    def crisis(self, tipo, rebeldes):
        """Tensión interna en tu ciudad: el jugador decide cómo resolverla."""
        civ = self.civ
        if any(d.get("crisis") for d in self.decisiones):
            return
        rebeldes = [p for p in rebeldes if not p.fundador]
        if len(rebeldes) < 3:
            return
        textos = {
            "racial": ("Disturbios raciales",
                       "Los %d peces de otras razas se sienten tratados como extranjeros en su propia ciudad. "
                       "Hay peleas en las calles y algunos hablan de independizarse." % len(rebeldes)),
            "religiosa": ("Cisma religioso",
                          "Los %d fieles de una fe minoritaria se niegan a obedecer a los sacerdotes oficiales. "
                          "La ciudad está a punto de partirse en dos." % len(rebeldes)),
            "social": ("Revuelta de los pobres",
                       "Los %d peces más pobres se han reunido en la plaza. Dicen que trabajan más que nadie y no "
                       "tienen nada." % len(rebeldes)),
        }
        titulo, texto = textos[tipo]

        def mediar():
            if civ.materiales >= 40:
                civ.materiales -= 40
                civ.calma[tipo] = self.m.tiempo + 300
                self.esperanza = min(100, self.esperanza + 3)
                if tipo == "social":
                    for p in rebeldes:
                        p.riqueza = min(100, p.riqueza + 30)
            else:
                self.m.mensaje("No tenéis 40 materiales: la mediación fracasa.", (255, 140, 110))
                self.descontento += 12

        def reprimir():
            civ.calma[tipo] = self.m.tiempo + 180
            self.descontento += 15
            self.esperanza -= 4

        def separar():
            self.m.escision(civ, rebeldes, "%s: se marchan en paz de %s" % (titulo, civ.lugar), guerra=False)

        self.decisiones.append(dict(titulo=titulo, texto=texto, crisis=True, opciones=[
            ("Mediar y repartir recursos (−40 materiales)", mediar),
            ("Imponer el orden (+descontento, −esperanza)", reprimir),
            ("Dejar que funden su propia ciudad (pierdes %d peces)" % len(rebeldes), separar)]))

    def ultimatum(self, enemigo, motivo):
        """Un pueblo hostil amenaza a tu ciudad: decides antes de que estalle la guerra."""
        if any(g[1] is enemigo for g in self.guerras_pendientes) or any(d.get("ultimatum") is enemigo for d in self.decisiones):
            return
        civ = self.civ
        coste = 30 + 10 * civ.era

        def pagar():
            if civ.comida >= coste and civ.materiales >= coste:
                civ.comida -= coste
                civ.materiales -= coste
                self.cambiar_relacion(enemigo, 70)
                self.descontento += 4
            else:
                self.m.mensaje("No tenéis suficiente para pagar el tributo.", (255, 140, 110))
                self.amenaza(enemigo, 90, motivo)

        def preparar():
            self.amenaza(enemigo, 90, motivo)

        self.decisiones.append(dict(
            titulo="Amenaza de %s" % enemigo.lugar, ultimatum=enemigo,
            texto="Las relaciones con %s se han roto (%s). Su embajador exige un tributo de %d de comida y %d de materiales "
                  "para mantener la paz." % (enemigo.nombre, motivo, coste, coste),
            opciones=[("Pagar el tributo (−%d comida, −%d materiales)" % (coste, coste), pagar),
                      ("Negarse y preparar la defensa (guerra en 90 s)", preparar)]))

    def amenaza(self, enemigo, segundos, motivo):
        self.guerras_pendientes.append([segundos, enemigo, motivo])
        self.m.mensaje("%s atacará en %d segundos. ¡Prepara a tus guerreros!" % (enemigo.nombre, segundos), (255, 120, 100))
        self.m.banner = ["¡Amenaza de guerra!", "%s atacará en %d s" % (enemigo.lugar, segundos), 3.5, (255, 110, 90)]

    def cambiar_relacion(self, otra, delta):
        r = clamp(self.civ.relaciones.get(otra.id, 0) + delta, -100, 100)
        self.civ.relaciones[otra.id] = otra.relaciones[self.civ.id] = r

    # -- calor y frío --
    def calcular_fuentes(self):
        civ = self.civ
        L = []
        if "fuego" in civ.techs and civ.centro is not None and civ.centro.vivo:
            L.append((civ.cx, civ.cy, 60 + 15 * civ.era))
        for e in civ.de_tipo("brasero"):
            L.append((e.x, e.y, 60))
        for e in civ.de_tipo("central"):
            L.append((e.x, e.y, 170))
        self.fuentes = L

    def caliente(self, x, y):
        for fx, fy, r in self.fuentes:
            if (x - fx) ** 2 + (y - fy) ** 2 < r * r:
                return True
        return False

    def fuente_cercana(self, x, y):
        if not self.fuentes:
            return None
        return min(self.fuentes, key=lambda f: (f[0] - x) ** 2 + (f[1] - y) ** 2)

    def al_morir(self, p, causa):
        self.muertes += 1
        self.causas = getattr(self, "causas", {})
        self.causas[causa] = self.causas.get(causa, 0) + 1
        self.esperanza -= {"frío": 2.5, "hambre": 2.0, "guerra": 1.2, "vejez": 0.2}.get(causa, 1.0)
        if causa == "frío":
            self.muertes_frio += 1
        if p.fundador:
            self.esperanza -= 10
            self.m.mensaje("Ha muerto %s, el fundador. Tu pueblo está de luto." % p.nombre, (220, 200, 160))

    # -- bucle --
    def actualizar(self, dt):
        if self.fin is not None:
            return
        civ = self.civ
        self.t_cap += dt
        # oleadas de frío
        if self.aviso is not None:
            self.aviso[0] -= dt
            if self.aviso[0] <= 0:
                _, nivel, dur, nombre = self.aviso
                self.aviso = None
                self.frio, self.t_frio, self.nombre_frio = nivel, dur, nombre
                self.m.mensaje("¡Ha llegado %s! Agua %s." % (nombre.lower(), NIVELES_FRIO[nivel].lower()), (170, 220, 255))
                self.m.banner = [nombre, "Agua " + NIVELES_FRIO[nivel].lower(), 3.5, (170, 220, 255)]
        if self.t_frio > 0:
            self.t_frio -= dt
            if self.t_frio <= 0:
                self.m.mensaje("%s ha pasado." % self.nombre_frio, (200, 240, 255))
                self.heladas += 1
                if self.nombre_frio == "La Gran Corriente Fría":
                    self.gran_superada = True
                self.frio = 0
        # eventos del capítulo
        for t, fn in self.capitulos[self.cap].get("eventos", []):
            clave = (self.cap, t)
            if clave not in self.hechos and self.t_cap >= t:
                self.hechos.add(clave)
                fn()
        for g in self.guerras_pendientes:
            g[0] -= dt
            if g[0] <= 0 and g[1].viva:
                self.m.declarar_guerra(g[1], civ, g[2])
        self.guerras_pendientes = [g for g in self.guerras_pendientes if g[0] > 0 and g[1].viva]
        # productividad
        civ.mult_extra = (1.4 if self.turnos_extra else 1.0) * (0.7 if self.descontento > 70 else 1.0)

        self.t_acc += dt
        if self.t_acc >= 0.5:
            a = self.t_acc
            self.t_acc = 0.0
            self.calcular_fuentes()
            curas = civ.de_tipo("enfermeria") + civ.de_tipo("hospital")
            for p in civ.peces:
                if not p.vivo:
                    continue
                if p.estado == "durmiendo" and p.casa is not None:
                    px, py = p.casa.x, p.casa.y
                else:
                    px, py = p.x, p.y
                cal = self.caliente(px, py)
                if self.frio > 0 and not cal:
                    p.frio += a * self.frio * 3.5
                else:
                    p.frio = max(0.0, p.frio - a * 10)
                if p.frio >= 100 and not p.enfermo:
                    p.enfermo = True
                if p.enfermo:
                    curando = any(dist(e.x, e.y, p.x, p.y) < 40 for e in curas)
                    if curando:
                        p.hp = min(p.hpmax, p.hp + a * 1.5)
                        p.frio = 0.0
                    elif cal:
                        p.hp = min(p.hpmax, p.hp + a * 0.2)
                    else:
                        p.hp -= a * 0.15 * (1 + self.frio)
                    if p.hp >= p.hpmax * 0.95 and p.frio < 20:
                        p.enfermo = False
                        p.estado, p.obj = "nadando", None
                    if p.hp <= 0:
                        self.m.matar(p, "frío")

        self.t_seg += dt
        if self.t_seg >= 1.0:
            a = self.t_seg
            self.t_seg = 0.0
            self.medidores(a)
            pendientes = any((self.cap, t) not in self.hechos for t, _ in self.capitulos[self.cap].get("eventos", []))
            if not self.decisiones and not pendientes and all(ok for _, ok in self.objetivos()):
                self.completar_capitulo()
            self.comprobar_fin()

    def medidores(self, a):
        civ = self.civ
        n = max(1, civ.poblacion)
        self.pob_max = max(self.pob_max, civ.poblacion)
        hambre = sum(1 for p in civ.peces if p.hambre > 80) / n
        enfermos = sum(1 for p in civ.peces if p.enfermo) / n
        sin_casa = (sum(1 for p in civ.peces if p.adulto and p.casa is None) / n) if "refugios" in civ.techs else 0.0
        frio = sum(1 for p in civ.peces if p.frio > 50) / n
        templos = len(civ.de_tipo("templo"))
        self.descontento += a * (hambre * 3 + sin_casa * 1.2 + enfermos * 1.5 + (1.2 if self.turnos_extra else 0)
                                 - 0.15 - 0.1 * len(civ.de_tipo("escuela")))
        self.esperanza += a * (0.15 * min(templos, 3) + (0.15 if civ.comida > n * 2 else 0) + 0.05 * len(civ.aliados)
                               - hambre * 2 - enfermos * 1.5 - (0.6 * frio if self.frio else 0) - (0.3 if civ.guerras else 0))
        self.descontento = clamp(self.descontento, 0, 100)
        self.esperanza = clamp(self.esperanza, 0, 100)
        for umbral, clave, texto in ((25, "esp", "La esperanza de tu pueblo se apaga. Si llega a cero, te abandonarán."),
                                     (75, "desc", "El descontento es peligroso. Si llega al máximo, te desterrarán.")):
            valor = self.esperanza if clave == "esp" else self.descontento
            malo = valor < umbral if clave == "esp" else valor > umbral
            if malo and clave not in self.avisos:
                self.avisos.add(clave)
                self.m.mensaje(texto, (255, 140, 110))
            elif not malo:
                self.avisos.discard(clave)

    def comprobar_fin(self):
        civ = self.civ
        vivos = civ.poblacion + sum(1 for p in self.m.nuevos if p.civ is civ)
        if not civ.viva or vivos == 0:
            self.fin = ("derrota", "Tu pueblo ha desaparecido del fondo del mar. Solo queda el eco de su historia.")
        elif self.esperanza <= 0:
            self.fin = ("derrota", "Tu pueblo ha perdido toda esperanza. Han abandonado la ciudad para buscar otro líder.")
        elif self.descontento >= 100:
            self.fin = ("derrota", "La rabia ha estallado: tu pueblo se ha rebelado y te ha desterrado al abismo.")


# ---------------------------------------------------------------------------
# DIBUJO 2,5D
# ---------------------------------------------------------------------------
# Proyección oblicua: el suelo se ve desde arriba y la altura (z) se dibuja
# hacia arriba y un poco a la derecha, como en los juegos clásicos en 2,5D.
ISO = 0.35


def proy(x, y, z):
    return (x + z * ISO, y - z)


def agua(c, f=0.22):
    return mezcla(c, (60, 120, 150), f)


def caja(surf, x, y, w, d, h, col):
    """Prisma con base centrada en (x, y): semiancho w, semifondo d, altura h.
    Devuelve el centro de la tapa."""
    hx = h * ISO
    pygame.draw.polygon(surf, oscuro(col, 0.55), [(x + w, y + d), (x + w, y - d), (x + w + hx, y - d - h), (x + w + hx, y + d - h)])
    pygame.draw.polygon(surf, oscuro(col, 0.75), [(x - w, y + d), (x + w, y + d), (x + w + hx, y + d - h), (x - w + hx, y + d - h)])
    pygame.draw.polygon(surf, col, [(x - w + hx, y - d - h), (x + w + hx, y - d - h), (x + w + hx, y + d - h), (x - w + hx, y + d - h)])
    return x + hx, y - h


def piramide(surf, x, y, w, d, hb, hr, col):
    A, B = proy(x - w, y - d, hb), proy(x + w, y - d, hb)
    C, D = proy(x + w, y + d, hb), proy(x - w, y + d, hb)
    cima = proy(x, y, hb + hr)
    pygame.draw.polygon(surf, claro(col, 0.15), [A, B, cima])
    pygame.draw.polygon(surf, col, [A, D, cima])
    pygame.draw.polygon(surf, oscuro(col, 0.6), [B, C, cima])
    pygame.draw.polygon(surf, oscuro(col, 0.8), [D, C, cima])
    return cima


def cono(surf, x, y, r, h, col):
    cima = proy(x, y, h)
    pygame.draw.ellipse(surf, oscuro(col, 0.6), (x - r, y - r * 0.5, 2 * r, r))
    pygame.draw.polygon(surf, col, [(x - r, y), (x + r, y), cima])
    pygame.draw.polygon(surf, oscuro(col, 0.72), [(x + r * 0.15, y + r * 0.45), (x + r, y), cima])
    return cima


def cilindro(surf, x, y, r, h, col):
    hx = h * ISO
    pygame.draw.ellipse(surf, oscuro(col, 0.7), (x - r, y - r * 0.5, 2 * r, r))
    pygame.draw.polygon(surf, oscuro(col, 0.8), [(x - r, y), (x + r, y), (x + r + hx, y - h), (x - r + hx, y - h)])
    pygame.draw.ellipse(surf, col, (x - r + hx, y - h - r * 0.5, 2 * r, r))
    return x + hx, y - h


def ventanas(surf, x, y, w, d, h, filas, cols, col):
    """Ventanas en la fachada frontal de una caja."""
    if filas <= 0 or cols <= 0:
        return
    paso_z = h / (filas + 1)
    paso_x = 2 * w / (cols + 1)
    for j in range(1, filas + 1):
        z = j * paso_z
        for i in range(1, cols + 1):
            px, py = proy(x - w + i * paso_x, y + d, z)
            pygame.draw.rect(surf, col, (int(px) - 1, int(py) - 2, 3, 3))


# medidas aproximadas (semiancho, semifondo, altura) de cada edificio por era
DIMS = {
    "casa": [(9, 6, 9), (8, 6, 16), (7, 6, 14), (7, 6, 22), (7, 7, 38)],
    "centro": [(12, 8, 12), (10, 8, 28), (13, 10, 22), (13, 10, 32), (10, 10, 58)],
}
DIMS_FIJAS = {"brasero": (7, 6, 6), "enfermeria": (9, 8, 12), "granja": (11, 10, 5), "cuartel": (9, 8, 14), "escuela": (10, 8, 18), "central": (10, 8, 18),
              "estacion": (10, 9, 14), "fabrica": (11, 9, 28), "hospital": (10, 9, 18), "antena": (5, 5, 42)}


def dims(e):
    era = min(4, e.civ.era)
    if e.tipo in DIMS:
        w, d, h = DIMS[e.tipo][era]
    elif e.tipo == "templo":
        w, d, h = (10, 8, 12) if era < 2 else (10, 9, 26)
    else:
        w, d, h = DIMS_FIJAS[e.tipo]
    if not e.completo:
        h *= max(0.15, e.progreso / e.trabajo)
    return w, d, h


def sombra_edificio(capa, e):
    w, d, h = dims(e)
    x, y = e.x, e.y
    sx, sy = h * 0.45, h * 0.2
    pygame.draw.polygon(capa, (0, 0, 20, 70), [(x - w, y - d), (x + w, y - d), (x + w, y + d), (x + w - sx, y + d + sy),
                                               (x - w - sx, y + d + sy), (x - w - sx, y - d + sy)])


def altura_pez(p, t):
    if not p.adulto:
        return 5 + math.sin(t * 2 + p.fase) * 1.5
    return 8 + math.sin(t * 2 + p.fase) * 2


def colores_pez(p):
    r = RAZAS[p.raza]
    if p.mutacion == "albino":
        return (240, 238, 242), (225, 205, 215)
    return r["color"], r["aleta"]


def dibujar_pez(surf, p, t):
    r = RAZAS[p.raza]
    tam = (6.0 if p.adulto else 3.8) * p.tam_mult
    if p.rol == "guerrero" and p.adulto:
        tam *= 1.15
    z = altura_pez(p, t)
    x, y = proy(p.x, p.y, z)
    ang = p.ang
    dx, dy = math.cos(ang), math.sin(ang)
    nx, ny = -dy, dx
    L, W = tam, tam * r.get("ancho", 0.5)
    movimiento = min(1.0, (abs(p.vx) + abs(p.vy)) / 20)
    wag = math.sin(t * 14 + p.fase) * 0.5 * (0.3 + movimiento)

    def P(a, b):
        return (x + dx * a + nx * b, y + dy * a + ny * b)

    col, aleta = colores_pez(p)
    if p.frio > 40:
        col = mezcla(col, (200, 230, 255), min(0.6, (p.frio - 40) / 100))
    # cola
    cw, sw = math.cos(wag), math.sin(wag)
    bx, by = -dx * cw + dy * sw, -dx * sw - dy * cw
    base = P(-L * 0.75, 0)
    punta = (base[0] + bx * L * 0.75, base[1] + by * L * 0.75)
    px, py = -by, bx
    pygame.draw.polygon(surf, aleta, [base, (punta[0] + px * W * 1.1, punta[1] + py * W * 1.1),
                                      (punta[0] - px * W * 1.1, punta[1] - py * W * 1.1)])
    # aletas (las mutantes de seis aletas tienen tres pares)
    largo = 2.2 if p.raza == "pezluna" else 1.6
    posiciones = (0.45, 0.05, -0.35) if p.mutacion == "seis_aletas" else (0.25,)
    for a0 in posiciones:
        for s in (1, -1):
            pygame.draw.polygon(surf, aleta, [P(L * a0, W * 0.8 * s), P(L * (a0 - 0.5), W * largo * s), P(L * (a0 - 0.3), W * 0.6 * s)])
    cuerpo = [P(L, 0), P(L * 0.4, W), P(-L * 0.3, W * 0.85), P(-L * 0.85, 0), P(-L * 0.3, -W * 0.85), P(L * 0.4, -W)]
    pygame.draw.polygon(surf, col, cuerpo)
    # brillo del lomo (da volumen)
    pygame.draw.line(surf, claro(col, 0.35), P(L * 0.6, W * 0.25), P(-L * 0.4, W * 0.2), 1)
    if p.raza == "rayado" and p.mutacion != "albino":
        for a in (0.2, -0.3):
            pygame.draw.line(surf, (60, 50, 30), P(L * a, W * 0.9), P(L * a, -W * 0.9), 2)
    elif p.raza == "escamazul":
        pygame.draw.line(surf, (170, 210, 255), P(L * 0.7, 0), P(-L * 0.6, 0), 1)
    elif p.raza == "bigotudo":
        for s in (1, -1):
            pygame.draw.line(surf, (60, 45, 30), P(L * 0.9, W * 0.3 * s), P(L * 1.6, W * 1.0 * s), 1)
    elif p.raza == "globito":
        for a, b in ((0.2, 1.05), (-0.3, 0.95), (0.2, -1.05), (-0.3, -0.95)):
            q = P(L * a, W * b)
            pygame.draw.circle(surf, (60, 110, 40), (int(q[0]), int(q[1])), 1)
    if p.mutacion == "luminoso":
        for a in (0.4, 0.0, -0.4):
            q = P(L * a, 0)
            pygame.draw.circle(surf, (150, 255, 240), (int(q[0]), int(q[1])), 1)
    if p.mutacion == "dos_cabezas":
        for s in (1, -1):
            q = P(L * 0.8, W * 0.75 * s)
            pygame.draw.circle(surf, col, (int(q[0]), int(q[1])), max(2, int(W * 0.8)))
            e2 = P(L * 1.0, W * 0.85 * s)
            pygame.draw.circle(surf, (15, 15, 20), (int(e2[0]), int(e2[1])), 1)
    else:
        for s in (1, -1):
            q = P(L * 0.55, W * 0.55 * s)
            pygame.draw.circle(surf, (15, 15, 20), (int(q[0]), int(q[1])), 1)
    # accesorios según el rol y la época
    era = p.civ.era
    cab = P(L * 0.1, 0)
    ci = (int(cab[0]), int(cab[1]))
    if p.carga:
        q = P(L * 1.2, 0)
        pygame.draw.circle(surf, (90, 200, 90) if p.carga[0] == "comida" else (150, 150, 150), (int(q[0]), int(q[1])), 2)
    if p.riqueza >= 70 and p.adulto:
        q = P(-L * 0.45, 0)
        pygame.draw.circle(surf, (255, 215, 60), (int(q[0]), int(q[1])), 1)
    if p.mutacion == "genio":
        pygame.draw.circle(surf, (255, 240, 120), (ci[0], ci[1] - int(tam) - 3), 2, 1)
    if p.fundador:
        pygame.draw.polygon(surf, (255, 215, 60), [(ci[0] - 3, ci[1] - 3), (ci[0] - 3, ci[1] - 7), (ci[0] - 1, ci[1] - 5),
                                                   (ci[0], ci[1] - 8), (ci[0] + 1, ci[1] - 5), (ci[0] + 3, ci[1] - 7), (ci[0] + 3, ci[1] - 3)])
    if p.enfermo:
        pygame.draw.rect(surf, (90, 220, 110), (ci[0] - 1, ci[1] - int(tam) - 8, 3, 7))
        pygame.draw.rect(surf, (90, 220, 110), (ci[0] - 3, ci[1] - int(tam) - 6, 7, 3))
    elif p.frio > 50:
        pygame.draw.circle(surf, (190, 235, 255), (ci[0], ci[1] - int(tam) - 4), 2)
    rol = p.rol if p.adulto else "nino"
    if p.profeta:
        pygame.draw.circle(surf, (255, 225, 100), ci, int(tam + 4), 1)
    elif rol == "guerrero":
        if era <= 1:
            pygame.draw.line(surf, (230, 225, 200), P(L * 0.3, W * 1.1), P(L * 1.4, W * 1.3), 2)
        elif era == 2:
            pygame.draw.line(surf, (130, 90, 50), P(-L * 0.4, W * 1.2), P(L * 2.0, W * 1.2), 1)
            q = P(L * 2.0, W * 1.2)
            pygame.draw.circle(surf, (200, 200, 210), (int(q[0]), int(q[1])), 1)
        else:
            pygame.draw.circle(surf, (90, 100, 90), ci, 3)
            pygame.draw.line(surf, (40, 40, 45), P(L * 0.3, W * 1.1), P(L * 1.6, W * 1.1), 2)
        q = P(-L * 0.3, 0)
        pygame.draw.circle(surf, (200, 40, 40), (int(q[0]), int(q[1])), 1)
    elif rol == "constructor":
        pygame.draw.rect(surf, (250, 200, 40), (ci[0] - 2, ci[1] - 2, 4, 4))
    elif rol == "sabio":
        pygame.draw.circle(surf, (250, 250, 250) if era > 0 else (200, 120, 60), ci, 2)
    elif rol == "sacerdote":
        rc = p.religion.color if p.religion else (255, 255, 255)
        pygame.draw.circle(surf, rc, ci, int(tam + 2), 1)
    elif rol == "granjero":
        pygame.draw.circle(surf, (230, 210, 120), ci, 3)
    elif rol == "obrero":
        pygame.draw.circle(surf, (250, 140, 30), ci, 2)


def dibujar_edificio(surf, e, t, noche, electrico, glow):
    civ = e.civ
    era = min(4, civ.era)
    x, y = e.x, e.y
    col = civ.color
    luz_ventana = (255, 225, 120) if (noche and electrico) else ((255, 170, 80) if noche else (60, 80, 110))
    w, d, h = dims(e)
    if not e.completo:
        # andamio que crece con el progreso
        hx = h * ISO
        madera = (150, 120, 80)
        for (bx, by) in ((x - w, y + d), (x + w, y + d), (x + w, y - d), (x - w, y - d)):
            pygame.draw.line(surf, madera, (bx, by), (bx + hx, by - h), 2)
        for (ax, ay), (bx, by) in (((x - w, y + d), (x + w, y + d)), ((x + w, y + d), (x + w, y - d))):
            for z in (h * 0.5, h):
                pygame.draw.line(surf, madera, proy(ax, ay, z), proy(bx, by, z), 1)
        pygame.draw.line(surf, madera, (x - w, y + d), proy(x + w, y + d, h), 1)
        f = e.progreso / e.trabajo
        pygame.draw.rect(surf, (40, 40, 40), (x - w, y + d + 3, 2 * w, 3))
        pygame.draw.rect(surf, (250, 200, 40), (x - w, y + d + 3, int(2 * w * f), 3))
        return
    tp = e.tipo
    tapa = (x, y - h)
    if tp == "centro":
        if era == 0:
            # gran roca-cueva del clan y círculo de piedras
            pygame.draw.ellipse(surf, (80, 80, 86), (x - 14, y - 18, 26, 22))
            pygame.draw.ellipse(surf, (110, 108, 108), (x - 11, y - 20, 18, 14))
            pygame.draw.ellipse(surf, (25, 25, 30), (x - 5, y - 6, 9, 7))
            for k in range(7):
                a = k / 7 * math.tau
                cono(surf, x + math.cos(a) * 15, y + 8 + math.sin(a) * 7, 3, 4, (125, 120, 115))
            tapa = (x, y - 20)
        elif era == 1:
            for k in range(6):
                a = k / 6 * math.tau
                cono(surf, x + math.cos(a) * 15, y + 6 + math.sin(a) * 7, 3, 5, (125, 120, 115))
            top = cilindro(surf, x - 4, y - 2, 4, 28, (130, 90, 55))
            for z in (8, 16, 24):
                bx, by = proy(x - 4, y - 2, z)
                pygame.draw.line(surf, col, (bx - 4, by), (bx + 4, by), 2)
            pygame.draw.polygon(surf, col, [(top[0] - 7, top[1]), (top[0] + 7, top[1]), (top[0], top[1] - 7)])
            tapa = top
        elif era == 2:
            caja(surf, x, y, 13, 10, 14, (230, 222, 200))
            for i in range(5):
                cx = x - 11 + i * 5.5
                pygame.draw.line(surf, (250, 248, 240), (cx, y + 10), proy(cx, y + 10, 13), 2)
            tapa = piramide(surf, x, y, 14, 11, 14, 9, col)
        elif era == 3:
            caja(surf, x, y, 13, 10, 20, (165, 160, 155))
            ventanas(surf, x, y, 13, 10, 20, 2, 5, luz_ventana)
            cx, cy = proy(x, y, 20)
            pygame.draw.circle(surf, col, (int(cx), int(cy) - 4), 9)
            pygame.draw.circle(surf, claro(col, 0.4), (int(cx) - 3, int(cy) - 7), 3)
            pygame.draw.circle(surf, (245, 245, 235), (int(x + 6), int(y + 2 - 12)), 3)
            tapa = (cx, cy - 13)
        else:
            caja(surf, x, y, 10, 10, 58, oscuro(col, 0.85))
            ventanas(surf, x, y, 10, 10, 58, 9, 4, luz_ventana if noche else (180, 220, 250))
            tx, ty = proy(x, y, 58)
            pygame.draw.line(surf, (200, 200, 210), (tx, ty), (tx, ty - 14), 1)
            pygame.draw.circle(surf, (255, 60, 60) if int(t * 2) % 2 else (120, 30, 30), (int(tx), int(ty - 14)), 2)
            tapa = (tx, ty - 14)
        # hoguera
        if "fuego" in civ.techs:
            fx, fy = x, y + 8 if era <= 1 else y + 14
            parp = math.sin(t * 9 + e.fase)
            surf.blit(glow(16, (255, 140, 40), 100), (int(fx) - 16, int(fy) - 20))
            pygame.draw.polygon(surf, (255, 140, 40), [(fx - 4, fy), (fx + 4, fy), (fx + parp, fy - 10 - 2 * parp)])
            pygame.draw.polygon(surf, (255, 230, 120), [(fx - 2, fy), (fx + 2, fy), (fx + parp * 0.5, fy - 5)])
        # bandera
        bx, by = tapa
        pygame.draw.line(surf, (60, 40, 30), (bx + 2, by), (bx + 2, by - 14), 2)
        pygame.draw.polygon(surf, col, [(bx + 2, by - 14), (bx + 12 + math.sin(t * 3) * 2, by - 11), (bx + 2, by - 8)])
    elif tp == "casa":
        if era == 0:
            pygame.draw.ellipse(surf, (88, 88, 94), (x - 9, y - 9, 18, 14))
            pygame.draw.ellipse(surf, (118, 116, 114), (x - 7, y - 11, 12, 9))
            pygame.draw.ellipse(surf, (25, 25, 30), (x - 3, y - 2, 6, 5))
        elif era == 1:
            cono(surf, x, y, 8, 16, (80, 150, 75))
            for k in (-4, 0, 4):
                pygame.draw.line(surf, (50, 105, 55), (x + k, y + 2), proy(x, y, 16), 1)
            pygame.draw.ellipse(surf, (40, 30, 20), (x - 2, y - 2, 5, 5))
        elif era == 2:
            caja(surf, x, y, 7, 6, 7, (235, 205, 185))
            pygame.draw.rect(surf, (110, 70, 50), (int(x) - 1, int(y) + 1, 3, 5))
            piramide(surf, x, y, 8, 7, 7, 7, (200, 90, 70))
        elif era == 3:
            caja(surf, x, y, 7, 6, 22, (150, 140, 130))
            ventanas(surf, x, y, 7, 6, 22, 3, 2, luz_ventana)
        else:
            caja(surf, x, y, 7, 7, 38, (60, 105, 155))
            ventanas(surf, x, y, 7, 7, 38, 6, 2, luz_ventana if noche else (170, 215, 245))
        bx, by = proy(x + w, y - d, h)
        pygame.draw.circle(surf, col, (int(bx), int(by)), 2)
    elif tp == "granja":
        pygame.draw.rect(surf, (115, 95, 65), (x - w, y - d, 2 * w, 2 * d))
        pygame.draw.rect(surf, (90, 75, 50), (x - w, y - d, 2 * w, 2 * d), 1)
        for fila in range(4):
            yy = y - d + 3 + fila * 5
            for k in range(5):
                xx = x - w + 3 + k * 4.5
                bal = math.sin(t * 2 + k + fila) * 1.5
                pygame.draw.line(surf, (60, 170, 70), (xx, yy), (xx + bal + 1.5, yy - 5), 2)
    elif tp == "templo":
        rc = e.religion.color if e.religion else (230, 230, 230)
        sim = e.religion.simbolo if e.religion else 0
        if era < 2:
            pygame.draw.ellipse(surf, (120, 115, 105), (x - 11, y - 7, 22, 14))
            for k in range(6):
                a = k / 6 * math.tau
                caja(surf, x + math.cos(a) * 9, y + math.sin(a) * 5, 1.5, 1.5, 10, (150, 145, 135))
            caja(surf, x, y, 3, 3, 4, rc)
            tapa = proy(x, y, 12)
        else:
            caja(surf, x, y, 10, 9, 12, (238, 232, 218))
            for i in range(4):
                cx = x - 8 + i * 5.3
                pygame.draw.line(surf, (255, 252, 245), (cx, y + 9), proy(cx, y + 9, 11), 2)
            if sim in (0, 3):
                cx, cy = proy(x, y, 12)
                pygame.draw.circle(surf, rc, (int(cx), int(cy) - 3), 9)
                pygame.draw.circle(surf, claro(rc, 0.5), (int(cx) - 3, int(cy) - 6), 3)
                tapa = (cx, cy - 12)
            else:
                tapa = piramide(surf, x, y, 10, 9, 12, 14, rc)
        # símbolo flotante
        sx, sy = tapa[0], tapa[1] - 7 + math.sin(t * 2 + e.fase) * 1.5
        if sim == 0:
            pygame.draw.circle(surf, rc, (int(sx), int(sy)), 4, 1)
            pygame.draw.circle(surf, (255, 255, 255), (int(sx), int(sy)), 1)
        elif sim == 1:
            pygame.draw.line(surf, rc, (sx, sy + 4), (sx, sy - 4), 1)
            for k in (-3, 0, 3):
                pygame.draw.line(surf, rc, (sx + k, sy - 4), (sx + k, sy - 1), 1)
            pygame.draw.line(surf, rc, (sx - 3, sy - 1), (sx + 3, sy - 1), 1)
        elif sim == 2:
            pts = [(sx + math.cos(k / 10 * math.tau - math.pi / 2) * (5 if k % 2 == 0 else 2),
                    sy + math.sin(k / 10 * math.tau - math.pi / 2) * (5 if k % 2 == 0 else 2)) for k in range(10)]
            pygame.draw.polygon(surf, rc, pts)
        else:
            pts = [(sx + math.cos(a * 0.5) * a * 0.45, sy + math.sin(a * 0.5) * a * 0.45) for a in range(0, 12)]
            pygame.draw.lines(surf, rc, False, pts, 1)
        if noche:
            surf.blit(glow(18, rc, 70), (int(sx) - 18, int(sy) - 18))
    elif tp == "cuartel":
        caja(surf, x, y, 9, 8, 11, (130, 50, 45))
        for i in range(4):
            caja(surf, x - 7 + i * 4.7, y - 6, 1.2, 1.2, 14, (150, 60, 55))
        bx, by = proy(x + 6, y + 4, 11)
        pygame.draw.line(surf, (60, 40, 30), (bx, by), (bx, by - 12), 1)
        pygame.draw.polygon(surf, col, [(bx, by - 12), (bx + 8, by - 9), (bx, by - 6)])
    elif tp == "escuela":
        caja(surf, x, y, 10, 8, 11, (238, 222, 175))
        ventanas(surf, x, y, 10, 8, 11, 1, 4, luz_ventana)
        piramide(surf, x, y, 11, 9, 11, 7, (70, 100, 170))
    elif tp == "central":
        caja(surf, x, y, 10, 8, 9, (65, 65, 75))
        for k in (-5, 5):
            top = cilindro(surf, x + k, y, 3, 18, (200, 190, 60))
            if int(t * 6 + k) % 2:
                pygame.draw.circle(surf, (255, 255, 180), (int(top[0]), int(top[1])), 2)
        a, b = proy(x - 5, y, 18), proy(x + 5, y, 18)
        zig = [a, ((a[0] + b[0]) / 2 - 2, a[1] - 4 + math.sin(t * 20) * 2), b]
        pygame.draw.lines(surf, (255, 250, 140), False, zig, 1)
    elif tp == "estacion":
        pygame.draw.ellipse(surf, (90, 100, 115), (x - 12, y - 7, 24, 14))
        cx, cy = proy(x, y, 4)
        pygame.draw.circle(surf, (110, 170, 220), (int(cx), int(cy) - 4), 10)
        pygame.draw.circle(surf, (190, 230, 250), (int(cx) - 3, int(cy) - 8), 3)
        pygame.draw.circle(surf, (250, 220, 70), (int(cx), int(cy) - 4), 3)
    elif tp == "fabrica":
        caja(surf, x, y, 11, 9, 11, (120, 118, 120))
        for k in range(3):
            a = proy(x - 11 + k * 7.3, y - 9, 11)
            b = proy(x - 11 + k * 7.3, y + 9, 11)
            c = proy(x - 11 + k * 7.3 + 7.3, y + 9, 16)
            dd = proy(x - 11 + k * 7.3 + 7.3, y - 9, 16)
            pygame.draw.polygon(surf, (95, 95, 100), [a, b, c, dd])
        top = cilindro(surf, x + 7, y + 5, 2.5, 28, (110, 70, 60))
        e.chimenea = top
        ventanas(surf, x, y, 11, 9, 11, 1, 4, luz_ventana)
    elif tp == "hospital":
        caja(surf, x, y, 10, 9, 18, (240, 240, 245))
        ventanas(surf, x, y, 10, 9, 18, 2, 4, luz_ventana if noche else (150, 190, 220))
        cx, cy = proy(x, y, 18)
        pygame.draw.rect(surf, (220, 40, 50), (int(cx) - 2, int(cy) - 6, 4, 12))
        pygame.draw.rect(surf, (220, 40, 50), (int(cx) - 6, int(cy) - 2, 12, 4))
    elif tp == "brasero":
        pygame.draw.ellipse(surf, (95, 90, 88), (x - 8, y - 5, 16, 10))
        for k in range(8):
            a = k / 8 * math.tau
            caja(surf, x + math.cos(a) * 6, y + math.sin(a) * 3.5, 1.6, 1.4, 4, (130, 125, 120))
        brasa = 200 + int(55 * math.sin(t * 6 + e.fase))
        pygame.draw.ellipse(surf, (brasa, 90, 30), (x - 4, y - 5, 9, 5))
        surf.blit(glow(14, (255, 140, 50), 110), (int(x) - 14, int(y) - 18))
        for k in range(3):
            fx = x - 3 + k * 3
            alto = 6 + 3 * math.sin(t * 8 + k * 2 + e.fase)
            pygame.draw.polygon(surf, (255, 170, 60), [(fx - 2, y - 3), (fx + 2, y - 3), (fx + 1, y - 3 - alto)])
    elif tp == "enfermeria":
        caja(surf, x, y, 9, 8, 10, (235, 240, 235))
        piramide(surf, x, y, 10, 9, 10, 5, (120, 180, 140))
        cx, cy = proy(x, y + 8, 5)
        pygame.draw.rect(surf, (60, 170, 90), (int(cx) - 1, int(cy) - 4, 3, 8))
        pygame.draw.rect(surf, (60, 170, 90), (int(cx) - 4, int(cy) - 1, 9, 3))
    elif tp == "antena":
        top = cilindro(surf, x, y, 2, 42, (175, 175, 185))
        for k in (5, 9):
            pygame.draw.circle(surf, (120, 230, 230), (int(top[0]), int(top[1])), k + int(math.sin(t * 4) * 2), 1)
    if e.hp < e.hpmax:
        bx, by = proy(x, y, h)
        pygame.draw.rect(surf, (60, 20, 20), (bx - w, by - 9, 2 * w, 3))
        pygame.draw.rect(surf, (230, 60, 50), (bx - w, by - 9, int(2 * w * max(0, e.hp) / e.hpmax), 3))


# ---------------------------------------------------------------------------
# JUEGO
# ---------------------------------------------------------------------------
# (id, nombre, era necesaria, mantener pulsado)
PODERES = [
    ("crear", "Crear peces", 0, False), ("algas", "Algas", 0, True), ("inspirar", "Inspirar", 0, False),
    ("rayo", "Rayo", 0, True), ("observar", "Observar", 0, False), ("alianza", "Alianza", 0, False),
    ("milagro", "Milagro", 1, False), ("maremoto", "Maremoto", 1, False), ("profeta", "Profeta", 2, False),
    ("discordia", "Discordia", 2, False), ("paz", "Paz", 2, False), ("revolucion", "Revolución", 3, False),
    ("meteorito", "Meteorito", 4, False),
]
DESC_PODER = {
    "crear": "Crea un clan nuevo, o inmigrantes si haces clic en una civilización.",
    "algas": "Siembra bosques de algas (comida).",
    "inspirar": "Idea divina: +conocimiento a esa civilización.",
    "rayo": "Fulmina peces y daña edificios.",
    "observar": "Sigue a un pez y selecciona su civilización.",
    "alianza": "Clic en dos civilizaciones para aliarlas (o romper su alianza).",
    "milagro": "Sacia, cura y convierte a la fe de su pueblo.",
    "maremoto": "Una ola gigante arrasa edificios.",
    "profeta": "Un pez funda una religión nueva y la predica.",
    "discordia": "Esa civilización se enemista con todas.",
    "paz": "Firma la paz con todos sus enemigos.",
    "revolucion": "Parte de la población se rebela y se independiza.",
    "meteorito": "Destrucción total en una gran zona.",
}
VELOCIDADES = [1, 2, 5]
CONSTRUIBLES = ["casa", "brasero", "granja", "enfermeria", "templo", "cuartel",
                "escuela", "central", "estacion", "fabrica", "hospital", "antena"]
CORTOS_EDIF = {"brasero": "Brasero", "granja": "Granja", "enfermeria": "Enfermería", "templo": "Templo",
               "cuartel": "Cuartel", "escuela": "Escuela", "central": "Central", "estacion": "Estación",
               "fabrica": "Fábrica", "hospital": "Hospital", "antena": "Antena"}
DESC_EDIF = {
    "casa": "Hogar para %d peces. Los que no tienen casa pierden esperanza y pasan frío de noche." % 3,
    "brasero": "Da calor en un radio pequeño. Imprescindible durante las heladas.",
    "granja": "Dos granjeros producen comida sin agotar las algas.",
    "enfermeria": "Cura a los enfermos por frío que estén cerca.",
    "templo": "Un sacerdote difunde vuestra fe y da esperanza.",
    "cuartel": "Más guerreros y más fuertes.",
    "escuela": "Los sabios investigan más rápido y baja el descontento.",
    "central": "Anguilas eléctricas: gran radio de calor y +40% producción.",
    "estacion": "Submarinos de comercio con tus aliados.",
    "fabrica": "Tres obreros producen materiales.",
    "hospital": "Cura enfermos y alarga la vida de todos.",
    "antena": "Red de coral: +30% conocimiento.",
}
PRIORIDADES = [("comida", "Comida"), ("equilibrio", "Equilibrio"), ("materiales", "Material"), ("ciencia", "Ciencia")]
OPCIONES_GEN = [("fuerza", "Fuerza"), ("sabiduria", "Sabiduría"), ("longevidad", "Longevidad"), ("fertilidad", "Fertilidad")]
ALTURA_ROCA = 7


class PezMuestra:
    """Pez de muestra para dibujar en la pantalla de elección de raza."""

    class _Civ:
        era = 0

    def __init__(self, raza, x, y, t):
        self.raza = raza
        self.x, self.y = x, y
        self.ang = math.sin(t * 0.7) * 0.25
        self.vx, self.vy = 20, 0
        self.fase = 0
        self.adulto = True
        self.rol = "recolector"
        self.tam_mult = 5.0
        self.mutacion = None
        self.carga = None
        self.riqueza = 50
        self.profeta = False
        self.fundador = False
        self.enfermo = False
        self.frio = 0
        self.religion = None
        self.civ = PezMuestra._Civ()


class Juego:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("OceanBox: Civilizaciones del Abismo")
        # SCALED: el juego se dibuja a 1280x760 y pygame lo escala a la pantalla
        self.completa = False
        try:
            self.pantalla = pygame.display.set_mode((ANCHO, ALTO), pygame.SCALED)
            self.escalado = True
        except Exception:
            self.pantalla = pygame.display.set_mode((ANCHO, ALTO))
            self.escalado = False
        self.reloj = pygame.time.Clock()
        self.f_gra = pygame.font.SysFont(None, 52)
        self.f_tit = pygame.font.SysFont(None, 32)
        self.f_med = pygame.font.SysFont(None, 21)
        self.f_peq = pygame.font.SysFont(None, 18)
        self.botones = []
        self.botones_menu = []
        self.botones_decision = []
        self.boton_fin = None
        self.cache_glow = {}
        self.terreno = pygame.Surface((MW, ALTO))
        self.capa = pygame.Surface((MW, ALTO), pygame.SRCALPHA)
        self.app = "menu"
        self.partida = None
        self.raza_hist = "aletarroja"
        self.nombre_fundador = nombre_pez()
        self.preparar(Mundo(), "demo")    # océano de fondo para el menú
        if PANTALLA_COMPLETA_AL_INICIO:
            self.alternar_completa()

    def alternar_completa(self):
        if self.escalado:
            pygame.display.toggle_fullscreen()
        else:
            flags = 0 if self.completa else pygame.FULLSCREEN
            self.pantalla = pygame.display.set_mode((ANCHO, ALTO), flags)
        self.completa = not self.completa

    # -- terreno en relieve --
    def nivel_tile(self, f, c):
        m = self.mundo
        if m.tipo[f][c] in COMIDA_T:
            return int(m.comida[f][c] * 3.99)
        return 0

    def rehacer_terreno(self):
        for f in range(FILAS):
            for c in range(COLS):
                self.tile_plano(f, c)
        for f in range(FILAS):
            for c in range(COLS):
                if self.mundo.tipo[f][c] == ROCA:
                    self.relieve_roca(f, c)

    def actualizar_tile(self, f, c):
        self.tile_plano(f, c)
        m = self.mundo
        for ff in (f, f + 1):
            for cc in (c - 1, c, c + 1):
                if 0 <= ff < FILAS and 0 <= cc < COLS and m.tipo[ff][cc] == ROCA:
                    self.relieve_roca(ff, cc)

    def sombreado(self, f, c):
        """Luz desde el noroeste según la pendiente del fondo."""
        m = self.mundo
        h = m.altura[f][c]
        hn = m.altura[f - 1][c - 1] if f > 0 and c > 0 else h
        return clamp((h - hn) * 3.0, -0.22, 0.22)

    def matiz(self, col, sh):
        return claro(col, sh) if sh > 0 else oscuro(col, 1 + sh)

    def tile_plano(self, f, c):
        m = self.mundo
        s = self.terreno
        x, y = c * T, f * T
        tipo = m.tipo[f][c]
        rnd = random.Random(f * 1000 + c)
        nivel = self.nivel_tile(f, c)
        self.niveles[f][c] = nivel
        h = m.altura[f][c]
        sh = self.sombreado(f, c)
        var = rnd.randint(-6, 6)
        arena = self.matiz(agua((178 + var, 168 + var, 125 + var)), sh)
        rect = pygame.Rect(x, y, T, T)
        s.set_clip(rect)
        if tipo == ABISMO:
            s.fill(mezcla((25, 60, 105), (5, 15, 40), (0.3 - h) / 0.3), rect)
            if f > 0 and m.tipo[f - 1][c] != ABISMO:
                # pared del acantilado que cae al abismo
                for i in range(10):
                    pygame.draw.line(s, mezcla(agua((120, 105, 85)), (10, 25, 55), i / 10), (x, y + i), (x + T, y + i))
            if c > 0 and m.tipo[f][c - 1] != ABISMO:
                for i in range(4):
                    pygame.draw.line(s, mezcla((60, 75, 95), (10, 25, 55), i / 4), (x + i, y), (x + i, y + T))
        else:
            s.fill(arena, rect)
            for _ in range(3):
                pygame.draw.circle(s, self.matiz(agua((158 + var, 148 + var, 108 + var)), sh),
                                   (x + rnd.randint(0, T), y + rnd.randint(0, T)), 1)
            if tipo == ROCA:
                s.fill(oscuro(arena, 0.8), rect)
            elif tipo == ALGAS:
                for _ in range(1 + nivel * 2):
                    bx, by = x + rnd.randint(2, T - 3), y + rnd.randint(8, T - 1)
                    alto = rnd.randint(6, 11) * (0.5 + nivel / 6)
                    g = rnd.choice([(40, 140, 70), (30, 115, 60), (60, 160, 80)])
                    pygame.draw.ellipse(s, oscuro(g, 0.5), (bx - 3, by - 1, 6, 3))
                    curva = rnd.uniform(-2, 2)
                    pts = [(bx, by), (bx + curva, by - alto / 2), (bx + curva * 2 + 1, by - alto)]
                    pygame.draw.lines(s, g, False, pts, 2)
                    pygame.draw.circle(s, claro(g, 0.2), (int(pts[1][0]) + 2, int(pts[1][1])), 2)
                if nivel == 0:
                    for _ in range(3):
                        pygame.draw.circle(s, (100, 110, 70), (x + rnd.randint(2, T - 2), y + rnd.randint(2, T - 2)), 1)
            elif tipo == ARRECIFE:
                for _ in range(2 + nivel * 2):
                    cc = rnd.choice([(235, 100, 120), (250, 150, 80), (190, 90, 200), (250, 210, 100)])
                    if nivel == 0:
                        cc = (210, 205, 195)
                    bx, by = x + rnd.randint(3, T - 3), y + rnd.randint(6, T - 2)
                    if rnd.random() < 0.5:
                        pygame.draw.circle(s, oscuro(cc, 0.7), (bx, by), 3)
                        pygame.draw.circle(s, cc, (bx, by - 2), 3)
                    else:
                        pygame.draw.line(s, cc, (bx, by), (bx, by - 6), 2)
                        pygame.draw.line(s, cc, (bx, by - 3), (bx + 3, by - 6), 1)
                        pygame.draw.line(s, cc, (bx, by - 3), (bx - 3, by - 5), 1)
            elif tipo == FUMAROLA:
                cx, cy = x + T // 2, y + T - 4
                pygame.draw.ellipse(s, (50, 45, 45), (cx - 8, cy - 3, 16, 7))
                pygame.draw.polygon(s, (75, 65, 62), [(cx - 7, cy), (cx + 7, cy), (cx + 4, cy - 11), (cx - 2, cy - 11)])
                pygame.draw.polygon(s, (55, 48, 46), [(cx + 1, cy + 2), (cx + 7, cy), (cx + 4, cy - 11)])
                pygame.draw.ellipse(s, (240, 130, 50), (cx - 3, cy - 13, 7, 4))
        s.set_clip(None)

    def relieve_roca(self, f, c):
        m = self.mundo
        s = self.terreno
        x, y = c * T, f * T
        rnd = random.Random(f * 7919 + c)
        hz = ALTURA_ROCA
        hx = hz * ISO
        sh = self.sombreado(f, c)
        base = self.matiz(agua((112, 110, 112)), sh)
        sur_libre = f + 1 >= FILAS or m.tipo[f + 1][c] != ROCA
        este_libre = c + 1 >= COLS or m.tipo[f][c + 1] != ROCA
        if este_libre:
            pygame.draw.polygon(s, oscuro(base, 0.55), [(x + T, y + T), (x + T, y), (x + T + hx, y - hz), (x + T + hx, y + T - hz)])
        if sur_libre:
            pygame.draw.polygon(s, oscuro(base, 0.72), [(x, y + T), (x + T, y + T), (x + T + hx, y + T - hz), (x + hx, y + T - hz)])
        pygame.draw.rect(s, base, (x + hx, y - hz, T, T))
        for _ in range(3):
            g = rnd.randint(85, 135)
            px, py = x + hx + rnd.randint(3, T - 3), y - hz + rnd.randint(3, T - 3)
            pygame.draw.circle(s, agua((g, g, g + 4)), (int(px), int(py)), rnd.randint(2, 4))
            pygame.draw.circle(s, agua((g + 25, g + 25, g + 28)), (int(px) - 1, int(py) - 1), 1)

    def glow(self, r, col, a):
        r = max(1, int(r))
        clave = (r, col, a)
        g = self.cache_glow.get(clave)
        if g is None:
            g = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            for k in range(4, 0, -1):
                pygame.draw.circle(g, (col[0], col[1], col[2], max(0, min(255, a // k))), (r, r), max(1, int(r * k / 4)))
            self.cache_glow[clave] = g
        return g

    # -- entrada --
    def manejar_eventos(self):
        m = self.mundo
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return False
            if self.app in ("menu", "raza"):
                if not self.eventos_menu(e):
                    return False
                continue
            h = m.historia
            if h is not None and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if h.fin is not None:
                    if self.boton_fin is not None and self.boton_fin.collidepoint(e.pos):
                        self.partida = None
                        self.preparar(Mundo(), "demo")
                        self.app = "menu"
                    continue
                if h.decisiones and not self.ayuda:
                    self.clic_decision(e.pos)
                    continue
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
                self.construyendo = None
                continue
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    if self.construyendo:
                        self.construyendo = None
                    elif self.ayuda:
                        self.ayuda = False
                    else:
                        self.ir_al_menu()
                elif e.key in (pygame.K_F11, pygame.K_f):
                    self.alternar_completa()
                elif e.key == pygame.K_SPACE:
                    self.pausa = not self.pausa
                elif e.key == pygame.K_v:
                    self.ivel = (self.ivel + 1) % len(VELOCIDADES)
                elif e.key == pygame.K_h:
                    self.ayuda = not self.ayuda
                elif e.key == pygame.K_TAB and self.modo == "dios":
                    self.pestana = "genetica" if self.pestana == "mundo" else "mundo"
                elif e.key == pygame.K_g:
                    for c in m.civs:
                        c.reserva += 150
                    if h is not None:
                        h.civ.materiales += 100
                        h.civ.comida += 100
                    m.mensaje("Truco: +150 de conocimiento%s." % (" y +100 de comida y materiales" if h else " para todos"), (255, 230, 120))
                elif pygame.K_1 <= e.key <= pygame.K_9:
                    if self.modo == "dios":
                        self.elegir_poder(PODERES[e.key - pygame.K_1][0])
                    else:
                        self.construyendo = CONSTRUIBLES[e.key - pygame.K_1]
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                mx, my = e.pos
                if mx >= MW:
                    self.clic_panel(mx, my)
                elif self.ayuda:
                    self.ayuda = False
                elif self.modo == "historia":
                    if self.construyendo:
                        self.colocar(mx, my)
                    else:
                        pez = self.pez_en(mx, my, 16)
                        self.seguido = pez
                else:
                    self.usar_poder(mx, my, clic=True)
        return True

    def elegir_poder(self, pid):
        era_req = [p[2] for p in PODERES if p[0] == pid][0]
        if self.mundo.era_global() >= era_req:
            self.poder = pid
            self.alianza_a = None
            self.pestana = "mundo"
        else:
            self.mundo.mensaje("Ese poder se desbloquea cuando alguna civilización llegue a la %s." % ERAS[era_req], (255, 170, 130))

    def clic_panel(self, mx, my):
        g = self.mundo.gen
        for rect, tipo, valor in self.botones:
            if rect.collidepoint(mx, my):
                if tipo == "poder":
                    self.elegir_poder(valor)
                elif tipo == "raza":
                    self.raza_sel = valor
                    self.poder = "crear"
                elif tipo == "civ":
                    self.civ_sel = valor
                elif tipo == "pestana":
                    self.pestana = valor
                elif tipo == "completa":
                    self.alternar_completa()
                elif tipo == "gen":
                    clave, delta = valor
                    tope = len(PORCENTAJES_MUT) - 1 if clave == "mutacion" else len(MULTIPLICADORES) - 1
                    g[clave] = clamp(g[clave] + delta, 0, tope)
                elif tipo == "economia":
                    g["economia"] = valor
                elif tipo == "construir":
                    self.construyendo = None if self.construyendo == valor else valor
                elif tipo == "prioridad":
                    self.mundo.historia.civ.prioridad = valor
                elif tipo == "turnos":
                    hh = self.mundo.historia
                    hh.turnos_extra = not hh.turnos_extra
                elif tipo == "investigar":
                    civ = self.mundo.historia.civ
                    if civ.req_ok(TECH[valor]):
                        civ.tech_preferida = valor
                elif tipo == "vel":
                    if valor == "pausa":
                        self.pausa = not self.pausa
                    else:
                        self.ivel = valor
                        self.pausa = False
                return

    def pez_en(self, mx, my, r=12):
        """Busca el pez dibujado bajo el ratón (los peces nadan elevados)."""
        mejor, md = None, r * r
        t = self.mundo.tiempo
        for o in self.mundo.vecinos(mx - 3, my + 8, r + 14):
            if o.estado == "durmiendo":
                continue
            px, py = proy(o.x, o.y, altura_pez(o, t))
            d = (px - mx) ** 2 + (py - my) ** 2
            if d < md:
                mejor, md = o, d
        return mejor

    def usar_poder(self, mx, my, clic=False):
        m = self.mundo
        p = self.poder
        civ = m.civ_en(mx, my)
        if p == "crear" and clic:
            if civ is not None:
                m.poblar(civ, 3, self.raza_sel)
                m.mensaje("Llegan inmigrantes %s a %s." % (RAZAS[self.raza_sel]["nombre"].lower(), civ.nombre),
                          RAZAS[self.raza_sel]["color"])
            elif not m.transitable(mx, my):
                m.mensaje("No se puede crear un clan sobre el abismo.", (255, 170, 130))
            elif len(m.civs) >= MAX_CIVS:
                m.mensaje("Hay demasiadas civilizaciones (máx. %d)." % MAX_CIVS, (255, 170, 130))
            else:
                nueva = m.civ_nueva(self.raza_sel, mx, my)
                m.poblar(nueva, 8)
                m.mensaje("Un clan de %s cromañones aparece en %s." % (RAZAS[self.raza_sel]["nombre"].lower(), nueva.lugar),
                          RAZAS[self.raza_sel]["color"])
                self.civ_sel = nueva
        elif p == "algas":
            if clic or self.t_uso <= 0:
                m.sembrar_algas(mx, my)
                self.t_uso = 0.1
        elif p == "inspirar" and clic:
            if civ is None:
                m.mensaje("Haz clic dentro del territorio de una civilización.", (255, 170, 130))
            else:
                civ.reserva += 30 + 40 * civ.era
                for _ in range(25):
                    a = random.uniform(0, math.tau)
                    m.particula(civ.cx, civ.cy, math.cos(a) * 60, math.sin(a) * 60, 1.0, (255, 250, 180), 2)
                m.mensaje("%s recibe una inspiración divina." % civ.nombre, (255, 250, 180))
        elif p == "rayo":
            if clic or self.t_uso <= 0:
                m.rayo(mx, my)
                self.t_uso = 0.25
        elif p == "observar" and clic:
            pez = self.pez_en(mx, my, 16)
            self.seguido = pez
            if pez is not None:
                self.civ_sel = pez.civ
            elif civ is not None:
                self.civ_sel = civ
        elif p == "alianza" and clic:
            if civ is None:
                m.mensaje("Haz clic dentro del territorio de una civilización.", (255, 170, 130))
            elif self.alianza_a is None or not self.alianza_a.viva:
                self.alianza_a = civ
                self.civ_sel = civ
                m.mensaje("Elegida %s. Ahora haz clic en la otra civilización." % civ.nombre, (120, 190, 255))
            elif civ is self.alianza_a:
                m.mensaje("Elige una civilización distinta.", (255, 170, 130))
            else:
                a = self.alianza_a
                if civ.id in a.aliados:
                    m.romper_alianza(a, civ, "por voluntad divina, se rompe la alianza")
                    a.relaciones[civ.id] = civ.relaciones[a.id] = 0.0
                else:
                    m.aliar(a, civ, forzada=True)
                self.alianza_a = None
        elif p == "milagro" and clic:
            for o in m.vecinos(mx, my, 80):
                o.hambre = 0
                o.hp = o.hpmax
                if o.civ.religion_oficial is not None:
                    o.religion = o.civ.religion_oficial
            m.destellos.append([mx, my, 90, 0.8, (255, 240, 170)])
            for _ in range(30):
                a = random.uniform(0, math.tau)
                r = random.uniform(0, 80)
                m.particula(mx + math.cos(a) * r, my + math.sin(a) * r, 0, -20, 1.2, (255, 235, 140), 2)
        elif p == "maremoto" and clic:
            m.maremoto(mx, my)
        elif p == "profeta" and clic:
            elegido = self.pez_en(mx, my, 20)
            if elegido is None or not elegido.adulto or elegido.profeta:
                m.mensaje("Haz clic sobre un pez adulto para convertirlo en profeta.", (255, 170, 130))
            else:
                r = m.nueva_religion()
                elegido.profeta = True
                elegido.religion = r
                elegido.rol = "profeta"
                elegido.t_acc = 1.0
                m.mensaje("El profeta %s de %s funda %s." % (elegido.nombre, elegido.civ.lugar, r.nombre), r.color)
                self.seguido = elegido
        elif p == "discordia" and clic:
            if civ is not None:
                for o in m.civs:
                    if o is not civ and o.id in civ.contactos:
                        civ.relaciones[o.id] = o.relaciones[civ.id] = civ.relaciones.get(o.id, 0) - 50
                m.mensaje("Siembras la discordia en %s." % civ.nombre, (255, 120, 100))
        elif p == "paz" and clic:
            if civ is not None:
                for oid in list(civ.guerras):
                    o = m.civ_id.get(oid)
                    if o:
                        m.hacer_paz(civ, o)
                for oid in civ.contactos:
                    o = m.civ_id.get(oid)
                    if o:
                        civ.relaciones[oid] = o.relaciones[civ.id] = max(civ.relaciones.get(oid, 0), 0) + 50
                m.mensaje("Bendices a %s con la paz." % civ.nombre, (150, 255, 170))
        elif p == "revolucion" and clic:
            if civ is None or civ.poblacion < 10:
                m.mensaje("La revolución necesita una civilización de al menos 10 peces.", (255, 170, 130))
            elif len(m.civs) >= MAX_CIVS + 4:
                m.mensaje("Hay demasiadas naciones para otra revolución.", (255, 170, 130))
            else:
                ordenados = sorted(civ.peces, key=lambda o: dist(o.x, o.y, mx, my))
                rebeldes = ordenados[:len(ordenados) // 2]
                if dist(mx, my, civ.cx, civ.cy) < 50:
                    nx, ny = None, None
                else:
                    nx, ny = mx, my
                nueva = m.escision(civ, rebeldes, "¡Revolución en %s!" % civ.lugar, nx, ny)
                if nueva:
                    self.civ_sel = nueva
        elif p == "meteorito" and clic:
            m.meteorito(mx, my)

    # -- dibujo del mundo --
    def dibujar_mundo(self):
        m = self.mundo
        pan = self.pantalla
        t = m.tiempo
        if m.rehacer_terreno:
            m.rehacer_terreno = False
            m.tiles_sucios = set()
            self.rehacer_terreno()
        self.t_tiles -= 1
        if self.t_tiles <= 0:
            self.t_tiles = 20
            for f in range(FILAS):
                for c in range(COLS):
                    if m.tipo[f][c] in COMIDA_T and self.nivel_tile(f, c) != self.niveles[f][c]:
                        self.actualizar_tile(f, c)
        if m.tiles_sucios:
            for f, c in sorted(m.tiles_sucios):
                self.actualizar_tile(f, c)
            m.tiles_sucios = set()
        pan.blit(self.terreno, (0, 0))

        noche = m.es_noche()
        electrico = {c.id: c.tiene("central") for c in m.civs}

        # capa del suelo: territorios y sombras
        capa = self.capa
        capa.fill((0, 0, 0, 0))
        for c in m.civs:
            pygame.draw.circle(capa, (c.color[0], c.color[1], c.color[2], 26), (int(c.cx), int(c.cy)), int(c.radio))
            pygame.draw.circle(capa, (c.color[0], c.color[1], c.color[2], 120), (int(c.cx), int(c.cy)), int(c.radio), 2)
            for e in c.edificios:
                if e.vivo:
                    sombra_edificio(capa, e)
        for p in m.peces:
            if p.estado != "durmiendo":
                r = 4 * p.tam_mult if p.adulto else 3
                pygame.draw.ellipse(capa, (0, 0, 20, 60), (p.x - r, p.y - r * 0.45, 2 * r, r * 0.9))
        for v in m.vehiculos:
            pygame.draw.ellipse(capa, (0, 0, 20, 60), (v[0] - 8, v[1] - 3, 16, 6))
        pan.blit(capa, (0, 0))

        # caminos y rutas
        for c in m.civs:
            if c.era >= 2:
                for e in c.edificios:
                    if e.tipo != "centro" and e.completo:
                        pygame.draw.line(pan, agua((205, 195, 160), 0.1), (c.cx, c.cy), (e.x, e.y), 4 if c.era >= 3 else 3)
        for i, a in enumerate(m.civs):
            for b in m.civs[i + 1:]:
                if b.id in a.guerras:
                    self.linea_discontinua((a.cx, a.cy), (b.cx, b.cy), (230, 60, 50), 14)
                elif b.id in a.aliados:
                    pygame.draw.line(pan, (90, 160, 255), (a.cx, a.cy - 2), (b.cx, b.cy - 2), 2)
                    pygame.draw.line(pan, (200, 230, 255), (a.cx, a.cy + 2), (b.cx, b.cy + 2), 1)
                elif "comercio" in a.techs and "comercio" in b.techs and a.relaciones.get(b.id, 0) > 0:
                    self.linea_discontinua((a.cx, a.cy), (b.cx, b.cy), (240, 220, 120), 10)

        # objetos ordenados por profundidad (lo de más abajo se dibuja delante)
        objetos = []
        for c in m.civs:
            for e in c.edificios:
                if e.vivo:
                    objetos.append((e.y + 3, 0, e))
        for p in m.peces:
            if p.estado != "durmiendo":
                objetos.append((p.y, 1, p))
        for i, v in enumerate(m.vehiculos):
            objetos.append((v[1], 2, i))
        objetos.sort(key=lambda o: o[0])
        for _, tipo, obj in objetos:
            if tipo == 0:
                dibujar_edificio(pan, obj, t, noche, electrico.get(obj.civ.id, False), self.glow)
            elif tipo == 1:
                dibujar_pez(pan, obj, t)
            else:
                self.dibujar_submarino(m.vehiculos[obj])

        # tendido eléctrico (sobre postes)
        for c in m.civs:
            centrales = c.de_tipo("central")
            if centrales:
                ce = centrales[0]
                fl = 150 + int(80 * math.sin(t * 7))
                origen = proy(ce.x, ce.y, 18)
                for e in c.edificios:
                    if e.completo and e is not ce and e.tipo in ("casa", "centro", "fabrica", "escuela", "hospital"):
                        destino = proy(e.x, e.y, dims(e)[2])
                        medio = ((origen[0] + destino[0]) / 2, (origen[1] + destino[1]) / 2 + 6)
                        pygame.draw.lines(pan, (fl, fl, 60), False, [origen, medio, destino], 1)

        # trazadoras (arpones y torpedos)
        for x0, y0, x1, y1, vida, grande in m.trazadoras:
            f = 1 - vida / 0.25
            a0 = proy(x0, y0, 8)
            a1 = proy(x1, y1, 8)
            px, py = a0[0] + (a1[0] - a0[0]) * f, a0[1] + (a1[1] - a0[1]) * f
            if grande:
                g0 = max(0, f - 0.3)
                pygame.draw.line(pan, (240, 240, 240), (a0[0] + (a1[0] - a0[0]) * g0, a0[1] + (a1[1] - a0[1]) * g0), (px, py), 1)
                pygame.draw.circle(pan, (60, 60, 70), (int(px), int(py)), 3)
                if vida < 0.05:
                    pan.blit(self.glow(12, (255, 160, 60), 160), (int(a1[0]) - 12, int(a1[1]) - 12))
            else:
                pygame.draw.line(pan, (200, 200, 210), (px, py), (px + (a1[0] - a0[0]) * 0.1, py + (a1[1] - a0[1]) * 0.1), 1)

        # partículas, destellos y rayos
        for p in m.particulas:
            pygame.draw.circle(pan, p[6], (int(p[0]), int(p[1]) - 4), p[7])
        for x, y, r, vida, col in m.destellos:
            rr = max(2, int(r * (1.1 - vida)))
            pan.blit(self.glow(rr, col, int(200 * min(1, vida * 2))), (int(x) - rr, int(y) - rr))
        for pts, vida in m.rayos:
            pygame.draw.lines(pan, (255, 255, 220), False, pts, 4)
            pygame.draw.lines(pan, (150, 190, 255), False, pts, 1)

        # noche
        luz = m.luz()
        if luz < 0.6:
            alfa = int((0.6 - luz) / 0.6 * 140)
            capa.fill((5, 10, 40, alfa))
            pan.blit(capa, (0, 0))
            if noche:
                for c in m.civs:
                    for e in c.edificios:
                        if e.tipo == "casa" and e.completo and e.ocupantes:
                            gx, gy = proy(e.x, e.y + 6, dims(e)[2] * 0.4)
                            if electrico.get(c.id):
                                pan.blit(self.glow(10, (255, 230, 120), 110), (int(gx) - 10, int(gy) - 10))
                            elif c.era >= 1 and "fuego" in c.techs:
                                pan.blit(self.glow(7, (255, 150, 60), 90), (int(gx) - 7, int(gy) - 7))
                    if "fuego" in c.techs and c.centro.vivo:
                        pan.blit(self.glow(26, (255, 150, 50), 110), (int(c.cx) - 26, int(c.cy) - 18))
                for p in m.peces:
                    if p.mutacion == "luminoso" and p.estado != "durmiendo":
                        gx, gy = proy(p.x, p.y, altura_pez(p, t))
                        pan.blit(self.glow(9, (120, 255, 230), 150), (int(gx) - 9, int(gy) - 9))
            for fx, fy in m.fumarolas:
                pan.blit(self.glow(10, (255, 130, 50), 90), (int(fx) - 10, int(fy) - 4))

        # nombres de las civilizaciones
        for c in m.civs:
            self.texto(c.lugar, self.f_med, (255, 255, 255), c.cx, c.cy - c.radio - 2, centro=True, sombra=True)
        if self.modo == "historia":
            self.dibujar_extras_historia()
        if self.modo == "dios" and self.poder == "alianza" and self.alianza_a is not None and self.alianza_a.viva:
            a = self.alianza_a
            pygame.draw.circle(pan, (120, 190, 255), (int(a.cx), int(a.cy)), int(a.radio) + 4, 2)

        mx, my = pygame.mouse.get_pos()
        if self.seguido is not None:
            if not self.seguido.vivo:
                self.seguido = None
            else:
                sx, sy = proy(self.seguido.x, self.seguido.y, altura_pez(self.seguido, t))
                pygame.draw.circle(pan, (255, 255, 255), (int(sx), int(sy)), 12, 1)
                self.caja(self.lineas_pez(self.seguido) + ["Bajas causadas: %d" % self.seguido.bajas], MW - 250, 8)
        if mx < MW and not self.ayuda and self.modo != "demo" and self.app == "juego":
            info = self.info_bajo_raton(mx, my)
            if info:
                self.caja(info, mx + 14, my + 12)
        if mx < MW and not self.ayuda and self.modo == "dios":
            radios = {"algas": 40, "rayo": 25, "milagro": 80, "maremoto": 100, "meteorito": 130, "profeta": 20}
            if self.poder in radios:
                pygame.draw.circle(pan, (255, 255, 255), (mx, my), radios[self.poder], 1)

        # mensajes
        y = ALTO - 24
        for texto, vida, col in reversed(m.mensajes):
            self.texto(texto, self.f_med, col, 10, y, sombra=True, alfa=int(255 * min(1, vida / 1.5)))
            y -= 20

        if m.banner:
            tit, sub, vida, col = m.banner
            a = int(255 * min(1, vida))
            self.texto(tit, self.f_gra, claro(col, 0.3), MW // 2, 70, centro=True, sombra=True, alfa=a)
            self.texto(sub, self.f_tit, (240, 240, 240), MW // 2, 108, centro=True, sombra=True, alfa=a)
        if self.pausa:
            self.texto("PAUSA", self.f_tit, (255, 255, 255), MW // 2, 20, centro=True, sombra=True)
        if self.app != "juego":
            return
        if self.ayuda:
            self.dibujar_ayuda()
        elif m.historia is not None:
            if m.historia.fin is not None:
                self.dibujar_fin()
            elif m.historia.decisiones:
                self.dibujar_decision()

    def dibujar_submarino(self, v):
        x, y, tx, ty, col = v[0], v[1], v[2], v[3], v[4]
        x, y = proy(x, y, 14)
        a = math.atan2(ty - v[1], tx - v[0])
        dx, dy = math.cos(a), math.sin(a)
        pts = [(x + dx * 9, y + dy * 9), (x + dx * 4 - dy * 4, y + dy * 4 + dx * 4), (x - dx * 8 - dy * 4, y - dy * 8 + dx * 4),
               (x - dx * 8 + dy * 4, y - dy * 8 - dx * 4), (x + dx * 4 + dy * 4, y + dy * 4 - dx * 4)]
        pygame.draw.polygon(self.pantalla, (250, 215, 60), pts)
        pygame.draw.circle(self.pantalla, (180, 230, 255), (int(x + dx * 3), int(y + dy * 3) - 1), 2)
        pygame.draw.circle(self.pantalla, col, (int(x - dx * 3), int(y - dy * 3)), 2)

    def linea_discontinua(self, a, b, col, paso):
        d = dist(a[0], a[1], b[0], b[1])
        n = int(d / paso)
        for i in range(0, n, 2):
            f0, f1 = i / max(1, n), min(1, (i + 1) / max(1, n))
            pygame.draw.line(self.pantalla, col, (a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0),
                             (a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1), 2)

    def info_bajo_raton(self, mx, my):
        m = self.mundo
        pez = self.pez_en(mx, my)
        if pez is not None:
            return self.lineas_pez(pez)
        mejor = None
        for c in m.civs:
            for e in c.edificios:
                w, d, h = dims(e)
                if e.x - w <= mx <= e.x + w + h * ISO and e.y - d - h <= my <= e.y + d:
                    if mejor is None or e.y > mejor.y:
                        mejor = e
        if mejor is not None:
            e, c = mejor, mejor.civ
            l = [e.nombre(), c.nombre]
            if not e.completo:
                l.append("En construcción: %d%%" % int(100 * e.progreso / e.trabajo))
            if e.tipo == "casa":
                l.append("Habitantes: %d/%d" % (len(e.ocupantes), 3 + c.era))
                if e.ocupantes:
                    l.append("Familia: " + ", ".join(p.nombre for p in e.ocupantes[:4]))
            if e.tipo == "templo" and e.religion:
                l.append(e.religion.nombre)
            l.append("Resistencia: %d/%d" % (max(0, e.hp), e.hpmax))
            return l
        return None

    def lineas_pez(self, p):
        rol = "profeta" if p.profeta else (p.rol if p.adulto else "niño")
        clase = {"rico": "rica", "media": "media", "pobre": "pobre"}[p.clase]
        l = [p.nombre + " (" + RAZAS[p.raza]["nombre"][:-1] + ")",
             p.civ.nombre,
             "Oficio: " + rol + "   Edad: %d" % int(p.edad),
             "Estado: " + p.estado.replace("_", " "),
             "Fe: " + (p.religion.nombre if p.religion else "ninguna"),
             "Fuerza x%.1f   Sabiduría x%.1f" % (p.fuerza, p.sabiduria),
             "Clase %s (riqueza %d)   Hambre %d%%" % (clase, p.riqueza, min(100, p.hambre))]
        if p.mutacion:
            l.append("Mutación: " + MUTACIONES[p.mutacion][0])
        if p.fundador:
            l.insert(1, "Fundador de la ciudad")
        if p.enfermo:
            l.append("ENFERMO por el frío (salud %d%%)" % (100 * max(0, p.hp) / p.hpmax))
        elif p.frio > 5:
            l.append("Frío: %d%%" % min(100, p.frio))
        return l

    def caja(self, lineas, x, y):
        w = max(self.f_peq.size(l)[0] for l in lineas) + 16
        h = 17 * len(lineas) + 8
        x = min(x, MW - w - 4)
        y = min(y, ALTO - h - 4)
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        s.fill((5, 18, 38, 220))
        self.pantalla.blit(s, (x, y))
        pygame.draw.rect(self.pantalla, (110, 170, 230), (x, y, w, h), 1)
        for i, l in enumerate(lineas):
            col = (255, 255, 255) if i == 0 else ((230, 190, 255) if l.startswith("Mutación") else (200, 220, 240))
            self.texto(l, self.f_peq, col, x + 8, y + 5 + i * 17)

    def texto(self, t, fuente, col, x, y, centro=False, sombra=False, alfa=255):
        img = fuente.render(t, True, col)
        r = img.get_rect()
        if centro:
            r.center = (int(x), int(y))
        else:
            r.topleft = (int(x), int(y))
        if sombra:
            s = fuente.render(t, True, (0, 0, 0))
            if alfa < 255:
                s.set_alpha(alfa)
            self.pantalla.blit(s, (r.x + 1, r.y + 1))
        if alfa < 255:
            img.set_alpha(alfa)
        self.pantalla.blit(img, r)
        return r

    def dibujar_ayuda(self):
        if self.modo == "historia":
            lineas = [
                "MODO HISTORIA",
                "",
                "Empiezas con un solo pez. Encuentra las fumarolas, domina el fuego",
                "y construye una ciudad capaz de sobrevivir a las corrientes heladas.",
                "",
                "Tú decides QUÉ construir y DÓNDE: elige un edificio en el panel y haz clic",
                "dentro de tu territorio. Los peces trabajan y construyen solos.",
                "Durante las heladas, los peces lejos del calor enferman y mueren:",
                "construye braseros, casas y enfermerías a tiempo.",
                "Vigila la ESPERANZA y el DESCONTENTO: si fallan, tu pueblo te abandonará.",
                "Si se queda sin comida y muere toda la población, pierdes.",
                "",
                "1-9: elegir edificio   Clic derecho: cancelar   ESPACIO: pausa   V: velocidad",
                "ESC: menú   F11: pantalla completa   H: ayuda",
                "",
                "Haz clic para empezar.",
            ]
            self._caja_ayuda(lineas)
            return
        lineas = [
            "OCEANBOX: CIVILIZACIONES DEL ABISMO",
            "",
            "Eres el dios del océano. Dos clanes de peces cromañones acaban de despertar.",
            "Trabajan, construyen, investigan y avanzan de era hasta la Era Moderna.",
            "Aparecen religiones, clases sociales, alianzas, revoluciones y guerras.",
            "",
            "Pestaña MUNDO: poderes, civilizaciones y misiones de cada era.",
            "Pestaña GENÉTICA: fuerza, sabiduría, economía y mutaciones de los nuevos peces.",
            "",
            "Clic: usar poder   1-9: poderes   TAB: cambiar pestaña   ESPACIO: pausa",
            "V: velocidad   F11 o F: pantalla completa   H: ayuda   G: truco (+150 conocimiento)",
            "Pasa el ratón por encima de peces y edificios para ver su información.",
            "",
            "Haz clic para empezar.",
        ]
        self._caja_ayuda(lineas)

    def _caja_ayuda(self, lineas):
        w, h = 700, 24 * len(lineas) + 24
        x, y = (MW - w) // 2, (ALTO - h) // 2
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        s.fill((5, 18, 45, 230))
        self.pantalla.blit(s, (x, y))
        pygame.draw.rect(self.pantalla, (120, 190, 240), (x, y, w, h), 2)
        for i, l in enumerate(lineas):
            f = self.f_tit if i == 0 else self.f_med
            self.texto(l, f, (255, 230, 140) if i == 0 else (220, 235, 250), x + w // 2, y + 22 + i * 24, centro=True)

    # -- panel --
    def boton(self, r, texto, activo=False, bloq=False, fuente=None):
        mx, my = pygame.mouse.get_pos()
        if bloq:
            fondo = (20, 26, 36)
        elif activo:
            fondo = (40, 95, 145)
        elif r.collidepoint(mx, my):
            fondo = (35, 50, 75)
        else:
            fondo = (25, 38, 60)
        pygame.draw.rect(self.pantalla, fondo, r, border_radius=5)
        pygame.draw.rect(self.pantalla, (90, 150, 210) if activo else (45, 65, 95), r, 1, border_radius=5)
        self.texto(texto, fuente or self.f_peq, (90, 100, 120) if bloq else (255, 255, 255), r.centerx, r.centery, centro=True)

    def dibujar_panel(self):
        m = self.mundo
        pan = self.pantalla
        x0 = MW
        pygame.draw.rect(pan, (12, 22, 38), (x0, 0, PANEL, ALTO))
        pygame.draw.line(pan, (60, 100, 150), (x0, 0), (x0, ALTO), 2)
        self.botones = []
        mx, my = pygame.mouse.get_pos()
        eg = m.era_global()

        self.texto("OCEANBOX", self.f_tit, (120, 200, 255), x0 + PANEL // 2, 16, centro=True)
        r = pygame.Rect(x0 + PANEL - 34, 4, 28, 24)
        pygame.draw.rect(pan, (40, 95, 145) if r.collidepoint(mx, my) else (25, 38, 60), r, border_radius=5)
        ex, ey = r.x + 7, r.y + 6
        for (ax, ay), (dx, dy) in (((ex, ey), (1, 1)), ((ex + 14, ey), (-1, 1)), ((ex, ey + 12), (1, -1)), ((ex + 14, ey + 12), (-1, -1))):
            if self.completa:
                ax, ay = ax + dx * 4, ay + dy * 4
                dx, dy = -dx, -dy
            pygame.draw.line(pan, (255, 255, 255), (ax, ay), (ax + dx * 4, ay), 2)
            pygame.draw.line(pan, (255, 255, 255), (ax, ay), (ax, ay + dy * 4), 2)
        self.botones.append((r, "completa", None))
        dia = int(m.tiempo / DIA) + 1
        if self.modo == "historia":
            civ = m.historia.civ
            self.texto("Día %d (%s)   %s" % (dia, "noche" if m.es_noche() else "día", ERAS[civ.era]),
                       self.f_peq, (200, 210, 230), x0 + PANEL // 2, 36, centro=True)
            self.texto(self.recortar(civ.nombre, 34), self.f_med, claro(civ.color, 0.3), x0 + PANEL // 2, 55, centro=True)
        else:
            self.texto("Día %d (%s)   Era máx.: %s" % (dia, "noche" if m.es_noche() else "día", ERAS[eg]),
                       self.f_peq, (200, 210, 230), x0 + PANEL // 2, 36, centro=True)
        if self.modo == "historia":
            self.panel_historia(x0)
            self.panel_velocidad(x0)
            return
        # pestañas
        for i, (pid, nombre) in enumerate((("mundo", "MUNDO"), ("genetica", "GENÉTICA"))):
            r = pygame.Rect(x0 + 8 + i * 133, 46, 129, 22)
            self.boton(r, nombre, activo=self.pestana == pid, fuente=self.f_med)
            self.botones.append((r, "pestana", pid))
        if self.pestana == "mundo":
            self.panel_mundo(x0, eg)
        else:
            self.panel_genetica(x0)
        self.panel_velocidad(x0)

    def panel_velocidad(self, x0):
        m = self.mundo
        pan = self.pantalla
        y = ALTO - 56
        r = pygame.Rect(x0 + 8, y, 62, 24)
        pygame.draw.rect(pan, (140, 60, 60) if self.pausa else (25, 38, 60), r, border_radius=5)
        self.texto("Pausa", self.f_med, (255, 255, 255), r.centerx, r.centery, centro=True)
        self.botones.append((r, "vel", "pausa"))
        for i, v in enumerate(VELOCIDADES):
            r = pygame.Rect(x0 + 76 + i * 66, y, 60, 24)
            self.boton(r, "x%d" % v, activo=self.ivel == i and not self.pausa, fuente=self.f_med)
            self.botones.append((r, "vel", i))
        self.texto("Peces: %d   Naciones: %d   Religiones: %d" % (len(m.peces), len(m.civs), len({p.religion for p in m.peces if p.religion})),
                   self.f_peq, (170, 190, 215), x0 + 10, ALTO - 26)

    def panel_mundo(self, x0, eg):
        m = self.mundo
        pan = self.pantalla
        for i, (pid, nombre, era_req, _) in enumerate(PODERES):
            col, fila = i % 3, i // 3
            r = pygame.Rect(x0 + 8 + col * 89, 74 + fila * 25, 85, 22)
            bloq = eg < era_req
            etiqueta = ("%d.%s" % (i + 1, nombre)) if i < 9 and not bloq else nombre
            self.boton(r, etiqueta, activo=self.poder == pid, bloq=bloq)
            self.botones.append((r, "poder", pid))
        desc = DESC_PODER[self.poder]
        if self.poder == "alianza" and self.alianza_a is not None:
            desc = "Primera elegida: %s. Elige la segunda." % self.alianza_a.lugar
        self.texto(self.recortar(desc, 46), self.f_peq, (170, 190, 215), x0 + 10, 202)

        self.texto("Raza:", self.f_peq, (140, 160, 190), x0 + 10, 224)
        for i, rz in enumerate(ORDEN_RAZAS):
            r = pygame.Rect(x0 + 52 + i * 36, 219, 32, 20)
            pygame.draw.rect(pan, RAZAS[rz]["color"], r, border_radius=4)
            if self.raza_sel == rz:
                pygame.draw.rect(pan, (255, 255, 255), r, 2, border_radius=4)
            self.botones.append((r, "raza", rz))
        rz = RAZAS[self.raza_sel]
        self.texto(rz["nombre"] + ": " + rz["rasgo"], self.f_peq, claro(rz["color"], 0.3), x0 + 10, 243)

        self.texto("CIVILIZACIONES", self.f_peq, (140, 160, 190), x0 + 10, 262)
        y = 277
        if self.civ_sel is not None and not self.civ_sel.viva:
            self.civ_sel = m.civs[0] if m.civs else None
        for c in m.civs[:6]:
            r = pygame.Rect(x0 + 6, y, PANEL - 12, 18)
            if c is self.civ_sel:
                pygame.draw.rect(pan, (40, 70, 110), r, border_radius=4)
            pygame.draw.rect(pan, c.color, (x0 + 10, y + 4, 10, 10))
            self.texto(self.recortar(c.nombre, 23), self.f_peq, (230, 240, 255), x0 + 26, y + 2)
            self.texto("%d" % c.poblacion, self.f_peq, (170, 230, 180), x0 + 200, y + 2)
            if c.aliados:
                self.icono_alianza(x0 + 236, y + 9)
            if c.guerras:
                self.icono_espadas(x0 + 256, y + 9)
            self.botones.append((r, "civ", c))
            y += 19
        if not m.civs:
            self.texto("No queda ninguna. ¡Crea un clan nuevo!", self.f_peq, (255, 170, 130), x0 + 10, y)

        c = self.civ_sel
        y = 396
        pygame.draw.line(pan, (40, 60, 90), (x0 + 8, y - 4), (x0 + PANEL - 8, y - 4))
        if c is None:
            return
        self.texto(self.recortar(c.nombre, 26), self.f_med, claro(c.color, 0.3), x0 + 10, y)
        y += 19
        razas = ", ".join("%s %d" % (RAZAS[r]["nombre"], n) for r, n in sorted(c.razas.items(), key=lambda kv: -kv[1]))
        lineas = [
            "Era: %s   Población: %d" % (ERAS[c.era], c.poblacion),
            "Comida: %d   Materiales: %d" % (c.comida, c.materiales),
            self.recortar("Razas: " + razas, 46),
            self.recortar("Religión: " + (c.religion_oficial.nombre if c.religion_oficial else "ninguna"), 46),
            "Ricos %d%%  ·  Pobres %d%%  ·  Mutantes %d" % (c.pct_ricos * 100, c.pct_pobres * 100, c.mutantes),
        ]
        if c.aliados:
            lineas.append(self.recortar("ALIADOS: " + ", ".join(m.civ_id[a].lugar for a in c.aliados if a in m.civ_id), 46))
        if c.guerras:
            lineas.append(self.recortar("EN GUERRA con: " + ", ".join(m.civ_id[g].lugar for g in c.guerras if g in m.civ_id), 46))
        elif not c.aliados:
            lineas.append("En paz")
        if max(c.tension_racial, c.tension_rel, c.tension_social) > 20:
            lineas.append("Tensión: racial %d%% relig. %d%% social %d%%" % (c.tension_racial, c.tension_rel, c.tension_social))
        for l in lineas:
            if l.startswith("EN GUERRA") or l.startswith("Tensión"):
                col = (255, 120, 110)
            elif l.startswith("ALIADOS"):
                col = (130, 190, 255)
            else:
                col = (195, 210, 230)
            self.texto(l, self.f_peq, col, x0 + 10, y)
            y += 15
        y += 3
        if c.era_completa():
            self.texto("¡Todas las misiones completadas!", self.f_med, (255, 230, 120), x0 + 10, y)
            return
        self.texto("MISIONES (%s)" % ERAS[c.era], self.f_peq, (255, 220, 120), x0 + 10, y)
        y += 16
        for tch in TECHS:
            if tch["era"] != c.era:
                continue
            hecho = tch["id"] in c.techs
            prog = c.progreso.get(tch["id"], 0) / tch["coste"]
            self.texto(("[x] " if hecho else "[ ] ") + tch["nombre"], self.f_peq, (140, 255, 160) if hecho else (230, 235, 245), x0 + 10, y)
            if not hecho:
                pygame.draw.rect(pan, (35, 45, 65), (x0 + 180, y + 3, 88, 9))
                pygame.draw.rect(pan, (90, 170, 250), (x0 + 180, y + 3, int(88 * min(1, prog)), 9))
            y += 15
            if not hecho:
                txt, col = (tch["req_txt"], (255, 170, 120)) if not c.req_ok(tch) else (tch["desc"], (130, 150, 180))
                self.texto("   " + self.recortar(txt, 42), self.f_peq, col, x0 + 10, y)
                y += 15

    def panel_genetica(self, x0):
        m = self.mundo
        pan = self.pantalla
        g = m.gen
        y = 76
        self.texto("GENÉTICA DE LOS NUEVOS PECES", self.f_peq, (255, 220, 120), x0 + 10, y)
        y += 18
        self.texto("Se aplica a los que nazcan o crees a partir de ahora.", self.f_peq, (140, 160, 190), x0 + 10, y)
        y += 22
        for clave, nombre in OPCIONES_GEN:
            self.texto(nombre, self.f_med, (220, 235, 250), x0 + 12, y + 3)
            r1 = pygame.Rect(x0 + 140, y, 26, 22)
            r2 = pygame.Rect(x0 + 240, y, 26, 22)
            self.boton(r1, "-", fuente=self.f_med)
            self.boton(r2, "+", fuente=self.f_med)
            v = MULTIPLICADORES[g[clave]]
            col = (140, 255, 160) if v > 1 else ((255, 150, 130) if v < 1 else (230, 235, 245))
            self.texto("x%.2g" % v, self.f_med, col, x0 + 203, y + 11, centro=True)
            self.botones.append((r1, "gen", (clave, -1)))
            self.botones.append((r2, "gen", (clave, 1)))
            y += 27
        self.texto("Economía", self.f_med, (220, 235, 250), x0 + 12, y + 3)
        for i, nombre in enumerate(("Pobre", "Normal", "Rica")):
            r = pygame.Rect(x0 + 92 + i * 60, y, 56, 22)
            self.boton(r, nombre, activo=g["economia"] == i)
            self.botones.append((r, "economia", i))
        y += 27
        self.texto("Mutaciones", self.f_med, (220, 235, 250), x0 + 12, y + 3)
        r1 = pygame.Rect(x0 + 140, y, 26, 22)
        r2 = pygame.Rect(x0 + 240, y, 26, 22)
        self.boton(r1, "-", fuente=self.f_med)
        self.boton(r2, "+", fuente=self.f_med)
        self.texto("%d%%" % round(PORCENTAJES_MUT[g["mutacion"]] * 100), self.f_med, (230, 190, 255), x0 + 203, y + 11, centro=True)
        self.botones.append((r1, "gen", ("mutacion", -1)))
        self.botones.append((r2, "gen", ("mutacion", 1)))
        y += 32

        self.texto("CATÁLOGO DE MUTACIONES (vivos)", self.f_peq, (255, 220, 120), x0 + 10, y)
        y += 18
        cuenta = {}
        for p in m.peces:
            if p.mutacion:
                cuenta[p.mutacion] = cuenta.get(p.mutacion, 0) + 1
        total_peso = sum(v[2] for v in MUTACIONES.values())
        for k in ORDEN_MUT:
            nombre, desc, peso = MUTACIONES[k]
            prob = PORCENTAJES_MUT[g["mutacion"]] * peso / total_peso * 100
            self.texto(nombre, self.f_peq, (230, 190, 255), x0 + 12, y)
            self.texto("%d" % cuenta.get(k, 0), self.f_peq, (170, 230, 180), x0 + 200, y)
            self.texto("%.1f%%" % prob, self.f_peq, (150, 160, 190), x0 + 230, y)
            y += 14
            self.texto("  " + self.recortar(desc, 46), self.f_peq, (130, 150, 180), x0 + 10, y)
            y += 17

        c = self.civ_sel
        if c is not None and c.viva:
            y += 4
            self.texto(self.recortar("CLASES SOCIALES: " + c.lugar, 40), self.f_peq, (255, 220, 120), x0 + 10, y)
            y += 18
            media = max(0.0, 1 - c.pct_ricos - c.pct_pobres)
            ancho = PANEL - 20
            xx = x0 + 10
            for frac, col in ((c.pct_ricos, (240, 200, 70)), (media, (120, 170, 220)), (c.pct_pobres, (200, 110, 90))):
                w = int(ancho * frac)
                if w > 0:
                    pygame.draw.rect(pan, col, (xx, y, w, 10))
                xx += w
            y += 14
            self.texto("Ricos %d%%   Media %d%%   Pobres %d%%" % (c.pct_ricos * 100, media * 100, c.pct_pobres * 100),
                       self.f_peq, (195, 210, 230), x0 + 10, y)

    def icono_espadas(self, x, y):
        pygame.draw.line(self.pantalla, (240, 80, 70), (x - 5, y - 5), (x + 5, y + 5), 2)
        pygame.draw.line(self.pantalla, (240, 80, 70), (x + 5, y - 5), (x - 5, y + 5), 2)

    def icono_alianza(self, x, y):
        pygame.draw.circle(self.pantalla, (110, 180, 255), (x - 3, y), 4, 2)
        pygame.draw.circle(self.pantalla, (110, 180, 255), (x + 3, y), 4, 2)

    def recortar(self, t, n):
        return t if len(t) <= n else t[:n - 1] + "…"

    # =======================================================================
    # MENÚS Y MODO HISTORIA (interfaz)
    # =======================================================================
    def preparar(self, mundo, modo):
        self.mundo = mundo
        self.modo = modo
        self.poder = "crear"
        self.raza_sel = "rayado"
        self.pestana = "mundo"
        self.pausa = False
        self.ivel = 0
        self.ayuda = modo != "demo"
        self.seguido = None
        self.alianza_a = None
        self.t_uso = 0.0
        self.construyendo = None
        self.hover_edif = None
        if modo == "historia":
            self.civ_sel = mundo.historia.civ
        else:
            self.civ_sel = mundo.civs[0] if mundo.civs else None
        self.niveles = [[-1] * COLS for _ in range(FILAS)]
        self.rehacer_terreno()
        self.t_tiles = 0.0

    def nueva_partida(self, modo):
        if modo == "dios":
            self.preparar(Mundo(), "dios")
        else:
            m = Mundo(modo="historia", raza=self.raza_hist)
            m.historia.fundador.nombre = self.nombre_fundador
            self.preparar(m, "historia")
        self.partida = True
        self.app = "juego"

    def ir_al_menu(self):
        self.app = "menu"
        self.construyendo = None

    def eventos_menu(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if self.app == "raza":
                    self.app = "menu"
                elif self.partida:
                    self.app = "juego"
                elif self.completa:
                    self.alternar_completa()
                else:
                    return False
            elif e.key in (pygame.K_F11, pygame.K_f):
                self.alternar_completa()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for r, accion in self.botones_menu:
                if r.collidepoint(e.pos):
                    if accion == "continuar":
                        self.app = "juego"
                    elif accion == "historia":
                        self.nombre_fundador = nombre_pez()
                        self.app = "raza"
                    elif accion == "dios":
                        self.nueva_partida("dios")
                    elif accion == "completa":
                        self.alternar_completa()
                    elif accion == "salir":
                        return False
                    elif accion == "volver":
                        self.app = "menu"
                    elif accion == "comenzar":
                        self.nueva_partida("historia")
                    elif accion == "otro_nombre":
                        self.nombre_fundador = nombre_pez()
                    elif accion.startswith("raza:"):
                        self.raza_hist = accion[5:]
                    return True
        return True

    def boton_grande(self, r, texto, sub=None, activo=False):
        mx, my = pygame.mouse.get_pos()
        hover = r.collidepoint(mx, my)
        s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
        s.fill((40, 95, 145, 235) if (hover or activo) else (12, 28, 52, 220))
        self.pantalla.blit(s, r.topleft)
        pygame.draw.rect(self.pantalla, (130, 200, 255) if (hover or activo) else (60, 100, 150), r, 2, border_radius=8)
        if sub:
            self.texto(texto, self.f_tit, (255, 255, 255), r.centerx, r.y + 22, centro=True)
            self.texto(sub, self.f_peq, (180, 205, 230), r.centerx, r.y + 46, centro=True)
        else:
            self.texto(texto, self.f_tit, (255, 255, 255), r.centerx, r.centery, centro=True)

    def velo(self, alfa=150):
        s = pygame.Surface((ANCHO, ALTO), pygame.SRCALPHA)
        s.fill((3, 10, 28, alfa))
        self.pantalla.blit(s, (0, 0))

    def dibujar_menu(self):
        self.dibujar_mundo()
        self.velo(150)
        self.botones_menu = []
        cx = ANCHO // 2
        t = self.mundo.tiempo
        self.texto("OCEANBOX", self.f_gra, (120, 210, 255), cx, 120 + math.sin(t) * 3, centro=True, sombra=True)
        self.texto("Civilizaciones del Abismo", self.f_tit, (220, 235, 250), cx, 165, centro=True, sombra=True)
        y = 220
        opciones = []
        if self.partida:
            opciones.append(("continuar", "Continuar partida", "Volver a la partida en curso (%s)" % ("Historia" if self.modo == "historia" else "Dios")))
        opciones += [
            ("historia", "Modo Historia", "Empieza con un solo pez y guía a tu pueblo a través del frío, el hambre y la guerra"),
            ("dios", "Modo Dios", "Observa y controla un océano entero con tus poderes divinos"),
            ("completa", "Salir de pantalla completa" if self.completa else "Pantalla completa", None),
            ("salir", "Salir", None),
        ]
        for accion, titulo, sub in opciones:
            alto = 64 if sub else 44
            r = pygame.Rect(cx - 280, y, 560, alto)
            self.boton_grande(r, titulo, sub)
            self.botones_menu.append((r, accion))
            y += alto + 14

    def dibujar_eleccion_raza(self):
        self.dibujar_mundo()
        self.velo(185)
        self.botones_menu = []
        cx = ANCHO // 2
        t = self.mundo.tiempo
        self.texto("Elige la raza de tu pez fundador", self.f_tit, (255, 230, 140), cx, 50, centro=True, sombra=True)
        self.texto("Empezarás solo. Cada raza tiene una ventaja que marcará la historia de tu pueblo.",
                   self.f_med, (210, 225, 245), cx, 80, centro=True)
        w, h = 300, 170
        for i, rz in enumerate(ORDEN_RAZAS):
            col, fila = i % 3, i // 3
            r = pygame.Rect(cx - 465 + col * (w + 15), 110 + fila * (h + 15), w, h)
            sel = self.raza_hist == rz
            self.boton_grande(r, "", activo=sel)
            datos = RAZAS[rz]
            muestra = PezMuestra(rz, r.centerx - 10, r.y + 72, t)
            dibujar_pez(self.pantalla, muestra, t)
            self.texto(datos["nombre"], self.f_tit, claro(datos["color"], 0.2), r.centerx, r.y + 118, centro=True)
            self.texto(datos["rasgo"], self.f_peq, (210, 225, 245), r.centerx, r.y + 145, centro=True)
            if sel:
                pygame.draw.rect(self.pantalla, (255, 230, 140), r, 3, border_radius=8)
            self.botones_menu.append((r, "raza:" + rz))
        y = 110 + 2 * (h + 15) + 10
        self.texto("Nombre del fundador: %s" % self.nombre_fundador, self.f_tit, (255, 255, 255), cx - 60, y + 18, centro=True)
        r = pygame.Rect(cx + 120, y, 160, 36)
        self.boton_grande(r, "Otro nombre")
        self.botones_menu.append((r, "otro_nombre"))
        y += 60
        r = pygame.Rect(cx - 290, y, 270, 52)
        self.boton_grande(r, "Volver")
        self.botones_menu.append((r, "volver"))
        r = pygame.Rect(cx + 20, y, 270, 52)
        self.boton_grande(r, "Comenzar la historia", activo=True)
        self.botones_menu.append((r, "comenzar"))

    # -- ventanas de decisión y final --
    def envolver(self, texto, fuente, ancho):
        lineas = []
        for parrafo in texto.split("\n"):
            palabras = parrafo.split(" ")
            actual = ""
            for p in palabras:
                prueba = (actual + " " + p).strip()
                if fuente.size(prueba)[0] <= ancho:
                    actual = prueba
                else:
                    if actual:
                        lineas.append(actual)
                    actual = p
            lineas.append(actual)
        return lineas

    def dibujar_decision(self):
        h = self.mundo.historia
        d = h.decisiones[0]
        w = 600
        lineas = self.envolver(d["texto"], self.f_med, w - 50)
        alto = 70 + len(lineas) * 22 + len(d["opciones"]) * 44 + 20
        x, y = (MW - w) // 2, max(20, (ALTO - alto) // 2 - 40)
        s = pygame.Surface((w, alto), pygame.SRCALPHA)
        s.fill((6, 20, 44, 240))
        self.pantalla.blit(s, (x, y))
        pygame.draw.rect(self.pantalla, (220, 190, 110), (x, y, w, alto), 2, border_radius=6)
        self.texto(d["titulo"], self.f_tit, (255, 225, 140), x + w // 2, y + 28, centro=True)
        yy = y + 56
        for l in lineas:
            self.texto(l, self.f_med, (225, 235, 250), x + 25, yy)
            yy += 22
        yy += 12
        self.botones_decision = []
        for i, (texto, fn) in enumerate(d["opciones"]):
            r = pygame.Rect(x + 25, yy, w - 50, 36)
            self.boton(r, texto, fuente=self.f_med)
            self.botones_decision.append((r, i))
            yy += 44

    def clic_decision(self, pos):
        h = self.mundo.historia
        for r, i in self.botones_decision:
            if r.collidepoint(pos):
                d = h.decisiones.pop(0)
                fn = d["opciones"][i][1]
                if fn is not None:
                    fn()
                return

    def dibujar_fin(self):
        h = self.mundo.historia
        tipo, texto = h.fin
        self.velo(170)
        cx = MW // 2
        titulo = "¡VICTORIA!" if tipo == "victoria" else "DERROTA"
        col = (255, 225, 120) if tipo == "victoria" else (255, 120, 100)
        self.texto(titulo, self.f_gra, col, cx, 200, centro=True, sombra=True)
        lineas = self.envolver(texto, self.f_med, 620)
        y = 250
        for l in lineas:
            self.texto(l, self.f_med, (230, 240, 250), cx, y, centro=True)
            y += 24
        if tipo == "derrota":
            y += 10
            self.texto("Llegaste al %s. Días: %d   Muertes: %d" % (h.capitulos[h.cap]["titulo"], int(self.mundo.tiempo / DIA) + 1, h.muertes),
                       self.f_med, (190, 200, 220), cx, y, centro=True)
        r = pygame.Rect(cx - 150, y + 40, 300, 50)
        self.boton_grande(r, "Menú principal")
        self.boton_fin = r

    # -- panel del modo historia --
    def barra(self, x, y, w, valor, col, texto):
        pygame.draw.rect(self.pantalla, (30, 40, 58), (x, y, w, 14), border_radius=4)
        pygame.draw.rect(self.pantalla, col, (x, y, int(w * clamp(valor / 100, 0, 1)), 14), border_radius=4)
        self.texto("%s: %d" % (texto, valor), self.f_peq, (255, 255, 255), x + w // 2, y + 7, centro=True, sombra=True)

    def panel_historia(self, x0):
        m = self.mundo
        h = m.historia
        civ = h.civ
        pan = self.pantalla
        mx, my = pygame.mouse.get_pos()
        cap = h.capitulos[h.cap]
        y = 72
        self.texto(cap["titulo"], self.f_med, (255, 220, 120), x0 + 10, y)
        y += 19
        for txt, ok in h.objetivos():
            self.texto(("[x] " if ok else "[ ] ") + txt, self.f_peq, (140, 255, 160) if ok else (225, 232, 245), x0 + 10, y)
            y += 15
        y = max(y, 160)
        if h.frio:
            self.texto("FRÍO: %s (quedan %d s)" % (NIVELES_FRIO[h.frio], h.t_frio), self.f_peq, (170, 220, 255), x0 + 10, y)
        elif h.aviso:
            self.texto("¡%s en %d s!" % (h.aviso[3], h.aviso[0]), self.f_peq, (255, 200, 120) if h.aviso[0] > 60 else (255, 120, 100), x0 + 10, y)
        else:
            self.texto("Temperatura: agua templada", self.f_peq, (150, 200, 170), x0 + 10, y)
        if h.guerras_pendientes:
            g = min(h.guerras_pendientes, key=lambda g: g[0])
            self.texto("¡%s ataca en %d s!" % (g[1].lugar, g[0]), self.f_peq, (255, 110, 100), x0 + 150, y)
        y += 18
        n = civ.poblacion
        sin_casa = sum(1 for p in civ.peces if p.adulto and p.casa is None) if "refugios" in civ.techs else 0
        self.texto("Habitantes %d   Comida %d   Materiales %d" % (n, civ.comida, civ.materiales), self.f_peq, (225, 235, 250), x0 + 10, y)
        y += 15
        self.texto("Sin casa %d   Enfermos %d   Hambrientos %d" % (sin_casa, sum(1 for p in civ.peces if p.enfermo),
                                                                 sum(1 for p in civ.peces if p.hambre > 80)),
                   self.f_peq, (190, 200, 220), x0 + 10, y)
        y += 19
        self.barra(x0 + 10, y, PANEL - 20, h.esperanza, (90, 190, 120) if h.esperanza > 25 else (220, 90, 80), "Esperanza")
        y += 18
        self.barra(x0 + 10, y, PANEL - 20, h.descontento, (200, 90, 70) if h.descontento > 70 else (170, 120, 70), "Descontento")
        y += 22

        # construir
        self.texto("CONSTRUIR (clic derecho: cancelar)", self.f_peq, (140, 160, 190), x0 + 10, y)
        y += 15
        self.hover_edif = None
        for i, tipo in enumerate(CONSTRUIBLES):
            col, fila = i % 3, i // 3
            r = pygame.Rect(x0 + 8 + col * 89, y + fila * 31, 85, 28)
            coste, _, _, _, tech = EDIF[tipo]
            bloq = tech is not None and tech not in civ.techs
            nombre = NOMBRES_EDIF[tipo][min(4, civ.era)] if tipo == "casa" else CORTOS_EDIF[tipo]
            self.boton(r, "", activo=self.construyendo == tipo, bloq=bloq)
            self.texto(nombre, self.f_peq, (90, 100, 120) if bloq else (255, 255, 255), r.centerx, r.y + 9, centro=True)
            self.texto("%d mat." % coste, self.f_peq, (90, 100, 120) if bloq else
                       ((150, 230, 160) if civ.materiales >= coste else (230, 140, 120)), r.centerx, r.y + 21, centro=True)
            if r.collidepoint(mx, my):
                self.hover_edif = tipo
            self.botones.append((r, "construir", tipo))
        y += 4 * 31 + 2
        info = self.hover_edif or self.construyendo
        if info:
            tech = EDIF[info][4]
            txt = DESC_EDIF[info]
            if tech is not None and tech not in civ.techs:
                txt = "Necesita: " + TECH[tech]["nombre"]
            for l in self.envolver(txt, self.f_peq, PANEL - 20)[:2]:
                self.texto(l, self.f_peq, (180, 200, 225), x0 + 10, y)
                y += 14
        else:
            y += 28

        # prioridades
        y += 2
        self.texto("PRIORIDAD DEL TRABAJO", self.f_peq, (140, 160, 190), x0 + 10, y)
        y += 15
        for i, (pid, nombre) in enumerate(PRIORIDADES):
            r = pygame.Rect(x0 + 8 + i * 66, y, 63, 22)
            self.boton(r, nombre, activo=civ.prioridad == pid)
            self.botones.append((r, "prioridad", pid))
        y += 26
        r = pygame.Rect(x0 + 8, y, PANEL - 16, 22)
        self.boton(r, "Turnos extra: %s (+40%% producción, +descontento)" % ("SÍ" if h.turnos_extra else "no"), activo=h.turnos_extra)
        self.botones.append((r, "turnos", None))
        y += 28

        # investigación
        self.texto("INVESTIGACIÓN (%s)" % ERAS[civ.era], self.f_peq, (140, 160, 190), x0 + 10, y)
        y += 15
        disponibles = [t for t in TECHS if t["era"] == civ.era and t["id"] not in civ.techs]
        actual = civ.siguiente_tech()
        for t in disponibles[:3]:
            r = pygame.Rect(x0 + 8, y, PANEL - 16, 20)
            ok = civ.req_ok(t)
            elegido = actual is not None and actual["id"] == t["id"]
            self.boton(r, "", activo=elegido, bloq=not ok)
            prog = civ.progreso.get(t["id"], 0) / t["coste"]
            pygame.draw.rect(pan, (60, 120, 190) if ok else (40, 50, 65), (r.x + 2, r.bottom - 4, int((r.w - 4) * min(1, prog)), 2))
            etiqueta = t["nombre"] if ok else t["nombre"] + " — " + t["req_txt"]
            self.texto(self.recortar(etiqueta, 44), self.f_peq, (255, 255, 255) if ok else (120, 130, 150), r.x + 6, r.y + 3)
            self.botones.append((r, "investigar", t["id"]))
            y += 22
        if not disponibles:
            self.texto("¡Todo investigado!", self.f_peq, (255, 230, 120), x0 + 10, y)
            y += 16

        # vecinos
        y += 4
        otros = [o for o in m.civs if o is not civ and o.id in civ.contactos]
        if otros:
            self.texto("VECINOS", self.f_peq, (140, 160, 190), x0 + 10, y)
            y += 15
            for o in otros[:3]:
                rel = civ.relaciones.get(o.id, 0)
                estado = "ALIADO" if o.id in civ.aliados else ("GUERRA" if o.id in civ.guerras else "%+d" % rel)
                col = (130, 190, 255) if o.id in civ.aliados else ((255, 110, 100) if o.id in civ.guerras else (200, 210, 230))
                pygame.draw.rect(pan, o.color, (x0 + 10, y + 3, 9, 9))
                self.texto(self.recortar(o.nombre, 24), self.f_peq, (225, 232, 245), x0 + 24, y)
                self.texto(estado, self.f_peq, col, x0 + 215, y)
                y += 15

    def colocar(self, mx, my):
        m = self.mundo
        civ = m.historia.civ
        tipo = self.construyendo
        coste, _, _, tam, tech = EDIF[tipo]
        if tech is not None and tech not in civ.techs:
            m.mensaje("Aún no sabéis construir eso (necesita %s)." % TECH[tech]["nombre"], (255, 170, 130))
        elif dist(mx, my, civ.cx, civ.cy) > civ.radio + 40:
            m.mensaje("Demasiado lejos: construye dentro de tu territorio.", (255, 170, 130))
        elif not m.solar_valido(mx, my, tam):
            m.mensaje("No se puede construir ahí.", (255, 170, 130))
        elif civ.materiales < coste:
            m.mensaje("Faltan materiales (%d de %d)." % (civ.materiales, coste), (255, 170, 130))
        else:
            civ.materiales -= coste
            e = Edificio(civ, tipo, mx, my)
            if tipo == "templo":
                e.religion = civ.religion_oficial
            civ.edificios.append(e)

    def dibujar_extras_historia(self):
        """Calor, frío, fantasma de construcción."""
        m = self.mundo
        h = m.historia
        pan = self.pantalla
        t = m.tiempo
        mx, my = pygame.mouse.get_pos()
        mostrar_calor = h.frio or (h.aviso and h.aviso[0] < 120) or self.construyendo in ("brasero", "central")
        if mostrar_calor:
            capa = self.capa
            capa.fill((0, 0, 0, 0))
            for fx, fy, r in h.fuentes:
                pygame.draw.circle(capa, (255, 150, 60, 22), (int(fx), int(fy)), int(r))
                pygame.draw.circle(capa, (255, 170, 80, 110), (int(fx), int(fy)), int(r), 1)
            pan.blit(capa, (0, 0))
        if h.frio:
            capa = self.capa
            capa.fill((190, 225, 255, 25 + 18 * h.frio))
            pan.blit(capa, (0, 0))
            random.seed(int(t * 2))
            for i in range(40 * h.frio):
                x = (i * 97 + t * 15 * (1 + i % 3)) % MW
                y = (i * 53 + t * 25 * (1 + i % 2)) % ALTO
                pygame.draw.circle(pan, (235, 245, 255), (int(x), int(y)), 1 + (i % 3 == 0))
            random.seed()
        if self.construyendo and mx < MW:
            tipo = self.construyendo
            civ = h.civ
            coste, _, _, tam, tech = EDIF[tipo]
            valido = (m.solar_valido(mx, my, tam) and dist(mx, my, civ.cx, civ.cy) <= civ.radio + 40
                      and civ.materiales >= coste and (tech is None or tech in civ.techs))
            col = (120, 255, 140) if valido else (255, 110, 100)
            capa = self.capa
            capa.fill((0, 0, 0, 0))
            pygame.draw.rect(capa, (col[0], col[1], col[2], 70), (mx - tam, my - tam, 2 * tam, 2 * tam))
            pygame.draw.rect(capa, (col[0], col[1], col[2], 200), (mx - tam, my - tam, 2 * tam, 2 * tam), 2)
            if tipo in ("brasero", "central"):
                pygame.draw.circle(capa, (255, 170, 80, 140), (mx, my), 60 if tipo == "brasero" else 170, 1)
            if tipo in ("enfermeria", "hospital"):
                pygame.draw.circle(capa, (120, 255, 160, 120), (mx, my), 40, 1)
            pan.blit(capa, (0, 0))
            self.texto(NOMBRES_EDIF[tipo][min(4, civ.era)], self.f_peq, col, mx, my - tam - 10, centro=True, sombra=True)
            pygame.draw.circle(pan, (255, 255, 255), (int(civ.cx), int(civ.cy)), int(civ.radio + 40), 1)

    # -- bucle --
    def ejecutar(self):
        seguir = True
        while seguir:
            dt = min(self.reloj.tick(FPS) / 1000.0, 0.05)
            seguir = self.manejar_eventos()
            self.paso_frame(dt)
            pygame.display.flip()
        pygame.quit()

    def paso_frame(self, dt):
        if self.app == "menu" or self.app == "raza":
            if self.modo == "demo":
                self.mundo.paso(dt)
            else:
                self.mundo.construir_grid()
            self.mundo.efectos(dt)
            if self.app == "menu":
                self.dibujar_menu()
            else:
                self.dibujar_eleccion_raza()
            return
        if True:
            h = self.mundo.historia
            detenido = h is not None and (h.decisiones or h.fin is not None)
            self.t_uso -= dt
            mx, my = pygame.mouse.get_pos()
            mantener = [p[3] for p in PODERES if p[0] == self.poder][0]
            if self.modo == "dios" and mantener and pygame.mouse.get_pressed()[0] and mx < MW and not self.ayuda:
                self.usar_poder(mx, my)
            if not self.pausa and not self.ayuda and not detenido:
                vel = VELOCIDADES[self.ivel]
                pasos = 1 if vel == 1 else (2 if vel == 2 else 3)
                for _ in range(pasos):
                    self.mundo.paso(dt * vel / pasos)
            else:
                self.mundo.construir_grid()
            self.mundo.efectos(dt)
            self.dibujar_mundo()
            self.dibujar_panel()


if __name__ == "__main__":
    Juego().ejecutar()
    sys.exit()
