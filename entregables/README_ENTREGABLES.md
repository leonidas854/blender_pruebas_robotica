# Carpeta Oficial de Entregables

Organizada según `docs/consigna/entregables.pdf`.

## Disponibilidad de archivos (no certifica cumplimiento técnico)

| Categoría | Entregable Obligatorio | Estado | Ruta | Observación |
|---|---|---|---|---|
| Generales | `avatar_humanoide.blend` | PRESENTE | `entregables/generales/avatar_humanoide.blend` | Listo |
| Generales | `foto_personal_referencia.png (frente y perfil)` | PRESENTE | `entregables/generales/foto_personal_referencia.png` | Listo |
| Generales | `video_demostrativo_mocap.mp4` | PRESENTE | `entregables/generales/video_demostrativo_mocap.mp4` | Pendiente: dura 23.1 s; se exigen 60–120 s (webcam + terminal + Blender en vivo). |
| Generales | `presentacion_defensa.pdf/.pptx` | PRESENTE | `entregables/generales/presentacion_defensa.pdf` | Listo |
| Generales | `README.md & Git Log` | PRESENTE | `README.md` | Pendiente: mínimo 4–6 commits por integrante (cruzsharaid@gmail.com: 2/4 commits). |
| Camino 1 | `spec.md` | PRESENTE | `entregables/camino_1/spec.md` | Listo |
| Camino 1 | `prompt_history_ai.md` | PRESENTE | `entregables/camino_1/prompt_history_ai.md` | Listo |
| Camino 1 | `mocap_producer.py` | PRESENTE | `entregables/camino_1/mocap_producer.py` | Listo |
| Camino 1 | `blender_consumer_modal.py` | PRESENTE | `entregables/camino_1/blender_consumer_modal.py` | Listo |
| Camino 1 | `teleop_joint_state_payload.json` | PRESENTE | `entregables/camino_1/teleop_joint_state_payload.json` | Listo |
| Camino 2 | `informe_comparativo_industrial.pdf` | PRESENTE | `entregables/camino_2/informe_comparativo_industrial.pdf` | Listo (3 págs) |
| Camino 2 | `animacion_capturada.fbx/.bvh` | PRESENTE | `entregables/camino_2/datos/animacion_capturada_rokoko_01.fbx` | Listo |
| Camino 2 | `retargeting_humanoide.blend` | PRESENTE | `entregables/camino_2/retargeting_humanoide.blend` | Listo |
| Camino 2 | `extract_telemetry_ros.py & joint_telemetry_ros.csv` | PRESENTE | `entregables/camino_2/joint_telemetry_ros.csv` | Listo |

## Notas de Procedencia y Trazabilidad Real
Referencias personales, maestro original, informes históricos y demostración oficial incluidos por autorización del usuario. Las grabaciones MP4 de pruebas siguen excluidas. El archivo privado_local/ se publica como antecedente; los informes vigentes están en camino_1/ y camino_2/.

- **Camino 1 (Local MediaPipe + One Euro + UDP + ROS 2):** Ejecutado sobre las capturas reales `capturas/videos/captura_persona_01.mp4` (`254/254` frames) y `captura_persona_02.mp4` (`229/229` frames), con puente UDP 5006 hacia `ros2_bridge.py` (`0%` pérdida), horneado en Blender y validación modal en ventana viva (`validation_modal_lite.json`: `157/157`, `1.101 ms`; `validation_modal_live.json`: `50/50`, `2.613 ms`; captura previa `187/187`, `1.305 ms`).
- **Camino 2 (Rokoko FBX; FreeMoCap no utilizado):** Ejecutado sobre `capturas/fbx/captura_rokoko_01.fbx` (`255` frames) y `02.fbx` (`137` frames) mediante mapa explícito `bone_map_rokoko.json` (`51` huesos) y calibración `--align-rest-directions` de T-Pose (Frame 1) a A-Pose (`RIG_Viajero`, error `0.0002°`), generando `retargeting_humanoide.blend` y `joint_telemetry_ros.csv`.
