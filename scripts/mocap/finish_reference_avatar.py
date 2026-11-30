"""Acabado de capas, raíces del pelo y validación geométrica del avatar."""
import argparse,json,sys
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'scripts/mocap')]
from refine_live_layers import shift,seat,islands


def separate_evaluated(obj,other):
    deps=bpy.context.evaluated_depsgraph_get(); meshes=[]; records=[]
    for o in (obj,other):
        ev=o.evaluated_get(deps);m=ev.to_mesh();m.calc_loop_triangles();meshes.append((ev,m))
        pts=[o.matrix_world@v.co for v in m.vertices];tris=[tuple(t.vertices) for t in m.loop_triangles]
        records.append((pts,tris,BVHTree.FromPolygons(pts,tris)))
    offsets={}
    for reverse in (False,True):
        pts,tris,_=records[int(reverse)];_,other_tris,tree=records[1-int(reverse)]
        for idx,tri in enumerate(tris):
            a,b,c=[pts[i] for i in tri];normal=(b-a).cross(c-a).normalized();center=(a+b+c)/3
            for sample in (center,center.lerp(a,.6),center.lerp(b,.6),center.lerp(c,.6)):
                for hit,n,index,distance in tree.find_nearest_range(sample,.0003):
                    if normal.dot(n)<.999:continue
                    target=other_tris[index] if reverse else tri
                    for i in target:offsets[i]=(n if reverse else normal)*.0015
    for ev,m in meshes:ev.to_mesh_clear()
    shift(obj,offsets);bpy.context.view_layer.update();return len(offsets)


def mask_glove_contact():
 body=bpy.data.objects['Mocap_Cuerpo_Cerrado'];glove=bpy.data.objects['Live_Guantes'];deps=bpy.context.evaluated_depsgraph_get();ev=glove.evaluated_get(deps);m=ev.to_mesh()
 tree=BVHTree.FromPolygons([glove.matrix_world@v.co for v in m.vertices],[tuple(f.vertices) for f in m.polygons]);ev.to_mesh_clear()
 source=body.data.shape_keys.key_blocks[0].data;kd=KDTree(len(source))
 for i,v in enumerate(source):kd.insert(body.matrix_world@v.co,i)
 kd.balance();ev=body.evaluated_get(deps);m=ev.to_mesh();m.calc_loop_triangles();covered=set()
 for t in m.loop_triangles:
  pts=[body.matrix_world@m.vertices[i].co for i in t.vertices];a,b,c=pts;n=(b-a).cross(c-a).normalized();center=(a+b+c)/3
  if any(n.dot(normal)>.999 for sample in (center,center.lerp(a,.6),center.lerp(b,.6),center.lerp(c,.6)) for hit,normal,index,distance in tree.find_nearest_range(sample,.0004)):
   covered.update(kd.find(p)[1] for p in pts)
 ev.to_mesh_clear()
 # Piel cubierta en el dorso de ambos guantes; el límite de máscara anterior
 # dejaba una cara coplanar en esta unión del modelo.
 for i,v in enumerate(source):
  p=v.co
  if (Vector((abs(p.x),p.y,p.z))-Vector((.447,.005,1.0813))).length<.011:covered.add(i)
 adjacent=set(covered)
 for e in body.data.edges:
  if any(i in covered for i in e.vertices):adjacent.update(e.vertices)
 mod=body.modifiers.get('Outfit: piel cubierta');body.vertex_groups[mod.vertex_group].add(list(adjacent),1.,'REPLACE')
 print('MASKED_GLOVE_CONTACT',len(adjacent));return len(adjacent)


def finish(qa=None):
    rig=bpy.data.objects['RIG_Viajero']
    if bpy.data.objects.get('Rostro_referencia'):rig['mocap_face_surface']='Rostro_referencia'
    # El casquete nunca participa en resortes; sólo los mechones.
    for ob in bpy.data.collections['PERSONAJE'].all_objects:
        if ob.type!='MESH' or not ob.name.startswith(('Live_Cabello','Live_Mechon')):continue
        for group in islands(ob):
            pts=[ob.data.vertices[i].co for i in group]
            if max(p.x for p in pts)-min(p.x for p in pts)>.13 and max(p.y for p in pts)-min(p.y for p in pts)>.12:
                for vg in ob.vertex_groups:
                    if vg.name.startswith('hair.'):vg.remove(group)
                ob.vertex_groups['head'].add(group,1.,'REPLACE')
    fixed=0
    for _ in range(3):
        for a,b in [('Live_Guantes','Mocap_Cuerpo_Cerrado'),('Chaleco','Live_Camisa')]:fixed+=separate_evaluated(bpy.data.objects[a],bpy.data.objects[b])
    mask_glove_contact()
    if qa:seat(json.loads(Path(qa).read_text())['floating'])
    for mesh in bpy.data.meshes:
        if mesh.shape_keys:
            mesh.shape_keys.animation_data_clear()
            for key in mesh.shape_keys.key_blocks:key.value=0.
    # Relieve superficial procedural; ninguna imagen personal en materiales.
    for name,scale,distance,roughness in [('Piel',350,.00012,.52),('Cabello',700,.0001,.48),('Camisa',900,.00025,.78),('Abrigo',650,.0003,.72),('Chaleco',800,.0002,.68)]:
        mat=bpy.data.materials.get(name)
        if not mat:continue
        mat.use_nodes=True;nodes=mat.node_tree.nodes;links=mat.node_tree.links
        shader=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not shader:continue
        shader.inputs['Roughness'].default_value=roughness
        if name=='Piel':shader.inputs['Subsurface Weight'].default_value=.06
        noise=nodes.get('Detalle fino') or nodes.new('ShaderNodeTexNoise');noise.name='Detalle fino';noise.inputs['Scale'].default_value=scale
        bump=nodes.get('Relieve fino') or nodes.new('ShaderNodeBump');bump.name='Relieve fino';bump.inputs['Strength'].default_value=.2;bump.inputs['Distance'].default_value=distance
        links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return fixed

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--qa',type=Path)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);print('FINAL_LAYERS',finish(args.qa))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
