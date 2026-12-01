"""Captura externa: webcam/video -> MediaPipe Tasks -> One Euro -> JSON UDP."""
import argparse
import json
import math
import os
import socket
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / "mocap").is_dir() else HERE.parents[1]
SRC_DIR = HERE if (HERE / "mocap").is_dir() else ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from mocap.core import PacketBuilder, encode, joint_state
from mocap.diagnostics import tracking_quality
from mocap.hands import HandFilter, associate as associate_hands, draw as draw_hands
from mocap.capture import LatestFrame
from mocap.face import from_result as face_from_result
from mocap.inference import create_detectors, prefer_nvidia

POSE_CONNECTIONS = (
    (11, 12), (11, 23), (12, 24), (23, 24),
    (11, 13), (13, 15), (15, 17), (15, 19), (15, 21), (17, 19),
    (12, 14), (14, 16), (16, 18), (16, 20), (16, 22), (18, 20),
    (23, 25), (25, 27), (27, 29), (27, 31), (29, 31),
    (24, 26), (26, 28), (28, 30), (28, 32), (30, 32),
    (0, 1), (1, 2), (2, 3), (3, 7), (0, 4), (4, 5), (5, 6), (6, 8), (9, 10),
)


def _configure_preview_environment(cv2_dir, system_fonts=Path('/usr/share/fonts')):
    """Ajustar el Qt empaquetado por OpenCV antes de abrir su primera ventana."""
    if not sys.platform.startswith('linux'):
        return
    platforms = Path(cv2_dir) / 'qt/plugins/platforms'
    requested = os.environ.get('QT_QPA_PLATFORM', '')
    if (os.environ.get('DISPLAY') and (platforms / 'libqxcb.so').is_file()
            and not list(platforms.glob('*wayland*.so'))
            and (not requested or requested.split(';')[0].startswith('wayland'))):
        os.environ['QT_QPA_PLATFORM'] = 'xcb'
    fonts = os.environ.get('QT_QPA_FONTDIR')
    if fonts and not Path(fonts).is_dir() and Path(system_fonts).is_dir():
        os.environ['QT_QPA_FONTDIR'] = str(system_fonts)


def _put_text(cv2_mod, image, text, xy, scale, color):
    """Ajustar etiquetas también a videos verticales y cámaras de baja resolución."""
    width=cv2_mod.getTextSize(text,cv2_mod.FONT_HERSHEY_SIMPLEX,scale,1)[0][0]
    available=max(1,image.shape[1]-xy[0]-10)
    fitted=scale*min(1,available/max(1,width))
    cv2_mod.putText(image,text,xy,cv2_mod.FONT_HERSHEY_SIMPLEX,fitted,color,1,cv2_mod.LINE_AA)


