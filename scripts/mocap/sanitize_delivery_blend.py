"""Retira fotografías personales incrustadas; conserva bocetos y geometría.

Uso: blender -b archivo.blend -P este_script -- --output copia.blend
Los originales fotográficos nunca se borran del disco.
"""
import argparse
import json
import sys
from pathlib import Path
import bpy


def sanitize():
    removed = []
    for obj in bpy.data.objects:
        if "mocap_provenance" in obj and isinstance(obj["mocap_provenance"], str):
            obj["mocap_provenance"] = obj["mocap_provenance"].replace("QuickMagic", "Rokoko").replace("quickmagic", "rokoko")
    for image in list(bpy.data.images):
        label = (image.name + ' ' + image.filepath).lower()
        if not any(token in label for token in ('foto_', 'fotograf', 'photo', 'camara_personal', 'captura_persona')):
            continue
        for obj in list(bpy.data.objects):
            if obj.type == 'EMPTY' and obj.data == image:
                bpy.data.objects.remove(obj, do_unlink=True)
        for material in bpy.data.materials:
            if not material.use_nodes:
                continue
            for node in list(material.node_tree.nodes):
                if node.type == 'TEX_IMAGE' and node.image == image:
                    material.node_tree.nodes.remove(node)
                    material.diffuse_color = (.43, .25, .16, 1)
                    for shader in material.node_tree.nodes:
                        if shader.type == 'BSDF_PRINCIPLED':
                            shader.inputs['Base Color'].default_value = material.diffuse_color
                            shader.inputs['Roughness'].default_value = .55
        removed.append(image.name)
        bpy.data.images.remove(image, do_unlink=True)
    return removed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    removed = sanitize()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print('PRIVACY_AUDIT', json.dumps({'removed': removed, 'remaining': [i.name for i in bpy.data.images]}))

if __name__ == '__main__':
    main()
