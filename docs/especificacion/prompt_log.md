# Historial Exportado de Prompts e Ingeniería de Contexto (`prompt_history_ai.md`)

Registro cronológico real de las conversaciones, prompts textuales del estudiante y restricciones de ingeniería de contexto aplicadas junto a los asistentes de IA (Antigravity / modelos Gemini y sesiones previas en Windows/Linux) sobre el proyecto **Gemelo Digital «Viajero entre Épocas»**.

> **Nota de trazabilidad:** Todas las citas textuales de usuario (`> ...`) provienen de los registros reales de sesión del espacio de trabajo (véase también `docs/v2/prompt_log.md` y las transcripciones locales de sesión). No se fabrican conversaciones ni autoría estudiantil.

---

## 1. Sesión 20 de noviembre de 2026 — Preparación de entorno y habilidades Blender

- **Prompt textual del usuario** *(sesión `0e511f13`, 2026-11-20 13:42 UTC)*:
  > `/plan /goal instala blender skills`
- **Contexto e ingeniería aplicada:** Instalación y verificación de habilidades especializadas de Blender (`blender-core`, `blender-character-rigging`, `blender-asset-qa`, `blender-export-pipelines`, etc.) para trabajar con Blender 5.2 LTS de forma reproducible y sin romper geometría ni pesos existentes.

---

## 2. Sesión 22 de noviembre de 2026 (Parte A) — Escultura orgánica v2 del avatar

- **Prompt textual del usuario** *(registrado en `docs/v2/prompt_log.md`)*:
  > `En si quiero que todo esto subi documentacion con nuevas reglas donde tienes que trabajar, para mejjorar el render y demas, mismo se tiene que la entrega como tal, y tambien mejora continua, donde tiene que ser lo mas parecido a lo que te mande los bocetos, en si. Toma en cuenta que vi que mas facil es crear un modelo desde 0, donde directamente moldearlo se que se puede moldear en blender y esculpir eso quiero que sa la idea en este caso, asi sea mas facil y no tanto figuras geometicas, prende el server mcp, y de ahi trabaja. para eralizar la nueva entrega.`
- **Aclaración de alcance solicitada por la IA y respuesta textual del usuario:**
  > **IA:** *La documentación nueva pide también dos modalidades de captura de movimiento y videos con una persona real. ¿Esta entrega debe cubrir ya ambos caminos, o centrarse primero en el personaje esculpido, el rig y los renders?*  
  > **Usuario:** `Primero personaje, rig y renders`
- **Decisiones y correcciones de contexto:**
  - Prohibición de entregar primitivas rígidas o *stick figures* (exigencia de anatomía volumétrica cerrada de `227 722` vértices, `0` aristas no-manifold, pesos normalizados sin `NaN` y rostro basado en las 5 fotografías originales).
  - Conservación intacta de `viajero_v1_final.blend` antes de construir variantes en `viajero_v2_esculpido.blend` y recuperación explícita de dedos tras detectar erosión del voxel remesh.

---

## 3. Sesión 22–23 de noviembre de 2026 (Parte B) — Especificación SDD y arquitectura Camino 1 / Camino 2

- **Solicitudes reales y correcciones del usuario:**
  - Solicitud inicial con copia de la rúbrica `rubrica_evaluacion_mocap_retargeting.pdf` y aclaración explícita del usuario:
    > `Completar el proyecto de mocap según la rúbrica, con informe PDF y guía de defensa; el texto de Andestre se pegó por error.`
  - Aclaración ante consulta sobre videos personales y FreeMoCap (23 de noviembre de 2026):
    > `Todavía no; completa lo técnico y prepara la grabación`
  - Revisión de los commits del segundo integrante (`1a407c0` y `c49bc79`) sobre segregación de Caminos A/B y `blender_consumer_modal.py`.
- **Restricciones de Ingeniería de Contexto impuestas a la IA antes de generar código (`docs/especificacion/spec.md`):**
  1. **Redacción previa obligatoria de `spec.md`** antes de implementar `mocap_producer.py` y `blender_consumer_modal.py`.
  2. **Prohibición de bucles bloqueantes en Blender (`bpy`):** se rechazó cualquier lectura `while True` sobre el socket dentro de Blender; se impuso `bpy.types.Operator` modal con `event_timer_add(1/30)`, `sock.setblocking(False)`, límite de `32` datagramas / `4 ms` por tick y retornos `{'PASS_THROUGH'}` / `{'RUNNING_MODAL'}`.
  3. **Sistemas de coordenadas diestros (`det = +1`):** corrección explícita de mapeo de ejes MediaPipe `pose_world_landmarks` $\rightarrow$ Blender `(x, z, -y)` $\rightarrow$ ROS REP-103 `(-y, x, z)`, evitando reflexiones por inversión de un único eje.
  4. **Cinemática sin Gimbal Lock y jerarquía padre→hijo:** uso obligatorio de cuaterniones `[w, x, y, z]` de arco mínimo y transformación local respecto a `current_world[parent] * rest[parent]⁻¹ * rest[bone]`.
  5. **Separación estricta de evidencia real vs. sintética:** todo ensayo sin persona etiquetado como `synthetic_fixture`, sin fabricar latencias humanas ni capturas inexistentes, y corrección de incompatibilidad de Blender 5.2 (`Event.timer` inexistente $\rightarrow$ verificación por `event.type == 'TIMER'` y reloj monotónico).

---

## 4. Sesión 30 de noviembre de 2026 — Reorganización, ejecución real Camino 1 + Camino 2 y ajuste de contacto

