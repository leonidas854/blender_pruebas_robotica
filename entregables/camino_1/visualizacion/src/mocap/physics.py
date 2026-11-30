"""Colisiones geométricas y resortes amortiguados de coste acotado para webcam.

Son aproximaciones para interacción en vivo, no una simulación de tela FEM.
"""
import math
from mocap.core import sub, dot, norm, unit


def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)


def project_ellipsoid(point, center, radii, margin=0.):
    """Expulsión por el eje de profundidad; mantiene altura y lateralidad."""
    delta=sub(point,center);r=tuple(v+margin for v in radii)
    if sum((d/s)**2 for d,s in zip(delta,r)) >= 1:
        return tuple(point),False
    x,y,z=delta
    boundary=r[1]*math.sqrt(max(0.,1-(x/r[0])**2-(z/r[2])**2))
    y=(-1 if y<=0 else 1)*(boundary+.001)
    return add(center,(x,y,z)),True


def capsule_clearance(point,a,b,radius):
    axis=sub(b,a);length2=dot(axis,axis)
    t=max(0.,min(1.,dot(sub(point,a),axis)/length2)) if length2>1e-12 else 0.
    closest=add(a,mul(axis,t))
    return norm(sub(point,closest))-radius,closest


def project_capsule(point,a,b,radius,margin=0.):
    clearance,closest=capsule_clearance(point,a,b,radius+margin)
    if clearance>=0:return tuple(point),False
    delta=sub(point,closest)
    direction=unit(delta) if norm(delta)>1e-8 else (0.,-1.,0.)
    return add(closest,mul(direction,radius+margin+.001)),True


class SpringTip:
    """Péndulo con resorte a la pose animada, gravedad y subpasos estables."""
    def __init__(self,stiffness=90.,damping=16.,max_angle=.30):
        self.stiffness=stiffness;self.damping=damping;self.max_angle=max_angle
        self.position=None;self.velocity=(0.,0.,0.)

    def step(self,anchor,rest_tip,dt,colliders=()):
        length=norm(sub(rest_tip,anchor))
        if length<1e-6:return tuple(rest_tip)
        if self.position is None or dt>.5:
            self.position=tuple(rest_tip);self.velocity=(0.,0.,0.)
        dt=max(0.,min(.1,dt));steps=max(1,math.ceil(dt*120));h=dt/steps
        direction=unit(sub(rest_tip,anchor))
        for _ in range(steps):
            previous=self.position
            acceleration=add(add(mul(sub(rest_tip,self.position),self.stiffness),
                                 mul(self.velocity,-self.damping)),(0.,0.,-9.81))
            self.velocity=add(self.velocity,mul(acceleration,h))
            proposed=add(self.position,mul(self.velocity,h))
            d=sub(proposed,anchor)
            d=unit(d) if norm(d)>1e-8 else direction
            angle=math.acos(max(-1.,min(1.,dot(direction,d))))
            if angle>self.max_angle:
                tangent=sub(d,mul(direction,dot(d,direction)))
                tangent=unit(tangent) if norm(tangent)>1e-8 else (0.,-1.,0.)
                d=add(mul(direction,math.cos(self.max_angle)),mul(tangent,math.sin(self.max_angle)))
            proposed=add(anchor,mul(d,length))
            for a,b,radius in colliders:
                proposed,_=project_capsule(proposed,a,b,radius,margin=.012)
            # Mantener longitud del hueso; las colisiones son aproximadas.
            self.position=add(anchor,mul(unit(sub(proposed,anchor)),length))
            self.velocity=mul(sub(self.position,previous),1/h) if h>0 else self.velocity
        return self.position
