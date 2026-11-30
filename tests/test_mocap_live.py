"""Regresiones de captura, confianza y observabilidad del flujo en vivo."""
import importlib
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
import socket
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'src/camino_1')]
from mocap.core import PacketBuilder, encode
from mocap.synthetic import pose
import mocap_producer as producer


class LiveTests(unittest.TestCase):
    def test_camera_reader_discards_backlog_and_preserves_timestamps(self):
        import threading
        from mocap.capture import LatestFrame
        class Camera:
            def __init__(self):
                self.produced=0;self.released=False;self.batch=threading.Event();self.resume=threading.Event()
            def read(self):
                self.produced+=1
                if self.produced==4:
                    self.batch.set();self.resume.wait(2)
                    return False,None
                return True,self.produced
            def release(self):self.released=True
        camera=Camera();reader=LatestFrame(camera)
        try:
            self.assertTrue(camera.batch.wait(2))
            frame,epoch,mono=reader.read()
            self.assertEqual(frame,3)
            self.assertEqual(reader.skipped,2)
            self.assertLess(abs(time.time()*1000-epoch),1000)
            self.assertLess(abs(time.monotonic()-mono),1)
            camera.resume.set()
            self.assertIsNone(reader.read())
        finally:
            camera.resume.set();reader.close()
        self.assertTrue(camera.released)

    def test_visible_arms_without_hips_report_upper_body_tracking(self):
        points = pose(0)
        for i in (23, 24):
            points[i]['visibility'] = .01
        quality = producer.tracking_quality(PacketBuilder('cropped').build(points))
        self.assertTrue(quality['left_arm'])
        self.assertTrue(quality['left_arm_ready'])
        self.assertTrue(quality['right_arm_ready'])
        self.assertEqual(quality['arm_reference'], 'shoulders')
        self.assertIn('MEDIO CUERPO', quality['hint'])
        full = producer.tracking_quality(PacketBuilder('full').build(pose(0)))
        self.assertTrue(full['left_arm_ready'])
        self.assertTrue(full['right_arm_ready'])
        self.assertEqual(full['arm_reference'], 'torso')

    def test_qt_preview_uses_available_plugin_and_fonts(self):
        import os
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            plugins = folder / 'qt/plugins/platforms'
            plugins.mkdir(parents=True)
            (plugins / 'libqxcb.so').touch()
            fonts = folder / 'fonts'
            fonts.mkdir()
            env = {'DISPLAY': ':1', 'QT_QPA_PLATFORM': 'wayland;xcb',
                   'QT_QPA_FONTDIR': str(folder / 'missing')}
            with patch.dict(os.environ, env, clear=True):
                producer._configure_preview_environment(folder, fonts)
                self.assertEqual(os.environ['QT_QPA_PLATFORM'], 'xcb')
                self.assertEqual(os.environ['QT_QPA_FONTDIR'], str(fonts))
                os.environ['QT_QPA_PLATFORM'] = 'offscreen'
                producer._configure_preview_environment(folder, fonts)
                self.assertEqual(os.environ['QT_QPA_PLATFORM'], 'offscreen')
                os.environ.pop('DISPLAY')
                os.environ['QT_QPA_PLATFORM'] = 'wayland'
                producer._configure_preview_environment(folder, fonts)
                self.assertEqual(os.environ['QT_QPA_PLATFORM'], 'wayland')

    def test_preview_omits_occluded_and_offscreen_points(self):
        import cv2
        import numpy as np
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        low = [SimpleNamespace(x=.5, y=.5, visibility=.4)]
        off = [SimpleNamespace(x=-.3, y=.5, visibility=1.)]
        for landmarks in (low, off):
            shown = producer._draw_pose_overlay(cv2, frame, landmarks, 0, 30, 'test')
            self.assertFalse(shown[200:300].any(), 'No dibujar puntos no utilizables')

    def test_quality_reports_partial_and_missing_pose(self):
        self.assertTrue(hasattr(producer, 'tracking_quality'), 'Falta diagnóstico de confianza')
        packet = PacketBuilder('test').build(pose(0))
        self.assertEqual(producer.tracking_quality(packet)['state'], 'OK')
        packet['landmarks']['13']['visibility'] = .2
        quality = producer.tracking_quality(packet)
        self.assertEqual(quality['state'], 'PARCIAL')
        self.assertFalse(quality['left_arm'])
        self.assertTrue(quality['left_arm_estimated'])
        self.assertTrue(quality['right_arm'])
        self.assertEqual(producer.tracking_quality(PacketBuilder('test').build([]))['state'], 'SIN POSE')

    def test_make_allocates_new_recording_paths_on_each_run(self):
        commands = [subprocess.check_output(['make', '-s', '-n', 'mocap-webcam'], cwd=ROOT, text=True) for _ in range(2)]
        import shlex
        paths = [shlex.split(command.replace('\\\n', ' ')) for command in commands]
        recordings = [parts[parts.index('--record')+1] for parts in paths]
        self.assertNotEqual(*recordings, 'Repetir make no debe sobrescribir ni bloquear una sesión anterior')

    def test_bridge_reports_live_then_stale_and_preserves_recordings(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder);status=folder/'status.json';out=folder/'joints.jsonl'
            with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sender:
                sender.bind(('127.0.0.1',0));port=sender.getsockname()[1]
            process=subprocess.Popen([sys.executable,str(ROOT/'src/camino_1/ros2_bridge.py'),
                '--port',str(port),'--status',str(status),'--output',str(out),'--seconds','4'],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                deadline=time.monotonic()+3
                while not status.exists() and process.poll() is None and time.monotonic()<deadline:time.sleep(.02)
                self.assertTrue(status.exists(), 'El puente debe informar su estado incluso antes de recibir datos')
                builder=PacketBuilder('test')
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sender:
                    sender.sendto(encode(builder.build(pose(0))),('127.0.0.1',port))
                    deadline=time.monotonic()+1
                    while time.monotonic()<deadline:
                        data=json.loads(status.read_text())
                        if data['published']:break
                        time.sleep(.02)
                    self.assertEqual(data['published'],1)
                    self.assertEqual(data['mode'],'json')
                    self.assertEqual(len(data['positions']),8)
                    time.sleep(.8)
                    self.assertEqual(json.loads(status.read_text())['state'],'STALE')
                    self.assertEqual(len(out.read_text().splitlines()),1)
                    # Persona presente, pero ningún joint observable: no simular salud.
                    hidden=pose(0)
                    for point in hidden:point['visibility']=.1
                    sender.sendto(encode(builder.build(hidden)),('127.0.0.1',port))
                    time.sleep(.3)
                    self.assertEqual(json.loads(status.read_text())['state'],'STALE')
                    self.assertEqual(len(out.read_text().splitlines()),1)
            finally:
                process.terminate();process.communicate(timeout=5)
            before=out.read_bytes()
            result=subprocess.run([sys.executable,str(ROOT/'src/camino_1/ros2_bridge.py'),'--port',str(port),
                '--output',str(out),'--seconds','.1'],capture_output=True)
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(out.read_bytes(),before)

    def test_video_eof_reports_capture_resolution(self):
        import cv2
        import numpy as np
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            video_path = folder / 'tiny.mp4'
            report_path = folder / 'report.json'
            writer = cv2.VideoWriter(str(video_path), cv2.VideoWriter_fourcc(*'mp4v'), 30, (64, 48))
            self.assertTrue(writer.isOpened())
            for _ in range(2):
                writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
            writer.release()
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s1, socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s2:
                s1.bind(('127.0.0.1', 0)); s2.bind(('127.0.0.1', 0))
                p1, p2 = s1.getsockname()[1], s2.getsockname()[1]
            res = subprocess.run([
                sys.executable, str(ROOT / 'src/camino_1/mocap_producer.py'),
                '--video', str(video_path), '--no-preview', '--no-hands', '--port', str(p1), '--ros-port', str(p2),
                '--report', str(report_path),
            ], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            report = json.loads(report_path.read_text())
            self.assertEqual(report['frames'], 2)
            self.assertEqual(report['capture_resolution'], [64, 48])

    def test_ros2_bridge_publishes_initial_rest_and_holds_unseen_joints(self):
        import json, os, socket, subprocess, sys, tempfile, threading, time
        from pathlib import Path
        from mocap.core import PacketBuilder, encode
        from mocap.synthetic import pose as synthetic_pose

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fake_ros = tmp / 'fake_ros'
            (fake_ros / 'rclpy').mkdir(parents=True)
            (fake_ros / 'sensor_msgs').mkdir(parents=True)
            log_path = tmp / 'ros_msgs.jsonl'
            status_path = tmp / 'status.json'

            (fake_ros / 'rclpy' / '__init__.py').write_text(
                'import json, os, time\n'
                'class _Time:\n'
                '    def __init__(self, ns): self.nanoseconds = ns\n'
                'class _Clock:\n'
                '    def now(self): return _Time(time.time_ns())\n'
                'class _Pub:\n'
                '    def __init__(self, path): self.path = path\n'
                '    def publish(self, msg):\n'
                '        with open(self.path, "a", encoding="utf8") as f:\n'
                '            f.write(json.dumps({"sec": msg.header.stamp.sec, "nanosec": msg.header.stamp.nanosec, "frame_id": msg.header.frame_id, "name": list(msg.name), "position": list(msg.position)}) + "\\n")\n'
                '    def get_subscription_count(self): return 1\n'
                'class _Node:\n'
                '    def get_clock(self): return _Clock()\n'
                '    def create_publisher(self, cls, topic, depth): return _Pub(os.environ["ROS_TEST_LOG"])\n'
                '    def destroy_node(self): pass\n'
                'def init(): pass\n'
                'def create_node(name): return _Node()\n'
                'def spin_once(node, timeout_sec=0): pass\n'
                'def shutdown(): pass\n',
                encoding='utf8',
            )
            (fake_ros / 'sensor_msgs' / '__init__.py').write_text('', encoding='utf8')
            (fake_ros / 'sensor_msgs' / 'msg.py').write_text(
                'class _Stamp:\n'
                '    sec = 0\n'
                '    nanosec = 0\n'
                'class _Header:\n'
                '    def __init__(self): self.stamp = _Stamp(); self.frame_id = ""\n'
                'class JointState:\n'
                '    def __init__(self): self.header = _Header(); self.name = []; self.position = []\n',
                encoding='utf8',
            )

            root = Path(__file__).resolve().parents[1]
            env = dict(os.environ, PYTHONPATH=f"{fake_ros}{os.pathsep}{root / 'src'}", ROS_TEST_LOG=str(log_path))

            # 1) Sin UDP: debe publicar los 8 joints en pose neutra manteniendo state=STALE y published=0.
            subprocess.run(
                [sys.executable, str(root / 'src/camino_1/ros2_bridge.py'),
                 '--ros', '--port', str(port), '--seconds', '0.45', '--status', str(status_path)],
                env=env, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            idle_msgs = [json.loads(line) for line in log_path.read_text(encoding='utf8').splitlines()]
            self.assertGreaterEqual(len(idle_msgs), 2)
            self.assertEqual(idle_msgs[0]['frame_id'], 'base_link')
            self.assertEqual(len(idle_msgs[0]['name']), 8)
            self.assertEqual(idle_msgs[0]['position'], [0.0] * 8)
            idle_status = json.loads(status_path.read_text(encoding='utf8'))
            self.assertEqual(idle_status['state'], 'STALE')
            self.assertEqual(idle_status['published'], 0)

            # 2) Con brazo derecho oculto: publica igualmente los 8 joints (derecho retenido en 0.0)
            # y conserva marcas temporales monotónicas incluso si un paquete llega con timestamp algo previo.
            log_path2 = tmp / 'ros_msgs_partial.jsonl'
            status_path2 = tmp / 'status2.json'
            env2 = dict(env, ROS_TEST_LOG=str(log_path2))
            proc = subprocess.Popen(
                [sys.executable, str(root / 'src/camino_1/ros2_bridge.py'),
                 '--ros', '--port', str(port), '--seconds', '0.7', '--status', str(status_path2)],
                env=env2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                time.sleep(0.15)
                pts = synthetic_pose(0.4)
                pts[16]['visibility'] = 0.0  # Muñeca derecha oculta -> brazo derecho retenido
                pkt = PacketBuilder('test_partial').build(pts, t=0.4, timestamp_ms=int(time.time() * 1000) - 50)
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sender:
                    sender.sendto(encode(pkt), ('127.0.0.1', port))
                self.assertEqual(proc.wait(timeout=5), 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=5)
            partial_msgs = [json.loads(line) for line in log_path2.read_text(encoding='utf8').splitlines()]
            self.assertGreaterEqual(len(partial_msgs), 3)
            stamps = [m['sec'] * 1_000_000_000 + m['nanosec'] for m in partial_msgs]
            self.assertEqual(stamps, sorted(stamps))
            self.assertTrue(all(len(m['name']) == 8 for m in partial_msgs))
            last_positions = dict(zip(partial_msgs[-1]['name'], partial_msgs[-1]['position']))
            self.assertNotEqual(last_positions['left_elbow_flex'], 0.0)
            self.assertEqual(last_positions['right_elbow_flex'], 0.0)
            partial_status = json.loads(status_path2.read_text(encoding='utf8'))
            self.assertEqual(partial_status['published'], 1)
            self.assertEqual(partial_status['held_arms'], ['right'])


if __name__ == '__main__':
    unittest.main()
