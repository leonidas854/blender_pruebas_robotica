import copy
import math
from pathlib import Path
import sys
from types import SimpleNamespace as NS
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from mocap.core import PacketBuilder,encode,decode
from mocap.hands import associate,HandFilter
from mocap.physics import SpringTip,project_ellipsoid,project_capsule
from mocap.synthetic import pose


def hand_points():
    return [dict(x=i*.002,y=-i*.003,z=.002) for i in range(21)]


class HandsTests(unittest.TestCase):
    def test_udp_validates_hands_and_preserves_old_recordings(self):
        packet=PacketBuilder('hands').build(pose(0))
        self.assertNotIn('hands',decode(encode(packet)))
        packet['hands']={'L':dict(handedness_score=.99,landmarks=hand_points())}
        self.assertEqual(decode(encode(packet))['hands'],packet['hands'])
        for invalid in ([],{'L':{}},{'X':{}},{'L':dict(handedness_score=1.,landmarks=hand_points()[:20])}):
            broken=copy.deepcopy(packet);broken['hands']=invalid
            with self.assertRaises(ValueError):encode(broken)
        packet['hands']['L']['landmarks'][0]['x']=math.nan
        with self.assertRaises(ValueError):encode(packet)

    def test_association_uses_pose_wrists_even_when_hands_cross(self):
        body=[NS(x=.5,y=.5,visibility=1.) for _ in range(33)]
        body[15].x=.2;body[16].x=.8
        result=NS(hand_landmarks=[[NS(x=x,y=.5) for _ in range(21)] for x in (.8,.2)],
                  hand_world_landmarks=[[NS(**p) for p in hand_points()] for _ in range(2)],
                  handedness=[[NS(score=.9)],[NS(score=.9)]])
        hands,images=associate(result,body)
        self.assertEqual(set(hands),{'L','R'})
        self.assertEqual(images['L'][0].x,.2)
        self.assertEqual(images['R'][0].x,.8)
        body[15].visibility=.1
        self.assertEqual(set(associate(result,body)[0]),{'R'})

    def test_filter_never_reuses_a_missing_hand(self):
        f=HandFilter();hands={'L':dict(handedness_score=.9,landmarks=hand_points())}
        self.assertEqual(set(f.apply(hands,0)),{'L'})
        self.assertEqual(f.apply({},.1),{})
        moved=copy.deepcopy(hands)
        for p in moved['L']['landmarks']:p['x']+=.1
        self.assertAlmostEqual(f.apply(moved,1.)['L']['landmarks'][0]['x'],.1)


class PhysicsTests(unittest.TestCase):
    def test_collision_expels_inside_points_and_preserves_height(self):
        point,hit=project_ellipsoid((.02,-.02,.1),(0,0,0),(.2,.15,.3),.04)
        self.assertTrue(hit);self.assertEqual(point[0],.02);self.assertEqual(point[2],.1)
        self.assertGreaterEqual(sum((p/r)**2 for p,r in zip(point,(.24,.19,.34))),1.)
        point,hit=project_capsule((0,0,.5),(0,0,0),(0,0,1),.1,.02)
        self.assertTrue(hit);self.assertLessEqual(point[1],-.12)

    def test_clothing_spring_has_inertia_conserves_length_and_settles(self):
        spring=SpringTip();spring.step((0,0,1),(0,0,.6),1/30)
        moved=spring.step((.1,0,1),(.1,0,.6),1/30)
        self.assertLess(moved[0],.1)
        for _ in range(300):moved=spring.step((.1,0,1),(.1,0,.6),1/30)
        self.assertAlmostEqual(math.dist(moved,(.1,0,1)),.4,places=6)
        self.assertAlmostEqual(moved[0],.1,places=3)


if __name__=='__main__':unittest.main()
