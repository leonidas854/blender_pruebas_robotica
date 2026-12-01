"""Adaptación de proxies de contacto y huesos secundarios al rig de Blender."""
import math
from mathutils import Vector, Quaternion
from mocap.core import between
from mocap.physics import SpringTip, project_ellipsoid, project_capsule


class LivePhysics:
    def __init__(self,rig):
        self.rig=rig
        self.springs={name:SpringTip(stiffness=120. if name=='bag' else 75.,damping=17.)
                      for name in ('cloth.L','cloth.R','scarf','bag') if name in rig.data.bones}
        self.springs.update({b.name:SpringTip(stiffness=240.,damping=27.,max_angle=.16)
                            for b in rig.data.bones if b.name.startswith('hair.')})
        self.contacts=[]
        bones=rig.data.bones
        self.ordered=sorted(bones,key=lambda b:len(b.parent_recursive))
        self.rest_links={b.name:(b.parent.matrix_local.inverted()@b.matrix_local if b.parent else b.matrix_local.copy()) for b in self.ordered}
        self.parent_inverse={b.name:b.parent.matrix_local.inverted() for b in self.ordered if b.parent}
        self.head_rotation=None
        self.pelvis=bones['pelvis'].head_local.copy()
        left=bones['upper_arm.L'].head_local;right=bones['upper_arm.R'].head_local
        shoulder=(left+right)*.5;width=(left-right).length
        center=(self.pelvis+shoulder)*.5
        self.ellipsoids=[('torso',center,Vector((width*.53,.155,(shoulder.z-self.pelvis.z)*.61)))]
        if 'head' in bones:
            head=bones['head']
            self.ellipsoids.append(('head',(head.head_local+head.tail_local)*.5,Vector((.105,.115,head.length*.61))))

    def protect(self,point,torso,margin=.025,record=True):
        if self.rig.get('mocap_contact_mode','SOFT')=='OFF':return Vector(point)
        local=self.pelvis+torso.inverted()@(Vector(point)-self.pelvis)
        for name,center,radii in self.ellipsoids:
            if name=='head':
                head=self.rig.data.bones['head'];pivot=head.head_local
                rotation=torso.inverted()@(self.head_rotation or torso@head.matrix_local.to_quaternion())@head.matrix_local.to_quaternion().inverted()
                relative=rotation.inverted()@(Vector(local)-pivot)+pivot
                delta=relative-center;r=radii+Vector((margin,)*3)
                length=sum((delta[i]/r[i])**2 for i in range(3))**.5
                hit=length<1
                if hit:
                    relative=center+delta/max(length,1e-6) if length>1e-6 else center+Vector((0,-r.y,0))
                local=pivot+rotation@(relative-pivot)
            else:local,hit=project_ellipsoid(local,center,radii,margin)
            if hit and record:self.contacts.append(name)
        return self.pelvis+torso@(Vector(local)-self.pelvis)

    def elbow(self,shoulder,wrist,pole,l1,l2,torso,obstacles=()):
        """Elegir plano de codo cercano al observado que evite el torso/cabeza."""
        axis=(wrist-shoulder).normalized();distance=(wrist-shoulder).length
        along=(l1*l1-l2*l2+distance*distance)/(2*distance)
        height=math.sqrt(max(0.,l1*l1-along*along))
        center=shoulder+axis*along
        best=None
        for degrees in (0,10,-10,20,-20,40,-40,65,-65):
            elbow=center+(Quaternion(axis,math.radians(degrees))@pole)*height
            penalty=0.
            for a,b,start in ((shoulder,elbow,.35),(elbow,wrist,0.)):
                for fraction in (start,(start+1)/2,1.):
                    point=a.lerp(b,fraction)
                    safe=self.protect(point,torso,margin=.018,record=False)
                    penalty+=(safe-point).length_squared
                    for oa,ob,radius in obstacles:
                        safe,_=project_capsule(point,oa,ob,radius,margin=.03)
                        penalty+=(Vector(safe)-point).length_squared
            score=penalty*1000+abs(degrees)*.0001
            if best is None or score<best[0]:best=(score,elbow,penalty)
            if penalty<1e-8:break
        if best[2]>=.000025:
            self.contacts.append('contacto_aproximado')
            if self.rig.get('mocap_contact_mode','SOFT')=='STRICT':return None
        return best[1]

    def advance(self,dt):
        bones=self.rig.data.bones
        pose=self.rig.pose.bones
        matrices={}
        for bone in self.ordered:
            basis=matrices[bone.parent.name]@self.rest_links[bone.name] if bone.parent else self.rest_links[bone.name]
            matrices[bone.name]=basis@pose[bone.name].matrix_basis
        for name,spring in self.springs.items():
            bone=bones[name]
            delta=matrices[bone.parent.name] @ self.parent_inverse[bone.name]
            anchor=delta@bone.head_local;rest_tip=delta@bone.tail_local
            colliders=[]
            for side in ('L','R'):
                thigh=bones.get('thigh.'+side)
                if thigh:
                    matrix=matrices[thigh.name]
                    colliders.append((tuple(matrix.translation),tuple(matrix@Vector((0,thigh.length,0))),.085))
            if name=='scarf':
                pelvis=matrices['pelvis'].translation
                chest=matrices['chest'].translation
                colliders.append((tuple(pelvis),tuple(chest),.12))
            if name.startswith('hair.'):
                head=matrices['head'];length=bones['head'].length
                colliders=[(tuple(head@Vector((0,length*.2,0))),tuple(head@Vector((0,length*.8,0))),.065)]
                for side in ('L','R'):
                    hand=matrices['hand.'+side]
                    colliders.append((tuple(hand.translation),tuple(hand@Vector((0,bones['hand.'+side].length,0))),.025))
            tip=Vector(spring.step(anchor,rest_tip,dt,colliders))
            base=delta.to_quaternion()@bone.matrix_local.to_quaternion()
            desired=Quaternion(between(base@Vector((0,1,0)),tip-anchor))@base
            pose[name].rotation_mode='QUATERNION'
            value=base.inverted()@desired
            if abs(pose[name].rotation_quaternion.dot(value))<1-1e-8:pose[name].rotation_quaternion=value
