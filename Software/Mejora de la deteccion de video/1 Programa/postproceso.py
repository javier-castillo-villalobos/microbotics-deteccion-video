"""
Tarea 4 - postprocesado y tracking ligero
Javier Castillo Villalobos, dic 2026

No usa YOLO, OpenCV ni numpy a proposito: solo le llegan cajas con su
confianza, asi que da igual el modelo que las saque (YOLO, NanoDet,
MobileNet-SSD...). La idea es probarlo en el portatil y luego pasarlo
casi tal cual a C para la Luckfox Pico (RV1103, 64 MB de RAM).

Entra por cada frame: [(x1, y1, x2, y2, conf), ...] en pixeles
y el tiempo t en segundos.
Sale por cada persona: dict con id, centro, tamaño, angulo, distancia...
"""
import math
import struct

# parametros (se cambian aqui)
CONF_MIN = 0.50           # confianza minima
AREA_MIN = 0.005          # area minima de la caja (fraccion de la imagen)
PROPORCION_MIN = 0.3      # alto/ancho minimo: solo quita cajas absurdas
                          # (bajo a proposito: hay personas tumbadas o agachadas)
CONFIRMAR_FRAMES = 2      # frames seguidos para dar una persona por buena
TIEMPO_PERDIDA_S = 2.0    # segundos sin verla antes de borrar el track
IOU_MIN = 0.2             # solape minimo para emparejar por IoU
SALTO_MAX = 1.0           # si no hay solape: distancia maxima entre centros,
                          # en "alturas de caja" (para pocos fps)
CAMBIO_TAM_MAX = 1.6      # sin solape: la caja nueva no puede ser mas de 1,6
                          # veces mas alta (o mas baja) que la anterior
MAX_TRACKS = 16           # limite fijo (en C sera un array de este tamaño)
ALTURA_PERSONA_M = 1.70   # altura media supuesta
PROPORCION_DE_PIE = 1.6   # alto/ancho a partir del cual se asume persona de pie
FOCAL_PX = 600.0          # valor provisional, hay que calibrar con la camara de verdad
MARGEN_BORDE = 5          # px: si la caja toca el borde, la persona sale cortada
ALPHA = 0.3               # suavizado de la distancia (mas bajo = mas suave)



def iou(a, b):
    """Solape entre dos cajas (x1, y1, x2, y2), de 0 a 1."""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def salto(a, b):
    """Distancia entre centros dividida entre la altura de la caja anterior."""
    dx = (a[0] + a[2]) / 2 - (b[0] + b[2]) / 2
    dy = (a[1] + a[3]) / 2 - (b[1] + b[3]) / 2
    h = max(a[3] - a[1], 1.0)
    return math.hypot(dx, dy) / h


def pasa_filtros(det, W, H):
    x1, y1, x2, y2, conf = det
    w, h = x2 - x1, y2 - y1
    if conf < CONF_MIN or w <= 0 or h <= 0:
        return False
    if (w * h) / (W * H) < AREA_MIN:
        return False
    if h / w < PROPORCION_MIN:
        return False
    return True


