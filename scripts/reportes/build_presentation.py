"""Genera presentacion_defensa.pptx/.pdf alineada a docs/consigna/estructura_defensa_oral.pdf."""
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/reportes')]
import generate_charts

OUT_DIR = ROOT / 'entregables/generales'
CHARTS_DIR = ROOT / 'docs/mocap/charts'
RENDERS_DIR = ROOT / 'media/renders/mocap'

NAVY = RGBColor(0x0F, 0x17, 0x2A)
DARK_SLATE = RGBColor(0x1E, 0x29, 0x3B)
TEXT = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
CYAN = RGBColor(0x02, 0x84, 0xC7)
ORANGE = RGBColor(0xEA, 0x58, 0x0C)
GREEN = RGBColor(0x05, 0x96, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BG_LIGHT = RGBColor(0xF8, 0xFA, 0xFC)
BORDER = RGBColor(0xCB, 0xD5, 0xE1)


def _new_slide(prs, bg_color=BG_LIGHT):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = bg_color
    return slide


def _add_header(slide, kicker, title, accent=CYAN, page_num=None):
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.22), Inches(11.6), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = kicker.upper()
    r0.font.name = 'DejaVu Sans'
    r0.font.size = Pt(10.5)
    r0.font.bold = True
    r0.font.color.rgb = accent

    p1 = tf.add_paragraph()
    p1.space_before = Pt(2)
    r1 = p1.add_run()
    r1.text = title
    r1.font.name = 'DejaVu Sans'
    r1.font.size = Pt(19.5)
    r1.font.bold = True
    r1.font.color.rgb = NAVY

    if page_num is not None:
        ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.23), Inches(0.28))
        ftf = ft.text_frame
        fp = ftf.paragraphs[0]
        fr = fp.add_run()
        fr.text = f'Gemelo Digital Viajero entre Épocas · Defensa Oral (7 min) · Diapositiva {page_num}'
        fr.font.name = 'DejaVu Sans'
        fr.font.size = Pt(9.5)
        fr.font.color.rgb = MUTED


def _add_card(slide, left, top, width, height, title, lines, accent=CYAN, fill_rgb=WHITE, title_size=13, body_size=11):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.adjustments[0] = 0.03
    card.fill.solid()
    card.fill.fore_color.rgb = fill_rgb
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.08), Inches(0.07), Inches(height - 0.16))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.18), Inches(top + 0.10), Inches(width - 0.28), Inches(height - 0.20))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = title
    r0.font.name = 'DejaVu Sans'
    r0.font.size = Pt(title_size)
    r0.font.bold = True
    r0.font.color.rgb = NAVY

    for line in lines:
        p = tf.add_paragraph()
        p.space_before = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.name = 'DejaVu Sans'
        r.font.size = Pt(body_size)
        r.font.color.rgb = TEXT
    return card


def _add_picture_fit(slide, img_path: Path, left, top, max_w, max_h):
    with PILImage.open(img_path) as im:
        w, h = im.size
    scale = min(max_w / w, max_h / h)
    dw, dh = w * scale, h * scale
    x = left + (max_w - dw) / 2.0
    y = top + (max_h - dh) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), Inches(dw), Inches(dh))


def _add_table(slide, left, top, width, height, rows, col_fracs, header_rgb=NAVY, font_size=10):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top), Inches(width), Inches(height))
    tbl = shape.table
    for ci, frac in enumerate(col_fracs):
        tbl.columns[ci].width = Inches(width * frac)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_rgb if ri == 0 else (WHITE if ri % 2 == 1 else BG_LIGHT)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.name = 'DejaVu Sans'
            r.font.size = Pt(font_size)
            r.font.bold = (ri == 0)
            r.font.color.rgb = WHITE if ri == 0 else TEXT
    return shape


