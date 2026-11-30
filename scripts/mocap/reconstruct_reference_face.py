"""Reconstrucción facial aproximada desde el boceto aprobado, sin fotos personales.

La profundidad no es una medición: se adapta al rig existente y se valida visualmente.
Topología canónica MediaPipe bajo Apache-2.0; ver reference_data/README.md.
"""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector,Matrix
import argparse
ROOT=Path(__file__).resolve().parents[2]
ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
root=ROOT/'scripts/mocap/reference_data'
rig=bpy.data.objects['RIG_Viajero'];rig['mocap_face_surface']='Rostro_referencia'
for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
data=json.loads((root/'concept_face.json').read_text())
land=data['landmarks'];canon=[Vector(p) for p in data['canonical_vertices']];faces=[tuple(f) for f in data['faces']]
holes=[set(x) for x in ([33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],[78,95,88,178,87,14,317,402,318,324,308,415,310,311,312,13,82,81,80,191])]
faces=[f for f in faces if not any(set(f)<=h for h in holes)]
center=(land[234]['x']+land[454]['x'])/2;scale=.18/(land[454]['x']-land[234]['x']);height=.178/(land[152]['y']-land[10]['y'])
points=[Vector(((p['x']-center)*scale,-.085+p['z']*.25,1.552+(land[152]['y']-p['y'])*height)) for p in land[:468]]
raw=[p.copy() for p in points]
for i,p in enumerate(canon):
 j=min(range(len(canon)),key=lambda j:(canon[j]-Vector((-p.x,p.y,p.z))).length_squared)
 q=(raw[i]+Vector((-raw[j].x,raw[j].y,raw[j].z)))*.5;points[i]=q
for h in holes[:2]:
 c=sum((points[i] for i in h),Vector())/len(h)
 for i in h:points[i].z=c.z+(points[i].z-c.z)*1.55
# Una falda posterior conecta la mandíbula con el cráneo existente.
from collections import Counter
counts=Counter(tuple(sorted((a,b))) for f in faces for a,b in zip(f,f[1:]+f[:1]))
outer=[(a,b) for (a,b),n in counts.items() if n==1 and not any(a in h and b in h for h in holes)]
# Cerrar el cráneo detrás del contorno estimado: profundidad posterior inferida.
ordered=[outer[0][0]]
while len(ordered)<len(outer):
 nxt=next((b if a==ordered[-1] else a for a,b in outer if (a==ordered[-1] or b==ordered[-1]) and (b if a==ordered[-1] else a) not in ordered),None)
 if nxt is None:break
 ordered.append(nxt)
ring={};previous=ordered
for factor,depth in [(1.,.014),(.75,.080)]:
 current=[]
 for i in ordered:
  p=points[i];j=len(points);points.append(Vector((p.x*factor,depth,1.65+(p.z-1.65)*factor)));ring[j]=i;current.append(j)
 for i in range(len(ordered)):
  j=(i+1)%len(ordered);faces.append((previous[i],previous[j],current[j],current[i]))
 previous=current
pole=len(points);points.append(Vector((0,.104,1.65)));ring[pole]=10
for i in range(len(previous)):faces.append((previous[i],previous[(i+1)%len(previous)],pole))
mesh=bpy.data.meshes.new('Rostro_referencia');mesh.from_pydata(points,[],faces)
obj=bpy.data.objects.new('Rostro_referencia',mesh);bpy.data.collections['PERSONAJE'].objects.link(obj)
obj.vertex_groups.new(name='head').add(list(range(len(points))),1.,'REPLACE');obj.parent=rig
mesh.materials.append(bpy.data.materials['Piel']);mesh.materials.append(bpy.data.materials['Labios'])
lip_ids=[61,146,91,181,84,17,314,405,321,375,291,409,270,269,267,0,37,39,40,185]
poly=[(points[i].x,points[i].z) for i in lip_ids]
def inside(x,z):
 hit=False
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  if (b>z)!=(d>z) and x<(c-a)*(z-b)/(d-b)+a:hit=not hit
 return hit
for f in mesh.polygons:
 f.use_smooth=True;c=sum((points[i] for i in f.vertices),Vector())/len(f.vertices)
 if inside(c.x,c.z):f.material_index=1