class Tracker:
    """Tracker ligero: empareja por IoU y, si no hay solape (pocos fps),
    por cercanía de centros. Memoria fija: MAX_TRACKS."""

    def __init__(self):
        self.tracks = {}   # id -> {"caja", "vistos", "visto_t", "dist"}
        self.next_id = 1

    def _coste(self, caja_track, caja_nueva):
        """Menor = mejor. None = no pueden ser la misma persona."""
        v = iou(caja_track, caja_nueva)
        if v >= IOU_MIN:
            return 1.0 - v                       # 0 .. 0.8
        h_a = max(caja_track[3] - caja_track[1], 1.0)
        h_b = max(caja_nueva[3] - caja_nueva[1], 1.0)
        if max(h_a / h_b, h_b / h_a) > CAMBIO_TAM_MAX:
            return None                          # tamaño muy distinto: otra cosa
        s = salto(caja_track, caja_nueva)
        if s <= SALTO_MAX:
            return 1.0 + s                       # 1 .. 2 (peor que cualquier IoU)
        return None

    def update(self, cajas, t):
        # 1) Saco todas las parejas posibles y las ordeno de mejor a peor (voraz)
        parejas = []
        for tid, tr in self.tracks.items():
            for i, c in enumerate(cajas):
                k = self._coste(tr["caja"], c)
                if k is not None:
                    parejas.append((k, tid, i))
        parejas.sort()
        usados_t, usadas_c = set(), set()
        for k, tid, i in parejas:
            if tid in usados_t or i in usadas_c:
                continue
            tr = self.tracks[tid]
            tr["caja"] = cajas[i]
            tr["vistos"] += 1
            tr["visto_t"] = t
            usados_t.add(tid)
            usadas_c.add(i)
        # 2) Borro los que llevan demasiado tiempo sin verse
        for tid in [tid for tid, tr in self.tracks.items()
                    if t - tr["visto_t"] > TIEMPO_PERDIDA_S]:
            del self.tracks[tid]
        # 3) Las cajas que se quedan sin pareja son personas nuevas (si hay hueco)
        for i, c in enumerate(cajas):
            if i not in usadas_c and len(self.tracks) < MAX_TRACKS:
                self.tracks[self.next_id] = {"caja": c, "vistos": 1,
                                             "visto_t": t, "dist": None}
                self.next_id = self.next_id % 255 + 1   # cabe en 1 byte
        # 4) Devuelvo solo los confirmados que se han visto en este frame
        return {tid: tr for tid, tr in self.tracks.items()
                if tr["vistos"] >= CONFIRMAR_FRAMES and tr["visto_t"] == t}


def datos_caja(caja, W, H):
    """Datos útiles de una caja. La distancia solo se da si la persona
    parece de pie y no está cortada por el borde."""
    x1, y1, x2, y2 = caja[:4]
    w, h = x2 - x1, y2 - y1
    cx, cy = x1 + w / 2, y1 + h / 2
    ang = math.atan((cx - W / 2) / FOCAL_PX)
    cortada = y1 <= MARGEN_BORDE or y2 >= H - MARGEN_BORDE
    de_pie = h / w >= PROPORCION_DE_PIE
    valida = de_pie and not cortada
    return {
        "cx": round(cx / W, 3), "cy": round(cy / H, 3),
        "w_px": round(w), "h_px": round(h),
        "area": round(w * h / (W * H), 4),          # tamaño relativo en imagen
        "angulo_deg": round(math.degrees(ang), 1),
        "distancia_m": ALTURA_PERSONA_M * FOCAL_PX / h if valida else None,
        "postura": "cortada" if cortada else ("de_pie" if de_pie else "otra"),
    }


class Postproceso:
    """Todo junto: filtros + tracker + datos + suavizado."""

    def __init__(self):
        self.tracker = Tracker()

    def procesar(self, detecciones, W, H, t):
        cajas = [d[:4] for d in detecciones if pasa_filtros(d, W, H)]
        salida = []
        for tid, tr in self.tracker.update(cajas, t).items():
            d = datos_caja(tr["caja"], W, H)
            if d["distancia_m"] is not None:
                tr["dist"] = d["distancia_m"] if tr["dist"] is None else \
                    ALPHA * d["distancia_m"] + (1 - ALPHA) * tr["dist"]
                d["distancia_m"] = round(tr["dist"], 2)
            ang = math.radians(d["angulo_deg"])
            dist = d["distancia_m"]
            d["x_m"] = None if dist is None else round(dist * math.sin(ang), 2)
            d["y_m"] = None if dist is None else round(dist * math.cos(ang), 2)
            d["id"] = tid
            d["caja"] = tr["caja"]
            salida.append(d)
        return salida


def trama_esp32(tid, angulo_deg, distancia_m, area):
    """Mi propuesta de trama de 8 bytes para la ESP32-C3:
    0xAA | id (u8) | ángulo en décimas de grado (i16) |
    distancia en cm (u16, 0xFFFF = no válida) | área en milésimas (u8) | XOR."""
    dist_cm = 0xFFFF if distancia_m is None else min(int(distancia_m * 100), 0xFFFE)
    area_m = min(int(area * 1000), 255)
    cuerpo = struct.pack("<BBhHB", 0xAA, tid & 0xFF, int(angulo_deg * 10),
                         dist_cm, area_m)
    chk = 0
    for b in cuerpo:
        chk ^= b
    return cuerpo + bytes([chk])
