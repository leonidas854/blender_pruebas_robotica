"""Indicadores de observación; presencia de persona no equivale a pose completa."""
import json
import time
import math
from pathlib import Path


def tracking_quality(packet):
    landmarks = packet.get('landmarks', {})
    visible = {int(i) for i, p in landmarks.items() if p['visibility'] >= .6}
    regions = {
        'torso': {11, 12, 23, 24},
        'left_arm': {11, 13, 15}, 'right_arm': {12, 14, 16},
        'legs': {23, 24, 25, 26, 27, 28},
    }
    quality = {name: ids <= visible for name, ids in regions.items()}
    quality['visible'] = len(visible)
    quality['state'] = ('SIN POSE' if not packet.get('tracking') else
                        'OK' if all(quality[name] for name in regions) else 'PARCIAL')
    return quality


def write_status(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(payload, updated_at=time.time()), allow_nan=False), encoding='utf8')
    temp.replace(path)


def read_status(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf8'))
        if time.time()-data['updated_at'] > 2 or data.get('stopped'):
            return None
        return data
    except (OSError, ValueError, KeyError, TypeError):
        return None


class JointMotionFilter:
    """Velocidad angular acotada y recuperación gradual tras una oclusión."""
    def __init__(self,max_speed=8.,tau=.045):
        self.max_speed=max_speed;self.tau=tau;self.previous={}

    def apply(self,state,t):
        result=dict(state);result['position']=[]
        for name,target in zip(state['name'],state['position']):
            if name in self.previous:
                old,stamp=self.previous[name]
                dt=min(.1,max(0.,t-stamp))
                delta=target-old
                if name.endswith('_twist'):delta=math.atan2(math.sin(delta),math.cos(delta))
                delta*=1-math.exp(-dt/self.tau)
                target=old+max(-self.max_speed*dt,min(self.max_speed*dt,delta))
                if name.endswith('_twist'):target=math.atan2(math.sin(target),math.cos(target))
            self.previous[name]=(target,t)
            result['position'].append(target)
        return result
