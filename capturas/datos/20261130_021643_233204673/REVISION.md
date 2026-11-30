# Revisión de la última captura de webcam

Sesión: `20261130_021643_233204673`. Duración: 90,25 s. Resolución: 1024×768. Rendimiento efectivo: 11,38 FPS.

| Comprobación | Resultado |
|---|---:|
| Cuadros grabados / paquetes recibidos por el puente | 1027 / 1027 |
| Paquetes rechazados | 0 |
| Cuadros con persona detectada | 689 (67,1 %) |
| Cuadros con cuerpo completo utilizable según confianza ≥ 0,6 | 23 (2,2 %) |
| Torso utilizable | 275 (26,8 %) |
| Brazo izquierdo utilizable | 349 (34,0 %) |
| Brazo derecho utilizable | 369 (35,9 %) |
| Piernas utilizables | 23 (2,2 %) |
| Las seis articulaciones de brazos observables a la vez | 227 (22,1 %) |
| Mensajes publicados según el estado del puente | 416 |

La conexión UDP → ROS2 funcionó. Los codos variaron aproximadamente 1,91 rad a la izquierda y 2,13 rad a la derecha en los cuadros observables. No hubo recorte por límites. Estos cambios numéricos no prueban por sí solos fidelidad del movimiento.

ROS2 muestra solo brazos porque `src/mocap/core.py::joint_state` publica exclusivamente hombros y codos y `config/ros2/viajero_brazos.urdf` solo articula esos segmentos. Esta limitación del modelo es independiente del encuadre. MediaPipe sí guarda landmarks corporales y Blender puede utilizar las piernas cuando hay observaciones válidas.

En las muestras de video se observa principalmente el torso y los brazos de cerca, con una fuente luminosa detrás/arriba. Al alejarse mejora la visibilidad del torso, pero los tobillos y pies siguen generalmente fuera. La confianza mediana de tobillos fue 0,02 entre los cuadros con pose detectada, frente al umbral 0,6.

Para repetir: dejar la cámara fija, horizontal; comprobar cabeza y pies visibles con margen; iluminar desde delante; ensayar un brazo, el otro y una flexión suave de rodillas. Empezar la toma de evaluación cuando torso, ambos brazos y piernas indiquen OK. No reducir el umbral para hacer pasar puntos estimados como observaciones fiables.

Para representar el cuerpo completo en ROS2 hace falta ampliar también el URDF y el mapeo de articulaciones; mejorar el encuadre por sí solo no añade piernas al modelo actual.

Evidencia: `metrics.json`, `landmarks.jsonl`, video e índice de frames de la misma sesión y copia del estado final del puente en `revision.json`. No hay rosbag ni grabación sincronizada de las ventanas; no se certifica fidelidad ni latencia extremo a extremo. STALE después de terminar el productor es esperado.
