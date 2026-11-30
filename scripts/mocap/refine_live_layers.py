"""Separar caras coplanares y asentar adornos sobre sus prendas en una copia."""
from pathlib import Path
import bpy,json,sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def shift(obj,offsets):
    inv=obj.matrix_world.inverted().to_3x3()
    for i,delta in offsets.items():
        delta=inv@delta
        if obj.data.shape_keys:
            for key in obj.data.shape_keys.key_blocks:key.data[i].co+=delta
        else:obj.data.vertices[i].co+=delta
    obj.data.update()


def tree_for(obj):
    mesh=obj.data;mesh.calc_loop_triangles()
    source=mesh.shape_keys.key_blocks[0].data if mesh.shape_keys else mesh.vertices
    points=[obj.matrix_world@v.co for v in source]
    tris=[tuple(t.vertices) for t in mesh.loop_triangles]
    return BVHTree.FromPolygons(points,tris),points,tris


def separate(obj,other,gap=.0012):
    tree,points,tris=tree_for(other);obj.data.calc_loop_triangles();offsets={}
    for i,t in enumerate(obj.data.loop_triangles):
        ids=tuple(t.vertices);vs=[obj.matrix_world@(obj.data.shape_keys.key_blocks[0].data[j].co if obj.data.shape_keys else obj.data.vertices[j].co) for j in ids]
        normal=(vs[1]-vs[0]).cross(vs[2]-vs[0]).normalized()
        center=sum(vs,Vector())/3
        for sample in (center,*(center.lerp(v,.6) for v in vs)):
            for hit,n,index,distance in tree.find_nearest_range(sample,.0004):
                if obj==other and (i<=index or set(ids)&set(tris[index])):continue
                if normal.dot(n)<.999:continue
                for j in ids:offsets[j]=normal*gap
                break
    shift(obj,offsets);return len(offsets)


def islands(obj):
    adjacent=[[] for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a,b=edge.vertices;adjacent[a].append(b);adjacent[b].append(a)
    seen=set();out=[]
    for start in range(len(adjacent)):
        if start in seen:continue
        stack=[start];seen.add(start);group=[]
        while stack:
            i=stack.pop();group.append(i)
            for j in adjacent[i]:
                if j not in seen:seen.add(j);stack.append(j)
        out.append(group)
    return out


def seat(floating):
    moved=0
    for rec in floating:
        obj=bpy.data.objects.get(rec['object'])
        if not obj:continue
        groups=islands(obj);center=Vector(rec['center'])
        group=min(groups,key=lambda g:(sum((obj.matrix_world@obj.data.vertices[i].co for i in g),Vector())/len(g)-center).length)
        if len(group)>1000:continue
        excluded=set(group);points=[];tris=[]
        for other in bpy.data.collections['PERSONAJE'].all_objects:
            if other.type!='MESH' or other.hide_get():continue
            offset=len(points);points.extend(other.matrix_world@v.co for v in other.data.vertices)
            tris.extend(tuple(offset+i for i in face.vertices) for face in other.data.polygons if other!=obj or not any(i in excluded for i in face.vertices))
        tree=BVHTree.FromPolygons(points,tris);best=None
        for i in group:
            p=obj.matrix_world@obj.data.vertices[i].co
            hit,_,_,distance=tree.find_nearest(p,.04)
            if hit is not None and (best is None or distance<best[0]):best=(distance,hit-p)
        if best and best[0]>.002:
            distance,delta=best;delta*=min(.025,distance-.002)/distance
            shift(obj,{i:delta for i in group});moved+=1
    return moved


def run(qa_path=None):
    pairs=[('Live_Bordado','Live_Bufanda'),('Chaleco','Live_Camisa'),('Live_Guantes','Mocap_Cuerpo_Cerrado'),
           ('Chaleco','Live_Pantalon'),('Live_Bordado','Live_Bordado'),('Live_Cuero_borde','Live_Pantalon'),
           ('Live_Cuero','Live_Cuero'),('Live_Cuero','Live_Pantalon'),('Live_Bufanda','Live_Abrigo'),
           ('Live_Bufanda','Chaleco'),('Live_Cuero','Abrigo')]
    moved=0
    for first,second in pairs:
        a=bpy.data.objects.get(first);b=bpy.data.objects.get(second)
        if a and b:moved+=separate(a,b)
    mouth=bpy.data.objects.get('Boca_interior')
    if mouth:
        # Fondo oscuro delante de la superficie cerrada del avatar estilizado.
        shift(mouth,{v.index:Vector((0,-.003,0)) for v in mouth.data.vertices})
    attached=seat(json.loads(Path(qa_path).read_text())['floating']) if qa_path else 0
    return {'separated_vertices':moved,'seated_details':attached}

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--qa',type=Path);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);print('LAYERS',run(args.qa));bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
