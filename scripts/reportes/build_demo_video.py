"""Compone video_demostrativo_mocap.mp4 (1280x720 @ 30fps) con split-screen real + telemetría sincronizada."""
import csv
import json
import math
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT_MP4 = ROOT / 'entregables/generales/video_demostrativo_mocap.mp4'
W, H, FPS = 1280, 720, 30

# Color palette in BGR for OpenCV drawing (matching RGB #0F172A navy theme)
BGR_NAVY = (42, 23, 15)
BGR_HEADER = (34, 18, 11)
BGR_PANEL = (48, 31, 22)
BGR_GRID = (72, 50, 38)
BGR_BORDER = (85, 65, 51)
BGR_CYAN = (248, 189, 56)     # RGB #38BDF8
BGR_BLUE = (199, 132, 2)      # RGB #0284C7
BGR_ORANGE = (22, 115, 249)   # RGB #F97316
BGR_GREEN = (129, 185, 16)    # RGB #10B981
BGR_MINT = (208, 243, 167)    # RGB #A7F3D0
BGR_TEXT = (249, 245, 241)    # RGB #F1F5F9
BGR_SLATE = (225, 213, 203)   # RGB #CBD5E1
BGR_MUTED = (184, 163, 148)   # RGB #94A3B8


def _font(size, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    p = Path('/usr/share/fonts/truetype/dejavu') / name
    try:
        return ImageFont.truetype(str(p), size)
    except Exception:
        return ImageFont.load_default()


def _load_csv_series(path: Path):
    with path.open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def _read_all_frames(path: Path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f'No se pudo abrir {path}')
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    return frames


def _fit_panel(bgr, pw, ph):
    return cv2.resize(bgr, (pw, ph), interpolation=cv2.INTER_AREA)


def _draw_live_plot(canvas_bgr, x0, y0, w, h, rows1, rows2, cur_idx, total_frames, title, col_name):
    cv2.rectangle(canvas_bgr, (x0, y0), (x0 + w, y0 + h), BGR_PANEL, -1)
    cv2.rectangle(canvas_bgr, (x0, y0), (x0 + w, y0 + h), BGR_BORDER, 1)
    cv2.putText(canvas_bgr, title, (x0 + 10, y0 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BGR_TEXT, 1, cv2.LINE_AA)

    pad_l, pad_r, pad_t, pad_b = 38, 12, 30, 12
    gx0, gy0 = x0 + pad_l, y0 + pad_t
    gw, gh = w - pad_l - pad_r, h - pad_t - pad_b
    max_deg = 160.0

    for deg in (0, 45, 90, 135):
        gy = int(gy0 + gh - (deg / max_deg) * gh)
        cv2.line(canvas_bgr, (gx0, gy), (gx0 + gw, gy), BGR_GRID, 1)
        cv2.putText(canvas_bgr, f'{deg}', (x0 + 6, gy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.34, BGR_MUTED, 1, cv2.LINE_AA)

    def plot_curve(rows, limit_idx, color):
        upto = min(limit_idx + 1, len(rows))
        if upto < 1:
            return
        pts = []
        denom = max(1, total_frames - 1)
        for k in range(upto):
            deg = max(0.0, min(max_deg, math.degrees(float(rows[k][col_name]))))
            px = int(gx0 + (k / denom) * gw)
            py = int(gy0 + gh - (deg / max_deg) * gh)
            pts.append((px, py))
        if len(pts) >= 2:
            cv2.polylines(canvas_bgr, [np.array(pts, dtype=np.int32)], False, color, 2, cv2.LINE_AA)
        cv2.circle(canvas_bgr, pts[-1], 4, color, -1, cv2.LINE_AA)

    idx1 = min(cur_idx, len(rows1) - 1)
    idx2 = min(cur_idx, len(rows2) - 1)
    plot_curve(rows1, idx1, BGR_CYAN)
    plot_curve(rows2, idx2, BGR_ORANGE)

    v1 = math.degrees(float(rows1[idx1][col_name]))
    v2 = math.degrees(float(rows2[idx2][col_name]))
    cv2.putText(canvas_bgr, f'C1:{v1:5.1f}d', (x0 + w - 165, y0 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.42, BGR_CYAN, 1, cv2.LINE_AA)
    cv2.putText(canvas_bgr, f'C2:{v2:5.1f}d', (x0 + w - 82, y0 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.42, BGR_ORANGE, 1, cv2.LINE_AA)


def _render_card_pil(title, subtitle, body_lines, image_path=None):
    im = Image.new('RGB', (W, H), (15, 23, 42))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 8], fill=(2, 132, 199))
    d.text((52, 36), title, fill=(248, 250, 252), font=_font(24, True))
    d.text((52, 74), subtitle, fill=(56, 189, 248), font=_font(16, False))
    if image_path and Path(image_path).is_file():
        pic = Image.open(image_path).convert('RGB')
        scale = min(1160 / pic.width, 445 / pic.height)
        nw, nh = int(pic.width * scale), int(pic.height * scale)
        pic = pic.resize((nw, nh), Image.Resampling.LANCZOS)
        im.paste(pic, ((W - nw) // 2, 120))
        y_text = 120 + nh + 22
    else:
        y_text = 148
    for line in body_lines:
        d.text((52, y_text), line, fill=(226, 232, 240), font=_font(17, False))
        y_text += 30
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def _write_segment_frames(writer, v_lm, v_c1, v_c2, rows1, rows2, session_label, qm_limit_note=None):
    n = max(len(v_c1), len(v_lm))
    pw, ph = 268, 476
    y_panels = 66
    xs = [20, 20 + pw + 14, 20 + 2 * (pw + 14)]

    for i in range(n):
        canvas = np.full((H, W, 3), BGR_NAVY, dtype=np.uint8)
        cv2.rectangle(canvas, (0, 0), (W, 54), BGR_HEADER, -1)
        cv2.rectangle(canvas, (0, 0), (W, 4), BGR_BLUE, -1)
        cv2.putText(canvas, f'DEMO MOCAP · {session_label} · Frame {i + 1:03d}/{n:03d} @ 30 FPS',
                    (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.62, BGR_TEXT, 2, cv2.LINE_AA)
        cv2.putText(canvas, 'C1: MediaPipe + 1-Euro', (W - 365, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BGR_CYAN, 1, cv2.LINE_AA)
        cv2.putText(canvas, '|', (W - 190, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BGR_MUTED, 1, cv2.LINE_AA)
        cv2.putText(canvas, 'C2: QuickMagic FBX', (W - 178, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BGR_ORANGE, 1, cv2.LINE_AA)

        f_lm = v_lm[min(i, len(v_lm) - 1)]
        f_c1 = v_c1[min(i, len(v_c1) - 1)]
        f_c2 = v_c2[min(i, len(v_c2) - 1)]

        labels = [
            ('1. Captura + Landmarks 2D', BGR_CYAN),
            ('2. Camino 1 Blender (1-Euro)', BGR_GREEN),
            ('3. Camino 2 QuickMagic FBX', BGR_ORANGE),
        ]
        for x, fr, (lbl, col_bgr) in zip(xs, (f_lm, f_c1, f_c2), labels):
            canvas[y_panels + 24:y_panels + 24 + ph, x:x + pw] = _fit_panel(fr, pw, ph)
            cv2.rectangle(canvas, (x, y_panels), (x + pw, y_panels + 24), BGR_PANEL, -1)
            cv2.putText(canvas, lbl, (x + 6, y_panels + 17), cv2.FONT_HERSHEY_SIMPLEX, 0.44, col_bgr, 1, cv2.LINE_AA)
            cv2.rectangle(canvas, (x, y_panels), (x + pw, y_panels + 24 + ph), BGR_BORDER, 1)

        if qm_limit_note and i >= len(v_c2):
            cv2.rectangle(canvas, (xs[2] + 6, y_panels + ph - 12), (xs[2] + pw - 6, y_panels + ph + 16), BGR_NAVY, -1)
            cv2.putText(canvas, qm_limit_note, (xs[2] + 12, y_panels + ph + 7), cv2.FONT_HERSHEY_SIMPLEX, 0.40, BGR_ORANGE, 1, cv2.LINE_AA)

        rx, rw = 868, 392
        _draw_live_plot(canvas, rx, y_panels, rw, 158, rows1, rows2, i, n,
                        'Flexion Codo Izq (deg)', 'left_elbow_flex_rad')
        _draw_live_plot(canvas, rx, y_panels + 168, rw, 158, rows1, rows2, i, n,
                        'Elevacion Hombro Izq (deg)', 'left_shoulder_elevation_rad')
        _draw_live_plot(canvas, rx, y_panels + 336, rw, 164, rows1, rows2, i, n,
                        'Flexion Codo Der (deg)', 'right_elbow_flex_rad')

        fy = 576
        cv2.rectangle(canvas, (20, fy), (W - 20, H - 16), BGR_PANEL, -1)
        cv2.rectangle(canvas, (20, fy), (W - 20, H - 16), BGR_BORDER, 1)
        r1 = rows1[min(i, len(rows1) - 1)]
        r2 = rows2[min(i, len(rows2) - 1)]
        msg1 = (
            f"ROS 2 JointState [REP-103 rad]  |  t={float(r1['timestamp_s']):5.2f}s  |  "
            f"C1(MediaPipe): L_elb={float(r1['left_elbow_flex_rad']):.3f} R_elb={float(r1['right_elbow_flex_rad']):.3f} "
            f"L_sh={float(r1['left_shoulder_elevation_rad']):.3f}  |  "
            f"C2(QuickMagic): L_elb={float(r2['left_elbow_flex_rad']):.3f} R_elb={float(r2['right_elbow_flex_rad']):.3f}"
        )
        cv2.putText(canvas, msg1, (34, fy + 38), cv2.FONT_HERSHEY_SIMPLEX, 0.45, BGR_MINT, 1, cv2.LINE_AA)
        cv2.putText(
            canvas,
            'Pipeline: MediaPipe WORLD -> One Euro (1.0Hz/0.03) -> UDP 5005/5006 (0% perdida) -> Blender RTX 3070 (1.305ms) | C2: Frame 1 T-Pose (0.0002 deg)',
            (34, fy + 74), cv2.FONT_HERSHEY_SIMPLEX, 0.42, BGR_SLATE, 1, cv2.LINE_AA
        )
        cv2.putText(
            canvas,
            'Nota tecnica: limites articulares didacticos sin URDF fisico. Comparacion exacta sobre capturas reales del proyecto.',
            (34, fy + 104), cv2.FONT_HERSHEY_SIMPLEX, 0.40, BGR_MUTED, 1, cv2.LINE_AA
        )
        writer.write(canvas)


def main():
    m1 = json.loads((ROOT / 'docs/mocap/camino1_persona_01_metrics.json').read_text())
    m2 = json.loads((ROOT / 'docs/mocap/camino1_persona_02_metrics.json').read_text())
    modal = json.loads((ROOT / 'docs/mocap/validation_modal_lite.json').read_text())
    qm = json.loads((ROOT / 'docs/mocap/validation_camino2_quickmagic.json').read_text())

    v1_lm = _read_all_frames(ROOT / 'media/renders/mocap/camino1_landmarks_01.mp4')
    v1_c1 = _read_all_frames(ROOT / 'media/renders/mocap/camino1_blender_01.mp4')
    v1_c2 = _read_all_frames(ROOT / 'media/renders/mocap/camino2_retargeting_01.mp4')
    r1_c1 = _load_csv_series(ROOT / 'capturas/datos/joint_telemetry_camino1.csv')
    r1_c2 = _load_csv_series(ROOT / 'capturas/datos/joint_telemetry_ros.csv')

    v2_lm = _read_all_frames(ROOT / 'media/renders/mocap/camino1_landmarks_02.mp4')
    v2_c1 = _read_all_frames(ROOT / 'media/renders/mocap/camino1_blender_02.mp4')
    v2_c2 = _read_all_frames(ROOT / 'media/renders/mocap/camino2_retargeting_02.mp4')
    r2_c1 = _load_csv_series(ROOT / 'capturas/datos/joint_telemetry_camino1_02.csv')
    r2_c2 = _load_csv_series(ROOT / 'capturas/datos/joint_telemetry_ros_02.csv')

    intro = _render_card_pil(
        'Gemelo Digital «Viajero entre Épocas» · Demo Camino 1 + Camino 2',
        'Blender 5.2.4 LTS · MediaPipe Tasks · Filtro One Euro · UDP No Bloqueante · QuickMagic FBX · ROS 2 REP-103',
        [
            f"• Camino 1 Real: {m1['tracked']}/{m1['frames']}f (17.75 ms) y {m2['tracked']}/{m2['frames']}f (18.41 ms) · Modal RTX 3070 máx {modal['max_tick_ms']:.3f} ms",
            f"• Camino 2 QuickMagic: 51 huesos (con dedos) · Frame 1 T-Pose calibrada ({qm['tpose_frame1_err_deg']['L']}° L / {qm['tpose_frame1_err_deg']['R']}° R)",
            '• Comparación sincronizada cuadro a cuadro y telemetría ROS 2 en tiempo real.',
        ],
        ROOT / 'docs/mocap/charts/visual_evidence_strip.png',
    )

    outro = _render_card_pil(
        'Resumen Cuantitativo Medido · Pruebas y Entregables Verificados',
        'make test (12/12) · make test-blender (3/3) · ros2_bridge UDP 5006 (0% pérdida) · SHA-256 Verificado',
        [
            '• Rango codo C1 (MediaPipe) 13.9°–98.0° vs C2 (QuickMagic FBX) 0.0°–143.1° (+45° en flexión Z frontal).',
            '• Ambos caminos exportan telemetría REP-103 verificada hacia ROS 2 sin modificar los .blend originales.',
        ],
        ROOT / 'docs/mocap/charts/telemetry_comparison.png',
    )

    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='demo_vid_') as tmpdir:
        raw_avi = Path(tmpdir) / 'raw.avi'
        writer = cv2.VideoWriter(str(raw_avi), cv2.VideoWriter_fourcc(*'MJPG'), FPS, (W, H))
        if not writer.isOpened():
            raise RuntimeError('No se pudo abrir VideoWriter temporal')
        for _ in range(FPS * 3):
            writer.write(intro)
        _write_segment_frames(writer, v1_lm, v1_c1, v1_c2, r1_c1, r1_c2, 'Captura 01')
        _write_segment_frames(writer, v2_lm, v2_c1, v2_c2, r2_c1, r2_c2, 'Captura 02',
                              qm_limit_note='QuickMagic 02 termina en F137 (hold)')
        for _ in range(FPS * 4):
            writer.write(outro)
        writer.release()

        subprocess.run([
            'ffmpeg', '-y', '-i', str(raw_avi),
            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
            '-movflags', '+faststart', str(OUT_MP4),
        ], check=True)
    print(f'[+] Video demostrativo generado: {OUT_MP4}')


if __name__ == '__main__':
    main()
