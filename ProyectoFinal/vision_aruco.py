"""Visión común del proyecto: detección de un marcador ArUco y su pose completa.

Lo usan los dos programas:
  - webcam_aruco.py      -> webcam real o archivo de video
  - brazo_sigue_aruco.py -> cámara simulada de RoboDK (control servovisual)

Salidas que calcula (proyecto 4, "Interacción con objeto marcado"):
  (x, y)            centro del marcador en la imagen (px)
  (dx, dy)          desplazamiento virtual = centro del marcador - centro de la imagen (px)
  R (3x3), t (3x1)  rotación y traslación del marcador respecto a la cámara (solvePnP)
  posición 3D       t en mm, en el marco de la cámara (x derecha, y abajo, z adelante)
  yaw, pitch, roll  ángulos de Euler en grados (0, 0, 0 = marcador de frente a la cámara)
  (vx, vy, vz)      vector de movimiento en mm/s, por diferencia entre frames
"""
import math
import time

import cv2
import numpy as np

DICCIONARIO = cv2.aruco.DICT_4X4_50

# Pasa del marco "marcador" (z sale del marcador hacia la cámara) a uno alineado con
# la cámara, para que el marcador de frente dé yaw = pitch = roll = 0.
_GIRO_FRENTE = np.diag([1.0, -1.0, -1.0])


def matriz_camara_aprox(ancho, alto, fov_vertical_grados):
    """K aproximada si no tienes calibración (modelo pinhole, píxeles cuadrados)."""
    f = (alto / 2) / math.tan(math.radians(fov_vertical_grados) / 2)
    return np.array([[f, 0, ancho / 2], [0, f, alto / 2], [0, 0, 1]], dtype=np.float64)


def euler_desde_R(R):
    """yaw (giro izq/der, eje Y), pitch (inclinación arriba/abajo, eje X), roll (rotación, eje Z).
    Convención: R_rel = Rz(roll) · Ry(yaw) · Rx(pitch), en grados."""
    Rr = R @ _GIRO_FRENTE
    yaw = math.degrees(math.asin(max(-1.0, min(1.0, -Rr[2, 0]))))
    pitch = math.degrees(math.atan2(Rr[2, 1], Rr[2, 2]))
    roll = math.degrees(math.atan2(Rr[1, 0], Rr[0, 0]))
    return yaw, pitch, roll


