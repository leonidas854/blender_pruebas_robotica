"""Dos entregas independientes de ejecución. No opera sobre Git."""
from pathlib import Path
import shutil,json,hashlib,zipfile
ROOT=Path(__file__).resolve().parents[2];DEST=ROOT/'entregables/historico_viajero/mocap_previo'
A=DEST/'Camino_A';B=DEST/'Camino_B'

def copy(src,dst):
    src=ROOT/src if not isinstance(src,Path) else src
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dst)

def common(folder):
    folder.mkdir(parents=True,exist_ok=True)
    copy('docs/especificacion/spec.md',folder/'spec.md');copy('docs/especificacion/prompt_log.md',folder/'prompt_log.md')
    for name in ['ESTADO_ENTREGA.md','GUIA_DEFENSA.md','GRABACION.md']:
        copy('docs/mocap/'+name,folder/name)
    copy('docs/mocap/pdf/Guia_de_Defensa.pdf',folder/'Guia_de_Defensa.pdf')
    copy('src/mocap/__init__.py',folder/'mocap/__init__.py');copy('src/mocap/core.py',folder/'mocap/core.py')
    for name in ['asset_qa.json','asset_qa_lite.json','validation_lite.json','validation_blender.json','validation_B.json','validation_modal_integration.json','validation_modal_live.json','validation_modal_lite.json','validation_capture_linux.json','validation_recording_blender.json','validation_videos_linux.json','validation_ros_json_linux.json','validation_B_linux.json','test_results.txt']:
        copy('docs/mocap/'+name,folder/'evidencias'/name)
    for name in ['avatar_material.png','rostro_fotografico.png','anatomia_reposo.png','anatomia_flexion.png','anatomia_wire.png']:
        copy('media/renders/mocap/'+name,folder/'evidencias'/name)
    copy('docs/consigna/rubrica_evaluacion_mocap_retargeting.pdf',folder/'documentacion/rubrica-evaluacion-mocap-retargeting.pdf')
    copy('docs/consigna/5_practica_captura_movimiento_retargeting_ros2.pdf',folder/'documentacion/guia_practica.pdf')

