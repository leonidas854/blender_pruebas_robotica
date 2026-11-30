"""Reproduce una captura en ticks de 30 Hz y comprueba límites y geometría finita."""
import argparse,importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from mocap.blender_adapter import Retargeter
from mocap.recording import load_recording,sample_frames
parser=argparse.ArgumentParser();parser.add_argument('--recording',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
packets=load_recording(args.recording);frames=list(sample_frames(packets,30))
rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
lengths={b.name:b.length for b in rig.data.bones}
adapter=Retargeter(rig,smoothing=True);last=None;max_step=0.;limited_ticks=0;held_ticks=0;contact_ticks=0;finite_checks=0
for frame,packet in frames:
    before={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones}
    if packet['frame_id']!=last:
        adapter.apply(packet,dt=1/30);last=packet['frame_id']
    elif packet['tracking']:
        # No seguir avanzando hacia un objetivo que perdió vigencia.
        age=packets[0]['timestamp_ms']+(frame-1)*1000/30-packet['timestamp_ms']
        if age<=500:adapter.advance(1/30)
    max_step=max(max_step,max(before[b.name].rotation_difference(b.rotation_quaternion).angle for b in rig.pose.bones))
    limited_ticks+=bool(adapter.limited);held_ticks+=bool(adapter.held_arms);contact_ticks+=bool(adapter.contact_adjusted)
    if frame%300==1:
        bpy.context.view_layer.update()
        assert all(abs(b.length-lengths[b.name])<1e-5 for b in rig.pose.bones)
        body=bpy.data.objects['Mocap_Cuerpo_Cerrado'].evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh=body.to_mesh();assert all(math.isfinite(x) for v in mesh.vertices for x in v.co);body.to_mesh_clear();finite_checks+=1
assert max_step<=10/30+1e-4, max_step
report=dict(source=str(args.recording),source_session=packets[0]['session_id'],packets=len(packets),replay_ticks=len(frames),
    max_bone_step_deg=math.degrees(max_step),limit_deg_per_30hz_tick=math.degrees(10/30),limited_ticks=limited_ticks,
    ticks_with_held_arm=held_ticks,ticks_with_chest_adjustment=contact_ticks,finite_mesh_checks=finite_checks,
    bone_lengths_preserved=True,errors=[],scope='Reproducción de datos personales existentes; no es una nueva captura en vivo ni certifica todas las colisiones')
(ROOT/'docs/mocap/validation_contact_replay.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(report))
