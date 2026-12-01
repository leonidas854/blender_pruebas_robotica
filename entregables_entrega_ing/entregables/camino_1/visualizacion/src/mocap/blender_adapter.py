"""Retarget corporal con objetivos de muñeca, plano del codo y límites temporales."""
import math
from collections import deque
import statistics
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mocap.core import points_blender, SEGMENTS, arm_reference, between
from mocap.stability import PoseGuard
from mocap.hand_retarget import targets_for_hands
from mocap.live_physics import LivePhysics
from mocap.physics import capsule_clearance
from mocap.face_retarget import FaceRetarget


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
        self.arm_reference='unavailable'
        self.tracked_hands=[]
        self.estimated_arms=[]
        self.elbow_poles={}
        self.physics=LivePhysics(rig)
        self.face=FaceRetarget(rig)
        # Envolvente en reposo del torso vestido. Se consulta solo al llevar
        # las manos a la zona frontal; no es una simulación de colisiones.
        import bpy
        vertices=[];faces=[]
        for name in ('Mocap_Cuerpo_Cerrado','Camisa','Chaleco','Abrigo','Mocap_Torso_Contacto'):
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
        self.estimated_arms=[]
        self.contact_adjusted=[]
        self.physics.contacts=[]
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
        obstacles=[]
        contact_enabled=self.rig.get('mocap_contact_mode','SOFT')!='OFF'
        for side,ids in [('L',(11,13,15)),('R',(12,14,16))]:
            if not all(i in p for i in (ids[0],ids[2])):
                for name in ('upper_arm.'+side,'forearm.'+side):
                    if name in self.rig.pose.bones:
                        bone=self.rig.pose.bones[name]
                        if contact_enabled:obstacles.append((bone.head.copy(),bone.tail.copy(),.035))
        for side,ids in [('L',(11,13,15)),('R',(12,14,16))]:
            upper='upper_arm.'+side;fore='forearm.'+side
            if not all(i in p for i in (ids[0],ids[2])) or upper not in bones or fore not in bones:
                self.held_arms.append(side);continue
            shoulder=pelvis+self.torso@(bones[upper].head_local-pelvis)
            wrist=mapped(p[ids[2]])
            estimated=ids[1] not in p
            if estimated:
                # La muñeca sí se observa. Conservar el plano anterior del
                # codo, o usar reposo al comenzar, sin alterar los landmarks.
                pole=shoulder+self.torso@self.elbow_poles.get(side,Vector((.5 if side=='L' else -.5,0,-1)))
            else:
                pole=mapped(p[ids[1]])
            local=pelvis+self.torso.inverted()@(wrist-pelvis)
            if (contact_enabled and self.torso_surface and abs(local.x)<(left-right).length*.46
                    and pelvis.z+.1<local.z<max(left.z,right.z)+.02 and local.y<=.02):
                hit,normal,face,distance=self.torso_surface.ray_cast(Vector((local.x,-1,local.z)),Vector((0,1,0)),2.)
                if hit is not None and local.y>hit.y-.045:
                    local.y=hit.y-.045
                    wrist=pelvis+self.torso@(local-pelvis)
                    self.contact_adjusted.append(side)
            l1=bones[upper].length;l2=bones[fore].length
            wrist=self.physics.protect(wrist,self.torso)
            for oa,ob,radius in obstacles:
                # Resolver contacto entre manos/brazos por profundidad sin
                # invertir la lateralidad observada ni acortar huesos.
                clearance,closest=capsule_clearance(wrist,oa,ob,radius+.045)
                if clearance<0:
                    dx=wrist.x-closest[0];dz=wrist.z-closest[2]
                    wrist.y=closest[1]-math.sqrt(max(0.,(radius+.046)**2-dx*dx-dz*dz))
                    self.physics.contacts.append('other_arm')
            delta=wrist-shoulder
            if delta.length<1e-6:
                self.held_arms.append(side);continue
            direction=delta.normalized()
            distance=max(abs(l1-l2)+1e-5,min(l1+l2-1e-5,delta.length))
            wrist=shoulder+direction*distance
            # En vivo, los proxies aproximados no deben congelar una mano
            # observada al rozar la cabeza. Buscar un objetivo alcanzable.
            for _ in range(3):
                safe=self.physics.protect(wrist,self.torso,record=False)
                offset=safe-shoulder
                wrist=shoulder+offset.normalized()*min(l1+l2-1e-5,max(abs(l1-l2)+1e-5,offset.length))
            direction=(wrist-shoulder).normalized()
            pole=pole-shoulder;pole-=direction*pole.dot(direction)
            if pole.length<1e-5:
                pole=self.torso@Vector((1 if side=='L' else -1,0,0))
                pole-=direction*pole.dot(direction)
            if pole.length<1e-5:
                self.held_arms.append(side);continue
            elbow=self.physics.elbow(shoulder,wrist,pole.normalized(),l1,l2,self.torso,obstacles)
            if elbow is None:
                self.held_arms.append(side);continue
            if estimated:self.estimated_arms.append(side)
            else:self.elbow_poles[side]=self.torso.inverted()@(elbow-shoulder)
            if contact_enabled:obstacles.extend(((shoulder.copy(),elbow.copy(),.035),(elbow.copy(),wrist.copy(),.035)))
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
            self.elbow_poles.clear()
            self.physics=LivePhysics(self.rig)
        self.last_packet=identity
        stamp=packet.get('captured_timestamp_ms',packet['timestamp_ms'])/1000
        if dt is None:dt=1/30 if self.last_timestamp is None else min(.1,max(0,stamp-self.last_timestamp))
        self.last_timestamp=stamp
        packet=self.guard.process(packet)
        p=points_blender(packet);target={}
        axes,self.arm_reference=arm_reference(p)
        if self.arm_reference=='torso':
            self.torso=Matrix(axes).transposed().to_quaternion()
            for n in ('pelvis','spine','chest','neck'):
                if n in self.rest:target[n]=self.torso@self.rest[n]
        for n,(a,b) in SEGMENTS.items():
            if n.startswith(('upper_arm.','forearm.','hand.')):continue
            if n not in self.rest or a not in p or b not in p:continue
            d=Vector(p[b])-Vector(p[a])
            if d.length<1e-5:continue
            base=self.torso@self.rest[n]
            target[n]=Quaternion(between(base@Vector((0,1,0)),d))@base
        if all(i in p for i in (0,7,8)) and 'head' in self.rest:
            left=(Vector(p[7])-Vector(p[8])).normalized()
            front=Vector(p[0])-(Vector(p[7])+Vector(p[8]))*.5
            up=left.cross(-front).normalized();back=up.cross(left).normalized()
            if min(up.length,back.length)>.5:
                target['head']=Matrix((left,back,up)).transposed().to_quaternion()@self.rest['head']
        face_rotation=self.face.observe(packet.get('face'))
        if face_rotation is not None and 'head' in self.rest:
            target['head']=face_rotation@self.rest['head']
        self.physics.head_rotation=target.get('head',self.torso@self.rest.get('head',Quaternion()))
        self._arms(p,axes,target)
        self.tracked_hands=targets_for_hands(self,packet.get('hands',{}),axes,target)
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
            if not self.smoothing:
                if abs(bone.rotation_quaternion.dot(target))<1-1e-8:bone.rotation_quaternion=target
                continue
            old=bone.rotation_quaternion.copy()
            if old.dot(target)<0:target=-target
            angle=old.rotation_difference(target).angle
            speed=4. if name in ('pelvis','spine','chest','neck','head') else 10.
            fraction=1-math.exp(-dt/.045)
            if angle>1e-7 and fraction*angle>speed*dt:
                fraction=speed*dt/angle;self.limited+=1
            if angle>1e-5:bone.rotation_quaternion=old.slerp(target,fraction)
        self.physics.advance(dt)
        self.face.advance(dt)
        return len(self.targets)
