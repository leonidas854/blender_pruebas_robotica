"""Regresión del modo sentado en el rig real; no guarda ni modifica el .blend."""
import argparse
import copy
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'tests')]
from mocap.blender_adapter import Retargeter
from mocap.core import PacketBuilder
from test_mocap_contact import chest_pose

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--recording', type=Path)
parser.add_argument('--render', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
rig = bpy.data.objects['RIG_Viajero']
rig.animation_data_clear()


def reset():
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    return Retargeter(rig)


full = chest_pose()
cropped = copy.deepcopy(full)
for i in range(23, 33):
    cropped[i]['visibility'] = .01
adapter = reset()
adapter.apply(PacketBuilder('full').build(full))
bpy.context.view_layer.update()
expected = {name: rig.pose.bones[name].matrix.copy() for name in adapter.targets if name.startswith(('upper_arm.', 'forearm.', 'hand.'))}
adapter = reset()
builder = PacketBuilder('seated')
adapter.apply(builder.build(cropped, t=0))
bpy.context.view_layer.update()
assert adapter.arm_reference == 'shoulders'
assert not adapter.held_arms
for name, matrix in expected.items():
    error = max(abs(matrix[i][j]-rig.pose.bones[name].matrix[i][j]) for i in range(4) for j in range(4))
    assert error < 1e-5, (name, error)
assert not any(name in adapter.targets for name in ('pelvis', 'spine', 'chest', 'neck'))

# La desaparición de una muñeca retiene solo ese brazo, incluso sin caderas.
before = {name: rig.pose.bones[name].rotation_quaternion.copy() for name in expected}
hidden = copy.deepcopy(cropped)
hidden[15]['visibility'] = .01
adapter.apply(builder.build(hidden, t=.1))
assert adapter.held_arms == ['L']
for name in ('upper_arm.L', 'forearm.L', 'hand.L'):
    assert name not in adapter.targets
    assert abs(before[name].dot(rig.pose.bones[name].rotation_quaternion)) > 1-1e-6
assert 'forearm.R' in adapter.targets
adapter.apply(builder.build(full, t=.2))
assert adapter.arm_reference == 'torso'
assert 'pelvis' in adapter.targets

# Codo oculto con muñeca observada: IK aproximada, sin inmovilizar el brazo.
adapter=reset();builder=PacketBuilder('estimated_elbow')
adapter.apply(builder.build(cropped,t=0))
bpy.context.view_layer.update()
start_wrist=rig.pose.bones['forearm.L'].tail.copy()
hidden_elbow=copy.deepcopy(cropped)
hidden_elbow[13]['visibility']=.01
hidden_elbow[15]['y']-=.09
packet=builder.build(hidden_elbow,t=.2)
adapter.apply(packet);bpy.context.view_layer.update()
assert 'L' in adapter.estimated_arms and 'L' not in adapter.held_arms
assert (rig.pose.bones['forearm.L'].tail-start_wrist).length>.015
assert packet['landmarks']['13']['visibility']==.01
for name in ('upper_arm.L','forearm.L'):
    assert abs(rig.pose.bones[name].length-rig.data.bones[name].length)<1e-5
hidden_elbow[15]['visibility']=.01
adapter.apply(builder.build(hidden_elbow,t=.4))
assert 'L' in adapter.held_arms and 'L' not in adapter.estimated_arms

report = dict(blend=bpy.data.filepath, upper_body_matches_upright_full_body=True,
              missing_wrist_holds_only_its_arm=True, torso_recovery=True,
              visible_wrist_moves_with_estimated_elbow=True)
if args.recording:
    packets = [json.loads(line) for line in args.recording.read_text().splitlines()]
    adapter = reset()
    updated = {'L': 0, 'R': 0}
    movement = {'L': [], 'R': []}
    for packet in packets:
        adapter.apply(packet)
        for side in updated:
            name = 'forearm.'+side
            if name in adapter.targets:
                updated[side] += 1
                movement[side].append(tuple(rig.pose.bones[name].rotation_quaternion))
    assert all(n > 0 for n in updated.values()), updated
    assert all(len(set(values)) > 1 for values in movement.values())
    report['recording'] = str(args.recording)
    report['frames'] = len(packets)
    report['arm_updates'] = updated
    # Fotograma de la captura comunicada por el usuario: mano junto al rostro.
    adapter = reset()
    for packet in packets[:376]:
        adapter.apply(packet)
    assert 'hand.L' in adapter.targets
    bpy.context.view_layer.update()
    report['frame_375_hand_left'] = list(rig.pose.bones['forearm.L'].tail)

for obj in bpy.context.scene.objects:
    if obj.type != 'MESH' or not any(m.type == 'ARMATURE' and m.object == rig for m in obj.modifiers):
        continue
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    assert all(math.isfinite(x) for v in mesh.vertices for x in v.co), obj.name
    evaluated.to_mesh_clear()
report['finite_deformation'] = True

if args.render:
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'MATERIAL'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.background_type = 'WORLD'
    scene.world.color = (.06, .06, .06)
    camera_data = bpy.data.cameras.new('UpperBodyTestCamera')
    camera = bpy.data.objects.new('UpperBodyTestCamera', camera_data)
    scene.collection.objects.link(camera)
    camera.location = (0, -4, 1.35)
    camera.rotation_euler = (Vector((0, 0, 1.15))-camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 1.8
    scene.camera = camera
    scene.render.resolution_x = 700
    scene.render.resolution_y = 800
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    args.render.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(args.render.resolve())
    bpy.ops.render.render(write_still=True)
    assert args.render.stat().st_size > 0
    report['render'] = str(args.render)
print(json.dumps(report))
