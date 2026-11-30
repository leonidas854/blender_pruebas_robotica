# Bitácora real de asistencia

## 22 de noviembre de 2026

- Solicitud inicial: completar el trabajo con la rúbrica `rubrica-evaluacion-mocap-retargeting.pdf`, respetar la imagen de restricciones, preparar pautas de defensa y no hacer commits. El mensaje contenía texto de Andestre no relacionado.
- Aclaración del usuario: «Completar el proyecto de mocap según la rúbrica, con informe PDF y guía de defensa; el texto de Andestre se pegó por error.»
- Acciones del asistente: lectura de rúbrica y guía de laboratorio, inventario del proyecto, consulta de documentación oficial, preparación de `spec.md` antes de implementar mocap.
- Hallazgos: Blender 5.2.2 LTS en Windows; el archivo v2 final mencionado en documentación histórica no está disponible. Se conserva la sesión anterior y el personaje v1. No se encontraron videos mocap, BVH ni URDF.
- Restricciones aplicadas: socket no bloqueante, coordenadas world, cuaterniones, separación productor/Blender, fixtures sintéticos etiquetados, sin commits ni evidencia personal inventada.

Este archivo es un resumen de la sesión, no un historial de prompts inventado ni una declaración de que el estudiante implementó solo el código. El estudiante debe conservar/exportar la conversación real y documentar sus pruebas y correcciones posteriores.

## 23 de noviembre de 2026

- Solicitud: «hay mas cosas que se hizo, quiero que termines [...] las tareas [...] completo». Se revisaron los commits nuevos `1a407c0` y `c49bc79`.
- Aclaración: «Todavía no; completa lo técnico y prepara la grabación», respecto de videos personales y FreeMoCap.
- Se inició MCP con el avatar ligero, se corrigió restauración del receptor, se añadieron grabación MP4/índice/métricas y horneado JSONL, y se probaron oclusión y reapertura. Se completó el ensayo B, portabilidad de informes y empaquetado.
- Pruebas actuales: Linux, Blender 5.2.4 LTS, GPU RTX 4070 Laptop. Se conservaron las escenas originales y no se activó la cámara personal. La prueba MediaPipe reutilizó una fotografía estática.
- No se crearon commits, fuentes industriales ni evidencias personales ficticias. Las advertencias de topología/parecido anteriores continúan documentadas; esta revisión cierra herramientas de captura y entrega técnica.

## 30 de noviembre de 2026

- Solicitud del usuario: «ahora termina tanto el camino 1, como también el 2, como pedia la documentacion, haz un commit antes de ahi sigues.»
- Commit inicial de reorganización ejecutado (`fa4f045`), consolidando `.blend`, scripts, `Makefile`, `README.md` y carpetas `capturas/{videos,fbx,datos}` con los dos videos reales de persona y las dos capturas QuickMagic FBX proporcionadas.
- Camino 1 completado con evidencia real: `captura_persona_01.mp4` (254/254 frames tracked, `17.75 ms` promedio productor) y `captura_persona_02.mp4` (229/229 frames tracked, `18.41 ms` promedio productor), prueba modal en ventana Blender viva (`validation_modal_lite.json`: `187/187` aplicados en RTX 3070, `max_tick_ms=1.305 ms`), puente UDP ROS 2 (`254` y `229` estados articulares guardados en JSONL), horneado y render EEVEE (`camino1_blender_01.mp4`, `camino1_blender_02.mp4`) y extracción de telemetría CSV (`joint_telemetry_camino1.csv`).
- Camino 2 completado con capturas reales QuickMagic (`captura_quickmagic_01.fbx`, 255 frames; `captura_quickmagic_02.fbx`, 137 frames): creado `bone_map_quickmagic.json` y calibración `--align-rest-directions` para resolver la diferencia T-Pose (Frame 1 QuickMagic) vs A-Pose (`RIG_Viajero`), generando `avatar_retargeting.blend`, `avatar_retargeting_02.blend`, telemetría `joint_telemetry_ros.csv` (`0..143.14°` rango codo), renders EEVEE (`camino2_retargeting_01.mp4`, `02.mp4`) y validación headless (`test_retarget_quickmagic.py`).

### Corrección de contacto y movimientos rápidos

- Solicitud real: mejorar el gesto de tocar el pecho/acercar la mano al cuerpo y evitar que los movimientos bruscos deformen la pose; el usuario pidió continuar el trabajo durante la ejecución.
- Se reprodujo un error de 9,1 cm en el objetivo de muñeca del avatar y la ausencia del eje que orienta el plano del codo en ROS2. La inspección visual detectó además manos dentro del chaleco; se añadió un margen sobre el torso vestido.
- Cambios: IK analítica de brazos, giro axial de hombro en el URDF, guardas de longitud, retención de cadenas ocluidas, límites temporales, filtro más reactivo y ejercicio sintético explícito de contacto.
- Validación: 22 pruebas Python, suite Blender, ejercicio en ventana real (157/157 paquetes aplicados), ROS2 real (165 mensajes, ocho TF), y reproducción de 888 paquetes de la captura existente con longitudes preservadas y comprobaciones de malla finita. No se generó una captura personal nueva ni se afirmó control de hardware físico.