uv=mesh.uv_layers.new(name='UVMap')
for f in mesh.polygons:
 for li in f.loop_indices:
  idx=mesh.loops[li].vertex_index;uv.data[li].uv=(land[idx if idx<468 else ring[idx]]['x'],1-land[idx if idx<468 else ring[idx]]['y'])
md=obj.modifiers.new('Superficie facial','SUBSURF');md.levels=2;md.render_levels=2
md=obj.modifiers.new('Rig','ARMATURE');md.object=rig
body=bpy.data.objects['Mocap_Cuerpo_Cerrado'];group=body.vertex_groups.new(name='Rostro_reemplazado')
ids=[v.index for v in body.data.vertices if v.co.z>1.52]
group.add(ids,1.,'REPLACE');mod=body.modifiers.new('Rostro referencia','MASK');mod.vertex_group=group.name;mod.invert_vertex_group=True
for old in ('Boca_hendidura','Boca_interior','Live_Labios','Parpado_sup.L','Parpado_inf.L','Parpado_sup.R','Parpado_inf.R'):
 o=bpy.data.objects.get(old)
 if o:o.hide_render=True;o.hide_set(True)
for side,indices in [('L',(263,362,473)),('R',(33,133,468))]:
 a,b,_=indices;c=(points[a]+points[b])*.5;c.y+=.006
 for name in ('Ojo.'+side,'Iris.'+side):
  o=bpy.data.objects[name];vs=[o.matrix_world@v.co for v in (o.data.shape_keys.key_blocks[0].data if o.data.shape_keys else o.data.vertices)];old=sum(vs,Vector())/len(vs)
  target=c.copy()
  if name.startswith('Iris'):target.y-=.014
  delta=target-old
  if not o.data.shape_keys:
   for v in o.data.vertices:v.co+=delta
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks:
    for v in k.data:v.co+=delta
