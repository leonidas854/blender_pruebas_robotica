"""Integración aislada: productor sintético -> UDP -> ROS2 -> suscriptor + TF."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import tempfile

ROOT=Path(__file__).resolve().parents[2]
runner=['bash',str(ROOT/'scripts/sistema/run_ros2.sh'),'env','ROS_DOMAIN_ID=43']

def main():
    (ROOT/'tmp/mocap').mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ros2_test_',dir=ROOT/'tmp/mocap') as folder:
        folder=Path(folder);status=folder/'status.json';log=(folder/'launch.log').open('w')
        launch=subprocess.Popen(runner+['ros2','launch',str(ROOT/'scripts/ros2/view.launch.py'),
            'rviz:=false','port:=15066','status:='+str(status)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        check=None
        try:
            deadline=time.monotonic()+25
            while not status.exists() and launch.poll() is None and time.monotonic()<deadline:time.sleep(.1)
            if not status.exists():raise RuntimeError('ROS2 no inició: '+(folder/'launch.log').read_text())
            subprocess.run(runner+['python3',str(ROOT/'scripts/ros2/check_topics.py'),
                '--seconds','2','--output',str(folder/'idle.json')],check=True)
            idle_health=json.loads(status.read_text())
            if idle_health['state']!='STALE' or idle_health['published']!=0:
                raise RuntimeError(f'Estado inicial inesperado antes de UDP: {idle_health}')
            output=ROOT/'docs/mocap/validation_ros2_live.json'
            check=subprocess.Popen(runner+['python3',str(ROOT/'scripts/ros2/check_topics.py'),
                '--seconds','9','--expect-motion','--output',str(output)])
            subprocess.run([sys.executable,str(ROOT/'src/camino_1/mocap_producer.py'),'--synthetic',
                '--exercise','chest','--seconds','6','--port','15065','--ros-port','15066'],check=True)
            if check.wait(timeout=20):raise RuntimeError('Falló suscriptor ROS2')
            health=json.loads(status.read_text())
            if health['state']!='STALE':raise RuntimeError('El puente no detectó pérdida de señal')
            report=json.loads(output.read_text());report['stale_after_stop']=True;report['source']='synthetic_fixture_chest'
            output.write_text(json.dumps(report,indent=2)+'\n')
            print('ROS2_PIPELINE_OK: mensajes, límites, movimiento bilateral, TF y STALE')
        finally:
            if check and check.poll() is None:check.terminate();check.wait(timeout=5)
            if launch.poll() is None:
                os.killpg(launch.pid,signal.SIGINT)
                try:launch.wait(timeout=12)
                except subprocess.TimeoutExpired:os.killpg(launch.pid,signal.SIGTERM);launch.wait(timeout=5)
            log.close()

if __name__=='__main__':main()
