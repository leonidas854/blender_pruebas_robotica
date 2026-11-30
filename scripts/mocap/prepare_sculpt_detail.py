"""Copia de escultura: subdividir sólo el rostro, conservando rig y expresiones."""
import argparse,sys
from pathlib import Path
import bpy
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
if a.output.resolve()==Path(bpy.data.filepath).resolve():raise ValueError('Usar una copia, no el avatar en vivo')
face=bpy.data.objects['Rostro_referencia']
for mod in list(face.modifiers):
 if mod.type=='SUBSURF':face.modifiers.remove(mod)
bpy.ops.object.select_all(action='DESELECT');face.select_set(True);bpy.context.view_layer.objects.active=face
mod=face.modifiers.new('Escultura facial editable','MULTIRES')
while list(face.modifiers).index(mod)>0:bpy.ops.object.modifier_move_up(modifier=mod.name)
for _ in range(3):bpy.ops.object.multires_subdivide(modifier=mod.name,mode='CATMULL_CLARK')
mod.levels=2;mod.sculpt_levels=3;mod.render_levels=3
bpy.context.scene['sculpt_note']='Detalle facial editable sobre reconstrucción estimada del boceto; no es un escaneo.'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(a.output.resolve()))
