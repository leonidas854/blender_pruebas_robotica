# Carpeta Oficial de Entregables

Organizada estrictamente conforme a `docs/consigna/entregables.pdf`.

## Estado de Cumplimiento

| Categoría | Entregable Obligatorio | Estado | Ruta |
|---|---|---|---|
| Generales | `avatar_humanoide.blend` | ✅ LISTO | `entregables/generales/avatar_humanoide.blend` |
| Generales | `foto_personal_referencia.png` | ✅ LISTO | `entregables/generales/foto_personal_referencia.png` |
| Generales | `presentacion_defensa.pdf/.pptx` | ⏳ PENDIENTE | `entregables/generales/presentacion_defensa.pdf` |
| Generales | `video_demostrativo_mocap.mp4` | ⏳ PENDIENTE | `entregables/generales/video_demostrativo_mocap.mp4` |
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

## Notas de Procedencia y Pendientes Reales

- Los videos personales crudos (`capturas/videos/captura_persona_01.mp4`, `captura_persona_02.mp4`) y las capturas QuickMagic (`capturas/fbx/captura_quickmagic_01.fbx`, `02.fbx`) ya están clasificados en `capturas/`.
- `camino_2/retargeting_humanoide.blend` y `camino_2/joint_telemetry_ros.csv` aún conservan el ensayo sintético documentado mientras no se ejecute `make retarget-fbx` sobre los FBX nuevos de `capturas/fbx/`.
- `generales/video_demostrativo_mocap.mp4` requiere grabación en pantalla dividida (cámara + terminal + Blender en vivo) y `generales/presentacion_defensa.pdf` corresponde a las diapositivas de 7 minutos (`docs/consigna/estructura_defensa_oral.pdf`).
- `historico_viajero/` conserva de forma ordenada los entregables previos (`v1/`, `v2/`, `mocap_previo/`).
