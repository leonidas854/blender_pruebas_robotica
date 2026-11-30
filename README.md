# Gemelo Digital Humanoide & Captura de Movimiento (Viajero entre Épocas)

Proyecto integral de **Robótica y Visión Artificial** en **Blender 5.2.4 LTS + Python + MediaPipe + ROS 2**, organizado en carpetas limpias y controlado mediante `Makefile`.

---

## Mapa del Proyecto

| Carpeta / Archivo | Contenido |
|---|---|
| `Makefile` | Orquestador de comandos (`make help`, pruebas, Blender GPU, Camino 1, Camino 2, reportes y entregables) |
| **`entregables/`** | **Carpeta oficial de entrega** alineada a [`docs/consigna/entregables.pdf`](docs/consigna/entregables.pdf) (`generales/`, `camino_1/`, `camino_2/`, `historico_viajero/`) |
| **`blender/`** | Todos los archivos `.blend` centralizados:<br>• `activos/`: escenas listas para trabajar (`avatar_mocap.blend`, `avatar_mocap_ligero.blend`, `avatar_retargeting.blend`, `prueba_A_sintetica.blend`, `viajero_v2_esculpido.blend`, `viajero_v1_final.blend`)<br>• `etapas_v1/`, `etapas_v2/`, `materiales/`, `historico/` |
| **`capturas/`** | Insumos de captura de movimiento:<br>• `videos/`: videos personales grabados (`captura_persona_01.mp4`, `captura_persona_02.mp4`)<br>• `fbx/`: capturas QuickMagic/Newton (`captura_quickmagic_01.fbx`, `captura_quickmagic_02.fbx`)<br>• `bvh/` y `datos/`: fixtures y telemetrías generadas |
| **`src/`** | Código fuente del sistema Mocap:<br>• `src/mocap/`: núcleo matemático (cuaterniones, One Euro Filter, contrato UDP, adaptador Blender)<br>• `src/camino_1/`: `mocap_producer.py`, `blender_consumer_modal.py`, `bake_mocap_recording.py`, `ros2_bridge.py`<br>• `src/camino_2/`: `retarget_industrial.py`, `extract_joint_angles.py` |
| `scripts/` | Scripts auxiliares clasificados en `mocap/`, `viajero_v1/`, `viajero_v2/`, `reportes/`, `sistema/`, `archivo_robotica/` |
| `referencias/` | Fotografías personales originales y fichas técnicas de diseño del personaje |
| `models/` | Modelos neuronales MediaPipe (`pose_landmarker_full.task`, `face_landmarker.task`) |
| `docs/` | Consignas oficiales (`docs/consigna/`), especificaciones (`docs/especificacion/`), guías mocap (`docs/mocap/`), registros `v1/`, `v2/` y manuales |
| `media/` | Renders (`media/renders/`), exportaciones GLB/FBX (`media/exports/`) y archivo biométrico (`media/historico_robotica/`) |
| `tests/` | Pruebas unitarias (`test_mocap.py`) y pruebas de geometría en Blender |
| `config/` | Archivos de dependencias Python (`requirements-mocap.txt`, `requirements-report.txt`, `requirements-tested-linux.txt`) |

---

## Inicio Rápido con `Makefile`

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

1. Abre Blender con `make blender-mocap`, ve a **Scripting** → ejecuta `INICIAR_MOCAP.py` → en el viewport 3D presiona `N` → pestaña **Mocap** → **Iniciar UDP** (puerto `5005`).
2. En otra terminal ejecuta:
   ```bash
   make mocap-synthetic                              # Prueba rápida sintética (10 s)
   make mocap-video VIDEO=capturas/videos/captura_persona_01.mp4
   make mocap-webcam CAM=0 SECONDS=90                # Sesión en vivo con webcam + grabación
   ```
3. Para hornear una grabación `.jsonl` y/o levantar el puente ROS 2:
   ```bash
   make mocap-bake RECORDING=capturas/datos/captura_personal.jsonl OUT_BLEND=blender/activos/captura_01.blend
   make mocap-ros-bridge
   ```

### Camino 2: Flujo Industrial (QuickMagic / FreeMoCap) + ROS 2

```bash
# Retargeting de FBX real (ajustar MAP y CAL_FRAME al esqueleto fuente)
make retarget-fbx FBX_SOURCE=capturas/fbx/captura_quickmagic_01.fbx MAP=src/mocap/bone_map_quickmagic.json CAL_FRAME=1 OUT_BLEND=blender/activos/retargeting_real_01.blend

# Extraer telemetría articular en radianes para ROS 2
make extract-telemetry BLEND_RETARGET=blender/activos/avatar_retargeting.blend OUT_CSV=capturas/datos/joint_telemetry_ros.csv
```

### Reportes y Entregables

```bash
make reports              # Regenerar PDFs técnicos en docs/mocap/pdf/
make package-entregables  # Ensamblar carpeta entregables/ según docs/consigna/entregables.pdf
make verify-entregables   # Verificar integridad SHA-256 y ver estado [LISTO / PENDIENTE]
make clean                # Eliminar temporales (tmp/, __pycache__, *.blend1)
```

---

## Estado de Entregables Obligatorios (`docs/consigna/entregables.pdf`)

Ejecuta `make verify-entregables` o consulta [`entregables/README_ENTREGABLES.md`](entregables/README_ENTREGABLES.md) para ver el tablero actualizado.

- **Listos en `entregables/`:** `avatar_humanoide.blend`, `foto_personal_referencia.png`, `README.md`, `spec.md`, `prompt_history_ai.md`, `mocap_producer.py`, `blender_consumer_modal.py`, `teleop_joint_state_payload.json`, `informe_comparativo_industrial.pdf`, FBXs reales + BVH en `camino_2/datos/`, `retargeting_humanoide.blend`, `extract_telemetry_ros.py`, `joint_telemetry_ros.csv`.
- **Pendientes de completar por el equipo:**
  1. Mapear y hornear las nuevas capturas FBX de `capturas/fbx/` (`captura_quickmagic_01.fbx` y `02.fbx`) sobre `RIG_Viajero` y actualizar `joint_telemetry_ros.csv`.
  2. Grabar `entregables/generales/video_demostrativo_mocap.mp4` (1–2 min en pantalla dividida: webcam + terminal + Blender en vivo).
  3. Preparar `entregables/generales/presentacion_defensa.pdf` según [`docs/consigna/estructura_defensa_oral.pdf`](docs/consigna/estructura_defensa_oral.pdf) (línea de tiempo de 7 minutos).
