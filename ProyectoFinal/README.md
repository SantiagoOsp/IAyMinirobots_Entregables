# Seguimiento de un marcador ArUco con un brazo robótico en RoboDK

Proyecto del curso **Inteligencia Artificial & Mini Robots**, opción 4: *Interacción con objeto marcado*.

Una webcam ve un marcador ArUco (impreso o en la pantalla del celular). Con OpenCV se calcula la **pose completa** del marcador, y un brazo robótico simulado en **RoboDK** imita sus movimientos (control servovisual con cámara fija). Todos los datos se muestran y se grafican en tiempo real.

## Qué hace

| Salida pedida | Dónde se ve |
|---|---|
| Coordenadas (x, y) del centro del marcador | Panel de la ventana "Camara" |
| Desplazamiento virtual (dx, dy) respecto al centro de la imagen | Panel, flecha amarilla y gráfica |
| Matriz de rotación R (3×3) y vector de traslación t | Panel |
| Posición 3D respecto a la cámara y distancia | Panel y gráficas |
| Ángulos de Euler (yaw, pitch, roll) | Panel y gráfica |
| Vector de movimiento (vx, vy, vz) entre frames | Panel y gráfica |
| Ejes XYZ dibujados sobre el marcador | Ventana "Camara" (rojo X, verde Y, azul Z) |
| Objeto virtual superpuesto | Cubo azul sobre el marcador |
| Aplicación de control servovisual | El brazo de RoboDK sigue al marcador |

## Archivos

| Archivo | Para qué sirve |
|---|---|
| `panel_tiempo_real.py` | **Programa principal.** Webcam, panel de datos, gráficas en vivo y control del brazo. |
| `vision_aruco.py` | Detección del marcador y cálculo de la pose. Lo usan todos los demás. |
| `brazo_webcam.py` | Conexión con RoboDK y control del brazo. |
| `aruco_4x4_id7.png` | Marcador para imprimir o mostrar en el celular (diccionario 4x4_50, ID 7). |
| `BrazoUR3e.rdk` | Estación de RoboDK con el robot UR3e. |
| `webcam_aruco.py` | *(Opcional)* Versión simple sin gráficas ni robot. Puede grabar video y CSV. |
| `calibrar_camara.py` | *(Opcional)* Calibra la webcam para que las distancias sean más precisas. |

Los archivos tienen que estar todos en la misma carpeta.

## Instalación

