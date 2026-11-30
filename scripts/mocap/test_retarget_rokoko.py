"""Verifica en Blender el retargeting Camino 2 (Rokoko FBX T-Pose -> RIG_Viajero A-Pose)."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src')]
from mocap.core import angle
from mocap.fbx_provenance import inspect_rokoko_sources


def _bone_dir(rig, bone_name):
    pb = rig.pose.bones[bone_name]
    return tuple((rig.matrix_world @ pb.tail) - (rig.matrix_world @ pb.head))


def main():
    scene = bpy.context.scene
    rig = bpy.data.objects['RIG_Viajero']
    body = bpy.data.objects['Mocap_Cuerpo_Cerrado']
    lengths = {b.name: b.length for b in rig.data.bones}
    errors = []

    scene.frame_set(1)
    bpy.context.view_layer.update()
    tpose_err_l = math.degrees(angle(_bone_dir(rig, 'upper_arm.L'), (1.0, 0.0, 0.0)))
    tpose_err_r = math.degrees(angle(_bone_dir(rig, 'upper_arm.R'), (-1.0, 0.0, 0.0)))
    if max(tpose_err_l, tpose_err_r) > 2.0:
        errors.append(f'Frame 1 no calibrado a T-Pose: L={tpose_err_l:.2f}deg R={tpose_err_r:.2f}deg')

    scene.frame_set(min(10, scene.frame_end))
    bpy.context.view_layer.update()
    apose_z_l = _bone_dir(rig, 'upper_arm.L')[2]
    apose_z_r = _bone_dir(rig, 'upper_arm.R')[2]
    if apose_z_l >= -0.05 or apose_z_r >= -0.05:
        errors.append(f'Brazos no descienden hacia A-pose en frame 10: zL={apose_z_l:.3f} zR={apose_z_r:.3f}')

    max_len_drift = max(abs(rig.pose.bones[n].length - lengths[n]) for n in lengths)
    if max_len_drift > 1e-4:
        errors.append(f'Deriva de longitud ósea: {max_len_drift}')

    sample_frames = sorted({1, 10, 40, min(120, scene.frame_end), scene.frame_end})
    finite_checks = {}
    deps = bpy.context.evaluated_depsgraph_get()
    for f in sample_frames:
        scene.frame_set(f)
        bpy.context.view_layer.update()
        eval_obj = body.evaluated_get(deps)
        mesh = eval_obj.to_mesh()
        ok = all(math.isfinite(c) for v in mesh.vertices for c in v.co)
        eval_obj.to_mesh_clear()
        finite_checks[str(f)] = ok
        if not ok:
            errors.append(f'Malla no finita en frame {f}')

    report = dict(
        blend=Path(bpy.data.filepath).name,
        provenance='Rokoko FBX Export; Title y Author verificados. Captura previa no inferida.',
        sources=inspect_rokoko_sources(ROOT),
        frames=int(scene.frame_end - scene.frame_start + 1),
        tpose_frame1_err_deg=dict(L=round(tpose_err_l, 4), R=round(tpose_err_r, 4)),
        apose_frame10_dir_z=dict(L=round(apose_z_l, 4), R=round(apose_z_r, 4)),
        max_bone_length_drift_m=max_len_drift,
        finite_deformed_body=finite_checks,
        errors=errors,
    )
    out_path = ROOT / 'docs/mocap/validation_camino2_rokoko.json'
    out_path.write_text(json.dumps(report, indent=2), encoding='utf8')
    print(json.dumps(report, indent=2), flush=True)
    if errors:
        raise RuntimeError(errors)


if __name__ == '__main__':
    main()
