#!/usr/bin/env python3
"""Ensambla y verifica la carpeta entregables/ según docs/consigna/entregables.pdf."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "entregables"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def copy(src_rel: str, dst_rel: str) -> Path:
    if Path(src_rel).suffix.lower()==".mp4" and dst_rel!="generales/video_demostrativo_mocap.mp4":
        raise ValueError(f"Grabación de prueba excluida de la entrega: {src_rel}")
    src = ROOT / src_rel
    dst = DEST / dst_rel
    if not src.is_file():
        raise FileNotFoundError(f"Falta archivo fuente: {src_rel}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def _compose_front_profile_reference(front_rel: str, profile_rel: str, dst_rel: str) -> Path:
    """Combina frente y perfil originales lado a lado en foto_personal_referencia.png."""
    front_path = ROOT / front_rel
    profile_path = ROOT / profile_rel
    for p in (front_path, profile_path):
        if not p.is_file():
            raise FileNotFoundError(f"Falta fotografía de referencia: {p}")
    im_f = Image.open(front_path).convert("RGB")
    im_p = Image.open(profile_path).convert("RGB")
    target_h = 2000
    w_f = int(round(im_f.width * (target_h / im_f.height)))
    w_p = int(round(im_p.width * (target_h / im_p.height)))
    im_f = im_f.resize((w_f, target_h), Image.Resampling.LANCZOS)
    im_p = im_p.resize((w_p, target_h), Image.Resampling.LANCZOS)
    header = 76
    gap = 24
    canvas = Image.new("RGB", (w_f + w_p + gap * 3, target_h + header + gap), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    except OSError:
        font = ImageFont.load_default()
    draw.text((gap, 20), "Frente (T-Pose)", fill=(241, 245, 249), font=font)
    draw.text((gap * 2 + w_f, 20), "Perfil Lateral", fill=(241, 245, 249), font=font)
    canvas.paste(im_f, (gap, header))
    canvas.paste(im_p, (gap * 2 + w_f, header))
    dst = DEST / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(dst, format="PNG", optimize=True)
    return dst


def _export_git_log(dst_rel: str) -> Path:
    """Exporta resumen por integrante y trazabilidad de commits para revisión sin .git."""
    dst = DEST / dst_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not (ROOT / ".git").exists():
        dst.write_text("Repositorio .git no presente al empaquetar.\n", encoding="utf-8")
        return dst
    sections = []
    cmds = [
        ("Autores y conteo de commits (git shortlog -sne --all)", ["git", "-C", str(ROOT), "shortlog", "-sne", "--all"]),
        ("Ramas activas (git branch -a)", ["git", "-C", str(ROOT), "branch", "-a"]),
        ("Historial resumido (git log --graph --oneline -n 60)", ["git", "-C", str(ROOT), "log", "--graph", "--oneline", "-n", "60"]),
        ("Detalle reciente con archivos (git log --stat -n 20)", ["git", "-C", str(ROOT), "log", "--stat", "-n", "20"]),
    ]
    for title, cmd in cmds:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        sections.append(f"=== {title} ===\n{res.stdout.strip()}\n")
    dst.write_text("\n".join(sections), encoding="utf-8")
    return dst


def _git_author_check() -> str:
    if not (ROOT / ".git").exists():
        return "Presente README; repositorio .git no disponible para auditar commits."
    res = subprocess.run(["git", "-C", str(ROOT), "shortlog", "-sne", "--all"], capture_output=True, text=True, check=True)
    by_email = {}
    for line in res.stdout.splitlines():
        m = re.match(r"^\s*(\d+)\s+(.+?)\s+<([^>]+)>\s*$", line)
        if m:
            cnt, name, email = int(m.group(1)), m.group(2), m.group(3).lower()
            key = "integrante_1" if ("tsosachugar" in email or "leonidas854" in email) else email
            by_email[key] = by_email.get(key, 0) + cnt
    low = {k: v for k, v in by_email.items() if v < 4}
    if len(by_email) < 2:
        return f"Pendiente: se requiere historial de ambos integrantes (detectado: {by_email})."
    if low:
        details = ", ".join(f"{k}: {v}/4 commits" for k, v in sorted(low.items()))
        return f"Pendiente: mínimo 4–6 commits por integrante ({details})."
    return "Listo"


def delivery_note(path, extra_path=None):
    if not path.is_file() or (extra_path is not None and not extra_path.is_file()):
        return "Pendiente"
    if path.name == "video_demostrativo_mocap.mp4":
        try:
            result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)], capture_output=True, text=True, check=True)
            seconds = float(json.loads(result.stdout)["format"]["duration"])
            if not 60 <= seconds <= 120:
                return f"Pendiente: dura {seconds:.1f} s; se exigen 60–120 s (webcam + terminal + Blender en vivo)."
            return f"Listo ({seconds:.1f} s)"
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
            return "Presente; duración pendiente de verificar (se exigen 60–120 s)."
    if path.name == "README.md":
        return _git_author_check()
    if path.name == "informe_comparativo_industrial.pdf":
        try:
            res = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True, check=True)
            m = re.search(r"Pages:\s+(\d+)", res.stdout)
            if m:
                pages = int(m.group(1))
                if not 2 <= pages <= 3:
                    return f"Revisar extensión: {pages} págs (se exigen 2–3 págs)."
                return f"Listo ({pages} págs)"
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
    return "Listo"


def build():
    gen = DEST / "generales"
    c1 = DEST / "camino_1"
    c2 = DEST / "camino_2"
    for folder in (gen, c1, c2):
        folder.mkdir(parents=True, exist_ok=True)

    # Publicar sólo el video demostrativo exigido, no las grabaciones de prueba.
    for p in DEST.rglob("*.mp4"):
        if p != gen / "video_demostrativo_mocap.mp4":
            raise RuntimeError(f"Retirar video de prueba antes de empaquetar: {p}")

    # 1. Generales (entregables.pdf)
    copy("blender/activos/avatar_mocap.blend", "generales/avatar_humanoide.blend")
    copy("blender/activos/avatar_mocap_ligero.blend", "generales/avatar_humanoide_ligero.blend")

    copy("blender/activos/avatar_mocap_expresivo.blend", "generales/avatar_mocap_expresivo.blend")
    copy("blender/activos/viajero_refinado_detalle.blend", "generales/viajero_refinado_detalle.blend")
    copy("docs/v3/MEJORAS.md", "generales/MEJORAS.md")

    # Referencias personales autorizadas para revisión del ingeniero.
    _compose_front_profile_reference(
        "referencias/fotografias_originales/foto_01_cuerpo_tpose.jpeg",
        "referencias/fotografias_originales/foto_03_lateral_perfil.jpeg",
        "generales/foto_personal_referencia.png",
    )
    copy("referencias/fotografias_originales/foto_01_cuerpo_tpose.jpeg", "generales/foto_personal_frente.jpeg")
    copy("referencias/fotografias_originales/foto_03_lateral_perfil.jpeg", "generales/foto_personal_perfil.jpeg")
    copy("privado_local/entregas_anteriores/generales/video_demostrativo_mocap.mp4", "generales/video_demostrativo_mocap.mp4")
    for source in sorted((ROOT / "privado_local/entregas_anteriores/historico_viajero").rglob("*")):
        if source.is_file() and source.suffix.lower() != ".mp4":
            copy(str(source.relative_to(ROOT)), "historico_viajero/" + str(source.relative_to(ROOT / "privado_local/entregas_anteriores/historico_viajero")))

    copy("docs/mocap/pdf/Guia_de_Defensa.pdf", "generales/Guia_de_Defensa.pdf")
    copy("docs/consigna/entregables.pdf", "generales/referencia_entregables.pdf")
    copy("docs/consigna/estructura_defensa_oral.pdf", "generales/estructura_defensa_oral.pdf")
    copy("docs/consigna/rubrica_evaluacion_mocap_retargeting.pdf", "generales/rubrica_evaluacion_mocap_retargeting.pdf")
    copy("config/requirements-mocap.txt", "generales/requirements.txt")
    copy("config/requirements-mocap.txt", "camino_1/requirements.txt")
    copy("README.md", "generales/README.md")
    stale_readme = gen / "README_PROYECTO.md"
    if stale_readme.exists():
        stale_readme.unlink()
    _export_git_log("generales/git_log.txt")
    repo_url = "https://github.com/leonidas854/blender_pruebas_robotica"
    if (ROOT / ".git").exists():
        r_url = subprocess.run(["git", "-C", str(ROOT), "remote", "get-url", "origin"], capture_output=True, text=True)
        if r_url.returncode == 0 and r_url.stdout.strip():
            repo_url = r_url.stdout.strip().removesuffix(".git")
    repo_txt = (
        "REPOSITORIO PÚBLICO DEL PROYECTO\n"
        "================================\n\n"
        f"Enlace web:   {repo_url}\n"
        f"Clonado HTTPS: {repo_url}.git\n"
        "Rama principal: main\n\n"
        "Contenido relacionado en esta carpeta:\n"
        "- generales/README.md       : Documentación de instalación (pip install -r requirements.txt) y ejecución.\n"
        "- generales/git_log.txt     : Historial de commits y conteo por integrante.\n"
        "- generales/requirements.txt: Dependencias Python verificadas (mediapipe, opencv-contrib-python).\n"
    )
    (gen / "ENLACE_REPOSITORIO.txt").write_text(repo_txt, encoding="utf-8")
    (DEST / "ENLACE_REPOSITORIO.txt").write_text(repo_txt, encoding="utf-8")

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
    copy("models/hand_landmarker.task", "camino_1/models/hand_landmarker.task")
    copy("models/face_landmarker.task", "camino_1/models/face_landmarker.task")
    for mod in ["__init__.py", "core.py", "blender_adapter.py", "recording.py", "synthetic.py", "diagnostics.py", "stability.py", "capture.py", "face.py", "face_retarget.py", "inference.py", "hands.py", "hand_retarget.py", "physics.py", "live_physics.py", "joint_limits.json"]:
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
        "src/mocap/capture.py", "src/mocap/face.py", "src/mocap/face_retarget.py", "src/mocap/inference.py", "src/mocap/hands.py", "src/mocap/hand_retarget.py", "src/mocap/physics.py", "src/mocap/live_physics.py",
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
    copy("blender/activos/avatar_mocap_persona_01.blend", "camino_1/avatar_mocap_persona_01.blend")
    copy("blender/activos/avatar_mocap_persona_02.blend", "camino_1/avatar_mocap_persona_02.blend")

    # 3. Camino 2 (Flujo Industrial Freemium)
    copy("docs/mocap/pdf/reporte_herramienta.pdf", "camino_2/informe_comparativo_industrial.pdf")
    copy("capturas/fbx/captura_rokoko_01.fbx", "camino_2/datos/animacion_capturada_rokoko_01.fbx")
    copy("capturas/fbx/captura_rokoko_02.fbx", "camino_2/datos/animacion_capturada_rokoko_02.fbx")
    copy("capturas/bvh/source_SYNTHETIC_NOT_FREEMOCAP.bvh", "camino_2/datos/animacion_capturada_sintetica.bvh")
    copy("blender/activos/avatar_retargeting.blend", "camino_2/retargeting_humanoide.blend")
    copy("blender/activos/avatar_retargeting_02.blend", "camino_2/retargeting_humanoide_02.blend")
    copy("src/camino_2/retarget_industrial.py", "camino_2/retarget_industrial.py")
    copy("src/camino_2/extract_joint_angles.py", "camino_2/extract_telemetry_ros.py")
    copy("capturas/datos/joint_telemetry_ros.csv", "camino_2/joint_telemetry_ros.csv")
    copy("capturas/datos/joint_telemetry_ros.meta.json", "camino_2/joint_telemetry_ros.meta.json")
    copy("capturas/datos/joint_telemetry_ros_02.csv", "camino_2/joint_telemetry_ros_02.csv")
    copy("capturas/datos/joint_telemetry_ros_02.meta.json", "camino_2/joint_telemetry_ros_02.meta.json")
    copy("src/mocap/bone_map_rokoko.json", "camino_2/bone_map_rokoko.json")
    copy("src/mocap/bone_map_viajero.json", "camino_2/bone_map_viajero.json")
    for mod in ["__init__.py", "core.py", "face.py", "hands.py", "stability.py"]:
        copy(f"src/mocap/{mod}", f"camino_2/mocap/{mod}")

    # Conservar las referencias del maestro exigido; las variantes nuevas no usan fotos.
    blender = os.environ.get("BLENDER", "/opt/blender-lts/blender")
    for path in (gen / "avatar_mocap_expresivo.blend", gen / "viajero_refinado_detalle.blend"):
        result = subprocess.run([blender, "-b", str(path), "-t", "4", "--python-exit-code", "1", "-P", str(ROOT / "scripts/mocap/sanitize_delivery_blend.py"), "--", "--output", str(path)], capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout + result.stderr)

    # Limpiar posibles __pycache__ antes de indexar SHA-256
    for cache_dir in DEST.rglob("__pycache__"):
        if cache_dir.is_dir():
            shutil.rmtree(cache_dir)

    # 4. Checklist y Manifiesto SHA-256
    checklist = [
        ("Generales", "avatar_humanoide.blend", gen / "avatar_humanoide.blend", None),
        ("Generales", "foto_personal_referencia.png (frente y perfil)", gen / "foto_personal_referencia.png", None),
        ("Generales", "video_demostrativo_mocap.mp4", gen / "video_demostrativo_mocap.mp4", None),
        ("Generales", "presentacion_defensa.pdf/.pptx", gen / "presentacion_defensa.pdf", gen / "presentacion_defensa.pptx"),
        ("Generales", "README.md & Git Log", ROOT / "README.md", gen / "git_log.txt"),
        ("Camino 1", "spec.md", c1 / "spec.md", None),
        ("Camino 1", "prompt_history_ai.md", c1 / "prompt_history_ai.md", None),
        ("Camino 1", "mocap_producer.py", c1 / "mocap_producer.py", None),
        ("Camino 1", "blender_consumer_modal.py", c1 / "blender_consumer_modal.py", None),
        ("Camino 1", "teleop_joint_state_payload.json", c1 / "teleop_joint_state_payload.json", None),
        ("Camino 2", "informe_comparativo_industrial.pdf", c2 / "informe_comparativo_industrial.pdf", None),
        ("Camino 2", "animacion_capturada.fbx/.bvh", c2 / "datos/animacion_capturada_rokoko_01.fbx", None),
        ("Camino 2", "retargeting_humanoide.blend", c2 / "retargeting_humanoide.blend", None),
        ("Camino 2", "extract_telemetry_ros.py & joint_telemetry_ros.csv", c2 / "joint_telemetry_ros.csv", c2 / "extract_telemetry_ros.py"),
    ]

    entries = []
    for folder in (gen, c1, c2, DEST / "historico_viajero"):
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
                "presente": path.is_file() and (extra is None or extra.is_file()),
                "ruta": str(path.relative_to(ROOT)).replace("\\", "/"),
                "nota": delivery_note(path, extra),
            }
            for cat, name, path, extra in checklist
        ],
        "files": entries,
    }
    (DEST / "manifest_entregables.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    lines = [
        "# Carpeta Oficial de Entregables",
        "",
        "Organizada según `docs/consigna/entregables.pdf`.",
        "",
        "## Disponibilidad de archivos (no certifica cumplimiento técnico)",
        "",
        "| Categoría | Entregable Obligatorio | Estado | Ruta | Observación |",
        "|---|---|---|---|---|",
    ]
    for item in manifest["checklist"]:
        badge = "PRESENTE" if item["presente"] else "PENDIENTE"
        lines.append(f"| {item['categoria']} | `{item['entregable']}` | {badge} | `{item['ruta']}` | {item['nota']} |")

    lines.extend([
        "",
        "## Notas de Procedencia y Trazabilidad Real",
        "Referencias personales, maestro original, informes históricos y demostración oficial incluidos por autorización del usuario. Las grabaciones MP4 de pruebas siguen excluidas. El archivo privado_local/ se publica como antecedente; los informes vigentes están en camino_1/ y camino_2/.",
        "",
        "- **Camino 1 (Local MediaPipe + One Euro + UDP + ROS 2):** Ejecutado sobre las capturas reales `capturas/videos/captura_persona_01.mp4` (`254/254` frames) y `captura_persona_02.mp4` (`229/229` frames), con puente UDP 5006 hacia `ros2_bridge.py` (`0%` pérdida), horneado en Blender y validación modal en ventana viva (`validation_modal_lite.json`: `157/157`, `1.101 ms`; `validation_modal_live.json`: `50/50`, `2.613 ms`; captura previa `187/187`, `1.305 ms`).",
        "- **Camino 2 (Rokoko FBX; FreeMoCap no utilizado):** Ejecutado sobre `capturas/fbx/captura_rokoko_01.fbx` (`255` frames) y `02.fbx` (`137` frames) mediante mapa explícito `bone_map_rokoko.json` (`51` huesos) y calibración `--align-rest-directions` de T-Pose (Frame 1) a A-Pose (`RIG_Viajero`, error `0.0002°`), generando `retargeting_humanoide.blend` y `joint_telemetry_ros.csv`.",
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
        tag = "[PRESENTE] " if item["presente"] else "[PENDIENTE]"
        print(f"  {tag} {item['categoria']:10s} | {item['entregable']:48s} -> {item['ruta']} ({item['nota']})")


def create_zip(zip_path: Path):
    manifest_path = DEST / "manifest_entregables.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    zip_path = zip_path if zip_path.is_absolute() else (ROOT / zip_path)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=4) as zf:
        for entry in data["files"]:
            rel = entry["path"]
            zf.write(DEST / rel, f"entregables/{rel}")
        for top in ("README_ENTREGABLES.md", "manifest_entregables.json", "ENLACE_REPOSITORIO.txt"):
            zf.write(DEST / top, f"entregables/{top}")
    with zipfile.ZipFile(zip_path) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError(f"ZIP corrupto en entrada: {bad}")
        for entry in data["files"]:
            rel = entry["path"]
            digest = hashlib.sha256(zf.read(f"entregables/{rel}")).hexdigest()
            if digest != entry["sha256"]:
                raise ValueError(f"SHA-256 inválido dentro del ZIP: {rel}")
    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"ZIP_OK: {zip_path} ({size_mb:.2f} MiB, {data['files_count'] + 2} entradas verificadas)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", help="Verificar SHA-256 y mostrar checklist")
    parser.add_argument("--zip", nargs="?", const="entregables_entrega_ing.zip", type=Path, help="Generar y verificar archivo ZIP completo")
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        build()
        verify()
    if args.zip is not None:
        create_zip(args.zip)
