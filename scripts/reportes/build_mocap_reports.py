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
    modal_full = json.loads((ROOT / 'docs/mocap/validation_modal_live.json').read_text())
    qm = json.loads((ROOT / 'docs/mocap/validation_camino2_rokoko.json').read_text())
    return m1, m2, modal, modal_full, qm


def build_informe_camino_1(st, m1, m2, modal, modal_full, qm):
    out = PDF_DIR / 'Informe_Camino_A.pdf'
    doc = SimpleDocTemplate(str(out), pagesize=letter, leftMargin=0.65 * inch, rightMargin=0.65 * inch, topMargin=0.58 * inch, bottomMargin=0.62 * inch)
    story = []

    # Page 1: Cover + Real Evidence Overview
    story.append(Paragraph('INFORME TÉCNICO DE IMPLEMENTACIÓN · CAMINO 1 + INTEGRACIÓN GEMELO DIGITAL', st['kicker']))
    story.append(Paragraph('Captura Corporal Local, Retargeting en Blender 5.2 LTS y Telemetría ROS 2', st['title']))
    story.append(Paragraph(
        'Documento técnico actualizado con mediciones reales sobre capturas en video de cuerpo entero '
        '(<i>captura_persona_01.mp4</i> y <i>captura_persona_02.mp4</i>), validación modal en ventana viva con GPU NVIDIA, '
        'y contraste frente al Camino 2 industrial con Rokoko FBX.', st['body']))
    story.append(Paragraph('Las cifras históricas de Video 01/02 corresponden a captura de cuerpo; el productor vigente añade manos, rostro y contacto torso-muñeca (mediciones en docs/v3/MEJORAS.md). No son FPS garantizados del visor.', st['small']))
    story.append(Spacer(1, 4))
    kpi_rows = [
        ['Componente', 'Fuente / Escenario Ejecutado', 'Resultado Medido'],
        ['Camino 1 (Video 01)', 'captura_persona_01.mp4 (478×850 @ 30 fps)', f"{m1['tracked']}/{m1['frames']} frames (100%), prod. {m1['mean_producer_ms']:.2f} ms"],
        ['Camino 1 (Video 02)', 'captura_persona_02.mp4 (478×850 @ 30 fps)', f"{m2['tracked']}/{m2['frames']} frames (100%), prod. {m2['mean_producer_ms']:.2f} ms"],
        ['Blender Modal (Lite)', 'avatar_mocap_ligero.blend (TIMER 30 Hz)', f"{modal['applied']}/{modal['sent']} pkts, max tick {modal['max_tick_ms']:.3f} ms (<4 ms)"],
        ['Blender Modal (Full)', 'avatar_mocap.blend (escena completa)', f"{modal_full['applied']}/{modal_full['sent']} pkts, max tick {modal_full['max_tick_ms']:.3f} ms (<4 ms)"],
        ['Puente ROS 2 UDP 5006', 'ros2_bridge.py (JointState REP-103, 8 ejes)', '254/254 y 229/229 estados históricos; 182 msgs ROS 2 Humble reales'],
        ['Camino 2 Rokoko', 'captura_rokoko_01/02.fbx (255 + 137 f)', f"51 huesos, T-Pose err L={qm['tpose_frame1_err_deg']['L']}° R={qm['tpose_frame1_err_deg']['R']}°"],
    ]
    story.append(_table(kpi_rows, [1.55 * inch, 2.75 * inch, 2.9 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Evidencia de topología y retargeting (capturas independientes)', st['h2']))
    story.append(_img(CHARTS_DIR / 'visual_evidence_strip.png', 7.2 * inch, 3.25 * inch))
    story.append(Paragraph(
        'Izquierda a derecha: (1) Topología del avatar sin imágenes personales; '
        '(2) Avatar Viajero animado en Blender por Camino 1 en Frame 30; (3) Calibración Frame 1 T-Pose en Camino 2; '
        '(4) Flexión bilateral simétrica en Frame 120 de Camino 2.', st['small']))
    story.append(PageBreak())

    # Page 2: Avatar Topology, Weights & Identity
    story.append(Paragraph('01 / AVATAR HUMANOIDE CERRADO, IDENTIDAD Y PESOS', st['kicker']))
    story.append(Paragraph('Anatomía Cerrada, Identidad Fotográfica y Validación de Deformación', st['title']))
    img_row = [[
        _img(RENDERS_DIR / 'avatar_reposo.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'avatar_flexion.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'rostro_fotografico.png', 1.68 * inch, 2.35 * inch),
        _img(RENDERS_DIR / 'anatomia_wire.png', 1.68 * inch, 2.35 * inch),
    ]]
    gal = Table(img_row, colWidths=[1.8 * inch] * 4)
    gal.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')]))
    story.append(gal)
    story.append(Paragraph('Izquierda a derecha: reposo, flexión controlada, rostro con proyección fotográfica personal y topología anatómica cerrada.', st['small']))
    story.append(Spacer(1, 6))
    topo_rows = [
        ['Verificación QA / Rigging', 'Resultado Verificado en Blender 5.2 LTS'],
        ['Volumen Anatómico Cerrado (Mocap_Cuerpo_Cerrado)', '227 722 vértices · 227 724 caras · 1 componente conexa · 0 bordes abiertos'],
        ['Consistencia Topológica', '0 aristas no-manifold · 0 normales inconsistentes en superficie cerrada'],
        ['Escena Completa con Vestuario', '1 097 092 triángulos base (avatar_mocap.blend) + copia ligera + variante expresiva (231 440 tris)'],
        ['Esqueleto y Pesos (RIG_Viajero)', '57 huesos jerárquicos · sumas de pesos normalizadas verificadas sin NaN/inf'],
        ['Preservación de Longitudes Óseas', 'Escala constante (1,1,1); deriva máxima de longitud medida: 1.49e-07 m'],
    ]
    story.append(_table(topo_rows, [2.75 * inch, 4.45 * inch], st))
    story.append(Spacer(1, 8))
    story.append(Paragraph('Restricciones Cumplidas en Escena', st['h2']))
    story.append(Paragraph(
        'Se preservan intactos los archivos históricos (<i>viajero_v1_final.blend</i> y <i>viajero_v2_esculpido.blend</i>). '
        'El maestro <i>avatar_humanoide.blend</i> conserva las referencias fotográficas empaquetadas, mientras las animaciones '
        'mocap se hornean en copias dedicadas bajo <i>blender/activos/</i> manteniendo vestuario completo.', st['body']))
    story.append(PageBreak())

    # Page 3: Architecture & UDP Protocol
    story.append(Paragraph('02 / ARQUITECTURA DESACOPLADA Y CONTRATO UDP v1', st['kicker']))
    story.append(Paragraph('Separación Productor Externo ↔ Blender Modal No Bloqueante', st['title']))
    arch_rows = [
        ['Etapa', 'Módulo', 'Responsabilidad Técnica'],
        ['1. Captura e Inferencia', 'src/camino_1/mocap_producer.py', 'OpenCV lee webcam/MP4 sin espejo → RGB → MediaPipe Pose/Hand/FaceLandmarker (33 world landmarks en metros). Soporta --annotate-video para superposición 2D sin alterar flujo raw.'],
        ['2. Filtrado One Euro', 'src/mocap/core.py', 'Filtro One Euro adaptativo por coordenada (vigente: min_cutoff=1.5 Hz, beta=1.0; histórico: 1.0 Hz/0.03) + umbral visibilidad >= 0.6 y reset tras huecos > 0.5 s.'],
        ['3. Transporte UDP Local', '127.0.0.1:5005 / :5006', 'Datagrama JSON UTF-8 <= 60 KB (schema_version=1, UUID sesión, frame_id creciente, cuaterniones y telemetría). Validación estricta anti-NaN.'],
        ['4. Consumidor Blender', 'blender_consumer_modal.py', 'Socket UDP setblocking(False) drenado mediante wm.event_timer_add(1/30) con tope de 32 datagramas / 4 ms por tick. Retención en oclusión y estado STALE a 500 ms.'],
        ['5. Horneado y ROS 2', 'bake_mocap_recording.py / ros2_bridge.py', 'Horneado causal sample-and-hold sobre keyframes constantes + puente ROS 2 sensor_msgs/JointState de 8 articulaciones (con límites didácticos).'],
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
        '<b>4. Giro axial (twist), contacto y límites declarados:</b> La extensión de contacto y ROS 2 añade el plano de flexión '
        'hombro–codo–muñeca (<font face="Courier">left/right_shoulder_twist</font>) para completar 8 ejes en <font face="Courier">viajero_brazos.urdf</font> '
        'y margen frontal sobre el torso vestido (modo SOFT). Los límites en <i>ros2_bridge.py</i> son didácticos al no existir robot físico.', st['body']))
    story.append(PageBreak())

    # Page 5: Real Signal & Verification Results
    story.append(Paragraph('04 / VALIDACIÓN MEDIDA SOBRE CAPTURAS REALES Y PRUEBAS', st['kicker']))
    story.append(Paragraph('Desempeño Real del Productor MediaPipe, Receptor Modal y Puente ROS 2', st['title']))
    story.append(_img(CHARTS_DIR / 'camino1_pipeline_metrics.png', 7.2 * inch, 2.75 * inch))
    story.append(Spacer(1, 6))
    test_rows = [
        ['Suite / Validación', 'Condición de Ejecución', 'Resultado Verificado'],
        ['make test (38 unit tests)', 'tests/test_mocap*.py (matemática, UDP, contacto, manos/cara, URDF)', '38/38 OK'],
        ['make test-blender (8 scripts)', 'Blender 5.2 headless (modal, grabación, Rokoko, contacto, dedos, cara)', 'Suites reproducibles por Makefile'],
        ['test_modal_live.py (lite)', 'avatar_mocap_ligero.blend con TIMER real en vivo', f"{modal['applied']}/{modal['sent']} pkts, max tick {modal['max_tick_ms']:.3f} ms, errors=[]"],
        ['test_modal_live.py (full)', 'avatar_mocap.blend escena completa con TIMER real', f"{modal_full['applied']}/{modal_full['sent']} pkts, max tick {modal_full['max_tick_ms']:.3f} ms, errors=[]"],
        ['captura_persona_01 / 02', 'Videos reales MP4 (254f y 229f) → UDP → Bake + CSV', '100% tracking, 0% pérdida UDP 5006, mallas finitas'],
        ['test_retarget_rokoko.py', 'avatar_retargeting.blend (Rokoko 255f)', f"T-Pose err {qm['tpose_frame1_err_deg']['L']}°/{qm['tpose_frame1_err_deg']['R']}°, drift {qm['max_bone_length_drift_m']:.2e} m"],
    ]
    story.append(_table(test_rows, [1.85 * inch, 2.55 * inch, 2.8 * inch], st))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        'Nota técnica de medición: <i>mean_producer_ms</i> (17.75 ms y 18.41 ms) mide el ciclo histórico de cuerpo completo (lectura OpenCV + MediaPipe Pose + One Euro + UDP) '
        'por debajo de 33.3 ms (30 FPS). Con cuerpo + manos + cara sobre clip de 60 f se midieron 45.81 ms (GPU) / 46.47 ms (CPU) en docs/v3/MEJORAS.md.', st['small']))
    story.append(PageBreak())

    # Page 6: Requirements Checklist & References
    story.append(Paragraph('05 / CUMPLIMIENTO DE RÚBRICA Y TRAZABILIDAD', st['kicker']))
    story.append(Paragraph('Cierre Técnico Integral y Fuentes Documentadas', st['title']))
    req_rows = [
        ['Requisito de la Práctica', 'Evidencia Entregable', 'Estado'],
        ['Avatar cerrado, texturado y con pesos', 'avatar_humanoide.blend + avatar_humanoide_ligero.blend + QA JSON', 'LISTO'],
        ['Camino 1 captura real + código + ROS 2', 'mocap_producer.py, blender_consumer_modal.py, ros2_bridge.py + capturas reales', 'LISTO'],
        ['Camino 2 industrial + mapa + CSV + informe', 'retarget_industrial.py, bone_map_rokoko.json, 2 FBX Rokoko + CSV + PDF', 'LISTO'],
        ['Pruebas unitarias y headless Blender', 'make test (38/38) + make test-blender (8 scripts)', 'LISTO'],
        ['Presentación 7 min + video demostrativo', 'presentacion_defensa.pptx/.pdf (lista) + video_demostrativo_mocap.mp4 (en grabación 60–120 s)', 'EN CIERRE'],
        ['Historial Git progresivo y documentación', 'spec.md + prompt_history_ai.md + README.md + git_log.txt (commits 2.º integrante en curso)', 'EN CIERRE'],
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


def build_reporte_comparativo(st, m1, m2, modal, qm):
    """Informe técnico comparativo (3 páginas) según entregables.pdf, guía práctica y rúbrica."""
    story = [
        Paragraph('CAMINO 2 · INFORME TÉCNICO COMPARATIVO (NUBE FREEMIUM VS. PROCESAMIENTO LOCAL)', st['kicker']),
        Paragraph('Arquitectura Profunda en Nube, Latencia, Costos y Retargeting Rokoko FBX', st['title']),
        Paragraph(
            'Evaluación comparativa entre el <b>Camino 1 local en tiempo real</b> (MediaPipe Tasks + Filtro One Euro + UDP no bloqueante) '
            'y el <b>Camino 2 industrial</b> mediante exportación <b>Rokoko FBX</b> (y contraste con alternativas freemium como QuickMagic '
            'y locales multicámara como FreeMoCap). En los dos archivos FBX entregados se verificaron las cabeceras '
            '<b>Title: Rokoko FBX Export</b> y <b>Author: Rokoko</b>, corrigiendo la atribución previa a QuickMagic sin alterar bytes.',
            st['body'],
        ),
        Paragraph('1. Arquitectura de Visión Profunda en Nube vs. Inferencia Local Cuadro a Cuadro', st['h2']),
        Paragraph(
            '• <b>Redes profundas en la nube (Rokoko Video / QuickMagic):</b> El video monocular se procesa fuera del equipo local en servidores GPU. '
            'En la literatura estándar de estimación 3D monocular, estos pipelines combinan extractores espaciales convolucionales (CNN 2D) con '
            '<b>modelos temporales (Redes Convolucionales Temporales —TCN— o Transformers espaciotemporales)</b> que analizan ventanas de múltiples fotogramas '
            'para resolver ambigüedades de profundidad (<i>depth lifting</i> 2D→3D) e interpolar trayectorias durante <b>oclusiones breves</b>, seguidos de cinemática inversa '
            'sobre un esqueleto humano estándar. <i>Transparencia técnica:</i> las cabeceras FBX de Rokoko no divulgan la topología interna propietaria exacta de su red ni si la captura previa usó video, traje o guantes.<br/>'
            '• <b>Procesamiento local en tiempo real (Camino 1):</b> <i>MediaPipe PoseLandmarker</i> ejecuta inferencia liviana en CPU/GPU local cuadro a cuadro '
            'entregando 33 <i>pose_world_landmarks</i> (en metros centrados en caderas). Sin ventana futura para no añadir retardo, las oclusiones (<font face="Courier">visibility &lt; 0.60</font>) se gestionan mediante '
            '<b>retención explícita de la última pose válida</b> y suavizado causal con <i>One Euro Filter</i>.',
            st['body'],
        ),
        _img(CHARTS_DIR / 'camino2_flow_diagram.png', 7.2 * inch, 2.35 * inch),
        Spacer(1, 4),
        Paragraph('2. Procedencia Verificada de los Archivos FBX y Trazabilidad SHA-256', st['h2']),
    ]
    rows = [['Fuente FBX Original', 'Frames / FPS', 'Archivo Entregado y SHA-256 Verificado']]
    for idx, frames in [(1, 255), (2, 137)]:
        path = ROOT / f'capturas/fbx/captura_rokoko_{idx:02d}.fbx'
        digest = next((s['sha256'] for s in qm['sources'] if path.name in s['path']), '')
        rows.append([path.name, f'{frames} f @ 30 fps', f'animacion_capturada_rokoko_{idx:02d}.fbx<br/><font size="7">{digest}</font>'])
    story.append(_table(rows, [1.85 * inch, 1.15 * inch, 4.2 * inch], st, accent_header=ORANGE))
    story.append(PageBreak())

    # Page 2: Latency, Costs, Freemium Limitations + T-Pose vs A-Pose Resolution & Evidence
    story.append(Paragraph('02 / LATENCIA, COSTOS, CAPA FREEMIUM Y CALIBRACIÓN T-POSE ↔ A-POSE', st['kicker']),
                 )
    story.append(Paragraph('Comparativa Crítica de Operación, Costos y Resolución Cinemática', st['title']))
    comp_rows = [
        ['Criterio Técnico', 'Camino 1 (Local SDD)', 'Camino 2 (Nube Freemium)', 'FreeMoCap (Local Multicámara)'],
        ['Latencia / Modo', f"Tiempo real local: {m1['mean_producer_ms']:.2f}–{m2['mean_producer_ms']:.2f} ms/f (cuerpo) + {modal['max_tick_ms']:.2f} ms modal Blender", 'Offline por lotes: subida MP4 + cola en servidor + descarga FBX/BVH (minutos); streaming live requiere plan pago', 'Offline local; exige calibración previa y triangulación multicámara'],
        ['Costos y Capa Gratuita', '$0 (100% Open Source y local, sin cuentas ni suscripciones)', 'Capa Freemium con límites de minutos/créditos, marcas/resoluciones o plugins live de pago', '$0 software Open Source; requiere hardware (>=2 cámaras)'],
        ['Privacidad y Red', 'Cero dependencia de red; videos no salen del equipo', 'Dependencia total de internet y subida de video a servidores externos', '100% local; sin subida a la nube'],
        ['Oclusión y Dedos', 'Retención explícita si vis<0.6; añade 21 pts/mano y 15 exp. faciales locales (45.8 ms/f)', 'Suavizado temporal en nube; 51 huesos activos en FBX incl. 30 huesos de dedos (Finger1..5)', 'Alta robustez geométrica por triangulación multiángulo'],
        ['Integración ROS 2', 'Directa en vivo por UDP :5006 -> JointState (8 ejes REP-103)', 'Extracción offline cuadro a cuadro vía extract_joint_angles.py -> CSV', 'Compatible con retarget_industrial.py vía BVH/FBX'],
    ]
    story.append(_table(comp_rows, [1.25 * inch, 2.05 * inch, 2.1 * inch, 1.8 * inch], st))
    story.append(Spacer(1, 5))
    story.append(Paragraph('Resolución Matemática T-Pose vs. A-Pose y Stubs Dummy del Importador FBX', st['h2']))
    story.append(Paragraph(
        f"Las capturas Rokoko inician en Frame 1 en <b>T-Pose horizontal</b> (<font face='Courier'>LeftArm=(+1,0,0)</font>), mientras "
        f"<i>RIG_Viajero</i> fue modelado en <b>A-Pose</b> (brazos a ~53° hacia abajo). Además, el importador FBX de Blender deja colas dummy "
        f"invertidas. Con <font face='Courier'>--align-rest-directions</font> en <i>retarget_industrial.py</i> se mide la dirección anatómica real "
        f"(<font face='Courier'>child.head - bone.head</font>) tras alinear el marco corporal, rotando el reposo al arco mínimo antes de aplicar los deltas. "
        f"Validación medida: error T-Pose Frame 1 = <b>{qm['tpose_frame1_err_deg']['L']}° (L) / {qm['tpose_frame1_err_deg']['R']}° (R)</b> y deriva de longitud ósea = <b>{qm['max_bone_length_drift_m']:.2e} m</b>.",
        st['body'],
    ))
    images = [_img(RENDERS_DIR / f'camino2_qm1_f{f:03d}.png', 1.65 * inch, 1.95 * inch) for f in [1, 10, 40, 120]]
    gal = Table([images], colWidths=[1.8 * inch] * 4)
    gal.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER')]))
    story.append(gal)
    story.append(Paragraph('Evidencia visual Rokoko 01 en RIG_Viajero: F1 (T-Pose calibrada), F10 (descenso A-Pose), F40 y F120.', st['small']))
    story.append(PageBreak())

    # Page 3: Telemetry & ROS 2 Reproducibility
    story.append(Paragraph('03 / TELEMETRÍA ARTICULAR COMPARATIVA Y REPRODUCIBILIDAD ROS 2', st['kicker']))
    story.append(_img(CHARTS_DIR / 'telemetry_comparison.png', 7.2 * inch, 4.95 * inch))
    story.append(Spacer(1, 4))
    story.append(_table([
        ['Medida Observada', 'Camino 1 (grabación histórica)', 'Camino 2 (Rokoko 01)'],
        ['Flexión codo izquierdo / derecho', '13.89°–89.50°  /  25.16°–97.96°', '0.00°–139.83°  /  0.00°–143.14°'],
        ['Elevación hombro / Rodilla der.', '7.4°–85.9°  /  19.4°–32.6°', '7.2°–90.0°  /  0.0°–17.6°'],
        ['Comando reproducible / Salida', 'make mocap-video / ros2_bridge.py', 'make retarget-fbx + extract_joint_angles.py -> CSV (255 y 137 filas)'],
    ], [2.1 * inch, 2.35 * inch, 2.75 * inch], st, accent_header=ORANGE))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        '<b>Alcance y límites declarados:</b> Las curvas pertenecen a capturas independientes sin sincronización ni referencia externa de verdad; '
        'sirven para comparar rangos dinámicos, no error absoluto de seguimiento. <i>extract_joint_angles.py</i> calcula ángulos geométricos en radianes '
        'para alimentar <font face="Courier">joint_trajectory_controller</font> en ROS 2 (sin hardware físico ni URDF certificado en este repositorio). '
        'Comando exacto: <font face="Courier">make retarget-fbx FBX_SOURCE=capturas/fbx/captura_rokoko_01.fbx MAP=src/mocap/bone_map_rokoko.json CAL_FRAME=1</font>.',
        st['small'],
    ))
    out = PDF_DIR / 'reporte_herramienta.pdf'
    SimpleDocTemplate(str(out), pagesize=letter, leftMargin=34, rightMargin=34, topMargin=30, bottomMargin=30).build(
        story, onFirstPage=_footer('Camino 2 · Informe Comparativo Industrial'), onLaterPages=_footer('Camino 2 · Informe Comparativo Industrial')
    )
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
        ['Min 2 (1:00–2:00)', 'Camino 1 en Vivo (Video + Terminal + Blender)', 'MediaPipe 33 world landmarks → One Euro (fc = 1.5 + 1.0|d|; hist. 1 + 0.03|d|) → UDP 5005/5006 no bloqueante.'],
        ['Min 3 (2:00–3:00)', 'Camino 1 Telemetría y Oclusión / STALE', 'Base local (inverse(base)*Q), retención ante oclusión, estado STALE 500 ms y ROS 2 JointState (8 ejes).'],
        ['Min 4 (3:00–4:00)', 'Camino 2 Retargeting Industrial (Rokoko)', 'Por qué Rokoko FBX (51 huesos mapeados, dedos) + soporte FreeMoCap en retarget_industrial.py.'],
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
        'make test && make test-blender              # Verifica núcleo Python (38) + Blender headless (8)\n'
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
    m1, m2, modal, modal_full, qm = _load_metrics()
    p1 = build_informe_camino_1(st, m1, m2, modal, modal_full, qm)
    p2 = build_reporte_comparativo(st, m1, m2, modal, qm)
    p3 = build_guia_defensa(st)
    print('PDFs generated:', p1, p2, p3)


if __name__ == '__main__':
    main()
