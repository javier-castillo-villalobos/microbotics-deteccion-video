"""
Tarea 4 - prueba sin webcam
Javier Castillo Villalobos, dic 2026

Paso YOLO por una foto de ejemplo y despues mi postproceso, para ver que
todo esta bien instalado antes de usar la camara.
"""
import time

import cv2
from ultralytics import YOLO

import postproceso as pp

modelo = YOLO("yolov8n.pt")                       # se descarga la primera vez
res = modelo("https://ultralytics.com/images/bus.jpg", classes=[0], conf=0.25,
             verbose=False)[0]
img = res.orig_img.copy()
H, W = img.shape[:2]
dets = [(*b, c) for b, c in zip(res.boxes.xyxy.tolist(), res.boxes.conf.tolist())]
print(f"Imagen {W}x{H}: YOLO ha encontrado {len(dets)} personas")

post = pp.Postproceso()
# Meto la misma foto 3 veces (0,33 s entre una y otra) para que el tracker confirme
for k in range(3):
    t0 = time.perf_counter()
    personas = post.procesar(dets, W, H, k * 0.33)
    ms = (time.perf_counter() - t0) * 1000
print(f"Post-procesado: {ms:.3f} ms por frame, {len(personas)} personas confirmadas\n")

for p in personas:
    print(f"ID {p['id']}: angulo {p['angulo_deg']} deg, area {p['area']}, "
          f"postura {p['postura']}, distancia {p['distancia_m']} m, "
          f"trama {pp.trama_esp32(p['id'], p['angulo_deg'], p['distancia_m'], p['area']).hex(' ')}")
    x1, y1, x2, y2 = map(int, p["caja"])
    color = (0, 255, 0) if p["distancia_m"] is not None else (0, 165, 255)
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 3)
    cv2.putText(img, f"ID {p['id']}", (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

cv2.imwrite("resultado.jpg", img)
print("\nPRUEBA OK - guardado resultado.jpg")
