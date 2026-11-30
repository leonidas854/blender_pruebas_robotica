import unittest,sys,copy,math
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mocap.core import PacketBuilder,encode,decode
from mocap.face import from_result
from mocap.synthetic import pose
from mocap.inference import create_detectors

class FaceTests(unittest.TestCase):
    def test_face_optional_and_rotation_validated(self):
        p=PacketBuilder('face').build(pose(0))
        self.assertNotIn('face',decode(encode(p)))
        p['face']={'blendshapes':{'jawOpen':.8},'rotation':[[1,0,0],[0,1,0],[0,0,1]]}
        self.assertEqual(decode(encode(p))['face'],p['face'])
        for invalid in ({'blendshapes':{'jawOpen':math.nan}},{'blendshapes':{'unknown':.5}},
                        {'blendshapes':{},'rotation':[[1,0,0],[0,1,0],[0,0,-1]]},
                        {'blendshapes':{},'rotation':[[2,0,0],[0,1,0],[0,0,1]]}):
            p['face']=invalid
            with self.assertRaises(ValueError):encode(p)
    def test_no_face_does_not_invent_expression(self):
        self.assertIsNone(from_result(NS(face_landmarks=[],face_blendshapes=[])))
    def test_auto_fallback_closes_partial_gpu_before_cpu(self):
        closed=[];calls=[]
        class Options:
            def __init__(self,**kw):self.__dict__.update(kw)
        class Base(Options):Delegate=NS(CPU='CPU',GPU='GPU')
        class Detector:
            @staticmethod
            def create_from_options(options):
                delegate=options.base_options.delegate;calls.append(delegate)
                if delegate=='GPU' and len(calls)==2:raise RuntimeError('No GPU hands')
                return NS(close=lambda:closed.append(delegate))
        vision=NS(RunningMode=NS(VIDEO='VIDEO'),PoseLandmarker=Detector,HandLandmarker=Detector,
                  PoseLandmarkerOptions=Options,HandLandmarkerOptions=Options)
        detectors,backend,errors=create_detectors(NS(tasks=NS(BaseOptions=Base,vision=vision)),'pose','hands')
        self.assertEqual(backend,'CPU');self.assertEqual(closed,['GPU']);self.assertEqual(len(errors),1)
        self.assertEqual(set(detectors),{'pose','hands'})

if __name__=='__main__':unittest.main()
