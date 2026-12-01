"""Descarta observaciones incoherentes; nunca rellena una articulación oculta."""
import copy
import math
import statistics
from collections import deque


class PoseGuard:
    SEGMENTS=((11,13),(13,15),(12,14),(14,16),(23,25),(25,27),(24,26),(26,28))

    def __init__(self):
        self.lengths={pair:deque(maxlen=31) for pair in self.SEGMENTS}
        self.reasons=[]
        self.session=None

    def filter_points(self,points):
        self.reasons=[]
        if not points:return []
        result=copy.deepcopy(points)
        for a,b in self.SEGMENTS:
            if min(points[a].get('visibility',1),points[b].get('visibility',1))<.6:continue
            length=math.sqrt(sum((points[a][k]-points[b][k])**2 for k in ('x','y','z')))
            history=self.lengths[(a,b)]
            reference=statistics.median(history) if history else length
            if not .06<=length<=.85 or not .5*reference<=length<=1.7*reference:
                result[b]['visibility']=0.
                self.reasons.append(f'longitud_incoherente:{a}-{b}')
            else:history.append(length)
        return result

    def process(self,packet):
        if packet['session_id']!=self.session:
            self.__init__();self.session=packet['session_id']
        result=copy.deepcopy(packet)
        points=[packet['landmarks'][str(i)] for i in range(33)] if packet['tracking'] else []
        for i,p in enumerate(self.filter_points(points)):result['landmarks'][str(i)]=p
        result['stability_rejections']=list(self.reasons)
        return result
