"""Valida dedos, contactos y ropa sobre una copia; guarda evidencia PNG/JSON."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'.agents/skills/blender-asset-qa/scripts')]
from mocap.blender_adapter import Retargeter
from mocap.hands import FINGERS
from mocap.physics import project_ellipsoid


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recording',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--qa',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output_dir.mkdir(parents=True,exist_ok=True)
    rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    packets=[json.loads(line) for line in args.recording.read_text().splitlines()]
    adapter=Retargeter(rig)
    hands=0;times=[];poses=[]
    selected=next(i for i,p in enumerate(packets) if p.get('hands'))+10
    for packet in packets:
        before=time.perf_counter();adapter.apply(packet);times.append((time.perf_counter()-before)*1000)
        if adapter.tracked_hands:
            hands+=1
            for side in adapter.tracked_hands:
                names=[f'{finger}.{i:02d}.{side}' for finger in FINGERS for i in (1,2,3)]
                assert all(n in adapter.targets for n in names)
                poses.append(tuple(tuple(rig.pose.bones[n].rotation_quaternion) for n in names))
    assert hands>0,'Sin dedos aplicados'
    assert len(set(poses))>1,'Las falanges no cambian al cambiar las observaciones'
    # Recuperación y pérdida: ningún target de dedos se inventa tras ocultación.
    packet=dict(packets[-1],frame_id=packets[-1]['frame_id']+1,hands={})
    before={b.name:b.rotation_quaternion.copy() for b in rig.pose.bones if b.name.split('.')[0] in FINGERS}
    adapter.apply(packet)
    assert not adapter.tracked_hands
    for name,q in before.items():
        assert name not in adapter.targets
        assert abs(q.dot(rig.pose.bones[name].rotation_quaternion))>1-1e-6
    # Penetraciones deliberadas dentro de torso y cabeza se expulsan.
    for name,center,radii in adapter.physics.ellipsoids:
        point=adapter.physics.protect(center,adapter.torso)
        local=adapter.physics.pelvis+adapter.torso.inverted()@(point-adapter.physics.pelvis)
        _,inside=project_ellipsoid(local,center,radii,.055)
        assert not inside,name
    assert rig.get('live_physics_version')==1
    for name in ('Abrigo','Bufanda_cola'):
        obj=bpy.data.objects[name]
        ids={g.index for g in obj.vertex_groups if g.name.startswith(('cloth.','scarf'))}
        assert any(g.group in ids and g.weight>.1 for v in obj.data.vertices for g in v.groups),name
    report=dict(blend=bpy.data.filepath,frames=len(packets),frames_with_fingers=hands,
                unique_finger_poses=len(set(poses)),missing_hands_held=True,
                contact_proxies_pass=True,mean_retarget_ms=sum(times)/len(times),
                max_retarget_ms=max(times),dynamic_objects=json.loads(rig['live_physics_setup']))
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    if args.qa:
        import qa_check
        objects=[o.name for o in bpy.data.collections['PERSONAJE'].all_objects if o.type=='MESH']
        qa=qa_check.run(objects=objects,profile='render',max_tris=300000,no_modifiers=True)
        (args.output_dir/'asset_qa.json').write_text(json.dumps(qa,indent=2))
        assert qa['pass'],qa['errors']
        report['triangles']=sum(o['tris'] for o in qa['objects'].values())
        report['qa_warnings']=qa['warnings']
    adapter=Retargeter(rig)
    for packet in packets[:selected+1]:adapter.apply(packet)
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
        assert all(math.isfinite(x) for v in mesh.vertices for x in v.co),obj.name
        evaluated.to_mesh_clear()
    scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
    scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_cavity=True;scene.world.color=(.07,.07,.07)
    scene.render.resolution_x=800;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    camera=bpy.data.objects.new('ReviewCamera',bpy.data.cameras.new('ReviewCamera'))
    scene.collection.objects.link(camera);scene.camera=camera;camera.data.type='ORTHO'
    scene.render.image_settings.file_format='PNG'
    for label,location,target,size in (
        ('front',(0,-4,1.3),(0,0,1.1),1.9),
        ('side',(3,-3,1.3),(0,0,1.1),1.9),
        ('hand',(.55,-2,1.8),tuple(rig.pose.bones['hand.L'].head),.33)):
        camera.location=location;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=size;scene.render.filepath=str(args.output_dir/(label+'.png'))
        bpy.ops.render.render(write_still=True)
    report['finite_meshes']=True
    (args.output_dir/'validation.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=='__main__':main()
