# Captura en vivo, personaje y ROS2

Revisión del 30 de noviembre de 2026. Ejecutar desde la raíz del proyecto.

## Inicio en tres terminales

```bash
# Terminal 1: personaje con materiales, encuadre y receptor UDP automático
make blender-mocap

# Terminal 2: ROS2 real, modelo de brazos y RViz
make ros2-view

# Terminal 3: cámara con esqueleto y diagnóstico, captura de 90 segundos
make mocap-webcam CAM=0 SECONDS=90
```

Si Blender ya estaba abierto, volver a ejecutar **Scripting → INICIAR_MOCAP.py**. Luego ir a **N → Mocap → Materiales / encuadrar → Iniciar UDP**. Esto carga el código actualizado; una ventana abierta antes del cambio conserva el panel antiguo hasta recargarlo.

**Detener con Ctrl+C el antiguo `make mocap-ros-bridge` antes de abrir `ros2-view`**: ambos reciben en 5006 y no pueden compartir ese puerto. `ros2-view` usa ROS2 Humble local o el contenedor Distrobox `ros2dev` existente. No instala paquetes. El dominio ROS es 42 y la comunicación se limita al equipo local. Cerrar RViz o pulsar Ctrl+C termina los procesos de esa demostración.

Cada ejecución de `mocap-webcam` crea carpetas nuevas en `capturas/datos/<sesión>/` y `capturas/videos/<sesión>/`. Conserva el video, landmarks, último JointState y métricas. Si se indican rutas personalizadas mediante `RECORDING`, `CAM_OUT`, `SAMPLE_OUT` o `REPORT_OUT`, también deben ser nuevas. Para no grabar y solo ensayar:

```bash
python3 src/camino_1/mocap_producer.py --camera 0 --seconds 0
```

`Q`, Escape o cerrar la ventana de cámara termina la captura. **Detener UDP** o Escape en Blender detiene el receptor y restaura la animación/pose anterior. Al iniciar, el personaje parte de reposo para que las zonas ocultas no hereden una pose de otra animación.

## Ver el personaje y entender el esqueleto

En **N → Mocap**:

- **Materiales / encuadrar**: vista frontal iluminada, con colores y texturas. Es la opción recomendada para seguir el movimiento.
- **Esqueleto superpuesto**: muestra los huesos por delante de la piel y la ropa. Permite ver hombros, codos, columna y piernas.
- **Render en vivo (EEVEE)**: usa luces y materiales de la escena. La primera compilación de materiales puede tardar varios segundos; esperar a que termine “Compiling EEVEE engine shaders”.

Los botones ocultan las guías de luces, cámaras y relaciones en el viewport, sin borrar objetos. El encuadre se calcula sobre el rig. Se puede orbitar, acercar y volver a encuadrar con cualquiera de los botones. Un viewport de materiales es una previsualización; no sustituye un render final ni garantiza 30 FPS.

## Colocar bien la webcam

Situar la cámara horizontal, aproximadamente a la altura del pecho. Iluminar el cuerpo de frente y evitar una lámpara brillante detrás. Para cuerpo completo, alejarse hasta incluir cabeza, caderas, manos y pies.

**Captura sentada / medio cuerpo:** si faltan las caderas, el seguimiento usa automáticamente ambos hombros y la vertical de la cámara como referencia aproximada. Cada brazo se mueve cuando su hombro, codo y muñeca tienen confianza suficiente. No requiere ver piernas ni caderas. El torso del avatar conserva su última pose: su inclinación adelante/atrás no es observable en este modo. El aviso `MEDIO CUERPO (torso aprox.)` identifica esa limitación; mostrar otra vez las caderas recupera el marco de torso completo. No se inventan articulaciones ocultas ni se baja el umbral de confianza.

