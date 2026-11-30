"""Refinamiento del concepto aprobado y raíces/puntas de cabello articuladas."""
import argparse,json,math,sys
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'scripts/mocap')]
from refine_live_layers import islands,separate


def move_vertices(obj,fn):
    inv=obj.matrix_world.inverted()
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            for v in key.data:v.co=inv@fn(obj.matrix_world@v.co)
    else:
        for v in obj.data.vertices:v.co=inv@fn(obj.matrix_world@v.co)
    obj.data.update()


def refine(rig):
    body=bpy.data.objects['Mocap_Cuerpo_Cerrado']
    def face(p):
        x,y,z=p
        if z<1.54 or y>-.035:return p
        mouth=math.exp(-(x/.058)**4-((z-1.602)/.023)**2)
        nose=math.exp(-(x/.027)**4-((z-1.635)/.023)**2)
        eye=math.exp(-((abs(x)-.039)/.025)**2-((z-1.671)/.013)**2)
        p.x+=x*.28*mouth+x*.10*nose
        p.z+=.0035*mouth+.003*eye
        p.y+=.0015*nose
        jaw=math.exp(-((z-1.574)/.023)**2)
        p.x*=1-.035*jaw
        return p
    move_vertices(body,face)
    for obj in bpy.data.collections['PERSONAJE'].all_objects:
        if obj.type!='MESH' or obj==body:continue
        if obj.name.startswith(('Boca','Ojo.','Iris.','Parpado','Ceja.')):
            move_vertices(obj,face)
        if obj.name.startswith('Ceja.'):
            c=sum((obj.matrix_world@v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices)
            move_vertices(obj,lambda p,c=c:Vector((p.x,p.y,c.z+(p.z-c.z)*.70)))
        if obj.name.startswith(('Live_Laton','Live_Pupila','Live_Labios')):
            # Sólo las piezas de la cara, sin tocar broches del vestuario.
            def accessory(p):
                if p.z<1.62:return p
                if obj.name=='Live_Laton' and p.y<-.102:
                    sign=1 if p.x>0 else -1;c=sign*.039
                    if abs(p.x)>.010:
                        dx=p.x-c;dz=p.z-1.672
                        if abs(dx)<.038 and abs(dz)<.037:
                            p.x=c+math.copysign((abs(dx)/.032)**.82*.033,dx)
                            p.z=1.675+math.copysign((abs(dz)/.031)**.82*.027,dz)
                    else:p.z+=.003
                    return p
                return face(p)
            move_vertices(obj,accessory)
    # Reducir brillo plástico y aumentar variación superficial fina.
    for name in ('Cabello','Mechon_luz'):
        mat=bpy.data.materials.get(name)
        if mat and mat.use_nodes:
            bsdf=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if bsdf:
                bsdf.inputs['Roughness'].default_value=.48
                if 'Anisotropic IOR Level' in bsdf.inputs:bsdf.inputs['Anisotropic IOR Level'].default_value=.4
    return body


def hair_rig(rig):
    objects=[o for o in bpy.data.collections['PERSONAJE'].all_objects if o.type=='MESH' and o.name.startswith(('Live_Cabello','Live_Mechon'))]
    patches=[]
    for obj in objects:
        for group in islands(obj):
            if len(group)>2500 or len(group)<12:continue
            points=[obj.matrix_world@obj.data.vertices[i].co for i in group]
            if max(p.x for p in points)-min(p.x for p in points)>.13 and max(p.y for p in points)-min(p.y for p in points)>.12:
                continue  # Casquete adherido a la cabeza, no un mechón.
            c=sum(points,Vector())/len(points)
            if c.z<1.68:continue
            # Raíz cercana al cuero cabelludo; extremo alejado, sin trasladar raíz.
            center=Vector((0,.015,1.70));root=min(points,key=lambda p:(p-center).length)
            tip=max(points,key=lambda p:(p-root).length)
            if (tip-root).length<.012:continue
            zone=('front' if c.y<-.025 else 'back' if c.y>.045 else 'crown')+('.L' if c.x>=0 else '.R')
            patches.append((obj,group,root.copy(),tip.copy(),zone))
    zones={z for _,_,_,_,z in patches}
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    with bpy.context.temp_override(object=rig,active_object=rig):
        bpy.ops.object.mode_set(mode='EDIT')
        for zone in sorted(zones):
            parts=[p for p in patches if p[4]==zone]
            root=sum((p[2] for p in parts),Vector())/len(parts)
            tip=sum((p[3] for p in parts),Vector())/len(parts)
            b=rig.data.edit_bones.new('hair.'+zone);b.head=root;b.tail=tip;b.parent=rig.data.edit_bones['head']
        bpy.ops.object.mode_set(mode='OBJECT')
    for obj,group,root,tip,zone in patches:
        axis=(tip-root).normalized();length=(tip-root).length
        hg=obj.vertex_groups.get('head');wg=obj.vertex_groups.get('hair.'+zone) or obj.vertex_groups.new(name='hair.'+zone)
        for i in group:
            p=obj.matrix_world@obj.data.vertices[i].co;t=max(0.,min(1.,(p-root).dot(axis)/length));w=t*t*(3-2*t)*.8
            for g in list(obj.data.vertices[i].groups):
                if obj.vertex_groups[g.group].name in rig.data.bones:obj.vertex_groups[g.group].remove([i])
            hg.add([i],1-w,'REPLACE');wg.add([i],w,'REPLACE')
        # Quitar regularidad del flequillo con desviación pequeña hacia el lado.
        if zone.startswith('front'):
            phase=root.x*97+root.z*31
            for i in group:
                p=obj.data.vertices[i].co;t=max(0.,min(1.,(p-root).dot(axis)/length))
                p.x+=math.sin(phase)*.0018*t*t
    rig['hair_dynamics']='Raíces fijas; seis zonas de mechones con resortes y contacto aproximado'
    return {'zones':sorted(zones),'locks':len(patches)}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--detail',type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    body=refine(rig);hair=hair_rig(rig)
    for _ in range(3):
        for a,b in (('Chaleco','Live_Camisa'),('Live_Guantes','Mocap_Cuerpo_Cerrado')):
            separate(bpy.data.objects[a],bpy.data.objects[b],gap=.002)
    scene=bpy.context.scene;scene['reference_refinement']='Boca más ancha, nariz redondeada, párpados, gafas redondeadas rectangulares; conserva concepto e identidad estilizada.'
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if args.detail:
        # La escultura se concentra en la cabeza: subdividir todo el cuerpo
        # con expresiones duplica trabajo y memoria sin mejorar el rostro.
        source=body.data;ids=[v.index for v in source.vertices if (body.matrix_world@v.co).z>1.535]
        mapping={old:new for new,old in enumerate(ids)}
        faces=[f for f in source.polygons if all(i in mapping for i in f.vertices)]
        mesh=bpy.data.meshes.new('Cabeza_escultura');mesh.from_pydata([source.vertices[i].co for i in ids],[],[tuple(mapping[i] for i in f.vertices) for f in faces])
        for mat in source.materials:mesh.materials.append(mat)
        head=bpy.data.objects.new('Cabeza_escultura',mesh);bpy.data.collections['PERSONAJE'].objects.link(head);head.matrix_world=body.matrix_world.copy();head.parent=rig
        for group in body.vertex_groups:head.vertex_groups.new(name=group.name)
        for old,new in mapping.items():
            for weight in source.vertices[old].groups:head.vertex_groups[weight.group].add([new],weight.weight,'REPLACE')
        for original in source.shape_keys.key_blocks:
            k=head.shape_key_add(name=original.name)
            for old,new in mapping.items():k.data[new].co=original.data[old].co
        uv=mesh.uv_layers.new(name='UVMap')
        for old,new in zip(faces,mesh.polygons):
            new.use_smooth=True;new.material_index=old.material_index
            for a,b in zip(old.loop_indices,new.loop_indices):uv.data[b].uv=source.uv_layers.active.data[a].uv
        mask=body.vertex_groups.new(name='Cabeza_separada');mask.add([i for i in ids if (body.matrix_world@source.vertices[i].co).z>1.54],1.,'REPLACE')
        md=body.modifiers.new('Cabeza esculpida separada','MASK');md.vertex_group=mask.name;md.invert_vertex_group=True
        bpy.context.view_layer.objects.active=head;bpy.ops.object.select_all(action='DESELECT');head.select_set(True)
        mod=head.modifiers.new('Escultura editable','MULTIRES')
        with bpy.context.temp_override(object=head,active_object=head,selected_objects=[head]):
            for _ in range(2):bpy.ops.object.multires_subdivide(modifier=mod.name,mode='CATMULL_CLARK')
        mod.levels=1;mod.sculpt_levels=2;mod.render_levels=2
        md=head.modifiers.new('Rig facial','ARMATURE');md.object=rig;md.use_deform_preserve_volume=True
        scene['variant']='Detalle editable con Multires 2; usar avatar_mocap_expresivo para webcam'
        bpy.ops.wm.save_as_mainfile(filepath=str(args.detail.resolve()))
    print('CONCEPT_REFINEMENT',hair)

if __name__=='__main__':main()
