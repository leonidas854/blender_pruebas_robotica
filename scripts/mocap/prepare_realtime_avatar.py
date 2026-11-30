"""Copia para webcam: menos objetos/ojales, rostro refinado y expresiones reales."""
import argparse,json,math,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'src'))
from mocap.face import EXPRESSIONS


def apply(obj,modifier):
    bpy.context.view_layer.objects.active=obj
    with bpy.context.temp_override(object=obj,active_object=obj,selected_objects=[obj],selected_editable_objects=[obj]):
        bpy.ops.object.modifier_apply(modifier=modifier.name)


def key(obj,name,delta):
    if not obj.data.shape_keys:obj.shape_key_add(name='Basis')
    k=obj.shape_key_add(name=name);k.value=0.
    for p,base in zip(k.data,obj.data.vertices):p.co=base.co+obj.matrix_world.inverted().to_3x3()@delta(obj.matrix_world@base.co)
    return k


def facial_shapes(body,rig):
    # Proyección al maestro anterior a la decimación: conservar detalle facial.
    with bpy.data.libraries.load(str(ROOT/'blender/activos/avatar_mocap.blend'),link=False) as (src,dst):
        dst.objects=['Mocap_Cuerpo_Cerrado']
    original=dst.objects[0]
    tree=BVHTree.FromPolygons([original.matrix_world@v.co for v in original.data.vertices],[tuple(f.vertices) for f in original.data.polygons])
    inv=body.matrix_world.inverted();projected=0
    for v in body.data.vertices:
        p=body.matrix_world@v.co
        if p.z>1.53:
            hit,normal,index,distance=tree.find_nearest(p)
            if hit is not None and distance<.009:
                v.co=inv@p.lerp(hit,.85);projected+=1
    bpy.data.objects.remove(original,do_unlink=True)
    # Relieve suave de labios/mejillas; no cambiar topología ni pesos.
    for v in body.data.vertices:
        p=body.matrix_world@v.co
        if p.z>1.55 and p.y<-.045:
            cheek=math.exp(-((abs(p.x)-.052)/.022)**2-((p.z-1.635)/.025)**2)
            lip=math.exp(-(p.x/.026)**4-((p.z-1.601)/.006)**2)
            p.y-=.0018*cheek+.0012*lip;v.co=inv@p
            nose=math.exp(-(p.x/.024)**4-((p.z-1.635)/.023)**2)
            p.y+=max(0.,-.098-p.y)*.48*nose
            v.co=inv@p
    # Las aletas acompañan el nuevo perfil, sin quedar flotando delante.
    for obj in bpy.data.objects:
        if not obj.name.startswith('Fosa_nasal'):continue
        for v in obj.data.vertices:v.co.y+=.010
    tree=BVHTree.FromPolygons([body.matrix_world@v.co for v in body.data.vertices],[tuple(f.vertices) for f in body.data.polygons])
    mouth=bpy.data.objects.get('Boca_hendidura')
    lip_material=mouth.data.materials[0]
    dark=bpy.data.materials.new('Interior_boca');dark.diffuse_color=(.055,.012,.015,1)
    dark.use_nodes=True;dark.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=dark.diffuse_color
    vertices=[];faces=[];count=64
    # Superficie labial redondeada, con abertura central independiente.
    for width,height,depth in ((.027,.004,0),(.0255,.003,-.0015),(.024,.0015,-.0005)):
        for i in range(count):
            angle=2*math.pi*i/count;x=width*math.cos(angle);z=1.601+height*math.sin(angle)
            hit,_,_,_=tree.ray_cast(Vector((x,-.3,z)),Vector((0,1,0)),.4)
            vertices.append((x,(hit.y if hit else -.094)-.001+depth,z))
    for row in (0,1):
        for i in range(count):faces.append((row*count+i,row*count+(i+1)%count,(row+1)*count+(i+1)%count,(row+1)*count+i))
    for name,verts,polys,material in (
        ('Boca_hendidura',vertices,faces,lip_material),
        ('Boca_interior',vertices[2*count:]+[(0,-.095,1.601)],[(i,(i+1)%count,count) for i in range(count)],dark)):
        obj=mouth if name=='Boca_hendidura' else bpy.data.objects.new(name,bpy.data.meshes.new(name))
        if obj!=mouth:bpy.data.collections['PERSONAJE'].objects.link(obj)
        mesh=bpy.data.meshes.new(name+'_expresivo');mesh.from_pydata(verts,[],polys);mesh.materials.append(material);obj.data=mesh
        obj.matrix_world=Matrix.Identity(4);obj.parent=rig
        obj.vertex_groups.clear();obj.vertex_groups.new(name='head').add(list(range(len(verts))),1.,'REPLACE')
        if not obj.modifiers:
            mod=obj.modifiers.new('Rostro','ARMATURE');mod.object=rig
        uv=mesh.uv_layers.new(name='UVMap')
        for f in mesh.polygons:
            f.use_smooth=True
            for li in f.loop_indices:
                p=mesh.vertices[mesh.loops[li].vertex_index].co;uv.data[li].uv=(.5+p.x/.06,.5+(p.z-1.601)/.012)
    def delta(p,name):
        x,y,z=p;front=max(0.,min(1.,(-y-.025)/.035));mouth=math.exp(-((z-1.601)/.025)**2-(x/.055)**4)*front
        out=Vector()
        if name=='jawOpen':
            w=max(0.,min(1.,(1.612-z)/.024))*math.exp(-((z-1.58)/.065)**4-(x/.075)**4)*front
            out.z=-.024*w;out.y=-.002*w
        elif name.startswith(('mouthSmile','mouthFrown')):
            sign=1 if name.endswith('Left') else -1
            w=mouth*max(0.,min(1.,sign*x/.018))
            out.z=(.009 if 'Smile' in name else -.006)*w;out.x=sign*.003*w
        elif name=='mouthPucker':out.x=-x*.22*mouth;out.y=-.006*mouth
        elif name.startswith('brow'):
            sign=1 if name.endswith('Left') else -1
            w=math.exp(-((z-1.695)/.014)**2-(x/.075)**4)*front
            if name!='browInnerUp':w*=max(0.,min(1.,sign*x/.015))
            else:w*=math.exp(-(x/.04)**2)
            out.z=(-.004 if 'Down' in name else .006)*w
        return out
    for name in EXPRESSIONS:
        if name.startswith(('jaw','mouth','brow')):key(body,name,lambda p,n=name:delta(p,n))
    for side,label in (('L','Left'),('R','Right')):
        for prefix in ('Ojo.','Iris.','Parpado_sup.','Parpado_inf.'):
            obj=bpy.data.objects.get(prefix+side)
            if obj is None:continue
            center=sum((obj.matrix_world@v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices)
            for name in ('eyeBlink'+label,'eyeSquint'+label):
                factor=1 if name.startswith('eyeBlink') else .45
                def blink(p,prefix=prefix,c=center,factor=factor):
                    taper=max(0.,1-((p.x-c.x)/.021)**2)
                    if prefix=='Parpado_sup.':return Vector((0,0,-.007*factor*taper))
                    if prefix=='Parpado_inf.':return Vector((0,0,.003*factor*taper))
                    return Vector((0,0,(1.6705-p.z)*.92*factor))
                key(obj,name,blink)
        brow=bpy.data.objects.get('Ceja.'+side)
        for name in ('browInnerUp','browOuterUp'+label,'browDown'+label):
            key(brow,name,lambda p,n=name:Vector((0,0,-.005 if 'Down' in n else .007)))
    for mouth in (bpy.data.objects['Boca_hendidura'],bpy.data.objects['Boca_interior']):
        for name in ('jawOpen','mouthSmileLeft','mouthSmileRight','mouthFrownLeft','mouthFrownRight','mouthPucker'):
            def move(p,n=name):
                if n=='jawOpen':return Vector((0,-.002,-.010+max(-.007,min(.007,(p.z-1.601)*2))))
                return delta(p,n)*.6
            key(mouth,name,move)
    return projected


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError(args.output)
    rig=bpy.data.objects['RIG_Viajero'];rig.animation_data_clear()
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    collection=bpy.data.collections['PERSONAJE'];objects=[o for o in collection.all_objects if o.type=='MESH']
    before=sum(len(o.data.polygons) for o in objects);reduced=[]
    for obj in objects:
        if obj.name=='Mocap_Cuerpo_Cerrado':continue
        obj.data.calc_loop_triangles();n=len(obj.data.loop_triangles)
        facial=obj.name.startswith(('Ojo.','Iris.','Parpado','Ceja','Boca','Gafas'))
        budget=160 if obj.name.startswith(('Ojal','Boton','Remache','Fajin_rojo_rombo')) else 400 if obj.name.startswith(('Pliegue','Mechon','Cord','Costura')) else 1600
        if facial:budget=900
        if n>budget and not obj.data.shape_keys:
            mod=obj.modifiers.new('Presupuesto webcam','DECIMATE');mod.ratio=budget/n
            # La reducción trabaja antes de Armature en pose de reposo.
            bpy.context.view_layer.objects.active=obj
            with bpy.context.temp_override(object=obj,active_object=obj):bpy.ops.object.modifier_move_to_index(modifier=mod.name,index=0)
            apply(obj,mod);reduced.append(obj.name)
    body=bpy.data.objects['Mocap_Cuerpo_Cerrado'];projected=facial_shapes(body,rig)
    # Conservar una envolvente de reposo del vestuario después de agruparlo.
    vertices=[];faces=[]
    for name in ('Camisa','Chaleco','Abrigo'):
        obj=bpy.data.objects.get(name)
        if not obj:continue
        offset=len(vertices);transform=rig.matrix_world.inverted()@obj.matrix_world
        vertices.extend(transform@v.co for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in f.vertices) for f in obj.data.polygons)
    mesh=bpy.data.meshes.new('Mocap_Torso_Contacto');mesh.from_pydata(vertices,[],faces)
    proxy=bpy.data.objects.new(mesh.name,mesh);bpy.context.scene.collection.objects.link(proxy)
    proxy.hide_render=True;proxy.hide_set(True)
    # La máscara se evalúa antes del skinning: los vértices cubiertos no se deforman.
    mask=next((m for m in body.modifiers if m.type=='MASK'),None)
    if mask:
        bpy.context.view_layer.objects.active=body
        with bpy.context.temp_override(object=body,active_object=body):bpy.ops.object.modifier_move_to_index(modifier=mask.name,index=0)
    # Mantener los elementos faciales independientes; unir piezas de igual material.
    batches={}
    for obj in objects:
        if obj==body or obj.data.shape_keys or obj.hide_get():continue
        if obj.name.startswith('Gafas_Lente'):
            obj.hide_set(True);obj.hide_render=True;continue
        if any(m.type!='ARMATURE' for m in obj.modifiers):continue
        signature=tuple(m.name if m else '' for m in obj.data.materials)
        batches.setdefault(signature,[]).append(obj)
    for signature,group in batches.items():
        if len(group)<2:continue
        bpy.ops.object.select_all(action='DESELECT')
        for obj in group:obj.hide_set(False);obj.select_set(True)
        active=group[0];bpy.context.view_layer.objects.active=active
        with bpy.context.temp_override(object=active,active_object=active,selected_objects=group,selected_editable_objects=group):bpy.ops.object.join()
        active.name='Live_'+(signature[0] if signature else 'Detalle')
    rig['mocap_contact_mode']='SOFT'
    scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE'
    scene.render.use_simplify=True;scene.render.simplify_subdivision=0
    if hasattr(scene,'eevee'):scene.eevee.taa_samples=16
    scene['variant']='Webcam optimizada: GPU, expresiones faciales, contacto suave'
    scene['mocap_original_reference']='referencias/personaje_aprobado/01_concepto_viajero_entre_epocas.png'
    scene['mocap_fast_view']=True
    final=[o for o in collection.all_objects if o.type=='MESH']
    for obj in final:
        # Eliminar restos de interpolación de pesos después de reducir.
        deform={g.index for g in obj.vertex_groups if g.name in rig.data.bones}
        for v in obj.data.vertices:
            groups=[g for g in v.groups if g.group in deform];total=sum(g.weight for g in groups)
            if total and abs(total-1)>1e-5:
                for g in groups:obj.vertex_groups[g.group].add([v.index],g.weight/total,'REPLACE')
    for obj in final:obj.data.calc_loop_triangles()
    report={'source':bpy.data.filepath,'output':str(args.output),'objects_before':len(objects),'objects_after':len(final),
        'triangles':sum(len(o.data.loop_triangles) for o in final),'reduced_objects':len(reduced),'facial_vertices_projected':projected,
        'expressions':{o.name:[k.name for k in o.data.shape_keys.key_blocks][1:] for o in final if o.data.shape_keys}}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    args.output.with_suffix('.json').write_text(json.dumps(report,indent=2));print('OPTIMIZED',report)

if __name__=='__main__':main()