class VisionAruco:
    def __init__(self, K, dist=None, lado_mm=100.0, id_objetivo=7, suavizado_v=0.5):
        self.K = K
        self.dist = np.zeros(5) if dist is None else dist
        self.lado = lado_mm
        self.id = id_objetivo
        self.alfa = suavizado_v
        dic = cv2.aruco.getPredefinedDictionary(DICCIONARIO)
        self.detector = cv2.aruco.ArucoDetector(dic, cv2.aruco.DetectorParameters())
        h = lado_mm / 2   # esquinas en el orden de OpenCV: sup-izq, sup-der, inf-der, inf-izq
        self.obj = np.array([[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]], dtype=np.float64)
        self._t_prev = None
        self._tiempo_prev = None
        self._v = np.zeros(3)

    def procesar(self, img, tiempo=None):
        """Devuelve un dict con todas las salidas, o None si no ve el marcador."""
        tiempo = time.time() if tiempo is None else tiempo
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        esquinas, ids, _ = self.detector.detectMarkers(gris)
        if ids is None:
            self._t_prev = None
            return None
        for c, i in zip(esquinas, ids.flatten()):
            if self.id >= 0 and i != self.id:
                continue
            c2 = c.reshape(4, 2).astype(np.float64)
            ok, rvec, tvec = cv2.solvePnP(self.obj, c2, self.K, self.dist,
                                          flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if not ok:
                return None
            R, _ = cv2.Rodrigues(rvec)
            t = tvec.flatten()
            x, y = c2.mean(axis=0)
            alto, ancho = img.shape[:2]

            # vector de movimiento entre frames (mm/s), con un filtro suave contra el ruido
            if self._t_prev is not None and tiempo > self._tiempo_prev:
                v_inst = (t - self._t_prev) / (tiempo - self._tiempo_prev)
                self._v = self.alfa * self._v + (1 - self.alfa) * v_inst
            self._t_prev, self._tiempo_prev = t, tiempo

            yaw, pitch, roll = euler_desde_R(R)
            return {
                "id": int(i), "esquinas": c2,
                "x": float(x), "y": float(y),
                "dx": float(x - ancho / 2), "dy": float(y - alto / 2),
                "R": R, "rvec": rvec, "t": t,
                "yaw": yaw, "pitch": pitch, "roll": roll,
                "v": self._v.copy(),
            }
        self._t_prev = None
        return None

    # ----------------------------- Dibujo -----------------------------
    def dibujar(self, img, d):
        """Contorno, centro, línea de (dx, dy), ejes XYZ y un cubo virtual sobre el marcador."""
        alto, ancho = img.shape[:2]
        centro_img = (ancho // 2, alto // 2)
        cv2.drawMarker(img, centro_img, (0, 255, 255), cv2.MARKER_CROSS, 30, 2)
        if d is None:
            return img
        cv2.polylines(img, [d["esquinas"].astype(np.int32)], True, (0, 255, 0), 2)
        c = (int(d["x"]), int(d["y"]))
        cv2.arrowedLine(img, centro_img, c, (0, 255, 255), 2, tipLength=0.05)
        cv2.circle(img, c, 5, (0, 0, 255), -1)
        self._cubo(img, d)
        cv2.drawFrameAxes(img, self.K, self.dist, d["rvec"], d["t"], self.lado * 0.6, 3)
        return img

    def _cubo(self, img, d):
        h, L = self.lado / 2, self.lado
        base = [[-h, h, 0], [h, h, 0], [h, -h, 0], [-h, -h, 0]]
        tapa = [[p[0], p[1], L] for p in base]          # +Z sale del marcador hacia la cámara
        pts, _ = cv2.projectPoints(np.array(base + tapa, np.float64), d["rvec"], d["t"],
                                   self.K, self.dist)
        pts = pts.reshape(-1, 2).astype(np.int32)
        capa = img.copy()
        cv2.fillConvexPoly(capa, pts[4:], (255, 120, 0))
        cv2.addWeighted(capa, 0.35, img, 0.65, 0, img)
        for a, b in [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                     (0, 4), (1, 5), (2, 6), (3, 7)]:
            cv2.line(img, tuple(pts[a]), tuple(pts[b]), (255, 120, 0), 2, cv2.LINE_AA)

    @staticmethod
    def panel(d, alto, ancho_panel=330, extra=()):
        """Panel lateral con todas las salidas numéricas."""
        p = np.full((alto, ancho_panel, 3), 30, np.uint8)
        lineas = []
        if d is None:
            lineas = ["Marcador no detectado"]
        else:
            R, t, v = d["R"], d["t"], d["v"]
            lineas = [
                f"ID marcador: {d['id']}",
                f"(x, y)   = ({d['x']:.0f}, {d['y']:.0f}) px",
                f"(dx, dy) = ({d['dx']:+.0f}, {d['dy']:+.0f}) px",
                "",
                "R (rotacion) =",
                *[f"  [{R[i,0]:+.2f} {R[i,1]:+.2f} {R[i,2]:+.2f}]" for i in range(3)],
                "t (traslacion, mm) =",
                f"  [{t[0]:+.1f} {t[1]:+.1f} {t[2]:+.1f}]",
                f"Distancia: {np.linalg.norm(t):.0f} mm",
                "",
                f"yaw   = {d['yaw']:+6.1f} deg",
                f"pitch = {d['pitch']:+6.1f} deg",
                f"roll  = {d['roll']:+6.1f} deg",
                "",
                "v (mm/s) =",
                f"  [{v[0]:+.0f} {v[1]:+.0f} {v[2]:+.0f}]",
            ]
        lineas += ["", *extra]
        for k, texto in enumerate(lineas):
            cv2.putText(p, texto, (10, 22 + 21 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                        (230, 230, 230), 1, cv2.LINE_AA)
        return p


def fila_csv(tiempo, d):
    """Una fila para guardar los datos y graficarlos en el informe."""
    if d is None:
        return [f"{tiempo:.3f}"] + [""] * 14
    t, v = d["t"], d["v"]
    vals = [d["x"], d["y"], d["dx"], d["dy"], *t, d["yaw"], d["pitch"], d["roll"], *v, d["id"]]
    return [f"{tiempo:.3f}"] + [f"{x:.3f}" for x in vals]


CABECERA_CSV = ["tiempo", "x", "y", "dx", "dy", "tx", "ty", "tz", "yaw", "pitch", "roll",
                "vx", "vy", "vz", "id"]
