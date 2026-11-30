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
    copy("capturas/datos/ros2_joint_states_sample.json", "camino_1/teleop_joint_state_payload.json")
    copy("docs/mocap/pdf/Informe_Camino_A.pdf", "camino_1/Informe_Camino_A.pdf")
    copy("models/pose_landmarker_full.task", "camino_1/models/pose_landmarker_full.task")
    for mod in ["__init__.py", "core.py", "blender_adapter.py", "recording.py", "synthetic.py", "joint_limits.json"]:
        copy(f"src/mocap/{mod}", f"camino_1/mocap/{mod}")
    copy("media/renders/mocap/ensayo_sintetico_A.mp4", "camino_1/datos/ensayo_sintetico_A.mp4")
    copy("capturas/datos/synthetic_landmarks.jsonl", "camino_1/datos/synthetic_landmarks.jsonl")

    # 3. Camino 2 (Flujo Industrial Freemium)
    copy("docs/mocap/pdf/reporte_herramienta.pdf", "camino_2/informe_comparativo_industrial.pdf")
    copy("capturas/fbx/captura_quickmagic_01.fbx", "camino_2/datos/animacion_capturada_quickmagic_01.fbx")
    copy("capturas/fbx/captura_quickmagic_02.fbx", "camino_2/datos/animacion_capturada_quickmagic_02.fbx")
    copy("capturas/bvh/source_SYNTHETIC_NOT_FREEMOCAP.bvh", "camino_2/datos/animacion_capturada_sintetica.bvh")
    copy("blender/activos/avatar_retargeting.blend", "camino_2/retargeting_humanoide.blend")
    copy("src/camino_2/retarget_industrial.py", "camino_2/retarget_industrial.py")
    copy("src/camino_2/extract_joint_angles.py", "camino_2/extract_telemetry_ros.py")
    copy("capturas/datos/joint_telemetry_ros.csv", "camino_2/joint_telemetry_ros.csv")
    copy("capturas/datos/joint_telemetry_ros.meta.json", "camino_2/joint_telemetry_ros.meta.json")
    copy("src/mocap/bone_map_viajero.json", "camino_2/bone_map_viajero.json")
    for mod in ["__init__.py", "core.py"]:
        copy(f"src/mocap/{mod}", f"camino_2/mocap/{mod}")

    # 4. Checklist y Manifiesto SHA-256
    checklist = [
        ("Generales", "avatar_humanoide.blend", gen / "avatar_humanoide.blend", True),
        ("Generales", "foto_personal_referencia.png", gen / "foto_personal_referencia.png", True),
        ("Generales", "presentacion_defensa.pdf/.pptx", gen / "presentacion_defensa.pdf", False),
        ("Generales", "video_demostrativo_mocap.mp4", gen / "video_demostrativo_mocap.mp4", False),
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
            if p.is_file():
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
        "## Notas de Procedencia y Pendientes Reales",
        "",
        "- Los videos personales crudos (`capturas/videos/captura_persona_01.mp4`, `captura_persona_02.mp4`) y las capturas QuickMagic (`capturas/fbx/captura_quickmagic_01.fbx`, `02.fbx`) ya están clasificados en `capturas/`.",
        "- `camino_2/retargeting_humanoide.blend` y `camino_2/joint_telemetry_ros.csv` aún conservan el ensayo sintético documentado mientras no se ejecute `make retarget-fbx` sobre los FBX nuevos de `capturas/fbx/`.",
        "- `generales/video_demostrativo_mocap.mp4` requiere grabación en pantalla dividida (cámara + terminal + Blender en vivo) y `generales/presentacion_defensa.pdf` corresponde a las diapositivas de 7 minutos (`docs/consigna/estructura_defensa_oral.pdf`).",
        "- `historico_viajero/` conserva de forma ordenada los entregables previos (`v1/`, `v2/`, `mocap_previo/`).",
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
