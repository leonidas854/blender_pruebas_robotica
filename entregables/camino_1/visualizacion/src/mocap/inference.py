"""Detectores MediaPipe con selección GPU comprobada y fallback explícito."""
import os
import sys


def create_detectors(mp, pose_model, hand_model=None, face_model=None, delegate='auto'):
    choices=('GPU','CPU') if delegate=='auto' else (delegate.upper(),)
    errors=[]
    for choice in choices:
        detectors={}
        try:
            def base(path):
                return mp.tasks.BaseOptions(model_asset_path=str(path),delegate=getattr(mp.tasks.BaseOptions.Delegate,choice))
            vision=mp.tasks.vision
            detectors['pose']=vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
                base_options=base(pose_model),running_mode=vision.RunningMode.VIDEO,num_poses=1,
                min_pose_detection_confidence=.5,min_tracking_confidence=.5))
            if hand_model:
                detectors['hands']=vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
                    base_options=base(hand_model),running_mode=vision.RunningMode.VIDEO,num_hands=2,
                    min_hand_detection_confidence=.5,min_hand_presence_confidence=.5,min_tracking_confidence=.5))
            if face_model:
                detectors['face']=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
                    base_options=base(face_model),running_mode=vision.RunningMode.VIDEO,num_faces=1,
                    output_face_blendshapes=True,output_facial_transformation_matrixes=True))
            print(f'[mocap] Inferencia: {choice}',file=sys.stderr,flush=True)
            return detectors,choice,errors
        except (RuntimeError,ValueError) as exc:
            for detector in detectors.values():detector.close()
            if choice=='CPU' or delegate!='auto':raise
            errors.append(str(exc)[:600])
            print('[mocap] GPU no disponible; usando CPU: '+str(exc)[:160],file=sys.stderr,flush=True)
    raise RuntimeError('No se pudo crear la inferencia')


def prefer_nvidia():
    """Optar por la GPU dedicada en equipos híbridos antes de crear EGL."""
    if sys.platform.startswith('linux'):
        os.environ.setdefault('__NV_PRIME_RENDER_OFFLOAD','1')
        os.environ.setdefault('__GLX_VENDOR_LIBRARY_NAME','nvidia')