### 1. Requisitos
- Windows 10/11 (también funciona en Linux o macOS).
- [Python 3.10 o más nuevo](https://www.python.org/downloads/). Al instalarlo, marca "Add Python to PATH".
- [RoboDK](https://robodk.com/download). La versión gratuita sirve.
- Una webcam.

### 2. Librerías de Python
Abre una terminal (PowerShell) en la carpeta del proyecto y ejecuta:
```bash
pip install opencv-contrib-python numpy matplotlib robodk
```
> Usa `opencv-contrib-python`, no `opencv-python`: el módulo ArUco viene en el paquete *contrib*. Si ya tienes `opencv-python` instalado, desinstálalo primero con `pip uninstall opencv-python`.

Para comprobar la instalación:
```bash
python -c "import cv2, robodk, matplotlib; print('OpenCV', cv2.__version__, '- todo listo')"
```

### 3. El marcador
- Abre `aruco_4x4_id7.png` en el celular con el brillo al máximo, o imprímelo. Si lo imprimes, déjale el borde blanco.
- **Mide con una regla el lado del cuadro negro, en mm.** Ese número es el valor de `--lado`.

## Uso

### Webcam + brazo en RoboDK (modo principal)
1. Abre RoboDK y carga `BrazoUR3e.rdk`. Deja el robot en una postura cómoda, que será su posición "casa".
2. En la terminal, dentro de la carpeta del proyecto:
   ```bash
   python panel_tiempo_real.py --robodk --lado 59
   ```
   Cambia `59` por la medida de tu marcador.
3. Muestra el marcador a la webcam. La primera pose que detecta queda como **referencia**. Desde ahí, el brazo copia lo que haces con el marcador: lo acercas o lo alejas, lo mueves a los lados, lo subes o lo bajas, y lo giras.

Se abren dos ventanas:
- **Camara**: la imagen con los ejes, el cubo, (dx, dy) y un panel con todos los valores numéricos.
- **Graficas**: los últimos 20 s de (dx, dy), t, yaw/pitch/roll, (vx, vy, vz), el error del brazo y la distancia.

En la consola se imprime el estado cada 2 s: fps, si detecta el marcador y qué hace el brazo.

### Solo webcam, sin robot
```bash
python panel_tiempo_real.py --lado 59
```

### Con un video en lugar de la webcam
```bash
python panel_tiempo_real.py --fuente mi_video.mp4 --lado 59
```

### Guardar los datos para el informe
```bash
python panel_tiempo_real.py --robodk --lado 59 --csv datos.csv
```
El CSV tiene una fila por frame con: tiempo, x, y, dx, dy, tx, ty, tz, yaw, pitch, roll, vx, vy, vz, id, ex, ey, ez. Se puede abrir en Excel para hacer gráficas.

Para grabar un video con los dibujos:
```bash
python webcam_aruco.py --lado 59 --grabar resultado.mp4
```

### Teclas (con la ventana "Camara" seleccionada)
| Tecla | Acción |
|---|---|
| `q` o `Esc` | Salir |
| `c` | Nueva referencia: el brazo vuelve a casa |
| `p` | Pausar o seguir |
| `s` | Guardar captura de las dos ventanas |

### Todas las opciones de `panel_tiempo_real.py`
| Opción | Qué hace | Por defecto |
|---|---|---|
| `--robodk` | Conecta con RoboDK y mueve el brazo | apagado |
| `--lado N` | Lado del cuadro negro del marcador, en mm | 100 |
| `--fuente X` | Número de webcam (0, 1, …) o ruta de un video | 0 |
| `--id N` | ID del marcador a seguir | 7 |
| `--sin-rotacion` | El brazo copia solo la posición, no los giros | apagado |
| `--calib archivo.npz` | Usa la calibración de la cámara | sin calibrar |
| `--fov N` | Campo de visión vertical aproximado si no hay calibración | 45 |
| `--csv archivo.csv` | Guarda todos los datos por frame | no guarda |

## Calibración de la cámara (opcional)
Sin calibración, la posición y la distancia son aproximadas. Para mejorarlas:
1. Imprime un tablero de ajedrez de 10×7 cuadros (9×6 esquinas interiores), por ejemplo [este de OpenCV](https://github.com/opencv/opencv/blob/4.x/doc/pattern.png), y mide el lado de un cuadro.
2. Ejecuta `python calibrar_camara.py --cuadro 25`, poniendo tu medida en lugar de 25.
3. Muestra el tablero en distintas posiciones e inclinaciones. Pulsa `Espacio` unas 15 veces y luego `q`. Se crea `calibracion.npz`.
4. Úsalo así: `python panel_tiempo_real.py --robodk --lado 59 --calib calibracion.npz`

## Ajustes del brazo
Están al inicio de `brazo_webcam.py`:
| Parámetro | Significado |
|---|---|
| `ESCALA` | mm que se mueve el robot por cada mm que mueves el marcador |
| `RANGO_MM`, `RANGO_GRADOS` | Hasta dónde puede alejarse el brazo de su posición casa |
| `KP` | Ganancia del controlador: más alto responde más rápido, pero puede oscilar |
| `PASO_MAX` | Movimiento máximo por ciclo, para que el brazo se mueva suave |
| `SUAVIZADO` | Filtro contra el temblor de la detección |
| `MAPEO` | Qué eje del robot corresponde a cada eje de la cámara. Si un eje va al revés, cambia el signo de su fila. |

## Cómo funciona

```
Webcam ──► OpenCV: detectar ArUco ──► solvePnP: R, t ──► Euler, (vx, vy, vz)
                                                     │
                          referencia ──► Δpose ──► objetivo del brazo ──► control P ──► cinemática inversa ──► RoboDK
```
1. **Detección:** `cv2.aruco.ArucoDetector` encuentra las 4 esquinas del marcador.
2. **Pose:** `cv2.solvePnP` usa esas esquinas, el tamaño real del marcador y la matriz de la cámara K para calcular R y t.
3. **Euler:** se obtienen de R con la convención R = Rz(roll)·Ry(yaw)·Rx(pitch). Un marcador de frente da (0, 0, 0).
4. **Movimiento:** v = (tₖ − tₖ₋₁) / Δt, con un filtro exponencial.
5. **Control:** el cambio de pose del marcador respecto a la referencia se convierte en una posición objetivo para la herramienta del robot. Un controlador proporcional la acerca poco a poco. RoboDK resuelve la cinemática inversa (`SolveIK`) y mueve las articulaciones.

Convenciones: en la cámara, x va a la derecha, y hacia abajo y z hacia adelante. En el marcador, x va a la derecha, y hacia arriba y z sale de la cara del marcador.

## Problemas comunes
| Problema | Solución |
|---|---|
| `module 'cv2' has no attribute 'aruco'` | Instala `opencv-contrib-python` en vez de `opencv-python`. |
| "No se pudo abrir ninguna webcam" | Cierra otras apps que usen la cámara (Zoom, Teams, la app Cámara, el navegador). Revisa Configuración > Privacidad > Cámara, o prueba `--fuente 1`. |
| "Abre RoboDK y carga un robot" | RoboDK tiene que estar abierto con la estación cargada antes de ejecutar. |
| El brazo dice "FUERA DE ALCANCE" | Pulsa `c` para volver a casa, baja `ESCALA` o elige una postura casa más central. |
| No detecta el marcador del celular | Sube el brillo, evita reflejos y no lo acerques ni lo alejes demasiado. Revisa que sea el ID 7. |
| La distancia no es realista | Revisa `--lado` o calibra la cámara. |
| Va lento | Cierra la ventana de gráficas (la cámara sigue) o sube `REFRESCO_GRAFICAS` en `panel_tiempo_real.py`. |
| "Invalid license" | Estás usando una función de pago de RoboDK. Este modo no la necesita; no uses `brazo_sigue_aruco.py`. |

## Librerías usadas
- [OpenCV](https://opencv.org/) (contrib): ArUco, solvePnP y dibujo.
- [NumPy](https://numpy.org/): cálculos.
- [Matplotlib](https://matplotlib.org/): gráficas en tiempo real.
- [RoboDK API](https://robodk.com/doc/en/PythonAPI/): control del robot simulado.
