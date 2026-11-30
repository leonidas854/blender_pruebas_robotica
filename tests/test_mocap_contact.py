"""Regresiones de acercamiento al pecho, giro axial y protección del stream."""
import copy
import math
import sys
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from mocap.core import PacketBuilder,joint_state,mp_to_blender,blender_to_ros,sub,unit
from mocap.synthetic import pose


def chest_pose():
    points=pose(0)
    for index,xyz in {13:(.28,-.12,.22),15:(.03,-.10,.40),14:(-.28,-.12,.22),16:(-.03,-.10,.40)}.items():
        points[index].update(x=xyz[0],y=-xyz[2],z=xyz[1])
    for wrist,hand in [(15,(17,19,21)),(16,(18,20,22))]:
        for i in hand:points[i].update(x=points[wrist]['x'],y=points[wrist]['y']-.04,z=points[wrist]['z'])
    return points


def urdf_rotation(robot,values,link):
    joints={j.find('child').get('link'):j for j in robot.findall('joint')}
    if link not in joints:return np.eye(3)
    j=joints[link];result=urdf_rotation(robot,values,j.find('parent').get('link'))
    if j.get('type')=='fixed':return result
    axis=np.array([float(x) for x in j.find('axis').get('xyz').split()]);x,y,z=axis
    skew=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    a=values.get(j.get('name'),0)
    return result @ (math.cos(a)*np.eye(3)+(1-math.cos(a))*np.outer(axis,axis)+math.sin(a)*skew)


class ContactTests(unittest.TestCase):
    def test_missing_hips_preserve_observed_arm_joints(self):
        full = chest_pose()
        cropped = copy.deepcopy(full)
        for i in range(23, 33):cropped[i]['visibility'] = .01
        expected = joint_state(PacketBuilder('full').build(full))
        actual = joint_state(PacketBuilder('seated').build(cropped))
        self.assertEqual(actual['name'], expected['name'])
        np.testing.assert_allclose(actual['position'], expected['position'], atol=1e-6)

    def test_upper_body_still_requires_each_elbow_and_wrist(self):
        for hidden in (13, 15):
            points = chest_pose()
            for i in (23, 24, hidden):points[i]['visibility'] = .01
            state = joint_state(PacketBuilder('cropped').build(points))
            self.assertFalse(any(n.startswith('left_') for n in state['name']))
            self.assertIn('right_shoulder_pitch', state['name'])

    def test_upper_body_reference_is_orthonormal_and_rejects_bad_shoulders(self):
        from mocap.core import arm_reference, points_blender
        points = chest_pose()
        for i in (23, 24):points[i]['visibility'] = .01
        p = points_blender(PacketBuilder('seated').build(points))
        # Simular hombros inclinados y giro hacia un lado.
        p[11] = (.18, .1, .5)
        p[12] = (-.18, -.1, .45)
        axes, mode = arm_reference(p)
        self.assertEqual(mode, 'shoulders')
        np.testing.assert_allclose(np.array(axes) @ np.array(axes).T, np.eye(3), atol=1e-6)
        self.assertAlmostEqual(np.linalg.det(axes), 1.)
        for bad in (p[12], (p[12][0], p[12][1], p[12][2]+.4)):
            p[11] = bad
            self.assertEqual(arm_reference(p), (None, 'unavailable'))
        p.pop(11)
        self.assertEqual(arm_reference(p), (None, 'unavailable'))

    def test_ros_forearm_points_to_chest_for_both_sides(self):
        packet=PacketBuilder('contact_test').build(chest_pose(),t=0)
        values=dict(zip(joint_state(packet)['name'],joint_state(packet)['position']))
        robot=ET.parse(ROOT/'config/ros2/viajero_brazos.urdf').getroot()
        for side,elbow,wrist in [('left',13,15),('right',14,16)]:
            points=chest_pose()
            def xyz(i):return mp_to_blender(tuple(points[i][k] for k in ('x','y','z')))
            expected=unit(blender_to_ros(sub(xyz(wrist),xyz(elbow))))
            actual=urdf_rotation(robot,values,side+'_forearm') @ np.array([0,0,-1])
            np.testing.assert_allclose(actual,expected,atol=1e-6,err_msg='Falta giro axial para orientar el codo hacia el pecho')

    def test_bad_wrist_does_not_enter_filter_or_ros(self):
        b=PacketBuilder('spike_test');p=pose(0)
        b.build(p,t=0)
        spike=copy.deepcopy(p);spike[15]['x']+=2
        bad=b.build(spike,t=1/30)
        self.assertLess(bad['landmarks']['15']['visibility'],.6,'Un antebrazo de dos metros debe retenerse')
        self.assertFalse(any(n.startswith('left_') for n in joint_state(bad)['name']))
        good=b.build(p,t=2/30)
        self.assertAlmostEqual(good['landmarks']['15']['x'],p[15]['x'],places=6,msg='El salto no debe contaminar One Euro')

    def test_occluded_wrist_holds_whole_arm_in_ros(self):
        points=pose(0);points[15]['visibility']=.2
        state=joint_state(PacketBuilder('occlusion').build(points,t=0))
        self.assertFalse(any(n.startswith('left_') for n in state['name']))
        self.assertIn('right_elbow_flex',state['name'])

if __name__=='__main__':unittest.main()

class StabilityTests(unittest.TestCase):
    def test_joint_output_limits_speed_and_unwraps_twist(self):
        from mocap import diagnostics
        self.assertTrue(hasattr(diagnostics,'JointMotionFilter'),'Falta protección temporal de articulaciones')
        f=diagnostics.JointMotionFilter(max_speed=4.)
        def state(v):return {'name':['left_shoulder_twist'],'position':[v],'velocity':[],'effort':[]}
        self.assertEqual(f.apply(state(3.1),0)['position'],[3.1])
        next_value=f.apply(state(-3.1),.1)['position'][0]
        self.assertLess(abs(math.atan2(math.sin(next_value-3.1),math.cos(next_value-3.1))),.2,'No recorrer 2 pi por cruzar la frontera angular')
        moved=f.apply(state(1.),.2)['position'][0]
        self.assertLessEqual(abs(math.atan2(math.sin(moved-next_value),math.cos(moved-next_value))),.4+1e-9)

class ResponsivenessTests(unittest.TestCase):
    def test_default_filter_tracks_fast_motion_without_large_lag(self):
        builder=PacketBuilder('fast_motion')
        for i in range(31):
            points=pose(0)
            for point in points:point['x']+=i/30
            packet=builder.build(points,t=i/30)
        self.assertLess(abs(packet['landmarks']['15']['x']-points[15]['x']),.07)
