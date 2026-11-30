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
            color='#F97316', lw=2.0, label='Camino 2 Codo Izq (QuickMagic FBX)')
    ax.plot(c2['timestamp_s'], [math.degrees(x) for x in c2['right_elbow_flex_rad']],
            color='#FB923C', lw=1.5, ls='--', label='Camino 2 Codo Der')
    ax.set_title('Comparativa de Flexión de Codo: Camino 1 (MediaPipe Local) vs Camino 2 (QuickMagic FBX)',
                 fontweight='bold', color='#0F172A', pad=8)
    ax.set_ylabel('Flexión (°) [geométrica]')
    ax.set_ylim(-5, 160)
    ax.legend(loc='upper right', fontsize=8, ncol=2, frameon=True)

    # Panel 2: Shoulder elevation comparison + T-pose calibration marker
    ax = axes[1]
    ax.plot(c1['timestamp_s'], [math.degrees(x) for x in c1['left_shoulder_elevation_rad']],
            color='#0284C7', lw=1.8, label='Camino 1 Elevación Hombro Izq')
    ax.plot(c2['timestamp_s'], [math.degrees(x) for x in c2['left_shoulder_elevation_rad']],
            color='#EA580C', lw=2.0, label='Camino 2 Elevación Hombro Izq (QuickMagic)')
    ax.axhline(90.0, color='#64748B', ls=':', lw=1.2, label='Horizontal T-Pose (90° = 1.571 rad)')
    ax.annotate('F1: T-Pose calibrada\n(0.0002° error)', xy=(0.0, 90.0), xytext=(0.7, 98.0),
                arrowprops=dict(arrowstyle='->', color='#EA580C', lw=1.2),
                fontsize=8.5, fontweight='bold', color='#9A3412')
    ax.set_title('Elevación Bilateral de Hombro y Resolución T-Pose (QuickMagic) ↔ A-Pose (RIG_Viajero)',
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
    ax.set_title('Rango Dinámico Medido por Articulación (Sesión Real captura_persona_01 vs quickmagic_01)',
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
    """Compone tira visual 4 paneles: landmarks 2D, Blender C1 F30, QuickMagic C2 F1 T-Pose, C2 F120."""
    # Extract exact annotated frame 30 from camino1_landmarks_01.mp4 via OpenCV if needed
    import cv2
    cap = cv2.VideoCapture(str(ROOT / 'media/renders/mocap/camino1_landmarks_01.mp4'))
    cap.set(cv2.CAP_PROP_POS_FRAMES, 30)
    ok, frame = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError('No se pudo leer frame 30 de camino1_landmarks_01.mp4')
    lm_img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    sources = [
        (lm_img, '1. Video Real + MediaPipe (F30)'),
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


def main():
    p1 = build_telemetry_comparison()
    p2 = build_camino1_metrics_chart()
    p3 = build_visual_evidence_strip()
    print('Charts generated:', p1, p2, p3)


if __name__ == '__main__':
    main()
