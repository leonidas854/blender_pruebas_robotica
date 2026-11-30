"""Prepara una copia con capas de ropa y pesos para dinámica ligera en vivo."""
import argparse
import json
from pathlib import Path
import sys

import bpy
import bmesh
import math
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'src'))


def repair_hand_weights(body,rig):
    """Evitar que un vértice de un dedo siga huesos de dedos vecinos."""
    from mocap.physics import capsule_clearance
    changed=0
    fingers=('thumb','index','middle','ring','pinky')
    for side in ('L','R'):
        hand=rig.data.bones['hand.'+side];axis=(hand.tail_local-hand.head_local).normalized()
        chains={finger:[rig.data.bones[f'{finger}.{i:02d}.{side}'] for i in (1,2,3)] for finger in fingers}
        groups={name:body.vertex_groups.get(name) or body.vertex_groups.new(name=name)
                for name in ['hand.'+side,'forearm.'+side]+[b.name for c in chains.values() for b in c]}
        for v in body.data.vertices:
            p=rig.matrix_world.inverted()@body.matrix_world@v.co
            along=(p-hand.head_local).dot(axis)
            if (p-hand.head_local).length>.17 or along<-.10:continue
            original={body.vertex_groups[g.group].name:g.weight for g in v.groups if body.vertex_groups[g.group].name in rig.data.bones}
            if along<.025:
                w=max(0.,min(1.,(along+.025)/.05));w=w*w*(3-2*w)
                weights={'hand.'+side:w,'forearm.'+side:1-w}
            else:
                ranked=[]
                for finger,chain in chains.items():
                    near=sorted((capsule_clearance(p,b.head_local,b.tail_local,0)[0],b.name) for b in chain)
                    ranked.append((near[0][0],finger,near))
                _,finger,near=min(ranked)
                first=chains[finger][0]
                progress=(p-first.head_local).dot((first.tail_local-first.head_local).normalized())
                w=max(0.,min(1.,(progress+.012)/.024));w=w*w*(3-2*w)
                values=[1/(distance+.003)**4 for distance,_ in near[:2]]
                total=sum(values)
                weights={name:w*value/total for (_,name),value in zip(near[:2],values)}
                weights['hand.'+side]=1-w
            blend=max(0.,min(1.,(along+.10)/.07));blend=blend*blend*(3-2*blend)
            weights={name:blend*weights.get(name,0)+(1-blend)*original.get(name,0) for name in set(weights)|set(original)}
            for g in list(v.groups):
                if body.vertex_groups[g.group].name in rig.data.bones:body.vertex_groups[g.group].remove([v.index])
            for name,weight in weights.items():
                if weight>1e-5:
                    group=groups.get(name) or body.vertex_groups.get(name) or body.vertex_groups.new(name=name)
                    group.add([v.index],weight,'REPLACE')
            changed+=1
    return changed


