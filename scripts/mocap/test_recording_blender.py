"""Regresión: archivo real de contrato -> acción, oclusión retenida y reapertura."""
import json
import math
import runpy
import sys
import tempfile
from pathlib import Path
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src/camino_1')]
from mocap.core import PacketBuilder,encode
from mocap.synthetic import pose

(ROOT/'tmp/mocap').mkdir(parents=True,exist_ok=True)
folder=Path(tempfile.mkdtemp(prefix='recording_regression_',dir=ROOT/'tmp/mocap'))
recording=folder/'synthetic.jsonl';output=folder/'synthetic_replayed.blend'
builder=PacketBuilder('synthetic_recording_regression_NOT_PERSONAL')
packets=[builder.build(pose(0),t=0,timestamp_ms=1000),
         builder.build(pose(.5),t=.5,timestamp_ms=1500),
         builder.build([],t=.6,timestamp_ms=1600),
         builder.build(pose(1),t=1,timestamp_ms=2000)]
recording.write_bytes(b'\n'.join(encode(p) for p in packets))
sys.argv=['blender','--','--recording',str(recording),'--output',str(output)]
runpy.run_path(str(ROOT/'src/camino_1/bake_mocap_recording.py'),run_name='__main__')
bpy.ops.wm.open_mainfile(filepath=str(output))
scene=bpy.context.scene;rig=bpy.data.objects['RIG_Viajero'];errors=[]
assert scene.frame_end==31
matrices=[]
for frame in (16,20,29):
    scene.frame_set(frame);bpy.context.view_layer.update()
    matrices.append([v for b in rig.pose.bones for row in b.matrix for v in row])
assert max(abs(a-b) for a,b in zip(matrices[0],matrices[1]))<1e-6
assert max(abs(a-b) for a,b in zip(matrices[0],matrices[2]))<1e-6
body=bpy.data.objects['Mocap_Cuerpo_Cerrado'];finite={}
for frame in (1,16,31):
    scene.frame_set(frame);bpy.context.view_layer.update()
    evaluated=body.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
    finite[str(frame)]=all(math.isfinite(x) for v in mesh.vertices for x in v.co)
    evaluated.to_mesh_clear()
assert all(finite.values())
meta=json.loads(scene['capture_metadata']);assert meta['source'].startswith('synthetic_')
report=dict(blender=bpy.app.version_string,source=meta['source'],frames=31,
            reopen_verified=True,occlusion_pose_held=True,finite_deformed_body=finite,
            action=rig.animation_data.action.name,errors=errors)
(ROOT/'docs/mocap/validation_recording_blender.json').write_text(json.dumps(report,indent=2),encoding='utf8')
print(json.dumps(report))
