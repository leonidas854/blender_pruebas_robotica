"""Puente opcional: UDP 5006 -> sensor_msgs/msg/JointState o JSONL."""
import argparse
import json
import sys
import time
import math
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE if (HERE / 'mocap').is_dir() else HERE.parents[1]
SRC_DIR = HERE if (HERE / 'mocap').is_dir() else ROOT / 'src'
if str(SRC_DIR) not in sys.path:sys.path.insert(0,str(SRC_DIR))
from mocap.core import Receiver,joint_state
from mocap.diagnostics import write_status,tracking_quality,JointMotionFilter
from mocap.stability import PoseGuard

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=5006)
    p.add_argument('--ros',action='store_true')
    p.add_argument('--output',type=Path)
    p.add_argument('--seconds',type=float,default=0)
    p.add_argument('--status',type=Path,default=ROOT/'tmp/mocap/bridge_status.json')
    p.add_argument('--limits',type=Path,default=SRC_DIR/'mocap/joint_limits.json')
    args=p.parse_args();limits=json.loads(args.limits.read_text())['limits_rad']
    if not math.isfinite(args.seconds) or args.seconds<0:p.error('--seconds debe ser finito y >= 0')
    if args.output and args.output.exists():p.error('La salida ya existe; usar un nombre nuevo')
    if args.output and args.output.resolve()==args.status.resolve():p.error('Estado y grabación requieren rutas diferentes')
    receiver=Receiver(args.port);node=None;writer=None
    health=dict(mode='ros2' if args.ros else 'json',state='ESPERANDO',published=0,subscribers=0,positions={},clamped=[],port=args.port)
    guard=PoseGuard();motion=JointMotionFilter();session=None
    try:
        if args.ros:
            import rclpy
            from sensor_msgs.msg import JointState
            rclpy.init();node=rclpy.create_node('viajero_mocap_bridge')
            publisher=node.create_publisher(JointState,'/joint_states',10)
        if args.output:
            args.output.parent.mkdir(parents=True,exist_ok=True)
            writer=args.output.open('x',encoding='utf8')
        start=time.monotonic();last_status=0.;last_console=0.;last_valid=None;quality=None
        while not args.seconds or time.monotonic()-start<args.seconds:
            packet=receiver.poll()
            if packet:
                if packet['session_id']!=session:
                    motion=JointMotionFilter();session=packet['session_id']
                packet=guard.process(packet)
            payload=joint_state(packet,limits) if packet and packet['tracking'] else None
            if packet:
                quality=tracking_quality(packet)
                health['stability_rejections']=guard.reasons
                health['held_arms']=[side for side,key in [('left','left_arm'),('right','right_arm')] if not quality[key]]
            if payload and payload['name']:
                last_valid=time.monotonic()
                raw=joint_state(packet)
                health['clamped']=[n for n,a,b in zip(payload['name'],raw['position'],payload['position']) if abs(a-b)>1e-8]
                # En extensión completa el plano del codo no es observable.
                # Al primer frame usar cero; luego conservar el último giro.
                for side in ('left','right'):
                    twist=side+'_shoulder_twist'
                    if side+'_shoulder_pitch' in payload['name'] and twist not in payload['name']:
                        payload['name'].append(twist)
                        payload['position'].append(motion.previous.get(twist,(0.,0.))[0])
                payload=motion.apply(payload,time.monotonic())
                health['held_arms']=[side for side in ('left','right') if side+'_elbow_flex' not in payload['name']]
                health['stability_rejections']=guard.reasons
                health['positions']=dict(zip(payload['name'],payload['position']))
                health['published']+=1
                if writer:writer.write(json.dumps(payload,allow_nan=False)+'\n');writer.flush()
                if node:
                    msg=JointState();stamp=payload['header']['stamp']
                    msg.header.stamp.sec=stamp['sec'];msg.header.stamp.nanosec=stamp['nanosec']
                    msg.header.frame_id='base_link';msg.name=payload['name'];msg.position=payload['position']
                    publisher.publish(msg)
                elif not writer:print(json.dumps(payload))
            now=time.monotonic()
            if now-last_status>=.2:
                health['state']=('STALE' if last_valid is None or now-last_valid>.5 else
                                 'RECIBIENDO' if quality and quality['torso'] and quality['left_arm'] and quality['right_arm'] else 'PARCIAL')
                health['subscribers']=publisher.get_subscription_count() if node else 0
                health['received']=receiver.stats['received'];health['rejected']=receiver.stats['rejected']
                write_status(args.status,health);last_status=now
            if now-last_console>=2:
                print(f"[{health['mode']}] {health['state']} | mensajes {health['published']} | suscriptores {health['subscribers']}",file=sys.stderr,flush=True)
                last_console=now
            if node:rclpy.spin_once(node,timeout_sec=0)
            time.sleep(.005)
    except KeyboardInterrupt:pass
    finally:
        receiver.close()
        write_status(args.status,dict(health,stopped=True))
        if writer:writer.close()
        if node:node.destroy_node();rclpy.shutdown()

if __name__=='__main__':main()
