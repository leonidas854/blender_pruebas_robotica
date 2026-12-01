"""Genera gráficos comparativos reales de telemetría Camino 1 vs Camino 2 desde CSVs y métricas medidas."""
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
CHARTS_DIR = ROOT / 'docs/mocap/charts'


def _read_csv(path: Path):
    with path.open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    data = {k: [] for k in rows[0]}
    for r in rows:
        for k, v in r.items():
            data[k].append(float(v))
    return data


def build_telemetry_comparison():
    c1 = _read_csv(ROOT / 'capturas/datos/joint_telemetry_camino1.csv')
    c2 = _read_csv(ROOT / 'capturas/datos/joint_telemetry_ros.csv')

    plt.rcParams.update({
        'font.size': 10,
        'axes.edgecolor': '#CBD5E1',
        'axes.grid': True,
        'grid.color': '#E2E8F0',
        'grid.linestyle': '--',
        'grid.alpha': 0.8,
    })

    fig, axes = plt.subplots(3, 1, figsize=(10.5, 9.2), dpi=180)
    fig.patch.set_facecolor('#FFFFFF')

    # Panel 1: Elbow flexion comparison
    ax = axes[0]
    ax.plot(c1['timestamp_s'], [math.degrees(x) for x in c1['left_elbow_flex_rad']],
            color='#0EA5E9', lw=1.8, label='Camino 1 Codo Izq (MediaPipe + One Euro)')
    ax.plot(c1['timestamp_s'], [math.degrees(x) for x in c1['right_elbow_flex_rad']],
            color='#38BDF8', lw=1.4, ls='--', label='Camino 1 Codo Der')
    ax.plot(c2['timestamp_s'], [math.degrees(x) for x in c2['left_elbow_flex_rad']],
            color='#F97316', lw=2.0, label='Camino 2 Codo Izq (Rokoko FBX)')
    ax.plot(c2['timestamp_s'], [math.degrees(x) for x in c2['right_elbow_flex_rad']],
            color='#FB923C', lw=1.5, ls='--', label='Camino 2 Codo Der')
    ax.set_title('Comparativa de Flexión de Codo: Camino 1 (MediaPipe Local) vs Camino 2 (Rokoko FBX)',
                 fontweight='bold', color='#0F172A', pad=8)
    ax.set_ylabel('Flexión (°) [geométrica]')
    ax.set_ylim(-5, 160)
    ax.legend(loc='upper right', fontsize=8, ncol=2, frameon=True)

    # Panel 2: Shoulder elevation comparison + T-pose calibration marker
    ax = axes[1]
    ax.plot(c1['timestamp_s'], [math.degrees(x) for x in c1['left_shoulder_elevation_rad']],
            color='#0284C7', lw=1.8, label='Camino 1 Elevación Hombro Izq')
    ax.plot(c2['timestamp_s'], [math.degrees(x) for x in c2['left_shoulder_elevation_rad']],
            color='#EA580C', lw=2.0, label='Camino 2 Elevación Hombro Izq (Rokoko)')
    ax.axhline(90.0, color='#64748B', ls=':', lw=1.2, label='Horizontal T-Pose (90° = 1.571 rad)')
    ax.annotate('F1: T-Pose calibrada\n(0.0002° error)', xy=(0.0, 90.0), xytext=(0.7, 98.0),
                arrowprops=dict(arrowstyle='->', color='#EA580C', lw=1.2),
                fontsize=8.5, fontweight='bold', color='#9A3412')
    ax.set_title('Elevación Bilateral de Hombro y Resolución T-Pose (Rokoko) ↔ A-Pose (RIG_Viajero)',
                 fontweight='bold', color='#0F172A', pad=8)
    ax.set_ylabel('Elevación (°)')
    ax.set_ylim(0, 118)
    ax.legend(loc='upper right', fontsize=8.5, frameon=True)

    # Panel 3: Dynamic range summary (max - min degrees across joints)
    ax = axes[2]
    joints = [
        ('Codo Izq', 'left_elbow_flex_rad'),
        ('Codo Der', 'right_elbow_flex_rad'),
        ('Hombro Elev Izq', 'left_shoulder_elevation_rad'),
        ('Hombro Elev Der', 'right_shoulder_elevation_rad'),
        ('Rodilla Izq', 'left_knee_flex_rad'),
        ('Rodilla Der', 'right_knee_flex_rad'),
    ]
    labels = [j[0] for j in joints]
    r1 = [math.degrees(max(c1[col]) - min(c1[col])) for _, col in joints]
    r2 = [math.degrees(max(c2[col]) - min(c2[col])) for _, col in joints]
    xs = list(range(len(joints)))
    w = 0.36
    b1 = ax.bar([x - w / 2 for x in xs], r1, width=w, color='#0EA5E9', label='Camino 1 (rango dinámico °)')
    b2 = ax.bar([x + w / 2 for x in xs], r2, width=w, color='#F97316', label='Camino 2 (rango dinámico °)')
    for rect in list(b1) + list(b2):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 1.8, f'{h:.1f}°', ha='center', va='bottom', fontsize=7.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel('Rango dinámico (°)')
    ax.set_ylim(0, 165)
    ax.set_title('Rango Dinámico Medido por Articulación (Sesión Real captura_persona_01 vs rokoko_01)',
                 fontweight='bold', color='#0F172A', pad=8)
    ax.legend(loc='upper right', fontsize=8.5, frameon=True)

    plt.tight_layout(h_pad=1.6)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    out = CHARTS_DIR / 'telemetry_comparison.png'
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def build_camino1_metrics_chart():
    m1 = json.loads((ROOT / 'docs/mocap/camino1_persona_01_metrics.json').read_text())
    m2 = json.loads((ROOT / 'docs/mocap/camino1_persona_02_metrics.json').read_text())
    modal = json.loads((ROOT / 'docs/mocap/validation_modal_lite.json').read_text())

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.8), dpi=180)
    fig.patch.set_facecolor('#FFFFFF')

    cats = ['Video 01\n(254 frames)', 'Video 02\n(229 frames)']
    tracked_pct = [100.0 * m1['tracked'] / m1['frames'], 100.0 * m2['tracked'] / m2['frames']]
    lat_ms = [m1['mean_producer_ms'], m2['mean_producer_ms']]

    bars1 = ax1.bar(cats, tracked_pct, color=['#0EA5E9', '#0284C7'], width=0.45)
    for b, n in zip(bars1, [m1['tracked'], m2['tracked']]):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() - 12, f'{b.get_height():.1f}%\n({n} pkts)',
                 ha='center', va='top', color='white', fontweight='bold', fontsize=9)
    ax1.set_ylim(0, 115)
    ax1.set_ylabel('Tracking & Entrega UDP 5006 (%)')
    ax1.set_title('Tasa de Detección Real (MediaPipe Tasks) y ROS 2 Bridge', fontweight='bold', fontsize=9.5)
    ax1.grid(axis='y', ls='--', alpha=0.6)

    perf_labels = ['Productor Vid 01\n(MediaPipe+1€)', 'Productor Vid 02\n(MediaPipe+1€)', 'Blender Modal\nMax Tick (RTX3070)']
    perf_vals = [lat_ms[0], lat_ms[1], modal['max_tick_ms']]
    bars2 = ax2.bar(perf_labels, perf_vals, color=['#10B981', '#059669', '#6366F1'], width=0.5)
    ax2.axhline(33.3, color='#EF4444', ls='--', lw=1.2, label='Presupuesto 30 FPS (33.3 ms)')
    ax2.axhline(4.0, color='#6366F1', ls=':', lw=1.2, label='Presupuesto drain modal (4.0 ms)')
    for b in bars2:
        ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f'{b.get_height():.2f} ms',
                 ha='center', va='bottom', fontsize=8.5, fontweight='bold')
    ax2.set_ylim(0, 38)
    ax2.set_ylabel('Tiempo (ms)')
    ax2.set_title('Latencia Medida en Pipeline Local Real', fontweight='bold', fontsize=9.5)
    ax2.legend(loc='upper right', fontsize=7.5)
    ax2.grid(axis='y', ls='--', alpha=0.6)

    plt.tight_layout()
    out = CHARTS_DIR / 'camino1_pipeline_metrics.png'
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def build_visual_evidence_strip():
    """Compone tira visual 4 paneles: landmarks 2D, Blender C1 F30, Rokoko C2 F1 T-Pose, C2 F120."""
    sources = [
        (Image.open(ROOT / 'media/renders/mocap/anatomia_wire.png'), '1. Topologia del avatar'),
        (Image.open(ROOT / 'media/renders/mocap/camino1_p1_f030.png'), '2. Camino 1 Blender (F30)'),
        (Image.open(ROOT / 'media/renders/mocap/camino2_qm1_f001.png'), '3. Camino 2 Calibración T-Pose (F1)'),
        (Image.open(ROOT / 'media/renders/mocap/camino2_qm1_f120.png'), '4. Camino 2 Retargeting (F120)'),
    ]
    pw, ph = 360, 640
    header = 38
    canvas = Image.new('RGB', (pw * 4 + 30, ph + header + 16), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
    except Exception:
        font = ImageFont.load_default()
    for i, (im, label) in enumerate(sources):
        x0 = 6 + i * (pw + 6)
        resized = im.convert('RGB').resize((pw, ph), Image.Resampling.LANCZOS)
        canvas.paste(resized, (x0, header + 8))
        draw.text((x0 + 8, 12), label, fill=(241, 245, 249), font=font)
    out = CHARTS_DIR / 'visual_evidence_strip.png'
    canvas.save(out)
    return out


def build_camino2_flow_diagram():
    """Genera diagrama comparativo de flujo: Camino 1 local vs Camino 2 nube Freemium / FreeMoCap."""
    from matplotlib.patches import FancyBboxPatch

    fig, ax = plt.subplots(figsize=(10.5, 3.35), dpi=180)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 34)
    ax.axis('off')

    def box(x, y, w, h, title, sub, edge, fill):
        patch = FancyBboxPatch(
            (x, y), w, h, boxstyle='round,pad=0.35,rounding_size=0.9',
            linewidth=1.3, edgecolor=edge, facecolor=fill,
        )
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h * 0.65, title, ha='center', va='center',
                fontsize=8.2, fontweight='bold', color='#0F172A')
        ax.text(x + w / 2, y + h * 0.28, sub, ha='center', va='center',
                fontsize=7.0, color='#334155')

    def arrow(x1, y1, x2, y2, color='#475569'):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color=color, lw=1.4))

    # Row 1: Camino 1 (Local Tiempo Real)
    ax.text(1.0, 31.2, 'CAMINO 1 · Procesamiento Local Tiempo Real (100% Offline, $0)',
            fontsize=8.8, fontweight='bold', color='#0284C7')
    box(1.5, 22.0, 17.5, 7.2, '1. OpenCV + Webcam', 'Lectura 30 FPS\nsin espejo', '#0284C7', '#F0F9FF')
    box(22.0, 22.0, 21.0, 7.2, '2. MediaPipe Tasks', '33 world landmarks (m)\n+ manos/rostro opcional', '#0284C7', '#F0F9FF')
    box(46.0, 22.0, 18.0, 7.2, '3. Filtro One Euro', 'fc_min=1.5 Hz, beta=1.0\nretención vis < 0.6', '#0284C7', '#F0F9FF')
    box(67.0, 22.0, 15.0, 7.2, '4. UDP No Bloq.', 'JSON :5005 / :5006\n<=60 KB, sin retry', '#0284C7', '#F0F9FF')
    box(85.0, 22.0, 13.5, 7.2, '5. Blender + ROS2', 'Modal TIMER 30Hz\nJointState 8 ejes', '#059669', '#ECFDF5')
    for x1, x2 in [(19.3, 21.7), (43.3, 45.7), (64.3, 66.7), (82.3, 84.7)]:
        arrow(x1, 25.6, x2, 25.6, '#0284C7')

    # Row 2: Camino 2 (Nube Freemium / Rokoko FBX)
    ax.text(1.0, 18.0, 'CAMINO 2 · Flujo Industrial Freemium en Nube (Rokoko / QuickMagic) + Respaldo Local (FreeMoCap)',
            fontsize=8.8, fontweight='bold', color='#EA580C')
    box(1.5, 8.8, 17.5, 7.2, '1. Video Monocular', 'Subida a nube\n(o >=2 cams FreeMoCap)', '#EA580C', '#FFF7ED')
    box(22.0, 8.8, 21.0, 7.2, '2. Red Profunda Nube', 'CNN espacial + temporal /\nTransformer (prof./oclusión)', '#EA580C', '#FFF7ED')
    box(46.0, 8.8, 18.0, 7.2, '3. Exportación FBX', 'Rokoko FBX (51 huesos)\nincluye 30 de dedos', '#EA580C', '#FFF7ED')
    box(67.0, 8.8, 15.0, 7.2, '4. Calibración T<->A', 'retarget_industrial.py\nchild.head-bone.head', '#EA580C', '#FFF7ED')
    box(85.0, 8.8, 13.5, 7.2, '5. Telemetría CSV', 'extract_joint_angles\nROS2 trajectory', '#7C3AED', '#F5F3FF')
    for x1, x2 in [(19.3, 21.7), (43.3, 45.7), (64.3, 66.7), (82.3, 84.7)]:
        arrow(x1, 12.4, x2, 12.4, '#EA580C')

    # Bottom note
    ax.text(1.5, 3.5,
            'Nota: en Camino 2, FreeMoCap ofrece alternativa local gratuita multicámara compatible con BVH/FBX sin dependencia de nube ni créditos.',
            fontsize=7.6, color='#475569', style='italic')

    plt.tight_layout(pad=0.3)
    out = CHARTS_DIR / 'camino2_flow_diagram.png'
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


def main():
    p1 = build_telemetry_comparison()
    p2 = build_camino1_metrics_chart()
    p3 = build_visual_evidence_strip()
    p4 = build_camino2_flow_diagram()
    print('Charts generated:', p1, p2, p3, p4)


if __name__ == '__main__':
    main()