def main():
    generate_charts.main()
    m1 = json.loads((ROOT / 'docs/mocap/camino1_persona_01_metrics.json').read_text())
    m2 = json.loads((ROOT / 'docs/mocap/camino1_persona_02_metrics.json').read_text())
    modal = json.loads((ROOT / 'docs/mocap/validation_modal_lite.json').read_text())
    modal_full = json.loads((ROOT / 'docs/mocap/validation_modal_live.json').read_text())
    qm = json.loads((ROOT / 'docs/mocap/validation_camino2_rokoko.json').read_text())

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Cover
    s = _new_slide(prs, NAVY)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.18), Inches(7.5))
    bar.fill.solid(); bar.fill.fore_color.rgb = CYAN; bar.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.7), Inches(0.7), Inches(11.9), Inches(2.2))
    tf = tb.text_frame; tf.word_wrap = True
    p0 = tf.paragraphs[0]; r0 = p0.add_run()
    r0.text = 'PRÁCTICA DE LABORATORIO · ROBÓTICA / BLENDER 5.2 LTS + ROS 2'
    r0.font.name = 'DejaVu Sans'; r0.font.size = Pt(12); r0.font.bold = True; r0.font.color.rgb = RGBColor(0x38, 0xBD, 0xF8)
    p1 = tf.add_paragraph(); p1.space_before = Pt(8); r1 = p1.add_run()
    r1.text = 'Gemelo Digital «Viajero entre Épocas»:\nCaptura Corporal Local (Camino 1) vs Retargeting Industrial (Camino 2)'
    r1.font.name = 'DejaVu Sans'; r1.font.size = Pt(28); r1.font.bold = True; r1.font.color.rgb = WHITE
    p2 = tf.add_paragraph(); p2.space_before = Pt(8); r2 = p2.add_run()
    r2.text = 'MediaPipe Tasks · Filtro One Euro · UDP No Bloqueante · Rokoko FBX (T-Pose ↔ A-Pose) · Telemetría ROS 2 REP-103'
    r2.font.name = 'DejaVu Sans'; r2.font.size = Pt(13); r2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)
    _add_picture_fit(s, CHARTS_DIR / 'visual_evidence_strip.png', 0.7, 3.05, 11.9, 3.9)

    # Slide 2: Min 1 - Avatar & Rig Topology
    s = _new_slide(prs)
    _add_header(s, 'Minuto 1 (0:00 – 1:00) · Avatar Humanoide y Anatomía Cerrada', 'Malla Cerrada, Identidad Fotográfica y Mapa Articular (57 Huesos)', CYAN, 2)
    _add_picture_fit(s, RENDERS_DIR / 'avatar_reposo.png', 0.55, 1.25, 2.25, 4.1)
    _add_picture_fit(s, RENDERS_DIR / 'rostro_fotografico.png', 2.9, 1.25, 2.25, 4.1)
    _add_picture_fit(s, RENDERS_DIR / 'anatomia_wire.png', 5.25, 1.25, 2.4, 2.3)
    _add_card(s, 5.25, 3.65, 2.4, 1.72, 'Control QA Topología', [
        '• 227 722 v / 227 724 f',
        '• 1 componente cerrada',
        '• 0 abiertos / non-manifold',
        '• 1 097 092 tris con ropa',
    ], CYAN, WHITE, 12, 9.8)
    _add_table(s, 7.85, 1.25, 4.95, 4.1, [
        ['Cadena Rig Viajero', 'Mapeo / Uso', 'Estado'],
        ['pelvis, spine, chest, neck, head', 'Eje vertebral + marco torso', '5 huesos'],
        ['clavicle, upper_arm, forearm, hand (.L/.R)', 'Brazos y orientación global→local', '8 huesos'],
        ['thumb/index/middle/ring/pinky (.01-.03)', 'Dedos completos en Camino 2', '30 huesos'],
        ['thigh, shin, foot, toe (.L/.R)', 'Miembros inferiores + rodillas', '8 huesos'],
        ['eye/cloth/bag/root', 'Accesorios y raíz fija origen', '6 huesos'],
    ], [0.42, 0.38, 0.20], NAVY, 10)
    _add_card(s, 0.55, 5.55, 12.25, 1.35, 'Decisión clave de ingeniería del avatar', [
        '• Escenas originales (viajero_v1_final.blend y viajero_v2_esculpido.blend) preservadas sin modificar; las pruebas y entregas corren en copias dedicadas.',
        '• Todos los pesos normalizados (sin NaN); longitud ósea inmutable bajo deformación (deriva máxima medida 1.49e-07 m).',
    ], GREEN, WHITE, 12, 10.5)

    # Slide 3: Min 2 - Camino 1 Real Pipeline
    s = _new_slide(prs)
    _add_header(s, 'Minuto 2 (1:00 – 2:00) · Camino 1 en Vivo', 'Pipeline Desacoplado: MediaPipe → One Euro → UDP Local', CYAN, 3)
    _add_picture_fit(s, CHARTS_DIR / 'visual_evidence_strip.png', 0.55, 1.2, 7.55, 3.55)
    _add_card(s, 8.25, 1.2, 4.55, 1.7, 'Mediciones verificadas', [
        f"• captura_persona_01.mp4: {m1['tracked']}/{m1['frames']} f ({m1['mean_producer_ms']:.2f} ms/f)",
        f"• captura_persona_02.mp4: {m2['tracked']}/{m2['frames']} f ({m2['mean_producer_ms']:.2f} ms/f)",
        f"• Modal lite {modal['applied']}/{modal['sent']} ({modal['max_tick_ms']:.3f} ms) · full {modal_full['applied']}/{modal_full['sent']} ({modal_full['max_tick_ms']:.3f} ms)",
    ], GREEN, WHITE, 12, 10.2)
    _add_card(s, 8.25, 3.05, 4.55, 1.7, 'Por qué Proceso Externo + UDP', [
        '• Blender no instala dependencias pesadas ni bloquea su UI durante inferencia MediaPipe.',
        '• Socket UDP localhost setblocking(False) en puertos 5005 (Blender) y 5006 (ROS 2).',
    ], CYAN, WHITE, 12, 10.5)
    _add_table(s, 0.55, 4.95, 12.25, 2.0, [
        ['1. Captura OpenCV', '2. MediaPipe Tasks', '3. Filtro One Euro (core.py)', '4. JSON UDP v1 (<=60 KB)', '5. Blender Modal TIMER'],
        ['Lectura cámara/MP4 sin espejo a 30 fps; salida --annotate-video opcional.',
         '33 pose_world_landmarks en metros relativos a cadera (x,y,z,vis).',
         'Vigente: min_cutoff=1.5 Hz, beta=1.0 (histórico 1.0/0.03); reset >0.5 s; vis>=0.6.',
         'Valida esquema, finite y cuaterniones unitarios antes de enviar.',
         'Drena <=32 pkts o <=4 ms por tick a 30 Hz; retorna PASS_THROUGH.'],
    ], [0.2] * 5, NAVY, 9.5)

    # Slide 4: Min 3 - Math, Occlusion, ROS2
    s = _new_slide(prs)
    _add_header(s, 'Minuto 3 (2:00 – 3:00) · Cinemática Local, Fallos y ROS 2', 'Bases Diestras, Continuidad de Cuaterniones, STALE y JointState', CYAN, 4)
    _add_picture_fit(s, CHARTS_DIR / 'camino1_pipeline_metrics.png', 0.55, 1.25, 7.65, 3.15)
    _add_card(s, 8.35, 1.25, 4.45, 3.15, 'Bases Diestras y Padre Local', [
        '• MediaPipe → Blender: (x, z, -y) [det=+1]',
        '• Blender → ROS 2 (REP-103): (-y, x, z) [det=+1]',
        '• Arco mínimo: normalize([1+dot(a,b), a×b])',
        '• Local en jerarquía de raíz a hojas:',
        '  base = Q_padre * rest[padre]⁻¹ * rest[hueso]',
        '  Q_local = base⁻¹ * Q_deseada (signo q/-q)',
    ], NAVY, WHITE, 12, 10.5)
    _add_card(s, 0.55, 4.6, 6.0, 2.3, 'Robustez ante Oclusión y Pérdida UDP', [
        '• Si visibility < 0.60, el segmento afectado mantiene su última pose válida sin saltar al reposo ni interpolar movimientos no observados.',
        '• Tras 500 ms sin datagramas válidos, el operador entra en estado STALE manteniendo pose estable y liberando puerto/timer al detener (ESC / Stop).',
    ], ORANGE, WHITE, 12, 10.5)
    _add_card(s, 6.75, 4.6, 6.05, 2.3, 'Puente ROS 2 (src/camino_1/ros2_bridge.py)', [
        '• Escucha puerto UDP 5006 y genera sensor_msgs/msg/JointState (8 ejes en viajero_brazos.urdf: pitch, roll, twist y codo bilateral).',
        '• Históricos: 254/254 y 229/229 (0% pérdida) + ROS 2 Humble real verificado (182 msgs).',
        '• Seguridad: límites articulares son didácticos al no existir URDF hardware.',
    ], GREEN, WHITE, 12, 10.2)

    # Slide 5: Min 4 - Camino 2 Rokoko
    s = _new_slide(prs)
    _add_header(s, 'Minuto 4 (3:00 – 4:00) · Camino 2 Industrial (Rokoko FBX)', 'Retargeting Rokoko FBX (51 Huesos) y Respaldo FreeMoCap', ORANGE, 5)
    _add_picture_fit(s, RENDERS_DIR / 'camino2_qm1_f001.png', 0.55, 1.2, 2.3, 4.1)
    _add_picture_fit(s, RENDERS_DIR / 'camino2_qm1_f010.png', 2.95, 1.2, 2.3, 4.1)
    _add_picture_fit(s, RENDERS_DIR / 'camino2_qm1_f040.png', 5.35, 1.2, 2.3, 4.1)
    _add_picture_fit(s, RENDERS_DIR / 'camino2_qm1_f120.png', 7.75, 1.2, 2.3, 4.1)
    _add_card(s, 10.2, 1.2, 2.6, 4.1, 'Capturas FBX Reales', [
        '• captura_rokoko_01.fbx',
        '  255 frames @ 30 fps',
        '  (avatar_retargeting.blend)',
        '',
        '• captura_rokoko_02.fbx',
        '  137 frames @ 30 fps',
        '  (avatar_retargeting_02.blend)',
        '',
        '• Incluye 30 huesos de dedos (Finger1..5) y Spine1..4.',
    ], ORANGE, WHITE, 12, 10)
    _add_card(s, 0.55, 5.5, 12.25, 1.4, 'Flujo Reproducible y Respaldo Local (src/camino_2/retarget_industrial.py)', [
        '• Mapa explícito destino → fuente en src/mocap/bone_map_rokoko.json (51 huesos activos desde Hips/Spine2/Spine4 hasta dedos y pies).',
        '• Además soporta importación BVH/FBX de FreeMoCap (flujo local sin nube ni créditos) mediante los mismos argumentos CLI y Makefile (make retarget-bvh).',
    ], NAVY, WHITE, 12, 10.5)

    # Slide 6: Min 5 - Mathematical Fix T-Pose vs A-Pose
    s = _new_slide(prs)
    _add_header(s, 'Minuto 5 (4:00 – 5:00) · Resolución Matemática T-Pose ↔ A-Pose', 'Hallazgos Reales en Blender 5.2.4 al Integrar Rokoko FBX', ORANGE, 6)
    _add_card(s, 0.55, 1.25, 6.0, 2.75, 'Problema 1: Diferencia de Postura Base (53°)', [
        '• Rokoko FBX inicia en Frame 1 con T-Pose horizontal perfecta: LeftArm = (+1, 0, 0).',
        '• RIG_Viajero fue modelado en A-Pose: upper_arm.L = (+0.602, 0, -0.799).',
        '• Aplicar deltas relativos sin alinear reposo bajaba los brazos -53° extra al pasar de T a A, metiéndolos dentro del torso.',
    ], ORANGE, WHITE, 13, 11)
    _add_card(s, 6.78, 1.25, 6.0, 2.75, 'Problema 2: Stubs Dummy del Importador FBX', [
        '• En Blender FBX sin reorientar, bone.tail - bone.head apunta invertido (LeftArm en -X, LeftThigh en +Z).',
        '• Usar la cola del hueso habría invertido brazos y piernas.',
        '• Solución: medir vector anatómico real de cadena (child.head - bone.head) en Frame 1.',
    ], CYAN, WHITE, 13, 11)
    _add_card(s, 0.55, 4.2, 7.6, 2.7, 'Algoritmo --align-rest-directions (retarget_industrial.py)', [
        '1. Calcular marco corporal global C = body_frame(dst) · body_frame(src, frame=1)⁻¹',
        '2. Obtener vector anatómico de cada hueso de extremidad: v_src = src_child.head - src.head',
        '3. Rotar orientación de reposo al arco mínimo: dir_fix = v_dst.rotation_difference(C · v_src)',
        '4. Aplicar cal_rest[hueso] = Q_obj⁻¹ · dir_fix · Q_obj · rest[hueso] y luego delta por frame.',
    ], NAVY, WHITE, 13, 10.5)
    _add_card(s, 8.35, 4.2, 4.43, 2.7, 'Validación Automática Medida', [
        f"• Error T-Pose Frame 1: L={qm['tpose_frame1_err_deg']['L']}° / R={qm['tpose_frame1_err_deg']['R']}°",
        f"• Descenso Frame 10 Z: L={qm['apose_frame10_dir_z']['L']} / R={qm['apose_frame10_dir_z']['R']}",
        f"• Deriva longitud ósea: {qm['max_bone_length_drift_m']:.2e} m",
        '• Todas las mallas evaluadas finitas (sin colapso)',
    ], GREEN, WHITE, 13, 10.5)

    # Slide 7: Min 6 - Telemetry Comparison
    s = _new_slide(prs)
    _add_header(s, 'Minuto 6 (5:00 – 6:00) · Telemetría Articular Comparativa Real', 'Rango Geométrico (rad / °): Camino 1 vs Camino 2 Rokoko', ORANGE, 7)
    _add_picture_fit(s, CHARTS_DIR / 'telemetry_comparison.png', 0.45, 1.18, 8.2, 5.75)
    _add_table(s, 8.75, 1.2, 4.05, 3.25, [
        ['Métrica CSV', 'Camino 1', 'Camino 2'],
        ['Codo Izq (°)', '13.9° – 89.5°', '0.0° – 139.8°'],
        ['Codo Der (°)', '25.2° – 98.0°', '0.0° – 143.1°'],
        ['Hombro Elev', '7.4° – 85.9°', '7.2° – 90.0°'],
        ['Rodilla Der', '19.4° – 32.6°', '0.0° – 17.6°'],
    ], [0.36, 0.32, 0.32], ORANGE, 9.5)
    _add_card(s, 8.75, 4.65, 4.05, 2.35, 'Hallazgos Físicos Clave', [
        '• Estas capturas muestran rangos distintos; no constituyen una medición de precisión ni están sincronizadas.',
        '• F1 del FBX se usa para calibración T-Pose; no se presupone sincronía con Camino 1.',
        '• Ángulos calculados geométricamente en radianes (joint_telemetry_*.csv).',
    ], NAVY, WHITE, 12, 10)

    # Slide 8: Min 7 - Decision Matrix & Verification
    s = _new_slide(prs)
    _add_header(s, 'Minuto 7 (6:00 – 7:00) · Criterio Técnico de Selección y Cierre', 'Comparativa Integral, Pruebas Verificadas y Entregables', GREEN, 8)
    _add_table(s, 0.55, 1.25, 12.23, 3.15, [
        ['Dimensión', 'Camino 1 (MediaPipe + One Euro + UDP)', 'Camino 2 (Rokoko FBX)', 'Alternativa no usada (FreeMoCap)'],
        ['Modo de Operación', 'En vivo, offline local (17.75–18.41 ms/frame)', 'Exportación de Rokoko → FBX local', 'Local multicámara → BVH/FBX'],
        ['Fidelidad Cinemática', 'Buena en plano frontal; Z monocular atenuado', 'Rango observado hasta 143°; dedos en FBX', 'Alta con calibración multicámara'],
        ['Coste y Privacidad', 'Gratis, sin subir videos personales a internet', 'Captura previa no documentada; retarget local', 'Gratis y local; exige >=2 cámaras'],
        ['Recomendación', 'Teleoperación tiempo real y demos en vivo', 'Datasets robóticos limpios con manos', 'Estudio multicámara sin nube'],
    ], [0.18, 0.28, 0.28, 0.26], NAVY, 10)
    _add_card(s, 0.55, 4.6, 5.95, 2.3, 'Pruebas reproducibles y sus informes', [
        '• make test: 38 pruebas unitarias en Python (matemática, One Euro, UDP loopback, oclusión, contacto, manos/rostro, URDF).',
        '• make test-blender: 8 scripts headless en Blender (modal, grabación, retargeting Rokoko, contacto, dedos, expresivo).',
        '• make validate-v1 / validate-v2 / test_modal_live (lite y escena completa) aprobados.',
    ], GREEN, WHITE, 12, 10.2)
    _add_card(s, 6.75, 4.6, 6.03, 2.3, 'Entregables Organizados y Auditables', [
        '• Estructura limpia en carpetas: blender/, src/{mocap,camino_1,camino_2}, capturas/, entregables/.',
        '• Manifiesto SHA-256 verificado mediante make verify-entregables.',
        '• Documentación honesta: métricas medidas, límites sin URDF e historial Git progresivo.',
    ], CYAN, WHITE, 12, 10.5)

    # Slide 9: Backup Minuto 8 (Live Mutations Cheat Sheet)
    s = _new_slide(prs)
    _add_header(s, 'Respaldo Minuto 8 · Prueba Técnica En Vivo (< 60 segundos)', 'Mapa Rápido de Mutaciones Frecuentes Solicitadas en Defensa', NAVY, 9)
    _add_table(s, 0.55, 1.3, 12.23, 4.1, [
        ['Cambio Pedido en Vivo', 'Archivo Exacto y Parámetro', 'Comportamiento Esperado', 'Verificación'],
        ['Suavizado vs respuesta rápida', 'src/camino_1/mocap_producer.py (--min-cutoff, --beta)', 'Más min_cutoff reduce lag; más beta acelera movimientos rápidos.', 'make test'],
        ['Desactivar corrección T↔A', 'src/camino_2/retarget_industrial.py (--align-rest-directions)', 'Sin el flag en F1, los brazos caen -53° hacia el torso.', 'make test-blender'],
        ['Cambiar timeout / drenaje UDP', 'src/camino_1/blender_consumer_modal.py (500 ms STALE / 4 ms)', 'Ajusta detección de desconexión sin congelar la UI.', 'test_modal_headless'],
        ['Simular fallo de ejes REP-103', 'src/mocap/core.py (mp_to_blender / blender_to_ros)', 'Invertir X provoca efecto espejo inmediato detectable.', 'test_coordinate_handedness'],
    ], [0.22, 0.29, 0.28, 0.21], ORANGE, 9.5)
    _add_card(s, 0.55, 5.65, 12.23, 1.25, 'Comando Único de Validación Completa', [
        '$ make test && make test-blender && make reports && make verify-entregables',
    ], GREEN, WHITE, 12, 11.5)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pptx_path = OUT_DIR / 'presentacion_defensa.pptx'
    prs.save(str(pptx_path))
    subprocess.run([
        'libreoffice', '--headless', '--convert-to', 'pdf',
        '--outdir', str(OUT_DIR), str(pptx_path),
    ], check=True)
    print('Presentation generated:', pptx_path, OUT_DIR / 'presentacion_defensa.pdf')


if __name__ == '__main__':
    main()
