"""Retarget corporal con objetivos de muñeca, plano del codo y límites temporales."""
import math
from collections import deque
import statistics
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mocap.core import points_blender, SEGMENTS, torso_axes, between
from mocap.stability import PoseGuard


class Retargeter:
    def __init__(self,rig,smoothing=False):
        self.rig=rig
        if max(abs(x-1) for x in rig.scale)>1e-5 or abs(rig.matrix_world.to_quaternion().angle)>1e-5:
            raise ValueError('El rig debe tener escala 1 y rotación de objeto aplicada')
        self.rest={b.name:b.matrix_local.to_quaternion() for b in rig.data.bones}
        self.ordered=sorted(rig.pose.bones,key=lambda b:len(b.parent_recursive))
        self.torso=Quaternion()
        self.guard=PoseGuard();self.smoothing=smoothing;self.targets={}
        self.last_packet=None;self.last_timestamp=None;self.held_arms=[]
        self.scales=deque(maxlen=31)
        self.limited=0
        self.contact_adjusted=[]
        # Envolvente en reposo del torso vestido. Se consulta solo al llevar
        # las manos a la zona frontal; no es una simulación de colisiones.
        import bpy
        vertices=[];faces=[]
        for name in ('Mocap_Cuerpo_Cerrado','Camisa','Chaleco','Abrigo'):
            obj=bpy.data.objects.get(name)
            if obj is None or obj.type!='MESH':continue
            transform=rig.matrix_world.inverted()@obj.matrix_world
            offset=len(vertices)
            vertices.extend(transform@v.co for v in obj.data.vertices)
            faces.extend(tuple(offset+i for i in face.vertices) for face in obj.data.polygons)
        self.torso_surface=BVHTree.FromPolygons(vertices,faces) if faces else None

    def _arms(self,p,axes,target):
        """IK analítica: conservar proporciones del avatar y posición relativa al pecho."""
        self.held_arms=[]
        self.contact_adjusted=[]
        if axes is None:
            self.held_arms=['L','R'];return
        bones=self.rig.data.bones
        if not all(n in bones for n in ('upper_arm.L','upper_arm.R','pelvis')):return
        left=Vector(bones['upper_arm.L'].head_local);right=Vector(bones['upper_arm.R'].head_local)
        human_center=(Vector(p[11])+Vector(p[12]))*.5
        width=(Vector(p[11])-Vector(p[12])).length
        if width<.1:
            self.held_arms=['L','R'];return
        self.scales.append(max(.5,min(2.,(left-right).length/width)))
        scale=statistics.median(self.scales)
        pelvis=bones['pelvis'].head_local
        center=pelvis+self.torso@((left+right)*.5-pelvis)
        def mapped(point):
            delta=Vector(point)-human_center
            local=Vector(tuple(delta.dot(Vector(axis)) for axis in axes))
            return center+self.torso@(local*scale)
        for side,ids in [('L',(11,13,15)),('R',(12,14,16))]:
            upper='upper_arm.'+side;fore='forearm.'+side
            if not all(i in p for i in ids) or upper not in bones or fore not in bones:
                self.held_arms.append(side);continue
            shoulder=pelvis+self.torso@(bones[upper].head_local-pelvis)
            wrist=mapped(p[ids[2]]);pole=mapped(p[ids[1]])
            local=pelvis+self.torso.inverted()@(wrist-pelvis)
            if (self.torso_surface and abs(local.x)<(left-right).length*.46
                    and pelvis.z+.1<local.z<max(left.z,right.z)+.02 and local.y<=.02):
                hit,normal,face,distance=self.torso_surface.ray_cast(Vector((local.x,-1,local.z)),Vector((0,1,0)),2.)
                if hit is not None and local.y>hit.y-.045:
                    local.y=hit.y-.045
                    wrist=pelvis+self.torso@(local-pelvis)
                    self.contact_adjusted.append(side)
            l1=bones[upper].length;l2=bones[fore].length
            delta=wrist-shoulder
            if delta.length<1e-6:
                self.held_arms.append(side);continue
            direction=delta.normalized()
            distance=max(abs(l1-l2)+1e-5,min(l1+l2-1e-5,delta.length))
            wrist=shoulder+direction*distance
            pole=pole-shoulder;pole-=direction*pole.dot(direction)
            if pole.length<1e-5:
                pole=self.torso@Vector((1 if side=='L' else -1,0,0))
                pole-=direction*pole.dot(direction)
            if pole.length<1e-5:
                self.held_arms.append(side);continue
            along=(l1*l1-l2*l2+distance*distance)/(2*distance)
            elbow=shoulder+direction*along+pole.normalized()*math.sqrt(max(0,l1*l1-along*along))
            u=(elbow-shoulder).normalized();f=(wrist-elbow).normalized()
            base=self.torso@self.rest[upper]
            swing=Quaternion(between(base@Vector((0,1,0)),u))
            q=swing@base
            normal=u.cross(f)
            reference=(base@Vector((0,1,0))).cross(self.torso@Vector((0,-1,0)))
            if normal.length>.05 and reference.length>1e-5:
                reference=(swing@reference).normalized();normal.normalize()
                twist=math.atan2(u.dot(reference.cross(normal)),reference.dot(normal))
                q=Quaternion(u,twist)@q
            target[upper]=q
            base=q@self.rest[upper].inverted()@self.rest[fore]
            target[fore]=Quaternion(between(base@Vector((0,1,0)),f))@base
            hand='hand.'+side
            if hand in self.rest:
                base=target[fore]@self.rest[fore].inverted()@self.rest[hand]
                index=19 if side=='L' else 20
                if index in p and (Vector(p[index])-Vector(p[ids[2]])).length>.01:
                    target[hand]=Quaternion(between(base@Vector((0,1,0)),Vector(p[index])-Vector(p[ids[2]])))@base
                else:target[hand]=base

    def apply(self,packet,keyframe=None,dt=None):
        identity=(packet['session_id'],packet['frame_id'])
        if identity==self.last_packet:return 0
        if self.last_packet and identity[0]!=self.last_packet[0]:
            self.scales.clear();self.last_timestamp=None
        self.last_packet=identity
        stamp=packet.get('captured_timestamp_ms',packet['timestamp_ms'])/1000
        if dt is None:dt=1/30 if self.last_timestamp is None else min(.1,max(0,stamp-self.last_timestamp))
        self.last_timestamp=stamp
        packet=self.guard.process(packet)
        p=points_blender(packet);target={};axes=None
        try:
            axes=torso_axes(p)
            self.torso=Matrix(axes).transposed().to_quaternion()
            for n in ('pelvis','spine','chest','neck'):
                if n in self.rest:target[n]=self.torso@self.rest[n]
        except (KeyError,ValueError):pass
        for n,(a,b) in SEGMENTS.items():
            if n.startswith(('upper_arm.','forearm.','hand.')):continue
            if n not in self.rest or a not in p or b not in p:continue
            d=Vector(p[b])-Vector(p[a])
            if d.length<1e-5:continue
            base=self.torso@self.rest[n]
            target[n]=Quaternion(between(base@Vector((0,1,0)),d))@base
        self._arms(p,axes,target)
        if all(i in p for i in (0,7,8)) and 'head' in self.rest:
            left=(Vector(p[7])-Vector(p[8])).normalized()
            front=Vector(p[0])-(Vector(p[7])+Vector(p[8]))*.5
            up=left.cross(-front).normalized();back=up.cross(left).normalized()
            if min(up.length,back.length)>.5:
                target['head']=Matrix((left,back,up)).transposed().to_quaternion()@self.rest['head']
        current={};self.targets={}
        for pb in self.ordered:
            rest=self.rest[pb.name]
            basis=(current[pb.parent.name]@self.rest[pb.parent.name].inverted()@rest) if pb.parent else rest
            pb.rotation_mode='QUATERNION'
            q=pb.rotation_quaternion.copy()
            if pb.name in target:
                q=basis.inverted()@target[pb.name];q.normalize()
                if q.dot(pb.rotation_quaternion)<0:q.negate()
                self.targets[pb.name]=q
            current[pb.name]=basis@q
        changed=self.advance(dt)
        if keyframe is not None:
            for name in self.targets:self.rig.pose.bones[name].keyframe_insert('rotation_quaternion',frame=keyframe,group=name)
        return changed

    def advance(self,dt):
        self.limited=0
        dt=max(0,min(.1,dt))
        for name,target in self.targets.items():
            bone=self.rig.pose.bones[name]
            if not self.smoothing:bone.rotation_quaternion=target;continue
            old=bone.rotation_quaternion.copy()
            if old.dot(target)<0:target=-target
            angle=old.rotation_difference(target).angle
            speed=4. if name in ('pelvis','spine','chest','neck','head') else 10.
            fraction=1-math.exp(-dt/.045)
            if angle>1e-7 and fraction*angle>speed*dt:
                fraction=speed*dt/angle;self.limited+=1
            bone.rotation_quaternion=old.slerp(target,fraction)
        return len(self.targets)
