"""Expresiones suaves sobre keys existentes; cabeza con rotación facial observada."""
import math
import bpy
from mathutils import Matrix
from mocap.face import EXPRESSIONS


class FaceRetarget:
    def __init__(self,rig):
        self.keys={name:[] for name in EXPRESSIONS}
        dedicated_surface=rig.get('mocap_face_surface')
        for obj in bpy.context.scene.objects:
            if obj.type!='MESH' or not obj.data.shape_keys:continue
            if obj.hide_render and obj.hide_get():continue
            if dedicated_surface and obj.name=='Mocap_Cuerpo_Cerrado':continue
            if not any(m.type=='ARMATURE' and m.object==rig for m in obj.modifiers):continue
            for key in obj.data.shape_keys.key_blocks:
                if key.name in self.keys:self.keys[key.name].append(key)
        self.original=[(key,key.value) for keys in self.keys.values() for key in keys]
        self.targets={};self.observed=False

    def observe(self,face):
        self.observed=bool(face)
        self.targets=face.get('blendshapes',{}) if face else {}
        if face and 'rotation' in face:
            camera_to_blender=Matrix(((1,0,0),(0,0,-1),(0,1,0)))
            return (camera_to_blender@Matrix(face['rotation'])@camera_to_blender.transposed()).to_quaternion()
        return None

    def advance(self,dt):
        fraction=1-math.exp(-max(0,dt)/(.035 if self.observed else .18))
        for name,keys in self.keys.items():
            target=self.targets.get(name,0.)
            for key in keys:
                value=key.value+(target-key.value)*fraction
                if abs(value-key.value)>1e-5:key.value=value

    def restore(self):
        for key,value in self.original:key.value=value