El productor ejecuta también Hand Landmarker: 21 puntos por mano para orientar la palma y animar las 15 falanges de cada lado. `Dedos I/D: 21/--` indica qué mano tiene observaciones. Ver una mano no garantiza observar el codo necesario para mover toda la cadena del brazo; los dedos pueden actualizarse sobre el brazo retenido. El aviso indica qué codo o muñeca tiene baja confianza. `make mocap-models` instala/verifica el modelo oficial; `PREVIEW_FLAGS=--no-hands` lo desactiva si se necesita reducir coste de CPU.

`make blender-mocap` abre ahora `avatar_mocap_expresivo.blend`, una copia que conserva el original. Incluye ropa con pesos para resortes amortiguados, separación de capas y protección geométrica de brazos contra torso, cabeza y el otro brazo. Es física simplificada para webcam, no una simulación completa de tela ni un sistema de colisión exacto para todas las superficies. Véase [física en vivo y dedos](FISICA_Y_MANOS.md).

Después de actualizar el código, ejecutar de nuevo `INICIAR_MOCAP.py` en Blender y pulsar **Iniciar UDP**, o abrir una nueva sesión con `make blender-mocap`. Reiniciar también el productor y, si se usa, el puente ROS2 para cargar los cambios.

La imagen muestra el esqueleto: verde para el lado izquierdo de la persona, azul para el derecho. Solo dibuja puntos dentro de la imagen con confianza suficiente (0,6), la misma usada por el retargeting. Se muestran resolución negociada, FPS efectivos y calidad por zona. La webcam probada negoció **1024×768**, aunque se solicitan 1280×720; manda la capacidad del dispositivo.

```bash
# Espejo visual opcional: los datos y el video original mantienen sus ejes
make mocap-webcam PREVIEW_FLAGS=--mirror-preview
```

En la revisión de las grabaciones previas, `captura_personal.jsonl` no tenía ningún cuadro con los cuatro puntos del torso utilizables; `webcam_vivo_02.jsonl` tenía 24 de 1174. Detectar una persona no significa tener articulaciones observables. El indicador nuevo hace visible esa diferencia.

## Saber qué parte funciona

| Indicador | Qué comprueba | Qué hacer si falla |
|---|---|---|
| Cámara: OK / PARCIAL / SIN POSE | Visibilidad de torso, brazos y piernas | Ajustar distancia, luz y encuadre |
| Blender: UDP recibido, contador creciente | Llegan datagramas al consumidor | Verificar Iniciar UDP y puerto 5005 |
| Huesos actualizados | Se aplican direcciones observadas | Revisar zonas ocultas y mover cada brazo por separado |
| STALE: pose retenida | Más de 0,5 s sin observación válida | Recuperar visibilidad o reiniciar productor |
| ROS2: `/joint_states` | El puente está en modo ROS2 real | Abrir `make ros2-view` |
| Solo JSON (ROS2 apagado) | Se está exportando JSON, sin publicación ROS2 | Cambiar el puente JSON por `ros2-view` |
| Suscriptores ROS ≥ 1 | Existe al menos un receptor de JointState | Comprobar `robot_state_publisher` |
| RViz: Global Status OK | El modelo tiene sus transformaciones | Revisar mensajes y Fixed Frame `base_link` |
| Límite aplicado | El puente recortó un ángulo al rango del modelo | Revisar amplitud del gesto y confianza |

El contador de “UDP enviado” de la cámara no confirma recepción. La edad del paquete y el tiempo de actualización de Blender tampoco son una medida de latencia visual extremo a extremo.

## Comprobar ambos brazos en ROS2

Con `ros2-view` y la cámara abiertos, elevar el brazo izquierdo, flexionar su codo y repetir con el derecho. Verde corresponde al brazo izquierdo del modelo y azul al derecho. En RViz activar **Ejes articulares** para inspeccionar las transformaciones internas.

```bash
# Suscriptor real durante 8 segundos: mensajes, límites, ocho articulaciones y TF
make ros2-check

# Inspección manual, dentro del mismo entorno/dominio
bash scripts/sistema/run_ros2.sh ros2 topic echo /joint_states
bash scripts/sistema/run_ros2.sh ros2 topic hz /joint_states
bash scripts/sistema/run_ros2.sh ros2 topic list

# Prueba automática aislada, sin cámara y sin ocupar 5005/5006
make ros2-test
```

