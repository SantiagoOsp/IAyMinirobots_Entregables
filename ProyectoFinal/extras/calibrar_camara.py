"""Calibración de la webcam con un tablero de ajedrez (opcional, mejora la precisión de t).

1. Imprime un tablero de 9x6 esquinas interiores (10x7 cuadros), por ejemplo el de
   https://github.com/opencv/opencv/blob/4.x/doc/pattern.png, y mide el lado de un cuadro.
2. python calibrar_camara.py --cuadro 25
3. Muestra el tablero en distintas posiciones e inclinaciones. Pulsa ESPACIO para
   capturar (unas 15 veces) y q para terminar. Se guarda calibracion.npz.
"""
import argparse
import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--camara", type=int, default=0)
ap.add_argument("--cuadro", type=float, default=25.0, help="lado de un cuadro en mm")
ap.add_argument("--columnas", type=int, default=9)
ap.add_argument("--filas", type=int, default=6)
a = ap.parse_args()

patron = (a.columnas, a.filas)
obj = np.zeros((a.columnas * a.filas, 3), np.float32)
obj[:, :2] = np.mgrid[0:a.columnas, 0:a.filas].T.reshape(-1, 2) * a.cuadro
pts_obj, pts_img = [], []
cap = cv2.VideoCapture(a.camara)
while True:
    ok, frame = cap.read()
    if not ok:
        break
    gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    hallado, esq = cv2.findChessboardCorners(gris, patron)
    vista = frame.copy()
    if hallado:
        cv2.drawChessboardCorners(vista, patron, esq, hallado)
    cv2.putText(vista, f"capturas: {len(pts_img)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    cv2.imshow("Calibracion", vista)
    k = cv2.waitKey(1) & 0xFF
    if k == ord(" ") and hallado:
        esq = cv2.cornerSubPix(gris, esq, (11, 11), (-1, -1),
                               (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001))
        pts_obj.append(obj)
        pts_img.append(esq)
    elif k == ord("q"):
        break
cap.release()
cv2.destroyAllWindows()
if len(pts_img) < 8:
    raise SystemExit("Hacen falta al menos 8 capturas.")
err, K, dist, _, _ = cv2.calibrateCamera(pts_obj, pts_img, gris.shape[::-1], None, None)
np.savez("calibracion.npz", K=K, dist=dist)
print(f"Error de reproyección: {err:.3f} px (bien si es < 0.5)")
print("K =\n", K, "\ndist =", dist.ravel())