- **Prompts textuales del usuario** *(sesión `0e511f13`, 2026-11-30 04:19–05:51 UTC)*:
  1. Reorganización estructural del repositorio y `Makefile`:
     > `/home/leonidas/SSD500/Develoment/blender_pruebas_robotica/documentacion /plan /goal te comento en si todo esto debo de realizar, quiero qeu ordenes todo el proyecto para poder seguir trabajando, donde este todo los blenders todo, asi sea mas facil de ver configures el makefile y asi sucesivamente solo se debe de poder tener en si los entregables y readme tambien como todo en carpetas, ya que esta todo desordenado. ayuidame en eso`
  2. Verificación del flujo con archivos FBX existentes en Camino 2:
     > `pregunta del camino 2 en si ya tenia el fbx, tenia que hacerlo en blender para poder usarlo despues eso hiciste?`
  3. Ejecución integral de ambos caminos sobre datos reales con control de versiones previo:
     > `/plan /goal ahora termina tanto el camino 1, como tambien el 2, como pedia la documentacio, haz un commit antes de ahi sigues.`
  4. Inspección del retargeting FBX sobre el avatar:
     > `pregunta del camino 2 y demas, en si me envioo el fbx, y si quiero verlo en blender como seria, ya que saca con un animatronico, entonces si quiero ver con eso como lo haria.`
  5. Operación en vivo con cámara web (Camino 1) y depuración de arranque:
     > `pero ahora si yo quiero usar la camara que eso pide el camino 1 como lo haria en si?`
     > `fijte si hice inicar y demas y no esta dando`
  6. Visualización e integración en ROS 2:
     > `pregunta sobhre el ros, como lo puedo ver si quisiera ver eso tambien.`
- **Correcciones técnicas ejecutadas tras las indicaciones y pruebas del usuario:**
  - **Camino 1 sobre capturas reales (`captura_persona_01.mp4` 254 f, `captura_persona_02.mp4` 229 f):** agregado de `--annotate-video`, puente UDP `5006` hacia `ros2_bridge.py` (`0%` pérdida), horneado offline y prueba viva en RTX 3070 (`validation_modal_lite.json`: `157/157` paquetes, `max_tick_ms=1.101 ms`; `validation_modal_live.json`: `50/50` paquetes, `max_tick_ms=2.613 ms`).
  - **Camino 2 con FBX reales y resolución matemática T-Pose $\leftrightarrow$ A-Pose:** implementado `bone_map_rokoko.json` (`51` huesos) y `--align-rest-directions` en `src/camino_2/retarget_industrial.py` usando cadenas anatómicas reales (`child.head - bone.head`) para evitar stubs dummy invertidos del importador FBX (`0.0002°` L / `0.0°` R en Frame 1, deriva `1.49e-07 m`).
  - **Corrección de atribución FBX (QuickMagic $\rightarrow$ Rokoko):** al inspeccionar las cabeceras binarias de ambos FBX (`Title: Rokoko FBX Export`, `Author: Rokoko`), se corrigió la atribución anterior errónea a QuickMagic conservando los SHA-256 originales.
  - **Corrección de contacto mano-pecho, giros rápidos y twist axial:** tras detectar error de `9.1 cm` en objetivo de muñeca, penetración en el chaleco y falta del eje `shoulder_twist` en ROS 2, se implementó IK analítica de brazo con margen sobre envolvente del torso vestido (`SOFT`/`OFF`), límites de velocidad articular, `left/right_shoulder_twist` en el URDF (`8` articulaciones) y ajuste por defecto de One Euro a `min_cutoff=1.5 Hz, beta=1.0`, validado con `38` pruebas unitarias Python y ROS 2 Humble real.
  - **Refinamiento facial y de rendimiento (`docs/v3/MEJORAS.md`):** reconstrucción facial expresiva con `15` blendshapes compatibles con MediaPipe y física simplificada en prendas/cabello (`231 440` tris base en `avatar_mocap_expresivo.blend`), conservando las fotos originales solo en el maestro `avatar_humanoide.blend`.

---

## 5. Sesión 01 de diciembre de 2026 — Auditoría integral contra `entregables.pdf` y cierre documental

- **Prompts textuales del usuario** *(sesión `39a60cfe`, 2026-12-01)*:
  > `file:///home/leonidas/SSD500/Arch/Downloads/entregables.pdf , quiero que veas todo esto en si parar poder enviar al ing, dame un en zip con toda la lista compelta. si falta algo dime, asi lo haga`
  > `resolve todo lo que puedas, como historial y demas, asi ir yendo, para mejorar tod como tal. mientras yo hago el video y mi compa los commits`
- **Auditoría y correcciones aplicadas:**
  - Exportación completa del historial de prompts reales en este documento.
  - Ampliación de `informe_comparativo_industrial.pdf` (3 páginas) para cubrir arquitectura neuronal en nube vs. local, latencia, costos/capa gratuita y diagrama de flujo según la consigna y rúbrica.
  - Corrección de imagen duplicada en `Informe_Camino_A.pdf` y `presentacion_defensa.pdf`, unificación de cifras verificadas, corrección de `mocap_provenance` en `avatar_retargeting*.blend` (Rokoko en lugar de QuickMagic), actualización de `spec.md`, generación de `foto_personal_referencia.png` (frente + perfil), `requirements.txt` en raíz, `README.md` y exportación de `git_log.txt`.
  - Pendientes explícitos en curso por parte del equipo: grabación de `video_demostrativo_mocap.mp4` (`60–120 s` en pantalla dividida webcam + terminal + Blender en vivo) y commits adicionales del segundo integrante (`foonky`) para alcanzar los `4–6` commits progresivos exigidos por la rúbrica.