`ros2-test` usa dominio 43, puerto 15066 y un fixture sintético, comprueba movimiento bilateral de codos, límites, ocho TF y estado STALE tras detenerse. Guarda `docs/mocap/validation_ros2_live.json`. No confundirlo con evidencia de captura personal.

El URDF `config/ros2/viajero_brazos.urdf` contiene dos hombros de tres ejes y dos codos: ocho articulaciones. Sus límites coinciden con `src/mocap/joint_limits.json`. Es un **modelo cinemático didáctico**, sin controladores, actuadores ni simulación física. El pitch/roll del hombro sigue el marco del torso; el nuevo eje `shoulder_twist` orienta el plano de flexión usando hombro, codo y muñeca. En extensión completa ese plano es ambiguo y se conserva el giro anterior (cero al iniciar). RViz ayuda a comprobar el circuito de datos, pero no demuestra control de un brazo físico.

La arquitectura sigue el contrato de [robot_state_publisher](https://github.com/ros/robot_state_publisher): URDF + JointState producen las transformaciones del modelo.

## Mano al pecho y movimientos rápidos

La actualización de contacto añade objetivos de muñeca proporcionales al torso, ajuste delante del pecho vestido, giro axial de hombro en ROS2 y límites de velocidad de rotación. Al perder la muñeca se retiene la cadena del brazo; al recuperarla se vuelve gradualmente al objetivo. La vista muestra “Brazo retenido” o “Mano ajustada al torso”.

Recargar `INICIAR_MOCAP.py` en Blender y reiniciar `make ros2-view` para cargar los ocho joints. Con ambos receptores abiertos y la webcam detenida:

```bash
make mocap-contact-test  # 16 segundos, gesto SINTÉTICO de manos al pecho
```

Después volver a `make mocap-webcam`. El filtro usa `MIN_CUTOFF=1.5 BETA=1.0`; el valor anterior de beta=0.03 respondía lentamente al movimiento rápido. Las protecciones reducen saltos, pero no recuperan una mano que la cámara no observa ni corrigen todas las colisiones de ropa y dedos. [Detalles, pruebas y comparación visual](CONTACTO_Y_ESTABILIDAD.md).

## Evidencia y límites de esta revisión

Evidencias revisadas: [materiales](charts/live_material.png), [esqueleto](charts/live_skeleton.png), [render EEVEE](charts/live_rendered.png), [brazos en RViz](charts/rviz_preview.png) y [resultado completo](validation_live_review.json).

```bash
make test
make test-blender
make ros2-test
```

Se verificaron cámara disponible, recepción UDP con temporizadores reales de Blender, materiales/esqueleto en ventana, ROS2 real y visualización RViz. La prueba breve de webcam de esta revisión no detectó una persona; solo verifica apertura y resolución. Falta repetir una captura personal con el cuerpo bien encuadrado para evaluar fidelidad y fluidez del movimiento real. No se modificaron mallas, pesos ni el archivo maestro del personaje.

Para grabar la defensa, mostrar simultáneamente webcam, Blender y RViz; mover ambos brazos, ocultar brevemente una mano y recuperar el seguimiento. Las grabaciones MP4 del productor contienen la cámara, no la pantalla de Blender/RViz. La evidencia existente de Camino 2 y las exportaciones permanecen en sus rutas del README principal.

## Rostro y rendimiento

La versión expresiva incluye 15 controles faciales y seis zonas de pelo con resortes. El modo GPU se intenta automáticamente y vuelve a CPU si no está disponible. Para reducir carga: `make mocap-webcam PREVIEW_FLAGS=--no-face`. El contacto suave se puede desactivar en el panel. Métricas, alcance y revisión visual: [mejoras del avatar](../v3/MEJORAS.md).
