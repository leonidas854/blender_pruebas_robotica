"""Renderiza animaciones y cuadros clave de escenas Mocap / Retargeting en Blender 5.2+."""
import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector


def _ensure_studio_rig(scene, rig_name='RIG_Viajero'):
    """Configura iluminación de estudio 3 puntos, mundo neutro y cámara de cuerpo entero."""
    for obj in bpy.data.objects:
        if obj.type == 'LIGHT':
            obj.hide_render = True

    world = bpy.data.worlds.get('Mocap_Studio_World') or bpy.data.worlds.new('Mocap_Studio_World')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (0.09, 0.11, 0.15, 1.0)
        bg.inputs[1].default_value = 0.75
    scene.world = world

    rig = bpy.data.objects.get(rig_name)
    target_z = 0.98
    if rig:
        target_z = rig.matrix_world.translation.z + 0.96

    lights = (
        ('Mocap_Studio_Key', (2.1, -3.4, 3.2), 520.0, 2.8, (1.0, 0.97, 0.92)),
        ('Mocap_Studio_Fill', (-2.6, -2.5, 2.2), 260.0, 3.5, (0.85, 0.92, 1.0)),
        ('Mocap_Studio_Rim', (0.2, 2.6, 2.8), 380.0, 2.2, (0.78, 0.90, 1.0)),
    )
    for name, loc, power, size, color in lights:
        obj = bpy.data.objects.get(name)
        if obj is None:
            ldata = bpy.data.lights.new(name, 'AREA')
            obj = bpy.data.objects.new(name, ldata)
            scene.collection.objects.link(obj)
        obj.hide_render = False
        obj.data.energy = power
        obj.data.shape = 'DISK'
        obj.data.size = size
        obj.data.color = color
        obj.location = loc
        obj.rotation_euler = (Vector((0.0, 0.0, target_z)) - obj.location).to_track_quat('-Z', 'Y').to_euler()

    cam = bpy.data.objects.get('CAM_Mocap_Render')
    if cam is None:
        cdata = bpy.data.cameras.new('CAM_Mocap_Render')
        cam = bpy.data.objects.new('CAM_Mocap_Render', cdata)
        scene.collection.objects.link(cam)
    cam.data.type = 'PERSP'
    cam.data.lens = 45.0
    cam.location = (0.32, -4.05, target_z + 0.12)
    cam.rotation_euler = (Vector((0.0, 0.0, target_z)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output-mp4', type=Path, help='Ruta de salida MP4 (opcional)')
    ap.add_argument('--key-frames', default='', help='Frames clave separados por coma, p.ej. 1,30,120')
    ap.add_argument('--key-dir', type=Path, help='Carpeta destino de PNGs clave')
    ap.add_argument('--key-prefix', default='frame', help='Prefijo para PNGs clave')
    ap.add_argument('--width', type=int, default=720)
    ap.add_argument('--height', type=int, default=960)
    ap.add_argument('--samples', type=int, default=10)
    ap.add_argument('--engine', default='BLENDER_EEVEE', choices=('BLENDER_EEVEE', 'BLENDER_WORKBENCH'))
    ap.add_argument('--start', type=int, default=None)
    ap.add_argument('--end', type=int, default=None)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])

    scene = bpy.context.scene
    _ensure_studio_rig(scene)

    scene.render.engine = args.engine
    if args.engine == 'BLENDER_EEVEE':
        scene.eevee.taa_render_samples = args.samples
        scene.view_settings.view_transform = 'AgX'
    else:
        scene.display.shading.color_type = 'TEXTURE'

    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'

    start = scene.frame_start if args.start is None else args.start
    end = scene.frame_end if args.end is None else args.end
    fps = scene.render.fps or 30

    if args.key_frames and args.key_dir:
        args.key_dir.mkdir(parents=True, exist_ok=True)
        for token in args.key_frames.split(','):
            token = token.strip()
            if not token:
                continue
            frame = max(start, min(end, int(token)))
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            out_png = args.key_dir / f'{args.key_prefix}_f{frame:03d}.png'
            scene.render.filepath = str(out_png)
            bpy.ops.render.render(write_still=True)

    if args.output_mp4:
        args.output_mp4.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='mocap_render_') as tmpdir:
            scene.frame_start = start
            scene.frame_end = end
            scene.render.filepath = os.path.join(tmpdir, 'f_')
            bpy.ops.render.render(animation=True)
            cmd = [
                'ffmpeg', '-y',
                '-framerate', str(fps),
                '-start_number', str(start),
                '-i', os.path.join(tmpdir, 'f_%04d.png'),
                '-c:v', 'libx264',
                '-pix_fmt', 'yuv420p',
                '-crf', '19',
                '-movflags', '+faststart',
                str(args.output_mp4),
            ]
            subprocess.run(cmd, check=True)
        print(f'[+] MP4 renderizado: {args.output_mp4} ({end - start + 1} frames @ {fps} fps)')


if __name__ == '__main__':
    main()
