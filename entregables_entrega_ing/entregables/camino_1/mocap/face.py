"""Expresiones observadas y orientación facial; protocolo sin dependencias 3D."""
import math

EXPRESSIONS = ('jawOpen', 'mouthSmileLeft', 'mouthSmileRight', 'mouthFrownLeft',
               'mouthFrownRight', 'mouthPucker', 'eyeBlinkLeft', 'eyeBlinkRight',
               'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight',
               'browDownLeft', 'browDownRight', 'eyeSquintLeft', 'eyeSquintRight')


def from_result(result):
    if not result.face_landmarks or not result.face_blendshapes:
        return None
    scores={c.category_name:float(c.score) for c in result.face_blendshapes[0]}
    face={'blendshapes':{name:max(0.,min(1.,scores.get(name,0.))) for name in EXPRESSIONS}}
    if result.facial_transformation_matrixes:
        # La matriz incluye escala; conservar sólo rotación ortonormal.
        import numpy as np
        matrix=np.asarray(result.facial_transformation_matrixes[0])[:3,:3]
        u,_,v=np.linalg.svd(matrix);rotation=u@v
        if np.linalg.det(rotation)>0:face['rotation']=rotation.tolist()
    return face


def validate_face(face):
    if face is None:return
    if not isinstance(face,dict) or not isinstance(face.get('blendshapes'),dict):
        raise ValueError('Rostro inválido')
    scores=face['blendshapes']
    if len(scores)>len(EXPRESSIONS):raise ValueError('Demasiadas expresiones')
    for name,value in scores.items():
        if name not in EXPRESSIONS or isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or not 0<=value<=1:
            raise ValueError('Expresión inválida')
    if 'rotation' in face:
        r=face['rotation']
        if not isinstance(r,list) or len(r)!=3 or any(not isinstance(row,list) or len(row)!=3 for row in r):
            raise ValueError('Rotación facial inválida')
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for row in r for v in row):raise ValueError('Rotación no finita')
        from mocap.core import dot,cross
        if any(abs(dot(r[i],r[j])-(i==j))>.01 for i in range(3) for j in range(3)) or dot(r[0],cross(r[1],r[2]))<.99:
            raise ValueError('Rotación facial no ortonormal')
