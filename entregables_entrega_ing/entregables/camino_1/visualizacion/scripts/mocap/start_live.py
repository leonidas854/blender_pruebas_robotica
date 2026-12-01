"""Inicio desde make blender-mocap: panel, encuadre y receptor sin tocar el .blend."""
from pathlib import Path
import sys
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'src/camino_1')]
import blender_consumer_modal as addon
addon.register()

def start():
    window=bpy.context.window
    if window is None:return .5
    layout=bpy.data.workspaces.get('Layout')
    if layout and window.workspace!=layout:
        window.workspace=layout
        # El contexto de pantalla se actualiza en el siguiente ciclo de UI.
        return .1
    addon.prepare_view(bpy.context,'MATERIAL')
    if not addon.MOCAP_OT_start._active:
        bpy.ops.mocap.start()
    return None

bpy.app.timers.register(start,first_interval=1.)
