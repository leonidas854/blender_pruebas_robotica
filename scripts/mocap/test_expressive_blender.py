"""Regresión facial, contacto en cabeza y tiempos sobre el avatar optimizado."""
import bpy,sys,json,math,time
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from mocap.blender_adapter import Retargeter
from mocap.core import PacketBuilder
from mocap.synthetic import pose
from mocap.face import EXPRESSIONS
rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
a=Retargeter(rig)
assert all(a.face.keys[name] for name in EXPRESSIONS)
for name,keys in a.face.keys.items():
 assert any(max((p.co-k.relative_key.data[i].co).length for i,p in enumerate(k.data))>.0001 for k in keys),name
# Expresión observada sin movimiento del torso. Pérdida relaja a neutral.
p=PacketBuilder('face_test').build(pose(0));p['face']={'blendshapes':{'jawOpen':1,'eyeBlinkLeft':1,'mouthSmileRight':.8},'rotation':[[1,0,0],[0,1,0],[0,0,1]]}
a.apply(p)
for _ in range(20):a.advance(1/30)
assert a.face.keys['jawOpen'][0].value>.99
assert a.face.keys['eyeBlinkLeft'][0].value>.99
assert a.face.keys['eyeBlinkRight'][0].value<.01
p['frame_id']+=1;p['face']=None;a.apply(p)
for _ in range(60):a.advance(1/30)
assert max(k.value for ks in a.face.keys.values() for k in ks)<.001
# Tocar frontal, lateral, parte alta y posterior de cabeza sin congelarse.
head=next((c,r) for n,c,r in a.physics.ellipsoids if n=='head');center,radii=head
shoulder=rig.data.bones['upper_arm.L'].head_local;l1=rig.data.bones['upper_arm.L'].length;l2=rig.data.bones['forearm.L'].length
results=[]
for index,direction in enumerate((Vector((.6,-1,0)),Vector((1,0,.1)),Vector((.4,0,1)),Vector((.6,1,.1)))):
 wrist=center+Vector(tuple(direction.normalized()[i]*(radii[i]+.035) for i in range(3)))
 axis=wrist-shoulder;distance=axis.length;axis.normalize()
 assert abs(l1-l2)<distance<l1+l2
 pole=Vector((1,0,-1));pole-=axis*pole.dot(axis);pole.normalize()
 along=(l1*l1-l2*l2+distance*distance)/(2*distance)
 elbow=shoulder+axis*along+pole*math.sqrt(max(0,l1*l1-along*along))
 points=pose(0)
 for i,v in ((11,shoulder),(12,rig.data.bones['upper_arm.R'].head_local),(13,elbow),(15,wrist)):
  points[i].update(x=v.x,y=-v.z,z=v.y,visibility=1.)
 for i in (14,16,23,24):points[i]['visibility']=0.
 packet=PacketBuilder('head_contact_'+str(index)).build(points)
 a.apply(packet);bpy.context.view_layer.update()
 assert 'L' not in a.held_arms,('held',index)
 error=(rig.pose.bones['forearm.L'].tail-wrist).length
 assert error<.035,(index,error)
 results.append(error)
print('EXPRESSIVE_OK',json.dumps({'supported_expressions':len(EXPRESSIONS),'missing_face_returns_neutral':True,'head_touch_wrist_error_m':results}))

# El pelo sigue la aceleración de la cabeza sin perder longitud ni anclaje.
hair=[n for n in a.physics.springs if n.startswith('hair.')]
assert len(hair)>=4
for step in range(30):
 rig.pose.bones['head'].rotation_mode='QUATERNION'
 rig.pose.bones['head'].rotation_quaternion=Quaternion((0,0,1),.35*math.sin(step*.22))
 a.physics.advance(1/30)
bpy.context.view_layer.update()
assert any(rig.pose.bones[n].rotation_quaternion.angle>.001 for n in hair)
for n in hair:
 assert all(math.isfinite(v) for v in rig.pose.bones[n].rotation_quaternion)
 assert abs(rig.pose.bones[n].length-rig.data.bones[n].length)<1e-5
print('HAIR_DYNAMICS_OK',len(hair))
