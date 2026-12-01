"""Orientación de palma y 15 falanges por lado, sin alterar sus longitudes."""
from mathutils import Matrix, Quaternion, Vector
import math
from mocap.core import between, mp_to_blender
from mocap.hands import FINGERS


def palm_basis(wrist, middle, index, pinky):
    y=(middle-wrist).normalized()
    x=index-pinky
    x-=y*x.dot(y)
    if y.length < .5 or x.length < .005:
        raise ValueError('Palma degenerada')
    x.normalize()
    return Matrix((x,y,x.cross(y).normalized())).transposed()


def targets_for_hands(adapter, hands, axes, targets):
    bones=adapter.rig.data.bones
    tracked=[]
    for side, hand in hands.items():
        name='hand.'+side
        required=[name]+[f'{finger}.{i:02d}.{side}' for finger in FINGERS for i in (1,2,3)]
        if not all(n in bones for n in required):
            continue
        p=[Vector(mp_to_blender((v['x'],v['y'],v['z']))) for v in hand['landmarks']]
        try:
            observed=palm_basis(p[0],p[9],p[5],p[17])
            rest=palm_basis(bones[name].head_local,bones['middle.01.'+side].head_local,
                            bones['index.01.'+side].head_local,bones['pinky.01.'+side].head_local)
        except ValueError:
            continue
        if name in targets and axes is not None:
            mapping=adapter.torso.to_matrix() @ Matrix(axes)
            q=(mapping @ observed @ rest.inverted()).to_quaternion() @ adapter.rest[name]
            fore='forearm.'+side
            base=targets[fore]@adapter.rest[fore].inverted()@adapter.rest[name]
            axis=targets[fore]@Vector((0,1,0))
            delta=q@base.inverted()
            projected=axis*Vector((delta.x,delta.y,delta.z)).dot(axis)
            twist=Quaternion((delta.w,*projected))
            if twist.magnitude>1e-6:
                twist.normalize()
                if twist.w<0:twist.negate()
                # Repartir pronación entre antebrazo y muñeca; no concentrar
                # todo el giro de palma en un único anillo de piel.
                targets[fore]=Quaternion().slerp(twist,.65)@targets[fore]
            base=targets[fore]@adapter.rest[fore].inverted()@adapter.rest[name]
            relative=base.inverted()@q
            swing=Quaternion(between(Vector((0,1,0)),relative@Vector((0,1,0))))
            if swing.angle>math.radians(75):
                q=base@Quaternion(swing.axis,math.radians(75))@swing.inverted()@relative
            targets[name]=q
        else:
            # Los dedos pueden observarse aun si el codo queda oculto. Mantener
            # la posición de brazo/mano y aplicar solo articulación local.
            q=adapter.rig.pose.bones[name].matrix.to_quaternion()
        transform=q.to_matrix() @ adapter.rest[name].inverted().to_matrix() @ rest @ observed.inverted()
        for finger, ids in FINGERS.items():
            parent=name
            parent_q=q
            for number,(a,b) in enumerate(zip(ids,ids[1:]),1):
                bone=f'{finger}.{number:02d}.{side}'
                direction=transform @ (p[b]-p[a])
                if direction.length < .002:
                    break
                base=parent_q @ adapter.rest[parent].inverted() @ adapter.rest[bone]
                rotation=Quaternion(between(base @ Vector((0,1,0)),direction)) @ base
                targets[bone]=rotation
                parent,parent_q=bone,rotation
        tracked.append(side)
    return tracked
