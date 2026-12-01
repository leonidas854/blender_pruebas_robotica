# Gemelo Digital Humanoide & Captura de Movimiento (Viajero entre Épocas)

Proyecto integral de **Robótica y Visión Artificial** en **Blender 5.2.4 LTS + Python + MediaPipe + ROS 2**, organizado en carpetas limpias y controlado mediante `Makefile`.

---

## Mapa del Proyecto

| Carpeta / Archivo | Contenido |
|---|---|
| `Makefile` | Orquestador de comandos (`make help`, pruebas, Blender GPU, Camino 1, Camino 2, reportes y entregables) |
| **`entregables/`** | **Carpeta oficial de entrega** alineada a [`docs/consigna/entregables.pdf`](docs/consigna/entregables.pdf) (`generales/`, `camino_1/`, `camino_2/`, `historico_viajero/`) |
| **`blender/`** | Todos los archivos `.blend` centralizados:<br>• `activos/`: escenas listas para trabajar (`avatar_mocap.blend`, `avatar_mocap_ligero.blend`, `avatar_retargeting.blend`, `prueba_A_sintetica.blend`, `viajero_v2_esculpido.blend`, `viajero_v1_final.blend`)<br>• `etapas_v1/`, `etapas_v2/`, `materiales/`, `historico/` |
| **`capturas/`** | Insumos de captura de movimiento:<br>• `videos/`: videos personales grabados (`captura_persona_01.mp4`, `captura_persona_02.mp4`)<br>• `fbx/`: capturas Rokoko/Newton (`captura_rokoko_01.fbx`, `captura_rokoko_02.fbx`)<br>• `bvh/` y `datos/`: fixtures y telemetrías generadas |
| **`src/`** | Código fuente del sistema Mocap:<br>• `src/mocap/`: núcleo matemático (cuaterniones, One Euro Filter, contrato UDP, adaptador Blender)<br>• `src/camino_1/`: `mocap_producer.py`, `blender_consumer_modal.py`, `bake_mocap_recording.py`, `ros2_bridge.py`<br>• `src/camino_2/`: `retarget_industrial.py`, `extract_joint_angles.py` |
| `scripts/` | Scripts auxiliares clasificados en `mocap/`, `viajero_v1/`, `viajero_v2/`, `reportes/`, `sistema/`, `archivo_robotica/` |
| `referencias/` | Fotografías personales originales y fichas técnicas de diseño del personaje |
| `models/` | Modelos neuronales MediaPipe (`pose_landmarker_full.task`, `face_landmarker.task`) |
| `docs/` | Consignas oficiales (`docs/consigna/`), especificaciones (`docs/especificacion/`), guías mocap (`docs/mocap/`), registros `v1/`, `v2/` y manuales |
| `media/` | Renders (`media/renders/`), exportaciones GLB/FBX (`media/exports/`) y archivo biométrico (`media/historico_robotica/`) |
| `tests/` | Pruebas unitarias (`test_mocap.py`) y pruebas de geometría en Blender |
| `config/` | Archivos de dependencias Python (`requirements-mocap.txt`, `requirements-report.txt`, `requirements-tested-linux.txt`) |

---

## Inicio Rápido (`pip` y `Makefile`)

### Instalación directa con `pip`

```bash
python3 -m venv .venv
source .venv/bin/activate          # En Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
```

Para ejecutar los scripts directamente desde el paquete de entrega (`entregables/camino_1/`):

```bash
cd entregables/camino_1
pip install -r requirements.txt
python3 mocap_producer.py --camera 0 --seconds 90
```

### Comandos automatizados con `Makefile`

```bash
# 1. Ver todos los comandos disponibles
make help

# 2. Verificar entorno (Python, MediaPipe, OpenCV, ReportLab, Blender 5.2, GPU NVIDIA)
make check-env

# 3. Ejecutar pruebas unitarias y pruebas headless en Blender
make test
make test-blender
```

### Abrir Blender con aceleración NVIDIA RTX 4070

```bash
make blender-mocap        # Avatar ligero recomendado para captura UDP en vivo
make blender-mocap-full   # Avatar detallado para inspección y retargeting
make blender-v2           # Escultura artística v2
```

### Camino 1: Ingeniería Pura + Spec-Driven Development

Guía actual: [webcam, materiales, esqueleto y brazos en ROS2](docs/mocap/GUIA_USO.md).

1. Abre Blender con `make blender-mocap`: prepara materiales, encuadre y receptor UDP (puerto `5005`). En **N → Mocap** puedes elegir **Materiales**, **Esqueleto superpuesto** o **Render en vivo (EEVEE)**. Si la ventana ya estaba abierta, vuelve a ejecutar `INICIAR_MOCAP.py` y pulsa **Iniciar UDP**.
2. En otra terminal ejecuta:
   ```bash
   make mocap-synthetic                              # Prueba rápida sintética (10 s)
   make mocap-video VIDEO=capturas/videos/captura_persona_01.mp4
   make mocap-webcam CAM=0 SECONDS=90                # Sesión en vivo con webcam + grabación
   ```
   La webcam muestra esqueleto, FPS y confianza por zona. El retargeting ajusta las manos al torso y suaviza saltos; `make mocap-contact-test` permite comprobar el gesto de mano al pecho sin cámara (fixture sintético). Cada ejecución crea una carpeta nueva. Sin caderas visibles se activa el modo de medio cuerpo, con referencia aproximada de hombros; deben verse ambos hombros y el codo y muñeca del brazo que se mueve. `PREVIEW_FLAGS=--mirror-preview` espeja solo la vista.