def close_pants(rig):
    """Unir visualmente las dos perneras bajo la cintura del outfit."""
    if bpy.data.objects.get('Pantalon_entrepierna'):return
    mesh=bpy.data.meshes.new('Pantalon_entrepierna')
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=1.)
    for v in bm.verts:v.co=Vector((v.co.x*.138,v.co.y*.107+.008,v.co.z*.12+.90))
    bm.to_mesh(mesh);bm.free()
    obj=bpy.data.objects.new('Pantalon_entrepierna',mesh)
    bpy.data.collections['PERSONAJE'].objects.link(obj)
    material=bpy.data.objects['Pantalon.L'].data.materials[0];mesh.materials.append(material)
    uv=mesh.uv_layers.new(name='UV')
    columns=math.ceil(math.sqrt(len(mesh.polygons)))
    for index,f in enumerate(mesh.polygons):
        f.use_smooth=True
        for corner,li in enumerate(f.loop_indices):
            x,y=((0,0),(1,0),(1,1),(0,1))[corner]
            uv.data[li].uv=((index%columns+.05+.9*x)/columns,(index//columns+.05+.9*y)/columns)
    obj.vertex_groups.new(name='pelvis').add(list(range(len(mesh.vertices))),1.,'REPLACE')
    mod=obj.modifiers.new('Deformacion Viajero','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
    obj.parent=rig


def configure(rig):
    """Idempotente; guardar siempre en una copia, nunca sobre el maestro."""
    if rig.get('live_physics_version')==1:
        return json.loads(rig['live_physics_setup'])
    rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    report={'dynamic_clothing':[], 'hidden_inner_layers':[], 'masked_body_vertices':0}
    close_pants(rig)
    scarf=bpy.data.objects.get('Bufanda_cola')
    if scarf and 'scarf' not in rig.data.bones:
        vertices=[rig.matrix_world.inverted()@scarf.matrix_world@v.co for v in scarf.data.vertices]
        zmin=min(v.z for v in vertices);zmax=max(v.z for v in vertices)
        top=[v for v in vertices if v.z>zmax-.035]
        bottom=[v for v in vertices if v.z<zmin+.035]
        bpy.context.view_layer.objects.active=rig;rig.select_set(True)
        with bpy.context.temp_override(object=rig,active_object=rig,selected_objects=[rig]):
            bpy.ops.object.mode_set(mode='EDIT')
            bone=rig.data.edit_bones.new('scarf')
            bone.head=sum(top,Vector())/len(top);bone.tail=sum(bottom,Vector())/len(bottom)
            bone.parent=rig.data.edit_bones['chest'];bone.use_deform=True
            bpy.ops.object.mode_set(mode='OBJECT')
    for obj in bpy.data.objects:
        if obj.type!='MESH':continue
        for mod in obj.modifiers:
            if mod.type=='ARMATURE' and mod.object==rig:
                mod.use_deform_preserve_volume=True
        if obj.name.startswith(('Correa_guante','Hebilla_guante')):
            side='L' if '.L' in obj.name else 'R'
            obj.vertex_groups.clear()
            obj.vertex_groups.new(name='forearm.'+side).add(list(range(len(obj.data.vertices))),1.,'REPLACE')
        is_coat=obj.name=='Abrigo' or obj.name.startswith(('Ribete_abrigo','Bolsillo_abrigo'))
        if not is_coat and obj!=scarf:continue
        groups=[obj.vertex_groups.get(n) or obj.vertex_groups.new(name=n)
                for n in (('cloth.L','cloth.R') if is_coat else ('scarf',))]
        for v in obj.data.vertices:
            p=rig.matrix_world.inverted()@obj.matrix_world@v.co
            weight=max(0.,min(1.,(1.08-p.z)/.27)) if is_coat else max(0.,min(1.,(zmax-p.z)/.065))
            if not weight:continue
            for old in list(v.groups):
                obj.vertex_groups[old.group].add([v.index],old.weight*(1-weight),'REPLACE')
            if is_coat:
                left=max(0.,min(1.,.5+p.x/.1))
                groups[0].add([v.index],weight*left,'REPLACE')
                groups[1].add([v.index],weight*(1-left),'REPLACE')
            else:groups[0].add([v.index],weight,'REPLACE')
        report['dynamic_clothing'].append(obj.name)
    # Estas mangas interiores están cubiertas por completo por las del abrigo.
    # Ocultarlas por outfit evita dos superficies casi coincidentes al doblar.
    for name in ('Camisa_manga.L','Camisa_manga.R'):
        obj=bpy.data.objects.get(name)
        if obj:
            obj.hide_render=True;obj.hide_set(True)
            report['hidden_inner_layers'].append(name)
    body=bpy.data.objects.get('Mocap_Cuerpo_Cerrado')
    if body:
        report['hand_vertices_reweighted']=repair_hand_weights(body,rig)
        group=body.vertex_groups.get('CoveredByOutfit') or body.vertex_groups.new(name='CoveredByOutfit')
        covered=[]
        clothing=[];faces=[]
        for name in ('Camisa','Chaleco','Abrigo','Abrigo_manga.L','Abrigo_manga.R',
                     'Pantalon.L','Pantalon.R','Pantalon_cintura','Pantalon_entrepierna'):
            obj=bpy.data.objects.get(name)
            if not obj:continue
            offset=len(clothing)
            clothing.extend(obj.matrix_world@v.co for v in obj.data.vertices)
            faces.extend(tuple(offset+i for i in f.vertices) for f in obj.data.polygons)
        shell=BVHTree.FromPolygons(clothing,faces)
        normals=body.matrix_world.to_3x3().inverted().transposed()
        for v in body.data.vertices:
            p=rig.matrix_world.inverted()@body.matrix_world@v.co
            weights={body.vertex_groups[g.group].name:g.weight for g in v.groups}
            torso=.87<p.z<1.44 and abs(p.x)<.13
            legs=sum(w for n,w in weights.items() if n.startswith(('thigh.','shin.')))> .8
            upper=sum(w for n,w in weights.items() if n.startswith('upper_arm.'))>.85
            if torso or legs or upper:
                origin=body.matrix_world@v.co;normal=(normals@v.normal).normalized()
                hit,_,_,_=shell.ray_cast(origin,normal,.08)
                if hit is not None:covered.append(v.index)
        if covered:group.add(covered,1.,'REPLACE')
        mask=body.modifiers.get('Outfit: piel cubierta') or body.modifiers.new('Outfit: piel cubierta','MASK')
        mask.vertex_group=group.name;mask.invert_vertex_group=True
        report['masked_body_vertices']=len(covered)
    rig['live_physics_version']=1
    rig['live_physics_setup']=json.dumps(report)
    bpy.context.scene['live_physics']='Resortes amortiguados y colisiones proxy; requiere controlador Python. No es tela horneada.'
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError(args.output)
    report=configure(bpy.data.objects['RIG_Viajero'])
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report['output']=str(args.output)
    args.output.with_suffix('.physics.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=='__main__':main()
