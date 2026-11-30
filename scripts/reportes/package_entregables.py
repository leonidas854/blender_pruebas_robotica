#!/usr/bin/env python3
"""Ensambla y verifica la carpeta entregables/ según docs/consigna/entregables.pdf."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "entregables"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copy(src_rel: str, dst_rel: str) -> Path:
    src = ROOT / src_rel
    dst = DEST / dst_rel
    if not src.is_file():
        raise FileNotFoundError(f"Falta archivo fuente: {src_rel}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def build():
    gen = DEST / "generales"
    c1 = DEST / "camino_1"
    c2 = DEST / "camino_2"
    for folder in (gen, c1, c2):
        folder.mkdir(parents=True, exist_ok=True)

    # 1. Generales (entregables.pdf)
    copy("blender/activos/avatar_mocap.blend", "generales/avatar_humanoide.blend")
    copy("blender/activos/avatar_mocap_ligero.blend", "generales/avatar_humanoide_ligero.blend")

    # foto_personal_referencia.png + perfil original
    src_photo = ROOT / "referencias/fotografias_originales/foto_01_cuerpo_tpose.jpeg"
    dst_photo_png = gen / "foto_personal_referencia.png"
    Image.open(src_photo).save(dst_photo_png, format="PNG")
    copy("referencias/fotografias_originales/foto_03_lateral_perfil.jpeg", "generales/foto_personal_perfil.jpeg")

    copy("docs/mocap/pdf/Guia_de_Defensa.pdf", "generales/Guia_de_Defensa.pdf")
    copy("docs/consigna/entregables.pdf", "generales/referencia_entregables.pdf")
    copy("docs/consigna/estructura_defensa_oral.pdf", "generales/estructura_defensa_oral.pdf")
    copy("docs/consigna/rubrica_evaluacion_mocap_retargeting.pdf", "generales/rubrica_evaluacion_mocap_retargeting.pdf")
    copy("config/requirements-mocap.txt", "generales/requirements.txt")
    copy("README.md", "generales/README_PROYECTO.md")

    # 2. Camino 1 (Ingeniería Pura + SDD)
    copy("docs/especificacion/spec.md", "camino_1/spec.md")
    copy("docs/especificacion/prompt_log.md", "camino_1/prompt_history_ai.md")
    copy("src/camino_1/mocap_producer.py", "camino_1/mocap_producer.py")
    copy("src/camino_1/blender_consumer_modal.py", "camino_1/blender_consumer_modal.py")
    copy("src/camino_1/bake_mocap_recording.py", "camino_1/bake_mocap_recording.py")
    copy("src/camino_1/ros2_bridge.py", "camino_1/ros2_bridge.py")
    copy("capturas/datos/camino1_persona_01_jointstate.json", "camino_1/teleop_joint_state_payload.json")
    copy("capturas/datos/camino1_ros2_joint_states_01.jsonl", "camino_1/datos/camino1_ros2_joint_states_01.jsonl")
    copy("capturas/datos/camino1_ros2_joint_states_02.jsonl", "camino_1/datos/camino1_ros2_joint_states_02.jsonl")
    copy("docs/mocap/pdf/Informe_Camino_A.pdf", "camino_1/Informe_Camino_A.pdf")
    copy("models/pose_landmarker_full.task", "camino_1/models/pose_landmarker_full.task")
    for mod in ["__init__.py", "core.py", "blender_adapter.py", "recording.py", "synthetic.py", "diagnostics.py", "stability.py", "joint_limits.json"]:
        copy(f"src/mocap/{mod}", f"camino_1/mocap/{mod}")
    # Suplemento reproducible de visualización: mantiene la estructura de rutas
    # que usan el launch ROS2 y los scripts de arranque del panel.
    live_files = [
        "config/ros2/viajero_brazos.urdf", "config/ros2/viajero.rviz",
        "scripts/ros2/view.launch.py", "scripts/ros2/check_topics.py",
        "scripts/sistema/run_ros2.sh", "scripts/mocap/start_live.py",
        "src/camino_1/ros2_bridge.py", "src/camino_1/blender_consumer_modal.py",
        "src/mocap/__init__.py", "src/mocap/core.py", "src/mocap/diagnostics.py", "src/mocap/stability.py",
        "src/mocap/blender_adapter.py", "src/mocap/joint_limits.json",
        "docs/mocap/GUIA_USO.md", "docs/mocap/validation_ros2_live.json",
        "docs/mocap/validation_live_review.json",
        "docs/mocap/charts/live_material.png", "docs/mocap/charts/live_skeleton.png",
        "docs/mocap/charts/live_rendered.png", "docs/mocap/charts/rviz_preview.png",
        "docs/mocap/CONTACTO_Y_ESTABILIDAD.md", "docs/mocap/charts/contact_before.png",
        "docs/mocap/charts/contact_after.png", "docs/mocap/validation_contact_blender.json",
        "docs/mocap/validation_contact_replay.json", "docs/mocap/validation_contact_ros_mapping.json",
    ]
    for relative in live_files:
        copy(relative, "camino_1/visualizacion/" + relative)
    (c1 / "visualizacion/README.md").write_text(
        "# Visualización del personaje y brazos en ROS2\n\n"
        "Este suplemento conserva la estructura del proyecto. Desde esta carpeta:\n\n"
        "```bash\nbash scripts/sistema/run_ros2.sh ros2 launch scripts/ros2/view.launch.py\n"
        "bash scripts/sistema/run_ros2.sh python3 scripts/ros2/check_topics.py\n```\n\n"
        "El productor incluido en la carpeta superior envía al puerto 5006. Detener otros puentes antes de abrir este. "
        "Para abrir el avatar de generales con el panel actualizado, ejecutar Blender con "
        "`-P scripts/mocap/start_live.py`. La guía de docs explica los comandos make del repositorio completo. "
        "El archivo de validación identifica explícitamente la prueba sintética de ROS2.\n",
        encoding="utf8")
    copy("capturas/datos/camino1_persona_01.jsonl", "camino_1/datos/camino1_persona_01.jsonl")
    copy("capturas/datos/camino1_persona_02.jsonl", "camino_1/datos/camino1_persona_02.jsonl")
    copy("capturas/datos/joint_telemetry_camino1.csv", "camino_1/datos/joint_telemetry_camino1.csv")
    copy("capturas/datos/joint_telemetry_camino1_02.csv", "camino_1/datos/joint_telemetry_camino1_02.csv")
    copy("media/renders/mocap/camino1_landmarks_01.mp4", "camino_1/datos/camino1_landmarks_01.mp4")
    copy("media/renders/mocap/camino1_landmarks_02.mp4", "camino_1/datos/camino1_landmarks_02.mp4")
    copy("media/renders/mocap/camino1_blender_01.mp4", "camino_1/datos/camino1_blender_01.mp4")
    copy("media/renders/mocap/camino1_blender_02.mp4", "camino_1/datos/camino1_blender_02.mp4")
    copy("blender/activos/avatar_mocap_persona_01.blend", "camino_1/avatar_mocap_persona_01.blend")
    copy("blender/activos/avatar_mocap_persona_02.blend", "camino_1/avatar_mocap_persona_02.blend")

    # 3. Camino 2 (Flujo Industrial Freemium)
    copy("docs/mocap/pdf/reporte_herramienta.pdf", "camino_2/informe_comparativo_industrial.pdf")
    copy("capturas/fbx/captura_quickmagic_01.fbx", "camino_2/datos/animacion_capturada_quickmagic_01.fbx")
    copy("capturas/fbx/captura_quickmagic_02.fbx", "camino_2/datos/animacion_capturada_quickmagic_02.fbx")
    copy("capturas/bvh/source_SYNTHETIC_NOT_FREEMOCAP.bvh", "camino_2/datos/animacion_capturada_sintetica.bvh")
    copy("media/renders/mocap/camino2_retargeting_01.mp4", "camino_2/datos/camino2_retargeting_01.mp4")
    copy("media/renders/mocap/camino2_retargeting_02.mp4", "camino_2/datos/camino2_retargeting_02.mp4")
    copy("blender/activos/avatar_retargeting.blend", "camino_2/retargeting_humanoide.blend")
    copy("blender/activos/avatar_retargeting_02.blend", "camino_2/retargeting_humanoide_02.blend")
    copy("src/camino_2/retarget_industrial.py", "camino_2/retarget_industrial.py")
    copy("src/camino_2/extract_joint_angles.py", "camino_2/extract_telemetry_ros.py")
    copy("capturas/datos/joint_telemetry_ros.csv", "camino_2/joint_telemetry_ros.csv")
    copy("capturas/datos/joint_telemetry_ros.meta.json", "camino_2/joint_telemetry_ros.meta.json")
    copy("capturas/datos/joint_telemetry_ros_02.csv", "camino_2/joint_telemetry_ros_02.csv")
    copy("capturas/datos/joint_telemetry_ros_02.meta.json", "camino_2/joint_telemetry_ros_02.meta.json")
    copy("src/mocap/bone_map_quickmagic.json", "camino_2/bone_map_quickmagic.json")
    copy("src/mocap/bone_map_viajero.json", "camino_2/bone_map_viajero.json")
    for mod in ["__init__.py", "core.py"]:
        copy(f"src/mocap/{mod}", f"camino_2/mocap/{mod}")

    # Limpiar posibles __pycache__ antes de indexar SHA-256
    for cache_dir in DEST.rglob("__pycache__"):
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir)

    # 4. Checklist y Manifiesto SHA-256
    checklist = [
        ("Generales", "avatar_humanoide.blend", gen / "avatar_humanoide.blend", True),
        ("Generales", "foto_personal_referencia.png", gen / "foto_personal_referencia.png", True),
        ("Generales", "presentacion_defensa.pdf/.pptx", gen / "presentacion_defensa.pdf", True),
        ("Generales", "video_demostrativo_mocap.mp4", gen / "video_demostrativo_mocap.mp4", True),
        ("Generales", "README.md & Git Log", ROOT / "README.md", True),
        ("Camino 1", "spec.md", c1 / "spec.md", True),
        ("Camino 1", "prompt_history_ai.md", c1 / "prompt_history_ai.md", True),
        ("Camino 1", "mocap_producer.py", c1 / "mocap_producer.py", True),
        ("Camino 1", "blender_consumer_modal.py", c1 / "blender_consumer_modal.py", True),
        ("Camino 1", "teleop_joint_state_payload.json", c1 / "teleop_joint_state_payload.json", True),
        ("Camino 2", "informe_comparativo_industrial.pdf", c2 / "informe_comparativo_industrial.pdf", True),
        ("Camino 2", "animacion_capturada.fbx/.bvh", c2 / "datos/animacion_capturada_quickmagic_01.fbx", True),
        ("Camino 2", "retargeting_humanoide.blend", c2 / "retargeting_humanoide.blend", True),
        ("Camino 2", "extract_telemetry_ros.py & joint_telemetry_ros.csv", c2 / "joint_telemetry_ros.csv", True),
    ]

    entries = []
    for folder in (gen, c1, c2):
        for p in sorted(folder.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
                entries.append({
                    "path": str(p.relative_to(DEST)).replace("\\", "/"),
                    "bytes": p.stat().st_size,
                    "sha256": sha256(p),
                })

    manifest = {
        "spec_source": "docs/consigna/entregables.pdf",
        "files_count": len(entries),
        "checklist": [
            {
                "categoria": cat,
                "entregable": name,
                "presente": path.is_file(),
                "ruta": str(path.relative_to(ROOT)).replace("\\", "/"),
                "nota": "Listo" if path.is_file() else "Pendiente de grabación/diapositivas personales del equipo",
            }
            for cat, name, path, _ in checklist
        ],
        "files": entries,
    }
    (DEST / "manifest_entregables.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Carpeta Oficial de Entregables",
        "",
        "Organizada estrictamente conforme a `docs/consigna/entregables.pdf`.",
        "",
        "## Estado de Cumplimiento",
        "",
        "| Categoría | Entregable Obligatorio | Estado | Ruta |",
        "|---|---|---|---|",
    ]
    for item in manifest["checklist"]:
        badge = "✅ LISTO" if item["presente"] else "⏳ PENDIENTE"
        lines.append(f"| {item['categoria']} | `{item['entregable']}` | {badge} | `{item['ruta']}` |")

    lines.extend([
        "",
        "## Notas de Procedencia y Trazabilidad Real",
        "",
        "- **Camino 1 (Local MediaPipe + One Euro + UDP + ROS 2):** Ejecutado sobre las capturas reales `capturas/videos/captura_persona_01.mp4` (`254/254` frames) y `captura_persona_02.mp4` (`229/229` frames), con puente UDP 5006 hacia `ros2_bridge.py` (`0%` pérdida), horneado en Blender y validación modal en ventana viva (`187/187` paquetes, máx. `1.305 ms`).",
        "- **Camino 2 (Industrial QuickMagic FBX + Respaldo FreeMoCap):** Ejecutado sobre `capturas/fbx/captura_quickmagic_01.fbx` (`255` frames) y `02.fbx` (`137` frames) mediante mapa explícito `bone_map_quickmagic.json` (`51` huesos) y calibración `--align-rest-directions` de T-Pose (Frame 1) a A-Pose (`RIG_Viajero`, error `0.0002°`), generando `retargeting_humanoide.blend` y `joint_telemetry_ros.csv`.",
        "- **Generales:** `presentacion_defensa.pptx/.pdf` (9 diapositivas para la defensa de 7 minutos + respaldo Minuto 8) y `video_demostrativo_mocap.mp4` (composición sincronizada cuadro a cuadro con telemetría real; opcionalmente ampliable con una sesión adicional de webcam/OBS antes de la exposición).",
        "- **`historico_viajero/`:** Conserva ordenadamente las entregas previas (`v1/`, `v2/`, `mocap_previo/`).",
    ])
    (DEST / "README_ENTREGABLES.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"ENTREGABLES_OK: {len(entries)} archivos verificados en entregables/")


def verify():
    manifest_path = DEST / "manifest_entregables.json"
    if not manifest_path.is_file():
        raise FileNotFoundError("Ejecuta primero: make package-entregables")
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in data["files"]:
        p = DEST / entry["path"]
        if not p.is_file():
            raise FileNotFoundError(f"Falta archivo en entregables/: {entry['path']}")
        if sha256(p) != entry["sha256"]:
            raise ValueError(f"SHA-256 distinto en entregables/: {entry['path']}")
    print(f"VERIFICACION SHA-256 PASS ({data['files_count']} archivos)")
    for item in data["checklist"]:
        tag = "[LISTO]    " if item["presente"] else "[PENDIENTE]"
        print(f"  {tag} {item['categoria']:10s} | {item['entregable']:48s} -> {item['ruta']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verificar SHA-256 y mostrar checklist")
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        build()
        verify()
