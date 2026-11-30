"""Verifica presets de inspección sin modificar la geometría ni la animación."""
from pathlib import Path
import sys
import bpy
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'src/camino_1')]
import blender_consumer_modal as addon
addon.register()
assert hasattr(addon, 'prepare_view'), 'Falta encuadre y presets de vista'
rig = bpy.data.objects['RIG_Viajero']
meshes = {o.name: (len(o.data.vertices), o.hide_render) for o in bpy.data.objects if o.type == 'MESH'}
action = rig.animation_data.action if rig.animation_data else None
for mode in ('MATERIAL', 'SKELETON', 'RENDERED'):
    addon.prepare_view(bpy.context, mode)
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            space = area.spaces.active
            assert not space.overlay.show_extras
            assert not space.overlay.show_relationship_lines
            assert space.region_3d.view_distance < 8, space.region_3d.view_distance
            assert space.shading.type == ('RENDERED' if mode == 'RENDERED' else 'MATERIAL')
            assert space.overlay.show_bones == (mode == 'SKELETON')
assert (rig.animation_data.action if rig.animation_data else None) == action
assert meshes == {o.name: (len(o.data.vertices), o.hide_render) for o in bpy.data.objects if o.type == 'MESH'}
print('LIVE_VIEW_OK: encuadre, materiales, esqueleto y render; geometría/acción intactas')
