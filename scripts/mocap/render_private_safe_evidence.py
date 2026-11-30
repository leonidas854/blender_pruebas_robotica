"""Regenera evidencias del rig sin texturas fotográficas ni fondos de webcam."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'scripts/mocap'))
from sanitize_delivery_blend import sanitize
sanitize();scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_cavity=True
scene.render.resolution_x=480;scene.render.resolution_y=720;scene.render.resolution_percentage=100
cam=bpy.data.objects.new('Evidencia_Sin_Fotos',bpy.data.cameras.new('Evidencia_Sin_Fotos'));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.95
cam.location=(0,-4,1.15);cam.rotation_euler=(Vector((0,0,.92))-cam.location).to_track_quat('-Z','Y').to_euler()
name=Path(bpy.data.filepath).name
if 'retargeting' in name:frames=[(f,f'camino2_qm1_f{f:03d}.png') for f in [1,10,40,120]]
elif 'persona_01' in name:frames=[(30,'camino1_p1_f030.png'),(120,'camino1_p1_f120.png')]
else:frames=[(1,'avatar_reposo.png'),(12,'avatar_flexion.png')]
for frame,file in frames:
 scene.frame_set(frame);scene.render.filepath=str(ROOT/'media/renders/mocap'/file);bpy.ops.render.render(write_still=True)