# Iris menos abultado y proporcional a la apertura palpebral.
for side in ('L','R'):
 o=bpy.data.objects['Iris.'+side];c=sum((v.co for v in o.data.shape_keys.key_blocks[0].data),Vector())/len(o.data.vertices)
 arrays=[k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [o.data.vertices]
 for vertices in arrays:
  for v in vertices:v.co=c+Vector(((v.co.x-c.x)*.72,(v.co.y-c.y)*.3,(v.co.z-c.z)*.72))
# Cuello volumétrico unido visualmente bajo la mandíbula y dentro del pañuelo.
verts=[];fs=[];segments=32
for z,rx,ry in [(1.49,.047,.046),(1.53,.044,.044),(1.57,.047,.045),(1.595,.052,.046)]:
 for i in range(segments):
  angle=2*math.pi*i/segments;verts.append((rx*math.cos(angle),.012+ry*math.sin(angle),z))
for row in range(3):
 for i in range(segments):
  j=(i+1)%segments;fs.append((row*segments+i,row*segments+j,(row+1)*segments+j,(row+1)*segments+i))
fs.extend([tuple(reversed(range(segments))),tuple(range(3*segments,4*segments))])
nm=bpy.data.meshes.new('Cuello_refinado');nm.from_pydata(verts,[],fs);no=bpy.data.objects.new('Cuello_refinado',nm);bpy.data.collections['PERSONAJE'].objects.link(no);nm.materials.append(bpy.data.materials['Piel']);no.parent=rig
for f in nm.polygons:f.use_smooth=True
for name in ('neck','head'):no.vertex_groups.new(name=name)
for v in nm.vertices:
 w=max(0,min(1,(v.co.z-1.51)/.06));no.vertex_groups['head'].add([v.index],w,'REPLACE');no.vertex_groups['neck'].add([v.index],1-w,'REPLACE')
no.modifiers.new('Rig','ARMATURE').object=rig
# Las cejas siguen la superficie facial, conservando su arco.
from mathutils.bvhtree import BVHTree
surface=BVHTree.FromPolygons(points,faces)
for o in bpy.data.objects:
 if not o.name.startswith('Ceja.'):continue
 arrays=[k.data for k in o.data.shape_keys.key_blocks] if o.data.shape_keys else [o.data.vertices]
 for vertices in arrays:
  for v in vertices:
   hit=surface.ray_cast(Vector((v.co.x,-.5,v.co.z)),Vector((0,1,0)))[0]
   if hit:v.co.y=hit.y-.002
# Controles semánticos sobre la superficie estimada del boceto.
obj.shape_key_add(name='Basis')
expressions=['jawOpen','mouthSmileLeft','mouthSmileRight','mouthFrownLeft','mouthFrownRight','mouthPucker','eyeBlinkLeft','eyeBlinkRight','browInnerUp','browOuterUpLeft','browOuterUpRight','browDownLeft','browDownRight','eyeSquintLeft','eyeSquintRight']
for name in expressions:
 k=obj.shape_key_add(name=name);k.value=0.
 for i,v in enumerate(k.data):
  x,y,z=points[i];side=1 if name.endswith('Left') else -1;side_weight=max(0.,min(1.,.5+side*x/.025))
  mouth=math.exp(-(x/.05)**4-((z-1.598)/.022)**2)
  if name=='jawOpen':
   w=max(0.,min(1.,(1.616-z)/.040))
   if i in [95,88,178,87,14,317,402,318,324,146,91,181,84,17,314,405,321,375]:w=max(w,.85)
   if i in [191,80,81,82,13,312,311,310,415,185,40,39,37,0,267,269,270,409]:w=min(w,.08)
   v.co.z-=.022*w;v.co.y+=.004*w
  elif name.startswith('mouthSmile'):v.co.x+=side*.006*mouth*side_weight;v.co.z+=.006*mouth*side_weight
  elif name.startswith('mouthFrown'):v.co.z-=.004*mouth*side_weight
  elif name=='mouthPucker':v.co.x*=1-.25*mouth;v.co.y-=.006*mouth
  elif name.startswith(('eyeBlink','eyeSquint')):
   ids=holes[1 if side==1 else 0];c=sum((points[j] for j in ids),Vector())/len(ids)
   if i in ids:v.co.z=c.z+(z-c.z)*(.03 if name.startswith('eyeBlink') else .5)
  elif name.startswith('brow'):
   w=math.exp(-((abs(x)-.035)/.035)**4-((z-1.685)/.014)**2)
   v.co.z+=w*(.006 if 'Up' in name else -.004)*(1 if name=='browInnerUp' else side_weight)
# Pabellones con volumen y cavidad oral oscura: sin fotografías proyectadas.
def ellipsoid(name,center,scale,mat):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,location=center)
 ob=bpy.context.object;ob.name=name
 for v in ob.data.vertices:v.co=Vector(center)+Vector(tuple(v.co[j]*scale[j] for j in range(3)))
 ob.location=(0,0,0)
 for collection in list(ob.users_collection):collection.objects.unlink(ob)
 bpy.data.collections['PERSONAJE'].objects.link(ob);ob.parent=rig
 ob.data.materials.append(bpy.data.materials[mat]);ob.vertex_groups.new(name='head').add(list(range(len(ob.data.vertices))),1.,'REPLACE')
 ob.modifiers.new('Rig','ARMATURE').object=rig
 for f in ob.data.polygons:f.use_smooth=True
 return ob
for side in (-1,1):ellipsoid('Oreja_volumen.'+('L' if side==1 else 'R'),(side*.091,.001,1.635),(.014,.011,.026),'Piel')
ellipsoid('Cavidad_oral',(0,-.058,1.585),(.037,.026,.024),'Interior_boca')
# Recalcular la orientación coherente del parche y su cráneo posterior.
import bmesh
bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
# Pupilas oscuras conservadas en la superficie del iris.
pup=bpy.data.objects.get('Live_Pupila')
if pup:pup.hide_render=True;pup.hide_set(True)
for mesh_data in bpy.data.meshes:
 if mesh_data.shape_keys:
  for key in mesh_data.shape_keys.key_blocks:key.value=0.
bpy.context.view_layer.update()
import sys
sys.path.insert(0,str(ROOT/'scripts/mocap'))
from sanitize_delivery_blend import sanitize
sanitize()
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
