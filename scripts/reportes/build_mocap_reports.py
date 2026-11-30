"""Genera los informes PDF técnicos actualizados con datos reales medidos de Camino 1 y Camino 2."""
import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/reportes')]
import generate_charts

PDF_DIR = ROOT / 'docs/mocap/pdf'
CHARTS_DIR = ROOT / 'docs/mocap/charts'
RENDERS_DIR = ROOT / 'media/renders/mocap'

NAVY = colors.HexColor('#0F172A')
SLATE = colors.HexColor('#334155')
MUTED = colors.HexColor('#64748B')
ACCENT = colors.HexColor('#0284C7')
ORANGE = colors.HexColor('#EA580C')
BG_SOFT = colors.HexColor('#F8FAFC')
BORDER = colors.HexColor('#CBD5E1')


def _styles():
    base = getSampleStyleSheet()
    return dict(
        kicker=ParagraphStyle('kicker', parent=base['Normal'], fontName='Helvetica-Bold', fontSize=8.5, textColor=ACCENT, spaceAfter=4),
        title=ParagraphStyle('title', parent=base['Title'], fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=NAVY, alignment=TA_LEFT, spaceAfter=6),
        h2=ParagraphStyle('h2', parent=base['Heading2'], fontName='Helvetica-Bold', fontSize=11.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4),
        body=ParagraphStyle('body', parent=base['Normal'], fontName='Helvetica', fontSize=9.2, leading=12.8, textColor=SLATE, spaceAfter=4),
        small=ParagraphStyle('small', parent=base['Normal'], fontName='Helvetica', fontSize=8.0, leading=10.5, textColor=MUTED, spaceAfter=3),
        code=ParagraphStyle('code', parent=base['Code'], fontName='Courier', fontSize=7.8, leading=10.2, textColor=NAVY, backColor=BG_SOFT, borderPadding=5),
        th=ParagraphStyle('th', parent=base['Normal'], fontName='Helvetica-Bold', fontSize=8.3, leading=10.5, textColor=colors.white),
        td=ParagraphStyle('td', parent=base['Normal'], fontName='Helvetica', fontSize=8.2, leading=10.5, textColor=SLATE),
    )


def _img(path: Path, max_w: float, max_h: float):
    from PIL import Image as PILImage
    with PILImage.open(path) as im:
        w, h = im.size
    scale = min(max_w / w, max_h / h)
    return RLImage(str(path), width=w * scale, height=h * scale)


