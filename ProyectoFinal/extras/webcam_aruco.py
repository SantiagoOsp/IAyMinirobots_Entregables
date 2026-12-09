"""Pose completa de un marcador ArUco con una webcam real o un archivo de video.

Uso:
  python webcam_aruco.py                         webcam 0
  python webcam_aruco.py --fuente video.mp4      archivo de video
  python webcam_aruco.py --lado 50 --id 7        lado REAL del marcador impreso en mm (¡mídelo!)
  python webcam_aruco.py --calib calibracion.npz usa la calibración de calibrar_camara.py
  python webcam_aruco.py --csv datos.csv         guarda todas las salidas por frame
  python webcam_aruco.py --grabar salida.mp4     graba el video con los dibujos

Teclas: q = salir, s = guardar captura.
"""
import argparse
import csv
import time

import cv2
import numpy as np

from vision_aruco import VisionAruco, matriz_camara_aprox, fila_csv, CABECERA_CSV


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuente", default="0", help="índice de webcam o ruta de video")
    ap.add_argument("--lado", type=float, default=100.0, help="lado del marcador negro en mm")
    ap.add_argument("--id", type=int, default=7, help="ID a seguir (-1 = cualquiera)")
    ap.add_argument("--calib", help="archivo .npz con K y dist")
    ap.add_argument("--fov", type=float, default=45.0, help="FOV vertical aprox. si no hay calibración")
    ap.add_argument("--csv")
    ap.add_argument("--grabar")
    a = ap.parse_args()

    fuente = int(a.fuente) if a.fuente.isdigit() else a.fuente
    cap = cv2.VideoCapture(fuente)
    ok, frame = cap.read()
    if not ok:
        raise SystemExit(f"No se pudo leer de: {a.fuente}")
    alto, ancho = frame.shape[:2]
    es_video = not isinstance(fuente, int)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30

    if a.calib:
        datos = np.load(a.calib)
        K, dist = datos["K"], datos["dist"]
    else:
        K, dist = matriz_camara_aprox(ancho, alto, a.fov), None
        print("Aviso: sin calibración, la distancia es aproximada. Usa calibrar_camara.py para mejorarla.")

    vision = VisionAruco(K, dist, lado_mm=a.lado, id_objetivo=a.id)
    escritor_csv = None
    if a.csv:
        f_csv = open(a.csv, "w", newline="")
        escritor_csv = csv.writer(f_csv)
        escritor_csv.writerow(CABECERA_CSV)
    grabador = None
    n, t0 = 0, time.time()

    while ok:
        # en un video el tiempo sale del número de frame, para que v sea correcta
        tiempo = n / fps if es_video else time.time() - t0
        d = vision.procesar(frame, tiempo)
        vision.dibujar(frame, d)
        salida = np.hstack([frame, VisionAruco.panel(d, alto)])
        if escritor_csv:
            escritor_csv.writerow(fila_csv(tiempo, d))
        if a.grabar:
            if grabador is None:
                grabador = cv2.VideoWriter(a.grabar, cv2.VideoWriter_fourcc(*"mp4v"), fps,
                                           (salida.shape[1], salida.shape[0]))
            grabador.write(salida)
        cv2.imshow("Pose del marcador ArUco", salida)
        k = cv2.waitKey(1 if not es_video else int(1000 / fps)) & 0xFF
        if k == ord("q"):
            break
        if k == ord("s"):
            cv2.imwrite(f"captura_{n}.png", salida)
        ok, frame = cap.read()
        n += 1

    cap.release()
    if grabador:
        grabador.release()
    if escritor_csv:
        f_csv.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
