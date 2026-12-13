# Microbotics - mejora de la detección de vídeo (tarea 4)

Mi parte de la tarea 4 en el grupo de mejora de la detección de vídeo de Microbotics (UMA).

YOLO detecta las personas en cada frame y `postproceso.py` (escrito a mano, sin numpy ni OpenCV, para poder pasarlo a C en la Luckfox Pico) se encarga de:

- filtrar falsos positivos (confianza, tamaño, proporción, cajas cortadas en el borde)
- seguir a cada persona con un ID aunque haya pocos fps (IoU + distancia entre centros)
- sacar el ángulo, la distancia aproximada y la postura
- empaquetarlo en una trama de 8 bytes para la ESP32

## Carpetas

```
Software/Mejora de la deteccion de video/
  1 Programa/              código y .bat para instalar y ejecutar (Windows + Anaconda)
  2 Documentacion/         explicación de cada archivo y esquemas
  3 Video/                 vídeo con el proceso paso a paso
  4 Resultados de prueba/  logs, CSV de detecciones y foto de resultado
```

## Cómo probarlo

En Windows con Anaconda, dentro de `1 Programa`:

1. `1_instalar.bat` (solo la primera vez: crea el entorno `tarea4` e instala ultralytics y opencv)
2. `2_probar_sin_camara.bat` (prueba con una foto de ejemplo, tiene que acabar en PRUEBA OK)
3. `3_ejecutar_webcam.bat` o `4_ejecutar_webcam_3fps.bat` (con la webcam; el segundo simula los fps de la placa)

El modelo `yolov8n.pt` no está en el repo: se descarga solo la primera vez que se ejecuta.

En la prueba sin cámara el postprocesado tarda unos 0,07 ms por frame en el portátil.
