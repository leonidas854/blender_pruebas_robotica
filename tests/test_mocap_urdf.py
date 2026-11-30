"""Contrato de límites y ejes del modelo didáctico con la telemetría del torso."""
import json
import math
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
import numpy as np

ROOT=Path(__file__).resolve().parents[1]

class ArmModelTests(unittest.TestCase):
    def test_limits_and_forward_kinematics(self):
        path=ROOT/'config/ros2/viajero_brazos.urdf'
        self.assertTrue(path.is_file(), 'Falta modelo articulado para RViz')
        robot=ET.parse(path).getroot()
        joints={j.attrib['name']:j for j in robot.findall('joint') if j.attrib['type']=='revolute'}
        limits=json.loads((ROOT/'src/mocap/joint_limits.json').read_text())['limits_rad']
        self.assertEqual(set(joints),set(limits))
        for name,joint in joints.items():
            self.assertEqual([float(joint.find('limit').attrib[k]) for k in ('lower','upper')],limits[name])
        def rotation(joint,value):
            axis=np.array([float(x) for x in joint.find('axis').attrib['xyz'].split()])
            x,y,z=axis;cross=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
            return np.eye(3)*math.cos(value)+(1-math.cos(value))*np.outer(axis,axis)+math.sin(value)*cross
        for side in ('left','right'):
            roll=joints[side+'_shoulder_roll'];pitch=joints[side+'_shoulder_pitch']
            self.assertEqual(pitch.find('parent').attrib['link'],roll.find('child').attrib['link'])
            # Casos analíticos: abajo, adelante, lateral izquierdo/derecho.
            for p,r,expected in [(0,0,(0,0,-1)),(math.pi/2,0,(1,0,0)),(0,math.pi/2,(0,1,0)),(0,-math.pi/2,(0,-1,0))]:
                observed=rotation(roll,r) @ rotation(pitch,p) @ np.array([0,0,-1])
                np.testing.assert_allclose(observed,expected,atol=1e-7)

if __name__=='__main__':unittest.main()
