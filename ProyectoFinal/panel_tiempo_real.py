"""Aplicación con gráficas en tiempo real del seguimiento del marcador ArUco.

Abre dos ventanas:
  - "Camara": la webcam con ejes XYZ, cubo virtual, (dx, dy) y un panel con
    (x, y), R, t, distancia, yaw/pitch/roll, v y el estado del brazo (OpenCV, rápida)
  - "Graficas": los últimos 20 s de (dx, dy), t, Euler, (vx, vy, vz) y el error del
    brazo con --robodk (matplotlib, se refresca 4 veces por segundo)
Con --robodk, el brazo abierto en RoboDK (en su propia ventana) imita los movimientos
del marcador. Sirve la versión gratuita de RoboDK.

Uso:
  pip install opencv-contrib-python numpy matplotlib   (y robodk para el modo robodk)
  python panel_tiempo_real.py                                   webcam 0
  python panel_tiempo_real.py --fuente video.mp4 --lado 100     video
  python panel_tiempo_real.py --robodk --lado 50                webcam + brazo en RoboDK
  python panel_tiempo_real.py --robodk --lado 50 --csv datos.csv

Teclas (con la ventana "Camara" activa): q = salir, p = pausar/seguir, s = guardar captura,
c = nueva referencia (el brazo vuelve a su postura inicial).
"""
import argparse
import csv
import sys
import time
from collections import deque

import cv2
import matplotlib.pyplot as plt
import numpy as np

from vision_aruco import VisionAruco, matriz_camara_aprox, fila_csv, CABECERA_CSV

VENTANA_SEG = 20          # segundos que se ven en las gráficas
REFRESCO_GRAFICAS = 0.25  # segundos entre redibujos de las gráficas (más alto = cámara más fluida)
COLORES = ["tab:red", "tab:green", "tab:blue"]


def abrir_webcam(indice):
    """Prueba varios backends (y otros índices) hasta que la webcam entregue imágenes."""
    if sys.platform.startswith("win"):
        backends = [("MSMF", cv2.CAP_MSMF), ("DirectShow", cv2.CAP_DSHOW), ("automático", cv2.CAP_ANY)]
    else:
        backends = [("automático", cv2.CAP_ANY)]
    indices = [indice] + [i for i in range(3) if i != indice]
    for i in indices:
        for nombre, b in backends:
            print(f"Probando webcam {i} con {nombre}...", flush=True)
            cap = cv2.VideoCapture(i, b)
            if not cap.isOpened():
                cap.release()
                continue
            for _ in range(30):                # las primeras imágenes a veces llegan vacías
                ok, frame = cap.read()
                if ok and frame is not None and frame.size > 0 and frame.max() > 0:
                    print(f"Webcam {i} abierta con {nombre}: {frame.shape[1]}x{frame.shape[0]}")
                    return cap, frame
                time.sleep(0.05)
            cap.release()
    raise SystemExit("No se pudo abrir ninguna webcam. Cierra otras apps que la usen (Zoom, Teams, "
                     "Cámara de Windows, el navegador) y revisa en Configuración > Privacidad > Cámara "
                     "que las apps de escritorio tengan permiso.")


