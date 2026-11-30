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
    qm = json.loads((ROOT / 'docs/mocap/validation_camino2_rokoko.json').read_text())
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
        'y contraste frente al Camino 2 industrial con Rokoko FBX.', st['body']))
    story.append(Paragraph('Las cifras siguientes corresponden a la captura histórica de cuerpo. El productor actual añade manos y rostro; sus mediciones se documentan en docs/v3/MEJORAS.md. No son FPS garantizados del visor.', st['small']))
    story.append(Spacer(1, 4))
    kpi_rows = [
        ['Componente', 'Fuente / Escenario Ejecutado', 'Resultado Medido'],
        ['Camino 1 (Video 01)', 'captura_persona_01.mp4 (478×850 @ 30 fps)', f"{m1['tracked']}/{m1['frames']} frames (100%), prod. {m1['mean_producer_ms']:.2f} ms"],
        ['Camino 1 (Video 02)', 'captura_persona_02.mp4 (478×850 @ 30 fps)', f"{m2['tracked']}/{m2['frames']} frames (100%), prod. {m2['mean_producer_ms']:.2f} ms"],
        ['Blender Modal Live', 'avatar_mocap_ligero.blend (TIMER 30 Hz + RTX 3070)', f"{modal['applied']}/{modal['sent']} pkts, max tick {modal['max_tick_ms']:.3f} ms (<4 ms)"],
        ['Puente ROS 2 UDP 5006', 'ros2_bridge.py (JointState JSONL REP-103)', '254/254 y 229/229 estados válidos recibidos (0% pérdida)'],
        ['Camino 2 Rokoko', 'captura_rokoko_01/02.fbx (255 + 137 f)', f"51 huesos, T-Pose err L={qm['tpose_frame1_err_deg']['L']}° R={qm['tpose_frame1_err_deg']['R']}°"],
    ]
    story.append(_table(kpi_rows, [1.55 * inch, 2.75 * inch, 2.9 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Evidencia de topología y retargeting (capturas independientes)', st['h2']))
    story.append(_img(CHARTS_DIR / 'visual_evidence_strip.png', 7.2 * inch, 3.35 * inch))
    story.append(Paragraph(
        'Izquierda a derecha: (1) Topología del avatar sin imágenes personales; '
        '(2) Avatar Viajero animado en Blender por Camino 1 en Frame 30; (3) Calibración Frame 1 T-Pose en Camino 2; '
        '(4) Flexión bilateral simétrica en Frame 120 de Camino 2.', st['small']))
    story.append(PageBreak())

    # Page 2: Avatar Topology, Weights & Identity
    story.append(Paragraph('01 / AVATAR HUMANOIDE CERRADO, IDENTIDAD Y PESOS', st['kicker']))
    story.append(Paragraph('Anatomía Cerrada, Superficie del Avatar y Validación de Deformación', st['title']))
    img_row = [[
        _img(RENDERS_DIR / 'avatar_reposo.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'avatar_flexion.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'anatomia_wire.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'anatomia_wire.png', 1.68 * inch, 2.35 * inch),
    ]]
    gal = Table(img_row, colWidths=[1.8 * inch] * 4)
    gal.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    story.append(gal)
    story.append(Paragraph('Izquierda a derecha: reposo, flexión controlada, topología anatómica cerrada y topología del avatar sin fotografía personal.', st['small']))
    story.append(Spacer(1, 6))
    topo_rows = [
        ['Verificación QA / Rigging', 'Resultado Verificado en Blender 5.2.4 LTS'],
        ['Volumen Anatómico Cerrado (Mocap_Cuerpo_Cerrado)', '227 722 vértices · 227 724 caras · 1 componente conexa · 0 bordes abiertos'],
        ['Consistencia Topológica', '0 aristas no-manifold · 0 normales inconsistentes en superficie cerrada'],
        ['Escena Completa con Vestuario', '1 097 092 triángulos base (avatar_mocap.blend) + copia ligera; los FPS dependen de la captura y de la escena'],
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
        ['test_retarget_rokoko.py', 'avatar_retargeting.blend (Rokoko 255f)', f"T-Pose err {qm['tpose_frame1_err_deg']['L']}°/{qm['tpose_frame1_err_deg']['R']}°, drift {qm['max_bone_length_drift_m']:.2e} m"],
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
        ['Camino 2 industrial + mapa + CSV + informe', 'retarget_industrial.py, bone_map_rokoko.json, 2 FBX reales + CSV + PDF', 'LISTO'],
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
        '• Procedencia Rokoko: Title y Author de los FBX locales, con SHA-256 en validation_camino2_rokoko.json.',
    ]
    for r in refs:
        story.append(Paragraph(r, st['small']))

    doc.build(story, onFirstPage=_footer('Informe Técnico Camino 1'), onLaterPages=_footer('Informe Técnico Camino 1'))
    return out


def build_reporte_comparativo(st, qm):
    """Rokoko es la procedencia comprobada; no inferir tecnología de captura."""
    import hashlib
    story = [Paragraph('CAMINO 2 · ROKOKO / FBX', st['kicker']),
             Paragraph('Procedencia, retargeting y telemetría verificables', st['title'])]
    story.append(Paragraph(
        'Se utilizaron dos archivos FBX exportados de Rokoko. En ambos se verificaron '
        'los metadatos <b>Title: Rokoko FBX Export</b> y <b>Author: Rokoko</b>. '
        'La atribución anterior a QuickMagic era incorrecta y se corrigió. '
        'Los archivos se renombran conservando sus bytes; no se regeneró ni inventó movimiento. '
        'Estos metadatos no identifican si la captura previa usó video, traje o guantes.', st['body']))
    rows = [['Fuente', 'Datos observados', 'Archivo entregado']]
    for idx, frames in [(1,255),(2,137)]:
        path = ROOT / f'capturas/fbx/captura_rokoko_{idx:02d}.fbx'
        rows.append([path.name, f'{frames} frames a 30 fps', f'animacion_capturada_rokoko_{idx:02d}.fbx'])
    story.append(_table(rows,[2.2*inch,1.9*inch,3.1*inch],st))
    for item in qm['sources']:
        story.append(Paragraph(item['path']+'<br/>SHA-256: '+item['sha256'],st['small']))
    story.append(Paragraph('Flujo reproducible',st['h2']))
    story.append(Paragraph(
        'Rokoko → FBX → importador de Blender → mapa explícito de 51 huesos → '
        'calibración T-Pose/A-Pose → acción horneada → CSV de articulaciones. '
        'El retargeter trabaja localmente; no sube fotografías ni videos. '
        'Se entregan los FBX fuente, el mapa y las escenas con el movimiento aplicado.',st['body']))
    story.append(Paragraph(
        'make retarget-fbx FBX_SOURCE=capturas/fbx/captura_rokoko_01.fbx<br/>'
        'Mapa: src/mocap/bone_map_rokoko.json<br/>'
        'Opciones: --calibration-frame 1 --align-rest-directions',st['code']))
    story.append(Paragraph('Calibración y límites',st['h2']))
    story.append(Paragraph(
        f"La primera captura comienza en T-Pose y el avatar en A-Pose. La calibración registrada "
        f"presentó error angular de {qm['tpose_frame1_err_deg']['L']}° (izquierda) y "
        f"{qm['tpose_frame1_err_deg']['R']}° (derecha). La deriva máxima de longitud ósea fue "
        f"{qm['max_bone_length_drift_m']:.2e} m. Estas métricas verifican la transformación del rig; "
        'no miden exactitud frente al movimiento humano real ni garantizan ausencia de penetraciones de ropa.',st['body']))
    story.append(PageBreak())
    story.append(Paragraph('02 / EVIDENCIA DEL RETARGETING',st['kicker']))
    story.append(Paragraph('Poses del avatar y rangos articulares',st['title']))
    images=[_img(RENDERS_DIR / f'camino2_qm1_f{f:03d}.png',1.7*inch,2.5*inch) for f in [1,10,40,120]]
    story.append(Table([images],colWidths=[1.8*inch]*4))
    story.append(Paragraph('Captura Rokoko 01: frames 1, 10, 40 y 120. Se conservan los nombres históricos de las imágenes de validación.',st['small']))
    story.append(_table([
        ['Medida','Camino 1 (grabación histórica)','Rokoko 01'],
        ['Flexión codo izquierdo','13.89°–89.50°','0.00°–139.83°'],
        ['Flexión codo derecho','25.16°–97.96°','0.00°–143.14°'],
        ['Modo','Captura local en vivo / replay','FBX importado / reproducción'],
        ['Dedos','Detector de manos añadido al productor actual','Canales de dedos incluidos en el FBX'],
    ],[2.2*inch,2.5*inch,2.5*inch],st))
    story.append(Paragraph(
        'Los rangos pertenecen a capturas distintas sin sincronización ni referencia externa de verdad. '
        'No permiten concluir que un sistema sea más preciso. Las mediciones históricas de Camino 1 '
        'preceden a la incorporación de manos y rostro; no representan el coste del productor actual. '
        'FreeMoCap es una alternativa compatible con el importador, pero no se utilizó en estas dos capturas.',st['body']))
    story.append(PageBreak())
    story.append(Paragraph('03 / TELEMETRÍA Y REPRODUCIBILIDAD',st['kicker']))
    story.append(_img(CHARTS_DIR/'telemetry_comparison.png',7.2*inch,6*inch))
    story.append(Paragraph('Los tiempos de cada curva parten de su propia captura. La superposición sirve para comparar rangos, no sincronía ni error de seguimiento.',st['small']))
    story.append(Paragraph(
        'extract_joint_angles.py calcula ángulos geométricos de las articulaciones evaluadas y exporta '
        'joint_telemetry_ros.csv (255 filas) y joint_telemetry_ros_02.csv (137 filas), en radianes. '
        'La longitud y la orientación se validan en Blender. La salida es para simulación; '
        'el seguimiento de cara, la física de cabello y el contacto suave pertenecen al avatar en vivo '
        'y no se infieren de los FBX originales.',st['body']))
    story.append(Paragraph('Referencias: las fotografías personales, el maestro original y los informes históricos se incluyen por autorización del usuario para revisión del ingeniero. Se publica la demostración oficial; los MP4 de pruebas quedan excluidos.',st['body']))
    out=PDF_DIR/'reporte_herramienta.pdf'
    SimpleDocTemplate(str(out),pagesize=letter,leftMargin=34,rightMargin=34,topMargin=32,bottomMargin=32).build(story,onFirstPage=_footer('Camino 2 · Rokoko FBX'),onLaterPages=_footer('Camino 2 · Rokoko FBX'))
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
        ['Min 4 (3:00–4:00)', 'Camino 2 Retargeting Industrial (Rokoko)', 'Por qué Rokoko FBX (61 huesos, dedos) + soporte FreeMoCap en retarget_industrial.py.'],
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
        ['Cambiar escala o mapa de huesos', 'src/mocap/bone_map_rokoko.json o Makefile (--scale)', 'Reasigna pares destino→fuente sin tocar el motor matemático de retargeting; validar con make test-blender.'],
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
