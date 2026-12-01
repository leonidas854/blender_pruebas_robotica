"""Blender: hornear una sesión JSONL en una copia, conservando fuente y oclusiones."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
import bpy

HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'mocap').is_dir() else HERE.parents[1]
SRC_DIR=HERE if (HERE/'mocap').is_dir() else ROOT/'src'
if str(SRC_DIR) not in sys.path:sys.path.insert(0,str(SRC_DIR))
from mocap.recording import load_recording,sample_frames
from mocap.blender_adapter import Retargeter


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recording',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--fps',type=int,default=30)
    parser.add_argument('--rig',default='RIG_Viajero')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() or args.output.with_suffix('.capture.json').exists():
        raise FileExistsError('Elegir salida nueva; no se sobrescriben capturas')
    packets=load_recording(args.recording)
    frames=list(sample_frames(packets,args.fps))
    rig=bpy.data.objects[args.rig];adapter=Retargeter(rig);scene=bpy.context.scene
    rig.animation_data_create();rig.animation_data.action=None;rig.animation_data.use_nla=False
    for bone in rig.pose.bones:
        bone.matrix_basis.identity();bone.rotation_mode='QUATERNION'
    for frame,packet in frames:
        scene.frame_set(frame)
        if packet['tracking']:adapter.apply(packet)
        # Key held joints too, so occlusions do not interpolate unseen motion.
        for bone in rig.pose.bones:bone.keyframe_insert('rotation_quaternion',frame=frame,group=bone.name)
    action=rig.animation_data.action
    action.name='A_CAPTURE_'+packets[0]['source'][:60];action.use_fake_user=True
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for key in curve.keyframe_points:key.interpolation='CONSTANT'
    scene.render.fps=args.fps;scene.render.fps_base=1;scene.frame_start=1;scene.frame_end=frames[-1][0]
    rig['mocap_provenance']=packets[0]['source']+'; JSONL session '+packets[0]['session_id']
    report=dict(source=packets[0]['source'],session_id=packets[0]['session_id'],
                recording_sha256=hashlib.sha256(args.recording.read_bytes()).hexdigest(),
                packets=len(packets),frames=scene.frame_end,fps=args.fps,
                no_tracking_packets=sum(not p['tracking'] for p in packets),
                max_packet_gap_ms=max((b['timestamp_ms']-a['timestamp_ms'] for a,b in zip(packets,packets[1:])),default=0),
                sampling='Causal sample-and-hold; no inferred motion during occlusion',
                warning='Source preserved as declared by producer; no independent certification of personal capture')
    scene['capture_metadata']=json.dumps(report)
    scene.frame_set(1)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.output.with_suffix('.capture.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
