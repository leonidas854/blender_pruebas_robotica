"""Suscriptor real: verifica JointState, límites, movimiento y TF de ambos brazos."""
import argparse
import json
import math
import os
import time
from pathlib import Path
import rclpy
from sensor_msgs.msg import JointState
from tf2_msgs.msg import TFMessage

ROOT=Path(__file__).resolve().parents[2]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seconds',type=float,default=8)
    parser.add_argument('--expect-motion',action='store_true')
    parser.add_argument('--output',type=Path,default=ROOT/'tmp/mocap/ros2_check.json')
    args=parser.parse_args()
    limits=json.loads((ROOT/'src/mocap/joint_limits.json').read_text())['limits_rad']
    samples=[];transforms=set();errors=[];spans={}
    rclpy.init();node=rclpy.create_node('viajero_verificador')
    def receive(msg):
        if len(msg.name)!=len(msg.position) or len(set(msg.name))!=len(msg.name):
            errors.append('Arrays JointState incoherentes');return
        sample=dict(zip(msg.name,msg.position));samples.append(sample)
        for name,value in sample.items():
            if name not in limits or not math.isfinite(value) or not limits[name][0]-1e-8<=value<=limits[name][1]+1e-8:
                errors.append('Valor inválido: '+name)
    node.create_subscription(JointState,'/joint_states',receive,10)
    node.create_subscription(TFMessage,'/tf',lambda msg:transforms.update(t.child_frame_id for t in msg.transforms),10)
    try:
        start=time.monotonic()
        while time.monotonic()-start<args.seconds:rclpy.spin_once(node,timeout_sec=.1)
        for name in limits:
            values=[sample[name] for sample in samples if name in sample]
            if values:spans[name]=max(values)-min(values)
        if not samples:errors.append('No se recibió /joint_states')
        missing=set(limits)-set(spans)
        if missing:errors.append('Articulaciones no observadas: '+', '.join(sorted(missing)))
        expected={'left_shoulder','right_shoulder','left_upper_arm','right_upper_arm','left_forearm','right_forearm','left_arm_axis','right_arm_axis'}
        if expected-transforms:errors.append('Faltan TF: '+', '.join(sorted(expected-transforms)))
        if args.expect_motion and any(spans.get(name,0)<.05 for name in ('left_elbow_flex','right_elbow_flex','left_shoulder_twist','right_shoulder_twist')):
            errors.append('No se observó movimiento bilateral de codos y giro axial')
        report=dict(ok=not errors,ros_distro='humble',domain_id=os.environ.get('ROS_DOMAIN_ID'),
                    messages=len(samples),joint_span_rad=spans,tf_children=sorted(transforms),errors=sorted(set(errors)),
                    scope='Publicación ROS2 real y cinemática URDF; no prueba de actuadores físicos')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2),encoding='utf8')
        print(json.dumps(report,indent=2))
        return 0 if report['ok'] else 1
    finally:node.destroy_node();rclpy.shutdown()

if __name__=='__main__':raise SystemExit(main())