def _draw_pose_overlay(cv2_mod, frame, landmarks_2d, frame_idx, fps, source_name):
    """Dibuja landmarks 2D MediaPipe y telemetria sobre una copia del frame."""
    annotated = frame.copy()
    h, w = annotated.shape[:2]
    pts = {}
    if landmarks_2d:
        for idx, lm in enumerate(landmarks_2d):
            vis = getattr(lm, 'visibility', 1.0)
            if vis is None or vis < 0.6 or not (0 <= lm.x < 1 and 0 <= lm.y < 1):
                continue
            px = max(0, min(w - 1, int(round(lm.x * w))))
            py = max(0, min(h - 1, int(round(lm.y * h))))
            pts[idx] = (px, py)
        for a, b in POSE_CONNECTIONS:
            if a in pts and b in pts:
                cv2_mod.line(annotated, pts[a], pts[b], (64, 220, 255), 2, cv2_mod.LINE_AA)
        for idx, xy in pts.items():
            color = (0, 255, 140) if idx % 2 == 1 else (255, 170, 50)
            cv2_mod.circle(annotated, xy, 4, color, -1, cv2_mod.LINE_AA)
    cv2_mod.rectangle(annotated, (0, 0), (w, 52), (18, 22, 30), -1)
    status = f'{len(pts)}/33 puntos visibles' if landmarks_2d else 'SIN POSE'
    _put_text(cv2_mod,annotated,f'{fps:.1f} FPS | {status} | F:{frame_idx:03d}',(10,22),.46,(235,240,245))
    _put_text(cv2_mod,annotated,'Verde: izquierdo | Azul: derecho | Q: salir',(10,42),.40,(90,225,180))
    return annotated


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    source_args=ap.add_mutually_exclusive_group()
    source_args.add_argument('--camera',type=int,default=0)
    source_args.add_argument('--video',type=Path)
    source_args.add_argument('--synthetic',action='store_true',help='Fixture, no captura real')
    ap.add_argument('--exercise',choices=('motion','chest'),default='motion',help='Ejercicio de --synthetic; chest lleva las manos al pecho')
    ap.add_argument('--seconds',type=float,default=0,help='0: hasta Q/Ctrl+C')
    ap.add_argument('--port',type=int,default=5005)
    ap.add_argument('--ros-port',type=int,default=5006)
    ap.add_argument('--min-cutoff',type=float,default=1.5)
    ap.add_argument('--beta',type=float,default=1.)
    ap.add_argument('--model',type=Path,default=ROOT/'models/pose_landmarker_full.task')
    ap.add_argument('--hand-model',type=Path,default=ROOT/'models/hand_landmarker.task')
    ap.add_argument('--delegate',choices=('auto','gpu','cpu'),default='auto',help='Aceleración de inferencia, con fallback en auto')
    ap.add_argument('--face-model',type=Path,default=ROOT/'models/face_landmarker.task')
    ap.add_argument('--no-face',action='store_true',help='Desactivar expresiones faciales')
    ap.add_argument('--no-hands',action='store_true',help='Desactivar detección de dedos (menos coste de CPU)')
    ap.add_argument('--record',type=Path,help='JSONL de landmarks; contiene datos personales')
    ap.add_argument('--sample',type=Path,help='Último JointState válido')
    ap.add_argument('--no-preview',action='store_true')
    ap.add_argument('--mirror-preview',action='store_true',help='Espejar solo la vista, nunca los datos ni la grabación')
    ap.add_argument('--width',type=int,default=1280,help='Resolución solicitada a webcam')
    ap.add_argument('--height',type=int,default=720)
    ap.add_argument('--fps',type=float,default=30,help='FPS solicitados a webcam; no garantiza FPS de inferencia')
    ap.add_argument('--camera-output',type=Path,help='Guardar imagen de cámara/video en MP4; no graba Blender')
    ap.add_argument('--annotate-video',type=Path,help='Guardar video anotado con esqueleto 2D MediaPipe en MP4')
    ap.add_argument('--report',type=Path,help='Métricas y procedencia de esta sesión, en JSON')
    args=ap.parse_args()
    if args.exercise!='motion' and not args.synthetic:ap.error('--exercise requiere --synthetic')
    if not math.isfinite(args.seconds) or args.seconds<0:ap.error('--seconds debe ser finito y >= 0')
    if args.width < 1 or args.height < 1 or not math.isfinite(args.fps) or args.fps <= 0:ap.error('Resolución y FPS deben ser positivos')
    if args.synthetic and (args.camera_output or args.annotate_video):ap.error('--camera-output y --annotate-video requieren cámara o video')
    paths=[p.resolve() for p in (args.record,args.sample,args.camera_output,args.annotate_video,args.report) if p]
    if args.camera_output:paths.append(args.camera_output.with_suffix('.frames.jsonl').resolve())
    if len(set(paths))!=len(paths):ap.error('Cada salida requiere una ruta diferente')
    if any(p.exists() for p in paths):ap.error('La salida ya existe; usar nombres nuevos para conservar la captura anterior')
    source='synthetic_fixture' if args.synthetic else ('video:'+args.video.name if args.video else 'webcam')
    if args.synthetic and args.exercise=='chest':source='synthetic_fixture_chest'
    builder=PacketBuilder(source,args.min_cutoff,args.beta)
    writer=None;cap=None;capture_reader=None;detector=None;hand_detector=None;video_writer=None;video_index=None;annotate_writer=None
    hand_filter=HandFilter();hand_frames={'L':0,'R':0};hand_worker=None;face_detector=None;face_frames=0;inference_backend=None;backend_errors=[]
    count=0;tracked=0;durations=[];capture_resolution=None;start=time.monotonic()
    quality_frames={key:0 for key in ('torso','left_arm','right_arm','left_arm_ready','right_arm_ready')}
    reference_frames={key:0 for key in ('torso','shoulders','unavailable')}
    last_diagnostic=-5.
    sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        if args.record:
            args.record.parent.mkdir(parents=True,exist_ok=True)
            writer=args.record.open('w',encoding='utf8')
        if not args.synthetic:
            prefer_nvidia()
            import cv2
            cv2.setNumThreads(1)
            import mediapipe as mp
            if not args.model.is_file():raise FileNotFoundError(args.model)
            cap=cv2.VideoCapture(str(args.video) if args.video else args.camera)
            if not cap.isOpened():raise RuntimeError('No se pudo abrir cámara/video')
            if not args.video:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
                cap.set(cv2.CAP_PROP_FRAME_WIDTH,args.width)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT,args.height)
                cap.set(cv2.CAP_PROP_FPS,args.fps)
                cap.set(cv2.CAP_PROP_BUFFERSIZE,1)
            if not args.no_preview:
                _configure_preview_environment(Path(cv2.__file__).parent)
                cv2.namedWindow('Mocap Viajero | seguimiento',cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
                cv2.resizeWindow('Mocap Viajero | seguimiento',960,600)
            for model in [args.model]+([] if args.no_hands else [args.hand_model])+([] if args.no_face else [args.face_model]):
                if not model.is_file():raise FileNotFoundError(model)
            detectors,inference_backend,backend_errors=create_detectors(mp,args.model,
                None if args.no_hands else args.hand_model,None if args.no_face else args.face_model,args.delegate)
            detector=detectors['pose'];hand_detector=detectors.get('hands');face_detector=detectors.get('face')
            if hand_detector or face_detector:
                hand_worker=ThreadPoolExecutor(max_workers=2,thread_name_prefix='landmark-inference')
            fps=cap.get(cv2.CAP_PROP_FPS)
            if not math.isfinite(fps) or not 1<=fps<=240:fps=30.
        start=time.monotonic()  # Excluir carga de modelo del límite de grabación.
        last_ms=-1
        if cap is not None and not args.video:capture_reader=LatestFrame(cap)
        while not args.seconds or time.monotonic()-start<args.seconds:
            before=time.monotonic();elapsed=before-start
            quit_requested=False
            hands={};hands_2d={};face=None
            if args.synthetic:
                from mocap.synthetic import pose,contact_pose
                points=(contact_pose if args.exercise=='chest' else pose)(elapsed);filter_t=before
            else:
                if capture_reader:
                    sample=capture_reader.read()
                    if sample is None:break
                    frame,captured_ms,captured_monotonic=sample
                else:
                    ok,frame=cap.read()
                    if not ok:break
                    captured_ms=time.time_ns()//1_000_000
                    captured_monotonic=time.monotonic()
                if capture_resolution is None:
                    capture_resolution=[int(frame.shape[1]),int(frame.shape[0])]
                # Video usa su propio tiempo; webcam, reloj monotónico de captura.
                stamp=max(last_ms+1,int(count/fps*1000) if args.video else int((captured_monotonic-start)*1000))
                last_ms=stamp;filter_t=stamp/1000
                rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                mp_image=mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)
                # Detectores independientes sobre el mismo fotograma. Esperar
                # ambos antes de asociar: no mezclar tiempos ni lados.
                hand_future=hand_worker.submit(hand_detector.detect_for_video,mp_image,stamp) if hand_detector else None
                face_future=hand_worker.submit(face_detector.detect_for_video,mp_image,stamp) if face_detector else None
                result=detector.detect_for_video(mp_image,stamp)
                points=[dict(x=p.x,y=p.y,z=p.z,visibility=p.visibility) for p in result.pose_world_landmarks[0]] if result.pose_world_landmarks else []
                landmarks_2d=result.pose_landmarks[0] if result.pose_landmarks else []
                if hand_detector:
                    hand_result=hand_future.result()
                    hands,hands_2d=associate_hands(hand_result,landmarks_2d)
                    hands=hand_filter.apply(hands,filter_t)
                if face_future:face=face_from_result(face_future.result())
                if args.camera_output:
                    if video_writer is None:
                        args.camera_output.parent.mkdir(parents=True,exist_ok=True)
                        video_writer=cv2.VideoWriter(str(args.camera_output),cv2.VideoWriter_fourcc(*'mp4v'),fps,(frame.shape[1],frame.shape[0]))
                        if not video_writer.isOpened():raise RuntimeError('No se pudo crear MP4')
                        video_index=args.camera_output.with_suffix('.frames.jsonl').open('x',encoding='utf8')
                    video_writer.write(frame)
                    video_index.write(json.dumps(dict(frame_id=count,captured_timestamp_ms=captured_ms,video_time_s=count/fps))+'\n')
                if args.annotate_video:
                    if annotate_writer is None:
                        args.annotate_video.parent.mkdir(parents=True,exist_ok=True)
                        annotate_writer=cv2.VideoWriter(str(args.annotate_video),cv2.VideoWriter_fourcc(*'mp4v'),fps,(frame.shape[1],frame.shape[0]))
                        if not annotate_writer.isOpened():raise RuntimeError('No se pudo crear MP4 anotado')
                    annotated=_draw_pose_overlay(cv2,frame,landmarks_2d,count,fps,source)
                    draw_hands(cv2,annotated,hands_2d)
                    annotate_writer.write(annotated)
            packet=builder.build(points,filter_t)
            packet['hands']=hands
            packet['face']=face
            face_frames+=int(face is not None)
            for side in hands:hand_frames[side]+=1
            quality=tracking_quality(packet)
            for key in quality_frames:
                quality_frames[key]+=int(quality[key])
            reference_frames[quality['arm_reference']]+=1
            if not args.synthetic and elapsed-last_diagnostic>=5:
                print(f"[mocap] {quality['state']} | {quality['hint']}",file=sys.stderr,flush=True)
                last_diagnostic=elapsed
            if not args.synthetic:packet['captured_timestamp_ms']=captured_ms
            if not args.synthetic and not args.no_preview:
                measured_fps=(count+1)/max(.001,time.monotonic()-start)
                preview_frame=cv2.flip(frame,1) if args.mirror_preview else frame
                if args.mirror_preview:
                    from types import SimpleNamespace
                    shown_landmarks=[SimpleNamespace(x=1-p.x,y=p.y,visibility=p.visibility) for p in landmarks_2d]
                else:shown_landmarks=landmarks_2d
                preview=_draw_pose_overlay(cv2,preview_frame,shown_landmarks,count,measured_fps,source)
                draw_hands(cv2,preview,hands_2d,args.mirror_preview)
                h,w=preview.shape[:2]
                cv2.rectangle(preview,(0,h-92),(w,h),(18,22,30),-1)
                color=(100,230,120) if quality['left_arm_ready'] and quality['right_arm_ready'] else (70,190,255)
                rows=[f"{quality['state']} | Torso: {'OK' if quality['torso'] else 'oculto'} | Brazos I/D: "
                      f"{'LISTO' if quality['left_arm_ready'] else 'CODO APROX.' if quality['left_arm_estimated'] else 'RETENIDO'}/{'LISTO' if quality['right_arm_ready'] else 'CODO APROX.' if quality['right_arm_estimated'] else 'RETENIDO'}",
                      f"Dedos I/D: {'21' if 'L' in hands else '--'}/{'21' if 'R' in hands else '--'} | Cara: {'SI' if face else '--'} | {inference_backend} | UDP: {args.port}/{args.ros_port}",
                      quality['hint']]
                for row,text in enumerate(rows):
                    _put_text(cv2,preview,text,(10,h-68+row*25),.45,color)
                cv2.imshow('Mocap Viajero | seguimiento',preview)
                quit_requested=(cv2.waitKey(1)&255 in (ord('q'),27) or cv2.getWindowProperty('Mocap Viajero | seguimiento',cv2.WND_PROP_VISIBLE)<1)
            data=encode(packet)
            sock.sendto(data,('127.0.0.1',args.port))
            sock.sendto(data,('127.0.0.1',args.ros_port))
            if writer:writer.write(data.decode()+'\n')
            if packet['tracking']:
                tracked+=1
                if args.sample:
                    args.sample.parent.mkdir(parents=True,exist_ok=True)
                    args.sample.write_text(json.dumps(joint_state(packet),indent=2),encoding='utf8')
            count+=1;durations.append((time.monotonic()-before)*1000)
            if quit_requested:break
            if args.synthetic:time.sleep(max(0,1/30-(time.monotonic()-before)))
            elif args.video:time.sleep(max(0,count/fps-(time.monotonic()-start)))
    except KeyboardInterrupt:pass
    finally:
        if hand_worker:hand_worker.shutdown(wait=True)
        if detector:detector.close()
        if hand_detector:hand_detector.close()
        if face_detector:face_detector.close()
        if capture_reader:capture_reader.close()
        elif cap:cap.release()
        if not args.synthetic:
            try:cv2.destroyAllWindows()
            except NameError:pass
        if writer:writer.close()
        if video_writer:video_writer.release()
        if video_index:video_index.close()
        if annotate_writer:annotate_writer.release()
        sock.close()
    report=dict(source=source,session_id=builder.session,frames=count,tracked=tracked,elapsed_s=time.monotonic()-start,
                effective_fps=count/max(.001,time.monotonic()-start),
                quality_frames=quality_frames,
                arm_reference_frames=reference_frames,
                hand_frames=hand_frames,face_frames=face_frames,inference_backend=inference_backend,backend_errors=backend_errors,
                skipped_camera_frames=capture_reader.skipped if capture_reader else 0,
                capture_resolution=capture_resolution if not args.synthetic and count else None,
                mean_producer_ms=sum(durations)/len(durations) if durations else None,
                steady_producer_ms=sum(durations[10:])/len(durations[10:]) if len(durations)>10 else None,
                camera_video=str(args.camera_output) if args.camera_output else None,
                annotated_video=str(args.annotate_video) if args.annotate_video else None,
                warning='Tiempo de productor, NO latencia extremo a extremo. MP4 a FPS nominal; marcas reales en .frames.jsonl.')
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
