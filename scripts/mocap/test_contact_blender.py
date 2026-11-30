"""Pruebas de mano al pecho y suavizado sin alterar el archivo maestro."""
from pathlib import Path
import sys, math, json
import bpy
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
from mocap.core import PacketBuilder
from mocap.blender_adapter import Retargeter
from mocap.synthetic import pose
from test_mocap_contact import chest_pose
rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
lengths={b.name:b.length for b in rig.data.bones}
left=rig.data.bones['upper_arm.L'].head_local;right=rig.data.bones['upper_arm.R'].head_local
scale=(left-right).length/.42
center=(left+right)*.5
adapter=Retargeter(rig)
adapter.apply(PacketBuilder('contact_static').build(chest_pose(),t=0))
bpy.context.view_layer.update()
errors={};wrists={}
for side,sign in [('L',1),('R',-1)]:
    expected=center+Vector((sign*.03,-.10,-.08))*scale
    actual=rig.pose.bones['forearm.'+side].tail
    wrists[side]=list(actual)
    errors[side]=Vector((actual.x-expected.x,0,actual.z-expected.z)).length
    assert actual.y <= -.17, f'Mano {side} penetra en el chaleco: y={actual.y}'
    assert errors[side]<.005, f'Mano {side} lejos del objetivo corporal: {errors[side]:.3f} m'
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
adapter=Retargeter(rig,smoothing=True)
builder=PacketBuilder('contact_motion')
for i in range(45):adapter.apply(builder.build(pose(0),t=i/30),dt=1/30)
before={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
adapter.apply(builder.build(chest_pose(),t=45/30),dt=1/30)
max_step=max(before[b.name].rotation_difference(b.rotation_quaternion).angle for b in rig.pose.bones)
assert max_step<=10/30+1e-5, f'Salto angular sin protección: {max_step}'
for i in range(46,100):adapter.apply(builder.build(chest_pose(),t=i/30),dt=1/30)
bpy.context.view_layer.update()
for bone in rig.pose.bones:assert abs(bone.length-lengths[bone.name])<1e-5
body=bpy.data.objects['Mocap_Cuerpo_Cerrado'].evaluated_get(bpy.context.evaluated_depsgraph_get())
mesh=body.to_mesh();assert all(math.isfinite(x) for v in mesh.vertices for x in v.co);body.to_mesh_clear()
report=dict(contact_xz_error_m=errors,wrist_positions_m=wrists,front_clearance_test_passed=True,max_first_step_deg=math.degrees(max_step),bone_lengths_preserved=True,finite_mesh=True,errors=[])
(ROOT/'docs/mocap/validation_contact_blender.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
