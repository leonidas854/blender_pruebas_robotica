"""Actualiza únicamente las copias mocap con un inicio portátil."""
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2]
bootstrap="""from pathlib import Path
import bpy, runpy
here = Path(bpy.data.filepath).resolve().parent
target = next((c for p in (here, *here.parents) for c in (p/'blender_consumer_modal.py', p/'src/camino_1/blender_consumer_modal.py') if c.is_file()), None)
if target is None:
    raise RuntimeError('No se encuentra blender_consumer_modal.py junto al proyecto')
runpy.run_path(str(target), run_name='__main__')
"""
bpy.context.preferences.filepaths.save_version=0
for name in ['avatar_mocap.blend','avatar_mocap_ligero.blend','prueba_A_sintetica.blend','avatar_retargeting.blend']:
    path=ROOT/'blender/activos'/name
    bpy.ops.wm.open_mainfile(filepath=str(path))
    text=bpy.data.texts.get('INICIAR_MOCAP.py')
    if text:text.clear();text.write(bootstrap)
    bpy.context.scene.display.shading.show_shadows=False
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    print('PORTABLE',name)
