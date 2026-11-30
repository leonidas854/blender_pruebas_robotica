"""Fixture analítico, NO captura humana ni salida de FreeMoCap."""
import math

def pose(t):
    p={i:(0.,0.,.6) for i in range(33)}
    p.update({0:(0,-.08,.75),7:(.08,0,.7),8:(-.08,0,.7),
              11:(.21,0,.48),12:(-.21,0,.48),23:(.1,0,0),24:(-.1,0,0)})
    for sign,ids,phase in [(1,(11,13,15,17,19,21,23,25,27,29,31),0),
                           (-1,(12,14,16,18,20,22,24,26,28,30,32),.7)]:
        sh,el,wr,pk,ix,th,hip,knee,ank,heel,toe=ids
        lift=.55+.4*math.sin(t*1.1+phase)
        flex=.65+.55*math.sin(t*1.4+phase)
        a=(sign*math.sin(lift),0,-math.cos(lift))
        b=(sign*math.sin(lift)*math.cos(flex),-math.sin(flex),-math.cos(lift)*math.cos(flex))
        p[el]=tuple(x+.25*y for x,y in zip(p[sh],a))
        p[wr]=tuple(x+.24*y for x,y in zip(p[el],b))
        for i in (pk,ix,th):p[i]=tuple(x+.07*y for x,y in zip(p[wr],b))
        p[knee]=(sign*.1,-.02,-.4);p[ank]=(sign*.1,0,-.8)
        p[heel]=(sign*.1,.02,-.84);p[toe]=(sign*.1,-.15,-.84)
    # Inversa exacta de (x,z,-y), sin reflexión lateral.
    return [dict(x=p[i][0],y=-p[i][2],z=p[i][1],visibility=1.) for i in range(33)]


def contact_pose(t):
    """Ejercicio analítico de manos hacia el pecho; NO captura de una persona."""
    points=pose(0)
    blend=.5-.5*math.cos(2*math.pi*t/8)
    targets={13:(.28,-.12,.22),15:(.03,-.10,.40),14:(-.28,-.12,.22),16:(-.03,-.10,.40)}
    for index,xyz in targets.items():
        for key,value in zip(('x','y','z'),(xyz[0],-xyz[2],xyz[1])):
            points[index][key]=(1-blend)*points[index][key]+blend*value
    for wrist,indices in [(15,(17,19,21)),(16,(18,20,22))]:
        for i in indices:
            for key in ('x','y','z'):points[i][key]=points[wrist][key]
            points[i]['y']-=.04
    return points