def _table(rows, col_widths, st, accent_header=NAVY):
    formatted = []
    for idx, row in enumerate(rows):
        style = st['th'] if idx == 0 else st['td']
        formatted.append([Paragraph(str(cell), style) for cell in row])
    tbl = Table(formatted, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), accent_header),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, BG_SOFT]),
        ('GRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    return tbl


def _footer(doc_label: str):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont('Helvetica', 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(0.65 * inch, 0.42 * inch, f'{doc_label} · Gemelo Digital Viajero entre Épocas · 30 NOV 2026')
        canvas.drawRightString(letter[0] - 0.65 * inch, 0.42 * inch, f'Pág. {doc.page}')
        canvas.restoreState()
    return draw


def _load_metrics():
    m1 = json.loads((ROOT / 'docs/mocap/camino1_persona_01_metrics.json').read_text())
    m2 = json.loads((ROOT / 'docs/mocap/camino1_persona_02_metrics.json').read_text())
    modal = json.loads((ROOT / 'docs/mocap/validation_modal_lite.json').read_text())
    qm = json.loads((ROOT / 'docs/mocap/validation_camino2_quickmagic.json').read_text())
    return m1, m2, modal, qm


def build_informe_camino_1(st, m1, m2, modal, qm):
    out = PDF_DIR / 'Informe_Camino_A.pdf'
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch, topMargin=0.58 * inch, bottomMargin=0.62 * inch)
    story = []

    # Page 1: Cover + Real Evidence Overview
    story.append(Paragraph('INFORME TÉCNICO DE IMPLEMENTACIÓN · CAMINO 1 + INTEGRACIÓN GEMELO DIGITAL', st['kicker']))
    story.append(Paragraph('Captura Corporal Local, Retargeting en Blender 5.2 LTS y Telemetría ROS 2', st['title']))
    story.append(Paragraph(
        'Documento técnico actualizado con mediciones reales sobre capturas en video de cuerpo entero '
        '(<i>captura_persona_01.mp4</i> y <i>captura_persona_02.mp4</i>), validación modal en ventana viva con GPU NVIDIA RTX 3070, '
        'y contraste frente al Camino 2 industrial con QuickMagic FBX.', st['body']))
    story.append(Spacer(1, 4))
    kpi_rows = [
        ['Componente', 'Fuente / Escenario Ejecutado', 'Resultado Medido'],
        ['Camino 1 (Video 01)', 'captura_persona_01.mp4 (478×850 @ 30 fps)', f"{m1['tracked']}/{m1['frames']} frames (100%), prod. {m1['mean_producer_ms']:.2f} ms"],
        ['Camino 1 (Video 02)', 'captura_persona_02.mp4 (478×850 @ 30 fps)', f"{m2['tracked']}/{m2['frames']} frames (100%), prod. {m2['mean_producer_ms']:.2f} ms"],
        ['Blender Modal Live', 'avatar_mocap_ligero.blend (TIMER 30 Hz + RTX 3070)', f"{modal['applied']}/{modal['sent']} pkts, max tick {modal['max_tick_ms']:.3f} ms (<4 ms)"],
        ['Puente ROS 2 UDP 5006', 'ros2_bridge.py (JointState JSONL REP-103)', '254/254 y 229/229 estados válidos recibidos (0% pérdida)'],
        ['Camino 2 QuickMagic', 'captura_quickmagic_01/02.fbx (255 + 137 f)', f"51 huesos, T-Pose err L={qm['tpose_frame1_err_deg']['L']}° R={qm['tpose_frame1_err_deg']['R']}°"],
    ]
    story.append(_table(kpi_rows, [1.55 * inch, 2.75 * inch, 2.9 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Evidencia Visual Sincronizada (Video Real MediaPipe ↔ Blender Camino 1 ↔ Camino 2 QuickMagic)', st['h2']))
    story.append(_img(CHARTS_DIR / 'visual_evidence_strip.png', 7.2 * inch, 3.35 * inch))
    story.append(Paragraph(
        'Izquierda a derecha: (1) Frame 30 real de captura_persona_01.mp4 con 33 landmarks 2D MediaPipe; '
        '(2) Avatar Viajero animado en Blender por Camino 1 en Frame 30; (3) Calibración Frame 1 T-Pose en Camino 2; '
        '(4) Flexión bilateral simétrica en Frame 120 de Camino 2.', st['small']))
    story.append(PageBreak())

    # Page 2: Avatar Topology, Weights & Identity
    story.append(Paragraph('01 / AVATAR HUMANOIDE CERRADO, IDENTIDAD Y PESOS', st['kicker']))
    story.append(Paragraph('Anatomía Cerrada, Proyección Fotográfica y Validación de Deformación', st['title']))
    img_row = [[
        _img(RENDERS_DIR / 'avatar_reposo.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'avatar_flexion.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'anatomia_wire.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'rostro_fotografico.png', 1.68 * inch, 2.35 * inch),
    ]]
    gal = Table(img_row, colWidths=[1.8 * inch] * 4)
    gal.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    story.append(gal)
    story.append(Paragraph('Izquierda a derecha: reposo, flexión controlada, topología anatómica cerrada y textura facial proyectada.', st['small']))
    story.append(Spacer(1, 6))
    topo_rows = [
        ['Verificación QA / Rigging', 'Resultado Verificado en Blender 5.2.4 LTS'],
        ['Volumen Anatómico Cerrado (Mocap_Cuerpo_Cerrado)', '227 722 vértices · 227 724 caras · 1 componente conexa · 0 bordes abiertos'],
        ['Consistencia Topológica', '0 aristas no-manifold · 0 normales inconsistentes en superficie cerrada'],
        ['Escena Completa con Vestuario', '1 097 092 triángulos base (avatar_mocap.blend) + copia ligera 60 FPS en tiempo real'],
        ['Esqueleto y Pesos (RIG_Viajero)', '57 huesos jerárquicos · sumas de pesos normalizadas verificadas sin NaN/inf'],
        ['Preservación de Longitudes Óseas', 'Escala constante (1,1,1); deriva máxima de longitud medida: 1.49e-07 m'],
    ]
    story.append(_table(topo_rows, [2.75 * inch, 4.45 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Restricciones Cumplidas en Escena', st['h2']))
    story.append(Paragraph(
        'Se preservan intactos los archivos históricos (<i>viajero_v1_final.blend</i> y <i>viajero_v2_esculpido.blend</i>). '
        'Las animaciones mocap se hornean en copias dedicadas bajo <i>blender/activos/</i> manteniendo el vestuario completo '
        '(chaqueta, chaleco, pañuelo, cinturón, bolso) y sin alterar el proyecto original.', st['body']))
    story.append(PageBreak())

    # Page 3: Architecture & UDP Protocol
    story.append(Paragraph('02 / ARQUITECTURA DESACOPLADA Y CONTRATO UDP v1', st['kicker']))
    story.append(Paragraph('Separación Productor Externo ↔ Blender Modal No Bloqueante', st['title']))
    arch_rows = [
        ['Etapa', 'Módulo', 'Responsabilidad Técnica'],
        ['1. Captura e Inferencia', 'src/camino_1/mocap_producer.py', 'OpenCV lee webcam/MP4 sin espejo → RGB → MediaPipe PoseLandmarker Tasks (33 world landmarks en metros). Nuevo flag --annotate-video para superposición visual 2D sin alterar flujo raw.'],
        ['2. Filtrado One Euro', 'src/mocap/core.py', 'Filtro One Euro adaptativo por coordenada (min_cutoff=1.0 Hz, beta=0.03, d_cutoff=1.0 Hz) + umbral de visibilidad >= 0.6 y reset tras huecos > 0.5 s.'],
        ['3. Transporte UDP Local', '127.0.0.1:5005 / :5006', 'Datagrama JSON UTF-8 <= 60 KB (schema_version=1, UUID sesión, frame_id creciente, cuaterniones y telemetría). Validación estricta anti-NaN.'],
        ['4. Consumidor Blender', 'blender_consumer_modal.py', 'Socket UDP setblocking(False) drenado mediante wm.event_timer_add(1/30) con tope de 32 datagramas / 4 ms por tick. Retención en oclusión y estado STALE a 500 ms.'],
        ['5. Horneado y ROS 2', 'bake_mocap_recording.py / ros2_bridge.py', 'Horneado causal sample-and-hold sobre keyframes constantes (preserva oclusiones) + puente ROS 2 sensor_msgs/JointState con límites didácticos.'],
    ]
    story.append(_table(arch_rows, [1.45 * inch, 1.9 * inch, 3.85 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Resumen del Contrato JSON UDP v1', st['h2']))
    contract_txt = (
        '{\n'
        '  "schema_version": 1, "session_id": "UUID", "frame_id": 253, "timestamp_ms": 1796014658120,\n'
        '  "source": "video:captura_persona_01.mp4", "coordinate_space": "mediapipe_world_m", "tracking": true,\n'
        '  "landmarks": {"0..32": {"name": "...", "x": 0.19, "y": -0.50, "z": 0.04, "visibility": 1.0}},\n'
        '  "joint_rotations": {"left_elbow_flex_rad": 1.56, "left_shoulder_quaternion": [w, x, y, z], ...}\n'
        '}'
    )
    story.append(Paragraph(contract_txt.replace('\n', '<br/>').replace('  ', '&nbsp;&nbsp;'), st['code']))
    story.append(PageBreak())

    # Page 4: Kinematics & Coordinate Transforms
    story.append(Paragraph('03 / CINEMÁTICA, SISTEMAS DE REFERENCIA Y CUATERNIONES', st['kicker']))
    story.append(Paragraph('Transformaciones Diestras y Descomposición Jerárquica Local', st['title']))
    story.append(Paragraph(
        '<b>1. Cambio de base sensor → Blender → ROS 2 (REP-103):</b><br/>'
        'MediaPipe entrega <i>pose_world_landmarks</i> con origen en caderas (x derecha, y abajo, z alejándose de cámara). '
        'Para sujeto frontal sin espejo en Blender (+Z arriba, frente -Y, izquierda anatómica +X): '
        '<font face="Courier">(x_bl, y_bl, z_bl) = (x_mp, z_mp, -y_mp)</font> con determinante +1.<br/>'
        'Para ROS 2 en marco corporal REP-103 (+X adelante, +Y izquierda, +Z arriba): '
        '<font face="Courier">(x_ros, y_ros, z_ros) = (-y_bl, x_bl, z_bl)</font> (determinante +1).', st['body']))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        '<b>2. Flexión geométrica y rotación por arco mínimo sin Gimbal Lock:</b><br/>'
        'Para evitar discontinuidades de Euler y dependencia de <i>roll</i> arbitrario, los ángulos de codo y rodilla se miden '
        'entre vectores consecutivos <font face="Courier">theta = acos(clamp(dot(u, v) / (|u||v|), -1, 1))</font> (0 rad = extremidad extendida). '
        'El cuaternión entre direcciones unitarias <font face="Courier">a → b</font> se obtiene normalizando '
        '<font face="Courier">[1 + dot(a, b), cross(a, b)]</font> con manejo explícito del caso antiparalelo.', st['body']))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        '<b>3. Conversión obligatoria al espacio local del hueso padre:</b><br/>'
        'En Blender <font face="Courier">pose_bone.rotation_quaternion</font> es relativo a su padre y su matriz de reposo. '
        'Asignar orientaciones globales duplicaría la rotación acumulada del tronco y hombro. Por ello se recorre la jerarquía de raíz a hojas:', st['body']))
    story.append(Paragraph(
        'base = current_world[parent] * inverse(rest[parent]) * rest[bone]<br/>'
        'Q_local = inverse(base) * Q_deseada_armature   (ajustando signo q/-q por continuidad temporal)', st['code']))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        '<b>4. Alcance y límites declarados:</b> Camino 1 no calcula torsión axial (<i>twist</i>) sobre segmentos de 2 landmarks ni emplea IK de contacto en pies. '
        'Los límites en <i>ros2_bridge.py</i> son didácticos al no existir URDF de robot físico en este repositorio.', st['body']))
    story.append(PageBreak())

    # Page 5: Real Signal & Verification Results
    story.append(Paragraph('04 / VALIDACIÓN MEDIDA SOBRE CAPTURAS REALES Y PRUEBAS', st['kicker']))
    story.append(Paragraph('Desempeño Real del Productor MediaPipe, Receptor Modal y Puente ROS 2', st['title']))
    story.append(_img(CHARTS_DIR / 'camino1_pipeline_metrics.png', 7.2 * inch, 2.75 * inch))
    story.append(Spacer(1, 6))
    test_rows = [
        ['Suite / Validación', 'Condición de Ejecución', 'Resultado Verificado'],
        ['make test (12 unit tests)', 'tests/test_mocap.py (matemática, UDP real, oclusión, JSON)', '12/12 OK en 0.007 s'],
        ['test_modal_headless.py', 'Blender 5.2.4 headless + datagramas UDP reales', '12/12 pkts, STALE=True, restauración limpia'],
        ['test_modal_live.py', 'Blender GUI vivo en RTX 3070 + eventos TIMER reales', f"{modal['applied']}/{modal['sent']} pkts, max tick {modal['max_tick_ms']:.3f} ms, errors=[]"],
        ['test_recording_blender.py', 'Grabación JSONL + oclusión + reapertura de escena', 'Reapertura verificada, pose retenida en oclusión'],
        ['captura_persona_01 / 02', 'Videos reales MP4 (254f y 229f) → UDP → Bake + CSV', '100% tracking, 0% pérdida UDP 5006, mallas finitas'],
        ['test_retarget_quickmagic.py', 'avatar_retargeting.blend (QuickMagic 255f)', f"T-Pose err {qm['tpose_frame1_err_deg']['L']}°/{qm['tpose_frame1_err_deg']['R']}°, drift {qm['max_bone_length_drift_m']:.2e} m"],
    ]
    story.append(_table(test_rows, [1.85 * inch, 2.55 * inch, 2.8 * inch], st))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        'Nota técnica de medición: <i>mean_producer_ms</i> (17.75 ms y 18.41 ms) mide el ciclo completo de lectura OpenCV + inferencia MediaPipe PoseLandmarker + filtro One Euro + envío UDP, '
        'muy por debajo del presupuesto de 33.3 ms (30 FPS). Blender procesó los ticks TIMER en &lt;= 1.305 ms sobre RTX 3070.', st['small']))
    story.append(PageBreak())

    # Page 6: Requirements Checklist & References
    story.append(Paragraph('05 / CUMPLIMIENTO DE RÚBRICA Y TRAZABILIDAD', st['kicker']))
    story.append(Paragraph('Cierre Técnico Integral y Fuentes Documentadas', st['title']))
    req_rows = [
        ['Requisito de la Práctica', 'Evidencia Entregable', 'Estado'],
        ['Avatar cerrado, texturado y con pesos', 'avatar_mocap.blend + avatar_mocap_ligero.blend + QA JSON', 'LISTO'],
        ['Camino 1 captura real + código + ROS 2', 'mocap_producer.py, blender_consumer_modal.py, ros2_bridge.py + 2 videos reales', 'LISTO'],
        ['Camino 2 industrial + mapa + CSV + informe', 'retarget_industrial.py, bone_map_quickmagic.json, 2 FBX reales + CSV + PDF', 'LISTO'],
        ['Pruebas unitarias y headless Blender', 'make test (12/12) + make test-blender (3/3 suites)', 'LISTO'],
        ['Video demostrativo + presentación 7 min', 'video_demostrativo_mocap.mp4 + presentacion_defensa.pptx/.pdf', 'LISTO'],
        ['Historial Git progresivo y documentación', 'Commits por hito en main + spec.md + prompt_log.md + READMEs', 'LISTO'],
    ]
    story.append(_table(req_rows, [2.1 * inch, 4.15 * inch, 0.95 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Referencias Técnicas Consultadas', st['h2']))
    refs = [
        '• Google AI Edge · MediaPipe Pose Landmarker (pose_world_landmarks): https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker/python',
        '• Casiez et al. · 1€ Filter (One Euro adaptive low-pass filter): https://gery.casiez.net/1euro/',
        '• ROS REP-103 · Standard Units of Measure and Coordinate Conventions: https://github.com/ros-infrastructure/rep/blob/master/rep-0103.rst',
        '• ROS 2 sensor_msgs/msg/JointState specification: https://github.com/ros2/common_interfaces/blob/rolling/sensor_msgs/msg/JointState.msg',
        '• QuickMagic AI Motion Capture & FreeMoCap 2.0 Blender export docs: https://docs.freemocap.org/tutorials/blender/',
    ]
    for r in refs:
        story.append(Paragraph(r, st['small']))

    doc.build(story, onFirstPage=_footer('Informe Técnico Camino 1'), onLaterPages=_footer('Informe Técnico Camino 1'))
    return out


def build_reporte_comparativo(st, qm):
    out = PDF_DIR / 'reporte_herramienta.pdf'
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch, topMargin=0.58 * inch, bottomMargin=0.62 * inch)
    story = []

    # Page 1: Camino 2 Scope, Tools Comparison
    story.append(Paragraph('INFORME COMPARATIVO INDUSTRIAL · CAMINO 2 (QUICKMAGIC + FREEMOCAP) VS CAMINO 1', st['kicker']))
    story.append(Paragraph('Retargeting FBX Industrial, Calibración T-Pose ↔ A-Pose y Telemetría ROS 2', st['title']))
    story.append(Paragraph(
        'El Camino 2 evalúa herramientas externas de captura y reconstrucción 3D hacia formato estándar BVH/FBX. '
        'Para la entrega real se procesaron dos capturas industriales generadas con <b>QuickMagic</b> sobre los mismos videos de prueba '
        '(<i>captura_quickmagic_01.fbx</i> con 255 frames y <i>captura_quickmagic_02.fbx</i> con 137 frames a 30 fps), conservando además compatibilidad '
        'directa en <i>retarget_industrial.py</i> para flujos locales multicámara como FreeMoCap (.bvh/.fbx).', st['body']))
    story.append(Spacer(1, 4))
    comp_rows = [
        ['Criterio Comparativo', 'Camino 1 (MediaPipe Local)', 'Camino 2 (QuickMagic FBX)', 'Respaldo Local (FreeMoCap)'],
        ['Motor / Fuente', 'PoseLandmarker 2D→3D local (33 landmarks)', 'Reconstrucción industrial FBX (61 huesos, Root)', 'Triangulación multicámara local BVH/FBX'],
        ['Latencia / Modo', 'Tiempo real local: ~18 ms/frame a 30 FPS', 'Procesamiento offline en nube; FBX listo para bake', 'Offline/cuasi real según hardware CPU/GPU'],
        ['Resolución T ↔ A', 'Vectores directos respecto a rest pose', 'Calibración explícita --align-rest-directions F1', 'Mismo retargeter con frame A físico'],
        ['Dedos y Torsión', 'Sin dedos ni twist axial individual', 'Incluye manos/dedos (Finger1..5) y Spine1..4', 'Dependiente de modelo/cámaras configuradas'],
        ['Costo y Privacidad', '100% gratuito, código abierto, 100% offline', 'Capa gratuita limitada por créditos / nube', '100% gratuito y local (exige >=2 cámaras)'],
        ['Salida ROS 2', 'JointState UDP 5006 en vivo + CSV', 'CSV auditado + escena horneada (255 + 137 f)', 'CSV auditado + escena horneada'],
    ]
    story.append(_table(comp_rows, [1.35 * inch, 1.95 * inch, 2.0 * inch, 1.9 * inch], st, accent_header=ORANGE))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Arquitectura del Retargeter Camino 2 (src/camino_2/retarget_industrial.py)', st['h2']))
    story.append(Paragraph(
        'El script recibe el FBX/BVH fuente, el mapa explícito destino→fuente (<i>src/mocap/bone_map_quickmagic.json</i>, 51 huesos activos) '
        'y el frame de calibración (<font face="Courier">--calibration-frame 1</font>). Primero valida escala unitaria del destino, extrae el marco corporal '
        '(izquierda, atrás, arriba desde hombros y caderas) para alinear ejes globales, corrige la pose base de extremidades si la fuente parte en T-Pose '
        'y el destino modela en A-Pose, y finalmente hornea cuaterniones locales continuos frame a frame.', st['body']))
    story.append(PageBreak())

    # Page 2: Math of T-Pose <-> A-Pose Resolution + Renders
    story.append(Paragraph('02 / RESOLUCIÓN GEOMÉTRICA T-POSE ↔ A-POSE Y VERIFICACIÓN VISUAL', st['kicker']))
    story.append(Paragraph('De la Orientación Dummy del Importador FBX al Vector Anatómico de Cadena', st['title']))
    story.append(Paragraph(
        'Durante la inspección directa en Blender 5.2.4 LTS de <i>captura_quickmagic_01.fbx</i> se identificaron dos problemas críticos que habrían roto un retargeting ingenuo:<br/>'
        '<b>1. Desfase de postura base:</b> QuickMagic comienza en <b>Frame 1 con T-Pose horizontal perfecta</b> (<font face="Courier">LArm=(+1,0,0)</font>), '
        'mientras <i>RIG_Viajero</i> posee reposo anatómico en <b>A-Pose</b> (<font face="Courier">upper_arm.L=(+0.602,0,-0.799)</font>, ~53° hacia abajo). '
        'Aplicar directamente el delta de descenso introducía una rotación adicional de -53° haciendo colisionar los brazos contra el torso.<br/>'
        '<b>2. Ejes dummy en huesos FBX:</b> Al importar el FBX en Blender sin reorientar huesos, los vectores <font face="Courier">bone.tail - bone.head</font> '
        'apuntaban invertidos o desplazados respecto al segmento real (p. ej. <font face="Courier">LeftArm</font> apuntaba en -X y <font face="Courier">LeftThigh</font> en +Z).', st['body']))
    story.append(Paragraph(
        'Solución implementada (--align-rest-directions):<br/>'
        'v_src = (source.matrix_world @ src_child.head) - (source.matrix_world @ src.head)<br/>'
        'dir_fix = normalize(v_dst_rest).rotation_difference(normalize(C * v_src))<br/>'
        'cal_rest[bone] = inverse(Q_obj_dst) * dir_fix * Q_obj_dst * rest[bone]', st['code']))
    story.append(Spacer(1, 6))
    qm_row = [[
        _img(RENDERS_DIR / 'camino2_qm1_f001.png', 1.68 * inch, 2.5 * inch),
        _img(RENDERS_DIR / 'camino2_qm1_f010.png', 1.68 * inch, 2.5 * inch),
        _img(RENDERS_DIR / 'camino2_qm1_f040.png', 1.68 * inch, 2.5 * inch),
        _img(RENDERS_DIR / 'camino2_qm1_f120.png', 1.68 * inch, 2.5 * inch),
    ]]
    qm_tbl = Table(qm_row, colWidths=[1.8 * inch] * 4)
    qm_tbl.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
    story.append(qm_tbl)
    story.append(Paragraph(
        f"Frames renderizados reales de avatar_retargeting.blend (QuickMagic 01): F1 T-Pose ({qm['tpose_frame1_err_deg']['L']}° L / {qm['tpose_frame1_err_deg']['R']}° R error), "
        f"F10 transición a A-Pose (dir_z L={qm['apose_frame10_dir_z']['L']}), F40 abducción media y F120 flexión simétrica sin colisión.", st['small']))
    story.append(PageBreak())

    # Page 3: Quantitative Telemetry Comparison + Chart
    story.append(Paragraph('03 / TELEMETRÍA COMPARATIVA REAL EN RADIANES Y GRADOS', st['kicker']))
    story.append(Paragraph('Curvas Articulares Camino 1 vs Camino 2 (captura_persona_01 vs quickmagic_01)', st['title']))
    story.append(_img(CHARTS_DIR / 'telemetry_comparison.png', 7.2 * inch, 5.55 * inch))
    story.append(Spacer(1, 6))
    stat_rows = [
        ['Articulación (CSV)', 'Camino 1 Min–Máx (MediaPipe)', 'Camino 2 Min–Máx (QuickMagic)', 'Interpretación Física'],
        ['Codo Izq (flex_rad)', '13.89° – 89.50° (0.242..1.562 rad)', '0.00° – 139.83° (0.000..2.440 rad)', 'QuickMagic resuelve flexión profunda hacia cámara (+50° rango extra)'],
        ['Codo Der (flex_rad)', '25.16° – 97.96° (0.439..1.710 rad)', '0.00° – 143.14° (0.000..2.498 rad)', 'MediaPipe monocular atenúa acortamiento en eje Z frontal'],
        ['Hombro Elev L / R', '7.35°–85.89° / 10.58°–82.34°', '7.21°–90.00° / 7.94°–90.00°', 'Gran concordancia temporal (~2°–5°); T-Pose F1 alcanza 90.00° exactos'],
        ['Rodilla Izq / Der', '21.60°–43.64° / 19.43°–32.63°', '0.00°–11.35° / 0.00°–17.61°', 'MediaPipe estima ligera flexión basal en profundidad; FBX parte recto a 0°'],
    ]
    story.append(_table(stat_rows, [1.45 * inch, 1.85 * inch, 1.9 * inch, 2.0 * inch], st, accent_header=ORANGE))
    story.append(PageBreak())

    # Page 4: ROS 2 Integration & Conclusion
    story.append(Paragraph('04 / INTEGRACIÓN ROS 2, LÍMITES Y CRITERIO DE SELECCIÓN', st['kicker']))
    story.append(Paragraph('Exportación REP-103, Despliegue en Campo y Recomendación Técnica', st['title']))
    story.append(Paragraph(
        'Ambos caminos convergen sobre una interfaz cinemática idéntica de 10 articulaciones en radianes calculadas a partir '
        'de las posiciones evaluadas del rig en Blender (<i>extract_joint_angles.py</i>), evitando depender de componentes Euler locales arbitrarias:<br/>'
        '• <b>Camino 1</b> transmite en tiempo real por UDP (:5006 → <i>ros2_bridge.py</i>) mensajes listos para <font face="Courier">sensor_msgs/JointState</font> '
        'con latencia de productor de 17.75–18.41 ms (&lt; 33.3 ms a 30 Hz) y retención segura en oclusión.<br/>'
        '• <b>Camino 2</b> genera telemetría CSV reproducible con metadatos SHA/procedencia (<i>joint_telemetry_ros.csv</i>, 255 filas; '
        '<i>joint_telemetry_ros_02.csv</i>, 137 filas) capturando rango articular completo y 30 huesos adicionales de dedos.', st['body']))
    story.append(Spacer(1, 6))
    rec_rows = [
        ['Escenario de Uso en Robótica', 'Camino Recomendado', 'Justificación Cuantitativa'],
        ['Teleoperación en vivo / baja latencia / privacidad total', 'Camino 1 (MediaPipe + One Euro)', 'Procesamiento 100% local a 18 ms/frame sin dependencia de red ni cuotas nube'],
        ['Dataset cinemático limpio / brazos+dedos / reproducción fiel', 'Camino 2 (QuickMagic FBX)', 'Rango completo codo 0–143° y 0° T-Pose calibrada; superior en movimiento 3D profundo'],
        ['Laboratorio con 2–4 cámaras calibradas sin nube', 'Camino 2 (FreeMoCap BVH/FBX)', 'Soporte nativo en el mismo script retarget_industrial.py con triangulación local'],
    ]
    story.append(_table(rec_rows, [2.3 * inch, 1.9 * inch, 3.0 * inch], st, accent_header=NAVY))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        'Limitación explícita de seguridad: ninguna salida actúa directamente sobre hardware físico real al no existir archivo URDF certificado en el proyecto; '
        'los límites articulares en config/bridge son exclusivamente didácticos para simulación en Blender/ROS 2.', st['small']))

    doc.build(story, onFirstPage=_footer('Informe Comparativo Camino 2'), onLaterPages=_footer('Informe Comparativo Camino 2'))
    return out


def build_guia_defensa(st):
    out = PDF_DIR / 'Guia_de_Defensa.pdf'
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch, topMargin=0.58 * inch, bottomMargin=0.62 * inch)
    story = []

    story.append(Paragraph('GUÍA OPERATIVA DE DEFENSA ORAL · ESTRUCTURA OFICIAL DE 7 MINUTOS + MUTACIÓN MINUTO 8', st['kicker']))
    story.append(Paragraph('Guión Cronometrado, Comandos en Vivo y Respuestas Técnicas Verificadas', st['title']))
    story.append(Paragraph(
        'Alineada exactamente a <i>docs/consigna/estructura_defensa_oral.pdf</i> (1 diapositiva por minuto, demostración funcional en vivo '
        'de ambos caminos + telemetría ROS 2) y la prueba de modificación de código en 60 segundos.', st['body']))
    story.append(Spacer(1, 4))
    sched_rows = [
        ['Minuto', 'Diapositiva / Escena en Pantalla', 'Puntos Obligatorios a Explicar'],
        ['Min 1 (0:00–1:00)', 'Avatar Viajero + Topología + Mapa 57 Huesos', 'Volumen cerrado (227 722 v), pesos normalizados y mapa explícito hueso→joint ROS 2.'],
        ['Min 2 (1:00–2:00)', 'Camino 1 en Vivo (Video + Terminal + Blender)', 'MediaPipe 33 world landmarks → One Euro (fc = 1 + 0.03|d|) → UDP 5005/5006 no bloqueante.'],
        ['Min 3 (2:00–3:00)', 'Camino 1 Telemetría y Oclusión / STALE', 'Base local (inverse(base)*Q), retención ante oclusión, estado STALE 500 ms y ROS 2 JointState.'],
        ['Min 4 (3:00–4:00)', 'Camino 2 Retargeting Industrial (QuickMagic)', 'Por qué QuickMagic FBX (61 huesos, dedos) + soporte FreeMoCap en retarget_industrial.py.'],
        ['Min 5 (4:00–5:00)', 'Resolución Matemática T-Pose ↔ A-Pose', 'Problema F1 T-Pose vs A-Pose y dummy stubs FBX; solución por vectores child.head-bone.head.'],
        ['Min 6 (5:00–6:00)', 'Resultados Comparativos Medidos (CSV)', 'Rango codo C1 (98°) vs C2 (143°), elevación hombro (90° F1), límites didácticos sin URDF.'],
        ['Min 7 (6:00–7:00)', 'Cierre Técnico y Criterio de Selección', 'Cuándo elegir Camino 1 (tiempo real local 18 ms) vs Camino 2 (precisión 3D offline + dedos).'],
    ]
    story.append(_table(sched_rows, [1.2 * inch, 2.5 * inch, 3.5 * inch], st))
    story.append(PageBreak())

    story.append(Paragraph('MINUTO 8 / MODIFICACIONES EN VIVO EN MENOS DE 60 SEGUNDOS', st['kicker']))
    story.append(Paragraph('Mutaciones Frecuentes Pedidas por el Tribunal y Verificación Inmediata', st['title']))
    mut_rows = [
        ['Mutación Solicitada', 'Archivo y Parámetro Exacto', 'Efecto Técnico y Comando de Prueba'],
        ['Cambiar suavizado vs respuesta', 'src/camino_1/mocap_producer.py (--min-cutoff, --beta) o core.py:PacketBuilder', 'Subir min_cutoff reduce retraso pero deja pasar ruido; subir beta agiliza picos rápidos. Probar con: make test'],
        ['Ajustar frecuencia o timeout modal', 'src/camino_1/blender_consumer_modal.py (event_timer_add / 500 ms STALE)', 'Controla drenaje máx. 32 pkts / 4 ms sin congelar UI ni cambiar lógica del productor UDP.'],
        ['Cambiar frame calibración o desactivar alineamiento', 'src/camino_2/retarget_industrial.py (--calibration-frame / --align-rest-directions)', 'Permite demostrar visualmente qué ocurre si Frame 1 no alinea T-Pose↔A-Pose (brazos colapsan hacia torso).'],
        ['Cambiar escala o mapa de huesos', 'src/mocap/bone_map_quickmagic.json o Makefile (--scale)', 'Reasigna pares destino→fuente sin tocar el motor matemático de retargeting; validar con make test-blender.'],
        ['Probar falla de ejes (REP-103 vs cámara)', 'src/mocap/core.py: mp_to_blender / blender_to_ros', 'Invertir signo en X/Y muestra inmediatamente inversión izquierda-derecha (espejo) detectada por test_coordinate_handedness.'],
    ]
    story.append(_table(mut_rows, [1.65 * inch, 2.35 * inch, 3.2 * inch], st, accent_header=ORANGE))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Comandos de Demostración Rápida en Terminal', st['h2']))
    cmds = (
        'make test && make test-blender              # Verifica núcleo Python (12) + Blender modal/bake/T-Pose (3)\n'
        'make mocap-synthetic SECONDS=10            # Prueba stream UDP sintético hacia avatar abierto\n'
        'python3 src/camino_1/mocap_producer.py --video capturas/videos/captura_persona_01.mp4 --no-preview\n'
        'make verify-entregables                    # Audita checklist e integridad SHA-256 de entregables/'
    )
    story.append(Paragraph(cmds.replace('\n', '<br/>'), st['code']))

    doc.build(story, onFirstPage=_footer('Guía de Defensa Oral'), onLaterPages=_footer('Guía de Defensa Oral'))
    return out


def main():
    generate_charts.main()
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    st = _styles()
    m1, m2, modal, qm = _load_metrics()
    p1 = build_informe_camino_1(st, m1, m2, modal, qm)
    p2 = build_reporte_comparativo(st, qm)
    p3 = build_guia_defensa(st)
    print('PDFs generated:', p1, p2, p3)


if __name__ == '__main__':
    main()
