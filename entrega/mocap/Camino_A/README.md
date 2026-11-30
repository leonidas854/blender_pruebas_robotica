# Camino A - ingeniería local

Lee primero `Informe_Camino_A.pdf`, `ESTADO_ENTREGA.md` y `Guia_de_Defensa.pdf`.
Esta carpeta funciona como raíz de ejecución; no necesita los scripts del Camino B.

## Preparar

Desde esta carpeta:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-mocap.txt
python -m unittest discover -s tests -p test_mocap.py -v
```

## Capturar

1. Abrir `robot_humanoide_mocap_ligero.blend` para captura; la versión detallada también está incluida.
2. En Scripting ejecutar el texto interno `INICIAR_MOCAP.py`.
3. Vista 3D > N > Mocap > Iniciar UDP; puerto 5005.
4. Ejecutar:

```powershell
.\.venv\Scripts\python.exe mocap_producer.py --camera 0 --seconds 90 --record datos/captura_personal.jsonl --sample datos/ros2_joint_states_personal.json
```

Q detiene cámara; botón Detener UDP o ESC detiene Blender. No reproducir simultáneamente una acción en la línea de tiempo.
Para ensayo sin cámara: `python mocap_producer.py --synthetic --seconds 10`.
Para video propio: `--video ruta.mp4`. Un video pregrabado no prueba réplica en vivo.

`prueba_A_sintetica.blend`, el MP4 breve y los archivos de datos con synthetic son ensayos, no captura personal. El MP4 está rotulado y no sustituye el video de 1-2 minutos exigido.

## Salida ROS

Abrir `python ros2_bridge.py --output datos/joint_states_personal.jsonl` antes del productor. En entorno ROS 2 cargado usar `--ros`; no se verificó rclpy aquí. Los límites son didácticos y faltan URDF/ejes de un robot físico.

La guía larga `GUIA_USO_REPOSITORIO.md` describe rutas del repositorio principal; en esta carpeta usa las rutas cortas anteriores. El material fotográfico está empaquetado en Blender. Las comprobaciones y límites están en `evidencias/`.
