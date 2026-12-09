"""El brazo de RoboDK imita al marcador que muestras a tu webcam real.

Funciona con la versión GRATUITA de RoboDK: solo usa conectar, cinemática directa e
inversa y mover el robot (no usa cámaras simuladas).

Idea (control servovisual con cámara fija):
  - La primera vez que la webcam ve el marcador, guarda su pose como "referencia" y
    la postura actual del robot como "casa".
  - Cuando mueves el marcador, el cambio de posición (Δt) y de orientación (Δyaw,
    Δpitch, Δroll) respecto a la referencia se convierte en una posición objetivo
    para la herramienta del robot.
  - Un controlador proporcional acerca la herramienta al objetivo poco a poco.

Uso normal: python panel_tiempo_real.py --robodk
Este archivo también funciona solo: python brazo_webcam.py  (ventana de OpenCV, sin gráficas)
"""
import math

import numpy as np

# ------------------------------- Parámetros -------------------------------
ESCALA = 1.5          # mm que se mueve el robot por cada mm que mueves el marcador
RANGO_MM = 250.0      # el objetivo no se aleja más de esto de la postura "casa"
RANGO_GRADOS = 30.0   # giro máximo de la herramienta respecto a "casa"
KP = 0.4              # fracción del error que se corrige en cada ciclo
PASO_MAX = 20.0       # mm máximos por ciclo (movimiento suave)
SUAVIZADO = 0.6       # filtro de la pose del marcador (0 = nada, 0.9 = mucho)

# Cómo se convierte el movimiento del marcador (marco de la cámara: x derecha,
# y abajo, z alejándose) en movimiento del robot (marco de su base).
# Fila i = eje i de la base (X, Y, Z). Si el robot se mueve al revés, cambia el signo.
MAPEO = np.array([
    [0, 0, -1],    # base X  <- acercar / alejar el marcador de la cámara
    [-1, 0, 0],    # base Y  <- mover el marcador a los lados
    [0, -1, 0],    # base Z  <- subir / bajar el marcador
], dtype=float)


class BrazoEspejo:
    def __init__(self, rotacion=True, RDK=None):
        from robodk.robolink import Robolink, ITEM_TYPE_ROBOT
        from robodk.robomath import Mat, transl, rotx, roty, rotz, invH
        self._transl, self._rotx, self._roty, self._rotz, self._invH = transl, rotx, roty, rotz, invH
        self.rotacion = rotacion
        self.RDK = RDK or Robolink()
        self.robot = self.RDK.Item("", ITEM_TYPE_ROBOT)
        if not self.robot.Valid():
            raise SystemExit("Abre RoboDK y carga un robot (por ejemplo UR5e) antes de ejecutar.")
        self.n_ejes = len(self.robot.Joints().list())
        self.casa = self._pose_herramienta()
        self.joints_casa = self.robot.Joints().list()
        self.ref = None                       # (t, euler) del marcador de referencia
        self.filtro = None
        self.objetivo = self.casa
        print("Conectado a RoboDK. Robot:", self.robot.Name())

    # ---- utilidades ----
    def _pose_herramienta(self):              # herramienta respecto a la base del robot
        return self.robot.SolveFK(self.robot.Joints()) * self.robot.PoseTool()

    def _ir_a(self, pose_herr):
        destino = pose_herr * self._invH(self.robot.PoseTool())
        j = self.robot.SolveIK(destino, self.robot.Joints()).list()
        if len(j) < self.n_ejes:
            return False
        self.robot.setJoints(j[:self.n_ejes])
        return True

    def fijar_referencia(self):
        """La próxima detección será la nueva referencia y el robot vuelve a casa."""
        self.ref = None
        self.filtro = None
        self.robot.setJoints(self.joints_casa)

    # ---- un ciclo de control ----
    def actualizar(self, d):
        """d = salida de VisionAruco.procesar. Devuelve (error xyz en mm, texto de estado)."""
        if d is None:
            return None, "marcador perdido: brazo quieto"
        medida = np.array([*d["t"], d["yaw"], d["pitch"], d["roll"]])
        self.filtro = medida if self.filtro is None else SUAVIZADO * self.filtro + (1 - SUAVIZADO) * medida
        if self.ref is None:
            self.ref = self.filtro.copy()
            return np.zeros(3), "referencia guardada"

        rel = self.filtro - self.ref
        desp = np.clip(ESCALA * MAPEO @ rel[:3], -RANGO_MM, RANGO_MM)
        objetivo = self._transl(*desp.tolist()) * self.casa
        if self.rotacion:
            yaw, pitch, roll = np.clip(rel[3:], -RANGO_GRADOS, RANGO_GRADOS)
            objetivo = (objetivo * self._rotz(math.radians(-roll)) * self._roty(math.radians(yaw))
                        * self._rotx(math.radians(-pitch)))
        self.objetivo = objetivo

        actual = self._pose_herramienta()
        error = np.array(objetivo.Pos()) - np.array(actual.Pos())
        paso = KP * error
        n = np.linalg.norm(paso)
        if n > PASO_MAX:
            paso *= PASO_MAX / n
        siguiente = objetivo.copy() if hasattr(objetivo, "copy") else objetivo
        siguiente.setPos((np.array(actual.Pos()) + paso).tolist())
        ok = self._ir_a(siguiente)
        return error, ("siguiendo" if ok else "FUERA DE ALCANCE")

    def cerrar(self):
        pass


def main():
    """Versión mínima sin gráficas: webcam + RoboDK."""
    import argparse
    import cv2
    from vision_aruco import VisionAruco, matriz_camara_aprox

    ap = argparse.ArgumentParser()
    ap.add_argument("--camara", type=int, default=0)
    ap.add_argument("--lado", type=float, default=50.0)
    ap.add_argument("--id", type=int, default=7)
    ap.add_argument("--sin-rotacion", action="store_true")
    a = ap.parse_args()
    cap = cv2.VideoCapture(a.camara)
    ok, frame = cap.read()
    if not ok:
        raise SystemExit("No se pudo abrir la webcam.")
    alto, ancho = frame.shape[:2]
    vision = VisionAruco(matriz_camara_aprox(ancho, alto, 45), lado_mm=a.lado, id_objetivo=a.id)
    brazo = BrazoEspejo(rotacion=not a.sin_rotacion)
    while ok:
        d = vision.procesar(frame)
        err, estado = brazo.actualizar(d)
        vision.dibujar(frame, d)
        cv2.imshow("Webcam -> RoboDK", np.hstack([frame, VisionAruco.panel(d, alto, extra=[estado])]))
        k = cv2.waitKey(1) & 0xFF
        if k == ord("q"):
            break
        if k == ord("c"):
            brazo.fijar_referencia()
        ok, frame = cap.read()
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
