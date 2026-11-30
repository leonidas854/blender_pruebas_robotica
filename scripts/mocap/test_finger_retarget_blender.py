"""Manos derecha/izquierda: reposo y flexión de índice sin mover otros dedos."""
from pathlib import Path
import sys
import math
import bpy
from mathutils import Matrix,Quaternion,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from mocap.core import PacketBuilder
from mocap.synthetic import pose
from mocap.hands import FINGERS
from mocap.blender_adapter import Retargeter

rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
bpy.context.view_layer.update()
builder=PacketBuilder('synthetic_finger_regression');adapter=Retargeter(rig)
hands={}
for side in ('L','R'):
    p=[Vector() for _ in range(21)];p[0]=rig.data.bones['hand.'+side].head_local.copy()
    for finger,indices in FINGERS.items():
        for i,index in enumerate(indices[:3],1):p[index]=rig.data.bones[f'{finger}.{i:02d}.{side}'].head_local.copy()
        p[indices[3]]=rig.data.bones[f'{finger}.03.{side}'].tail_local.copy()
    hands[side]=dict(handedness_score=1.,landmarks=[dict(x=v.x,y=-v.z,z=v.y) for v in p])
packet=builder.build(pose(0),t=0);packet['hands']=hands;adapter.apply(packet)
bpy.context.view_layer.update()
for side in ('L','R'):
    for finger in FINGERS:
        for i in (1,2,3):
            name=f'{finger}.{i:02d}.{side}'
            expected=(rig.data.bones[name].tail_local-rig.data.bones[name].head_local).normalized()
            actual=(rig.pose.bones[name].tail-rig.pose.bones[name].head).normalized()
            assert actual.dot(expected)>.999,name
# Doblar únicamente articulaciones 2 y 3 del índice, en ambos lados.
for side,hand in hands.items():
    pivot=rig.data.bones['index.02.'+side].head_local
    axis=rig.data.bones['index.02.'+side].matrix_local.to_quaternion()@Vector((1,0,0))
    rotation=Quaternion(axis,math.radians(65))
    for index in (7,8):
        d=hand['landmarks'][index];point=Vector((d['x'],d['z'],-d['y']))
        point=pivot+rotation@(point-pivot)
        d.update(x=point.x,y=-point.z,z=point.y)
packet=builder.build(pose(0),t=.1);packet['hands']=hands;adapter.apply(packet)
for side in ('L','R'):
    q=rig.pose.bones['index.02.'+side].rotation_quaternion
    assert abs(q.angle-math.radians(65))<.001,(side,q.angle)
    for finger in ('middle','ring','pinky'):
        assert abs(rig.pose.bones[f'{finger}.02.{side}'].rotation_quaternion.angle)<.001
print('FINGERS_OK: ambas manos, 30 falanges, flexion selectiva de 65 grados')
