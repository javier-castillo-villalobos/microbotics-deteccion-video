"""
Tarea 4 (Microbotics, grupo de mejora de la deteccion de video)
Demo en el portatil: YOLO + mi postproceso.py
Javier Castillo Villalobos, dic 2026

Uso:
  pip install ultralytics opencv-python
  python tarea4_tracking.py                           # webcam
  python tarea4_tracking.py --source video.mp4        # video
  python tarea4_tracking.py --fps 3                   # para simular los pocos fps de la Luckfox
  python tarea4_tracking.py --modelo best.pt          # el modelo que entrene Alberto
  python tarea4_tracking.py --calibrar 3.0 --altura 1.78
  python tarea4_tracking.py --trama                   # saca la trama que va a la ESP32
"""
import argparse
import csv
import time

import cv2
from ultralytics import YOLO

import postproceso as pp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="0 = webcam, o ruta a un vídeo")
    ap.add_argument("--modelo", default="yolov8n.pt")
    ap.add_argument("--csv", default="detecciones.csv")
    ap.add_argument("--fps", type=float, default=None,
                    help="procesar solo N frames por segundo (simula la placa)")
    ap.add_argument("--focal", type=float, default=None, help="sobrescribe FOCAL_PX")
    ap.add_argument("--calibrar", type=float, default=None,
                    help="distancia real (m) de una persona de pie para calcular FOCAL_PX")
    ap.add_argument("--altura", type=float, default=pp.ALTURA_PERSONA_M,
                    help="altura real (m) de la persona al calibrar")
    ap.add_argument("--trama", action="store_true", help="imprime la trama para la ESP32")
    args = ap.parse_args()
    if args.focal:
        pp.FOCAL_PX = args.focal

    modelo = YOLO(args.modelo)
    es_video = not args.source.isdigit()
    cap = cv2.VideoCapture(int(args.source) if not es_video else args.source)
    fps_video = cap.get(cv2.CAP_PROP_FPS) or 30
    post = pp.Postproceso()
    t0 = time.time()
    ultimo_t = -1e9
    n = 0

    with open(args.csv, "w", newline="") as f:
        campos = ["t_s", "frame", "id", "cx", "cy", "w_px", "h_px", "area",
                  "angulo_deg", "distancia_m", "x_m", "y_m", "postura"]
        out = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        out.writeheader()
        while True:
            ok, img = cap.read()
            if not ok:
                break
            n += 1
            # En videos saco el tiempo del numero de frame (no del reloj del PC)
            t = n / fps_video if es_video else time.time() - t0
            if args.fps and t - ultimo_t < 1.0 / args.fps:
                continue
            ultimo_t = t
            H, W = img.shape[:2]

            res = modelo(img, classes=[0], conf=0.25, verbose=False)[0]  # clase 0 = persona
            dets = [(*b, c) for b, c in zip(res.boxes.xyxy.tolist(),
                                            res.boxes.conf.tolist())]

            if args.calibrar:
                buenas = [d for d in dets if pp.pasa_filtros(d, W, H)]
                if buenas:
                    d = max(buenas, key=lambda b: b[3] - b[1])
                    h_px = d[3] - d[1]
                    print(f"h = {h_px:.0f} px  ->  FOCAL_PX ≈ "
                          f"{h_px * args.calibrar / args.altura:.0f}")

            for p in post.procesar(dets, W, H, t):
                out.writerow({"t_s": round(t, 2), "frame": n, **p})
                if args.trama:
                    print(pp.trama_esp32(p["id"], p["angulo_deg"],
                                         p["distancia_m"], p["area"]).hex(" "))
                x1, y1, x2, y2 = map(int, p["caja"])
                color = (0, 255, 0) if p["distancia_m"] is not None else (0, 165, 255)
                txt = f"ID {p['id']}  {p['angulo_deg']} deg  " + \
                      (f"{p['distancia_m']:.2f} m" if p["distancia_m"] is not None
                       else p["postura"])
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
                cv2.putText(img, txt, (x1, max(15, y1 - 6)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

            cv2.imshow("Tarea 4 (q para salir)", img)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()
    print(f"Datos guardados en {args.csv}")


if __name__ == "__main__":
    main()