def main():
    for name in ['validation_blender','validation_B','validation_modal_integration','validation_modal_lite','validation_recording_blender','validation_ros_json_linux','validation_B_linux']:
        result=json.loads((ROOT/'docs/mocap'/f'{name}.json').read_text())
        if result.get('errors'):raise ValueError(f'Validación fallida: {name}')
    common(A);common(B)
    for name in ['mocap_producer.py','blender_consumer_modal.py','ros2_bridge.py','bake_mocap_recording.py']:
        copy('src/camino_1/'+name,A/name)
    copy('src/camino_2/extract_joint_angles.py',A/'extract_joint_angles.py')
    copy('config/requirements-mocap.txt',A/'requirements-mocap.txt')
    for name in ['run_mocap.ps1','run_mocap.sh']:
        copy('scripts/sistema/'+name,A/name)
    for name in ['blender_adapter.py','synthetic.py','joint_limits.json','recording.py']:
        copy('src/mocap/'+name,A/'mocap'/name)
    copy('models/pose_landmarker_full.task',A/'models/pose_landmarker_full.task')
    copy('tests/test_mocap.py',A/'tests/test_mocap.py')
    for src_name,dst_name in [('avatar_mocap.blend','robot_humanoide_mocap.blend'),('avatar_mocap_ligero.blend','robot_humanoide_mocap_ligero.blend'),('prueba_A_sintetica.blend','prueba_A_sintetica.blend')]:
        copy('blender/activos/'+src_name,A/dst_name)
    for name in ['synthetic_landmarks.jsonl','ros2_joint_states_sample.json','joint_telemetry_A_synthetic.csv','joint_telemetry_A_synthetic.meta.json']:
        copy('capturas/datos/'+name,A/'datos'/name)
    copy('docs/mocap/pdf/Informe_Camino_A.pdf',A/'Informe_Camino_A.pdf')
    copy('docs/mocap/GUIA_USO.md',A/'GUIA_USO_REPOSITORIO.md')
    if (ROOT/'media/renders/mocap/ensayo_sintetico_A.mp4').is_file():copy('media/renders/mocap/ensayo_sintetico_A.mp4',A/'ensayo_sintetico_A.mp4')
    for name in ['retarget_industrial.py','extract_joint_angles.py']:
        copy('src/camino_2/'+name,B/name)
    copy('src/mocap/bone_map_viajero.json',B/'bone_map_viajero.json')
    copy('blender/activos/avatar_retargeting.blend',B/'robot_humanoide_retargeting.blend')
    copy('blender/activos/avatar_mocap.blend',B/'robot_humanoide_base.blend')
    copy('capturas/bvh/source_SYNTHETIC_NOT_FREEMOCAP.bvh',B/'datos/source_SYNTHETIC_NOT_FREEMOCAP.bvh')
    for name in ['joint_telemetry_ros.csv','joint_telemetry_ros.meta.json']:
        copy('capturas/datos/'+name,B/'datos'/name)
    copy('docs/mocap/pdf/reporte_herramienta.pdf',B/'reporte_herramienta.pdf')
    if (ROOT/'media/renders/mocap/ensayo_sintetico_B.mp4').is_file():copy('media/renders/mocap/ensayo_sintetico_B.mp4',B/'ensayo_sintetico_B.mp4')
    capture=ROOT/'docs/mocap/validation_mediapipe.json'
    if capture.exists():copy(capture,A/'evidencias'/capture.name)
    frozen=ROOT/'docs/mocap/requirements-tested.txt'
    if frozen.exists():copy(frozen,A/'requirements-tested.txt')
    copy('config/requirements-tested-linux.txt',A/'requirements-tested-linux.txt')
    (A/'README.md').write_text('''# Camino A - ingeniería local

Lee primero `Informe_Camino_A.pdf`, `ESTADO_ENTREGA.md` y `Guia_de_Defensa.pdf`.
Esta carpeta funciona como raíz de ejecución; no necesita los scripts del Camino B.

## Preparar

Desde esta carpeta:

```powershell
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements-mocap.txt
python -m unittest discover -s tests -p test_mocap.py -v
```

## Capturar

1. Abrir `robot_humanoide_mocap_ligero.blend` para captura; la versión detallada también está incluida.
2. En Scripting ejecutar el texto interno `INICIAR_MOCAP.py`.
3. Vista 3D > N > Mocap > Iniciar UDP; puerto 5005.
4. Ejecutar:

```powershell
.\\.venv\\Scripts\\python.exe mocap_producer.py --camera 0 --seconds 90 --record datos/captura_personal.jsonl --sample datos/ros2_joint_states_personal.json
```

Q detiene cámara; botón Detener UDP o ESC detiene Blender. No reproducir simultáneamente una acción en la línea de tiempo.
Para ensayo sin cámara: `python mocap_producer.py --synthetic --seconds 10`.
Para video propio: `--video ruta.mp4`. Un video pregrabado no prueba réplica en vivo.

`prueba_A_sintetica.blend`, el MP4 breve y los archivos de datos con synthetic son ensayos, no captura personal. El MP4 está rotulado y no sustituye el video de 1-2 minutos exigido.

## Salida ROS

Abrir `python ros2_bridge.py --output datos/joint_states_personal.jsonl` antes del productor. En entorno ROS 2 cargado usar `--ros`; no se verificó rclpy aquí. Los límites son didácticos y faltan URDF/ejes de un robot físico.

La guía larga `GUIA_USO_REPOSITORIO.md` describe rutas del repositorio principal; en esta carpeta usa las rutas cortas anteriores. El material fotográfico está empaquetado en Blender. Las comprobaciones y límites están en `evidencias/`.
''',encoding='utf8')
    (B/'README.md').write_text('''# Camino B - flujo industrial

Lee `reporte_herramienta.pdf` (3 páginas), `ESTADO_ENTREGA.md` y `Guia_de_Defensa.pdf`.
Esta carpeta tiene sus scripts y una copia base del avatar. Requiere Blender 5.2; sus scripts se ejecutan con el Python de Blender.

## Revisar el ensayo incluido

Abre `robot_humanoide_retargeting.blend` y reproduce 1-180. Fuente y telemetría en `datos/` son SINTÉTICAS; no provienen de FreeMoCap. El frame 1 es la calibración A y puede producir un salto al comenzar el movimiento de prueba. El MP4 de ensayo tampoco sustituye el video personal exigido.

## Completar la captura industrial

1. Grabar y procesar al estudiante en FreeMoCap; conservar proyecto, videos y versión.
2. Exportar BVH o FBX; preparar una pose A de calibración equivalente al reposo del avatar.
3. Adaptar `bone_map_viajero.json` a los nombres reales (destino -> fuente). Los nombres incluidos son del fixture.
4. Desde esta carpeta, ejecutar (reemplazar rutas y frame por los datos reales):

```powershell
& 'C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe' -b robot_humanoide_base.blend --python-exit-code 1 -P retarget_industrial.py -- --source CAPTURA_REAL.bvh --map MAPA_REAL.json --calibration-frame 1 --axis-forward Y --axis-up Z --scale 1 --provenance FreeMoCap_VERSION_FECHA --output captura_personal_retargeting.blend
```

Los ejes/unidades deben corresponder a la fuente. Y/Z y escala 1 describen el BVH nativo de ensayo, no toda exportación. El algoritmo alinea además el marco corporal de calibración. Root motion queda desactivado salvo `--root-motion`.

```powershell
& 'C:\\Program Files\\Blender Foundation\\Blender 5.2\\blender.exe' -b captura_personal_retargeting.blend --python-exit-code 1 -P extract_joint_angles.py -- --output datos/joint_telemetry_personal.csv
```

## Repetir exactamente la prueba incluida

Usar `--source datos/source_SYNTHETIC_NOT_FREEMOCAP.bvh --map bone_map_viajero.json --calibration-frame 1 --provenance synthetic_fixture_NOT_FreeMoCap` y una salida nueva. El exportador de CSV exige hombros, codos, muslos y piernas del rig Viajero.

El texto INICIAR_MOCAP que puede aparecer en la copia base pertenece al flujo A y no se usa aquí. Trabajar con el importador B desde terminal. No se requiere instalar sockets ni MediaPipe dentro de Blender.
''',encoding='utf8')
    (DEST/'LEEME.md').write_text('''# Entrega separada

- `Camino_A/`: productor, receptor modal, escenas, modelo MediaPipe, pruebas e informe.
- `Camino_B/`: importador/retargeter, escena base y animada, BVH de ensayo, CSV e informe de 3 páginas.

Cada carpeta incluye la guía de defensa, la rúbrica y un estado de cumplimiento. Las capturas y videos personales aún deben aportarse; las pruebas incluidas están identificadas como sintéticas. No se realizaron commits.

Los archivos sueltos de esta carpeta son resultados reproducibles de los scripts del repositorio; las entregas organizadas para revisar están en las dos subcarpetas anteriores.
''',encoding='utf8')
    for folder in [A,B]:
        entries=[]
        for p in sorted(folder.rglob('*')):
            if not p.is_file() or p.name=='manifest.json':continue
            entries.append(dict(path=str(p.relative_to(folder)).replace('\\','/'),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        (folder/'manifest.json').write_text(json.dumps(entries,indent=2),encoding='utf8')
        archive=DEST/(folder.name+'.zip')
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as zipped:
            for item in entries:
                zipped.write(folder/item['path'],folder.name+'/'+item['path'])
            zipped.write(folder/'manifest.json',folder.name+'/manifest.json')
        with zipfile.ZipFile(archive) as zipped:
            if zipped.testzip():raise ValueError('ZIP corrupto: '+str(archive))
            for item in entries:
                if hashlib.sha256(zipped.read(folder.name+'/'+item['path'])).hexdigest()!=item['sha256']:
                    raise ValueError('Hash incorrecto: '+item['path'])
        print(folder.name,len(entries),'files',sum(e['bytes'] for e in entries),'bytes; ZIP CRC/SHA256 OK')

if __name__=='__main__':main()