3. Para hornear una grabación `.jsonl` y/o levantar el puente ROS 2:
   ```bash
   make mocap-bake RECORDING=capturas/datos/captura_personal.jsonl OUT_BLEND=blender/activos/captura_01.blend
   make mocap-ros-bridge
   ```

Para **ROS2 real con ambos brazos en RViz**, detener primero el puente JSON y ejecutar `make ros2-view`. Con el productor funcionando, `make ros2-check` comprueba `/joint_states`, límites y transformaciones. `make ros2-test` ejecuta la prueba sintética aislada. Se usa ROS2 Humble local o el contenedor existente `ros2dev`; el URDF es didáctico y no controla actuadores físicos.

### Camino 2: Flujo Industrial (Rokoko / FreeMoCap) + ROS 2

```bash
# Retargeting de FBX real (ajustar MAP y CAL_FRAME al esqueleto fuente)
make retarget-fbx FBX_SOURCE=capturas/fbx/captura_rokoko_01.fbx MAP=src/mocap/bone_map_rokoko.json CAL_FRAME=1 OUT_BLEND=blender/activos/retargeting_real_01.blend

# Extraer telemetría articular en radianes para ROS 2
make extract-telemetry BLEND_RETARGET=blender/activos/avatar_retargeting.blend OUT_CSV=capturas/datos/joint_telemetry_ros.csv
```

### Reportes, Defensa y Entregables

```bash
make reports              # Regenerar gráficos y PDFs técnicos en docs/mocap/pdf/
make presentation         # Regenerar entregables/generales/presentacion_defensa.pptx y .pdf
make demo-video           # Regenerar entregables/generales/video_demostrativo_mocap.mp4
make package-entregables  # Ensamblar carpeta entregables/ según docs/consigna/entregables.pdf
make verify-entregables   # Verificar integridad SHA-256 y checklist de entregables obligatorios
make zip-entregables      # Empaquetar entregables/ en entregables_entrega_ing.zip con verificación CRC/SHA-256
make clean                # Eliminar temporales (tmp/, __pycache__, *.blend1)
```

---

## Estado de Entregables Obligatorios (`docs/consigna/entregables.pdf`)

Ejecuta `make verify-entregables` o consulta [`entregables/README_ENTREGABLES.md`](entregables/README_ENTREGABLES.md) para ver el estado verificado de los 14 ítems:

- **Generales (`entregables/generales/`):** `avatar_humanoide.blend`, `avatar_humanoide_ligero.blend`, `foto_personal_referencia.png` (compuesta frente + perfil junto a copias originales), `presentacion_defensa.pptx/.pdf` (defensa de 7 min + Minuto 8), `Guia_de_Defensa.pdf`, `requirements.txt`, `git_log.txt` y `README.md`.
- **Camino 1 (`entregables/camino_1/`):** `spec.md`, `prompt_history_ai.md` (historial exportado de prompts e ingeniería de contexto), `mocap_producer.py` (con `--annotate-video`), `blender_consumer_modal.py`, `bake_mocap_recording.py`, `ros2_bridge.py`, `teleop_joint_state_payload.json` (8 articulaciones URDF), `Informe_Camino_A.pdf`, `avatar_mocap_persona_01/02.blend` y JSONLs reales (`254/254` y `229/229` frames).
- **Camino 2 (`entregables/camino_2/`):** `informe_comparativo_industrial.pdf` (3 páginas: arquitectura nube Transformers/TCN vs local, latencia, costos/capa freemium, diagrama de flujo y gráficas reales), `animacion_capturada_rokoko_01/02.fbx`, `bone_map_rokoko.json`, `retarget_industrial.py` (calibración `--align-rest-directions` T-Pose ↔ A-Pose), `retargeting_humanoide.blend` (`255` f) + `02.blend` (`137` f), `extract_telemetry_ros.py` y `joint_telemetry_ros.csv`.
- **Pendientes en cierre por el equipo:**
  1. Reemplazar `video_demostrativo_mocap.mp4` (actualmente `23.1 s` offline) por una grabación HD de **60–120 s** en pantalla dividida mostrando webcam + terminal de ejecución + Blender en vivo (`make mocap-webcam`).
  2. Completar **4–6 commits progresivos** del segundo integrante (`foonky`, actualmente `2`) en el repositorio Git.

Las fotografías originales, las primeras entregas de `privado_local/` y la demostración oficial se incluyen por autorización del usuario para revisión del ingeniero. Las grabaciones de prueba siguen excluidas. El maestro `avatar_humanoide.blend` conserva las referencias personales; las variantes expresiva y de escultura continúan sin fotografías incrustadas. Los FBX de Camino 2 son exportaciones de **Rokoko** (Title y Author verificados), antes mal atribuidas a QuickMagic.

Para revisar la entrega, comenzar por [entregables/README_ENTREGABLES.md](entregables/README_ENTREGABLES.md). Las cinco fotos iniciales están en [referencias/fotografias_originales/](referencias/fotografias_originales/) y los antecedentes se explican en [privado_local/README.md](privado_local/README.md).
