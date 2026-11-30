# Carpeta Oficial de Entregables

Organizada estrictamente conforme a `docs/consigna/entregables.pdf`.

## Estado de Cumplimiento

| Categoría | Entregable Obligatorio | Estado | Ruta |
|---|---|---|---|
| Generales | `avatar_humanoide.blend` | ✅ LISTO | `entregables/generales/avatar_humanoide.blend` |
| Generales | `foto_personal_referencia.png` | ✅ LISTO | `entregables/generales/foto_personal_referencia.png` |
| Generales | `presentacion_defensa.pdf/.pptx` | ✅ LISTO | `entregables/generales/presentacion_defensa.pdf` |
| Generales | `video_demostrativo_mocap.mp4` | ✅ LISTO | `entregables/generales/video_demostrativo_mocap.mp4` |
| Generales | `README.md & Git Log` | ✅ LISTO | `README.md` |
| Camino 1 | `spec.md` | ✅ LISTO | `entregables/camino_1/spec.md` |
| Camino 1 | `prompt_history_ai.md` | ✅ LISTO | `entregables/camino_1/prompt_history_ai.md` |
| Camino 1 | `mocap_producer.py` | ✅ LISTO | `entregables/camino_1/mocap_producer.py` |
| Camino 1 | `blender_consumer_modal.py` | ✅ LISTO | `entregables/camino_1/blender_consumer_modal.py` |
| Camino 1 | `teleop_joint_state_payload.json` | ✅ LISTO | `entregables/camino_1/teleop_joint_state_payload.json` |
| Camino 2 | `informe_comparativo_industrial.pdf` | ✅ LISTO | `entregables/camino_2/informe_comparativo_industrial.pdf` |
| Camino 2 | `animacion_capturada.fbx/.bvh` | ✅ LISTO | `entregables/camino_2/datos/animacion_capturada_quickmagic_01.fbx` |
| Camino 2 | `retargeting_humanoide.blend` | ✅ LISTO | `entregables/camino_2/retargeting_humanoide.blend` |
| Camino 2 | `extract_telemetry_ros.py & joint_telemetry_ros.csv` | ✅ LISTO | `entregables/camino_2/joint_telemetry_ros.csv` |

## Notas de Procedencia y Trazabilidad Real

- **Camino 1 (Local MediaPipe + One Euro + UDP + ROS 2):** Ejecutado sobre las capturas reales `capturas/videos/captura_persona_01.mp4` (`254/254` frames) y `captura_persona_02.mp4` (`229/229` frames), con puente UDP 5006 hacia `ros2_bridge.py` (`0%` pérdida), horneado en Blender y validación modal en ventana viva (`187/187` paquetes, máx. `1.305 ms`).
- **Camino 2 (Industrial QuickMagic FBX + Respaldo FreeMoCap):** Ejecutado sobre `capturas/fbx/captura_quickmagic_01.fbx` (`255` frames) y `02.fbx` (`137` frames) mediante mapa explícito `bone_map_quickmagic.json` (`51` huesos) y calibración `--align-rest-directions` de T-Pose (Frame 1) a A-Pose (`RIG_Viajero`, error `0.0002°`), generando `retargeting_humanoide.blend` y `joint_telemetry_ros.csv`.
- **Generales:** `presentacion_defensa.pptx/.pdf` (9 diapositivas para la defensa de 7 minutos + respaldo Minuto 8) y `video_demostrativo_mocap.mp4` (composición sincronizada cuadro a cuadro con telemetría real; opcionalmente ampliable con una sesión adicional de webcam/OBS antes de la exposición).
- **`historico_viajero/`:** Conserva ordenadamente las entregas previas (`v1/`, `v2/`, `mocap_previo/`).