class Fuente:
    """Webcam o video: devuelve (imagen dibujada, datos, error=None, estado, tiempo)."""

    def __init__(self, a):
        origen = int(a.fuente) if a.fuente.isdigit() else a.fuente
        if isinstance(origen, int):
            self.cap, frame = abrir_webcam(origen)
        else:
            self.cap = cv2.VideoCapture(origen)
            ok, frame = self.cap.read()
            if not ok:
                raise SystemExit(f"No se pudo leer el video '{a.fuente}'.")
        print(f"Cámara lista: {frame.shape[1]}x{frame.shape[0]}")
        self.primero = frame
        self.es_video = not isinstance(origen, int)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        alto, ancho = frame.shape[:2]
        if a.calib:
            dat = np.load(a.calib)
            K, dist = dat["K"], dat["dist"]
        else:
            K, dist = matriz_camara_aprox(ancho, alto, a.fov), None
        self.vision = VisionAruco(K, dist, lado_mm=a.lado, id_objetivo=a.id)
        self.n, self.t0 = 0, time.time()

    def paso(self):
        if self.primero is not None:
            frame, self.primero = self.primero, None
        else:
            ok, frame = self.cap.read()
            fallos = 0
            while not ok and not self.es_video and fallos < 50:   # webcam: reintentar un poco
                time.sleep(0.02)
                ok, frame = self.cap.read()
                fallos += 1
            if not ok:
                if not self.es_video:
                    print("La webcam dejó de enviar imágenes.")
                return None
        tiempo = self.n / self.fps if self.es_video else time.time() - self.t0
        self.n += 1
        d = self.vision.procesar(frame, tiempo)
        self.vision.dibujar(frame, d)
        return frame, d, None, "detectado" if d else "sin marcador", tiempo

    def vista_escena(self):
        return None

    def cerrar(self):
        self.cap.release()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robodk", action="store_true", help="el brazo de RoboDK imita al marcador")
    ap.add_argument("--sin-rotacion", action="store_true", help="el brazo solo copia la posición")
    ap.add_argument("--fuente", default="0", help="webcam (0, 1...) o ruta de video")
    ap.add_argument("--lado", type=float, default=100.0, help="lado del marcador negro en mm")
    ap.add_argument("--id", type=int, default=7)
    ap.add_argument("--calib", help="calibracion.npz de calibrar_camara.py")
    ap.add_argument("--fov", type=float, default=45.0)
    ap.add_argument("--csv")
    a = ap.parse_args()

    fuente = Fuente(a)
    brazo = None
    if a.robodk:
        print("Conectando con RoboDK (debe estar abierto con un robot cargado)...")
        from brazo_webcam import BrazoEspejo
        brazo = BrazoEspejo(rotacion=not a.sin_rotacion)

    # --------------------------- Ventana de gráficas ---------------------------
    graficas = [
        ("Desplazamiento (px)", ["dx", "dy"], lambda d, e: [d["dx"], d["dy"]] if d else [np.nan] * 2),
        ("Posición t (mm)", ["tx", "ty", "tz"], lambda d, e: list(d["t"]) if d else [np.nan] * 3),
        ("Euler (°)", ["yaw", "pitch", "roll"],
         lambda d, e: [d["yaw"], d["pitch"], d["roll"]] if d else [np.nan] * 3),
        ("Velocidad (mm/s)", ["vx", "vy", "vz"], lambda d, e: list(d["v"]) if d else [np.nan] * 3),
    ]
    if a.robodk:
        graficas.append(("Error del brazo (mm)", ["ex", "ey", "ez"],
                         lambda d, e: list(e) if e is not None else [np.nan] * 3))
    graficas.append(("Distancia (mm)", ["|t|"],
                     lambda d, e: [float(np.linalg.norm(d["t"]))] if d else [np.nan]))

    plt.rcParams.update({"font.size": 8, "toolbar": "None"})
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.5), num="Graficas")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.94, bottom=0.07, hspace=0.35, wspace=0.25)
    axs = axs.ravel()
    tiempos = deque()
    series, lineas = [], []
    for ax, (titulo, nombres, _) in zip(axs, graficas):
        ax.set_title(titulo)
        ax.grid(alpha=0.3)
        series.append([deque() for _ in nombres])
        lineas.append([ax.plot([], [], color=COLORES[i], label=nm, lw=1.2)[0] for i, nm in enumerate(nombres)])
        ax.legend(loc="upper left", fontsize=7)
    for ax in axs[len(graficas):]:
        ax.axis("off")
    graficas_abiertas = [True]
    fig.canvas.mpl_connect("close_event", lambda ev: graficas_abiertas.__setitem__(0, False))
    plt.ion()
    plt.show(block=False)

    escritor = None
    if a.csv:
        f_csv = open(a.csv, "w", newline="")
        escritor = csv.writer(f_csv)
        escritor.writerow(CABECERA_CSV + ["ex", "ey", "ez"])

    n, pausa = 0, False
    t_consola, n_consola, t_graf = time.time(), 0, 0.0
    print("Listo. Muestra el marcador a la cámara. Teclas en la ventana 'Camara': "
          "q salir, p pausa, c referencia, s captura.")
    try:
        while True:
            k = cv2.waitKey(1) & 0xFF
            if k == ord("q") or k == 27:
                break
            if k == ord("p"):
                pausa = not pausa
                print("Pausa" if pausa else "Seguimos")
            if pausa:
                time.sleep(0.03)
                continue

            r = fuente.paso()
            if r is None:                      # se acabó el video o falló la webcam
                break
            img, d, err, estado, tiempo = r
            if brazo is not None:
                if k == ord("c"):
                    brazo.fijar_referencia()
                    print("Nueva referencia: el brazo vuelve a casa.")
                err, estado = brazo.actualizar(d)

            # ventana de la cámara (OpenCV)
            extra = [f"Estado: {estado}"]
            if err is not None:
                extra.insert(0, f"Error brazo: [{err[0]:+.0f} {err[1]:+.0f} {err[2]:+.0f}] mm")
            vista = np.hstack([img, VisionAruco.panel(d, img.shape[0], extra=extra)])
            cv2.imshow("Camara", vista)
            if n == 0:                         # traer la ventana al frente la primera vez
                cv2.setWindowProperty("Camara", cv2.WND_PROP_TOPMOST, 1)
                cv2.setWindowProperty("Camara", cv2.WND_PROP_TOPMOST, 0)
            if k == ord("s"):
                cv2.imwrite(f"captura_{n}.png", vista)
                if graficas_abiertas[0]:
                    fig.savefig(f"graficas_{n}.png", dpi=110)
                print(f"Capturas guardadas: captura_{n}.png, graficas_{n}.png")

            # series de tiempo (ventana deslizante)
            tiempos.append(tiempo)
            for (_, _, extraer), ser in zip(graficas, series):
                for sr, val in zip(ser, extraer(d, err)):
                    sr.append(val)
            while tiempos and tiempos[0] < tiempo - VENTANA_SEG:
                tiempos.popleft()
                for ser in series:
                    for sr in ser:
                        sr.popleft()
            if escritor:
                e = err if err is not None else [np.nan] * 3
                escritor.writerow(fila_csv(tiempo, d) + [f"{x:.2f}" for x in e])

            # ventana de gráficas: solo unas veces por segundo
            if graficas_abiertas[0] and time.time() - t_graf > REFRESCO_GRAFICAS:
                t_graf = time.time()
                for ax, ser, lin in zip(axs, series, lineas):
                    for ln, sr in zip(lin, ser):
                        ln.set_data(tiempos, sr)
                    ax.set_xlim(max(0, tiempo - VENTANA_SEG), max(VENTANA_SEG, tiempo))
                    vals = np.array([list(sr) for sr in ser], dtype=float)
                    if np.isfinite(vals).any():
                        lo, hi = np.nanmin(vals), np.nanmax(vals)
                        margen = max(1.0, 0.1 * (hi - lo))
                        ax.set_ylim(lo - margen, hi + margen)
                fig.canvas.draw_idle()
                fig.canvas.flush_events()
            n += 1

            # estado en la consola cada 2 s, para saber que todo sigue vivo
            if time.time() - t_consola > 2:
                fps = (n - n_consola) / (time.time() - t_consola)
                print(f"[{n:5d} frames | {fps:4.1f} fps] marcador: {'SÍ' if d else 'no'}"
                      + (f" | brazo: {estado}" if brazo is not None else ""), flush=True)
                t_consola, n_consola = time.time(), n
    except KeyboardInterrupt:
        print("\nDetenido con Ctrl+C.")
    finally:
        if escritor:
            f_csv.close()
        fuente.cerrar()
        if brazo is not None:
            brazo.cerrar()
        cv2.destroyAllWindows()
        plt.close("all")


if __name__ == "__main__":
    main()
