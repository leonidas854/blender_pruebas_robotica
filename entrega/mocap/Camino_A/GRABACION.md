# Preparar y conservar la grabación personal

Revisión: 23 de noviembre de 2026. Código probado en Linux con Blender 5.2.4 LTS. Los ensayos incluidos siguen siendo sintéticos o fotogramas estáticos; el usuario confirmó que todavía no dispone de capturas personales.

## Ubicación y entorno

Extraer `Camino_A.zip` y trabajar dentro de `Camino_A/`. Para trabajar desde el repositorio, las escenas están en `blender/mocap/`; los scripts se ejecutan desde la raíz. En Linux:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-mocap.txt
.venv/bin/python -m unittest discover -s tests -p test_mocap.py -v
```

En Windows sustituir `.venv/bin/python` por `.venv\Scripts\python.exe`. `requirements-mocap.txt` conserva las versiones fijadas del entorno anterior; `requirements-tested-linux.txt` registra las versiones usadas en esta revisión. No mezclar instalaciones. El Python interno de Blender no necesita MediaPipe.

## Camino A: sesión de 90 segundos

1. Abrir `robot_humanoide_mocap_ligero.blend`. Ejecutar el texto interno `INICIAR_MOCAP.py`. Vista 3D > N > Mocap > Iniciar UDP, puerto 5005. Mantener detenida la línea de tiempo.
2. Preparar una captura de pantalla en OBS que muestre Blender y la ventana del productor simultáneamente. OBS está instalado en este equipo. Con Wayland seleccionar la pantalla/ventana en el selector del sistema. El MP4 de cámara del productor **no contiene la pantalla de Blender**.
3. Iniciar la grabación de pantalla y después ejecutar:

```bash
.venv/bin/python mocap_producer.py --camera 0 --seconds 90 --record datos/sesion_01.jsonl --camera-output datos/camara_01.mp4 --sample datos/jointstate_01.json --report datos/sesion_01.metrics.json
```

4. Encuadrar cuerpo completo, sin espejo: 0–15 s reposo; 15–35 s brazo izquierdo; 35–55 s derecho; 55–70 s flexión suave; 70–80 s oclusión breve; 80–90 s recuperación. Evitar movimientos bruscos mientras se revisan deformaciones de ropa.
5. Q termina el productor. Detener UDP restaura pose/acción previas. Detener OBS y conservar su video junto con el registro. Para otra toma usar sufijo `_02`: el productor rechaza sobrescribir archivos existentes.

Se guardan video de cámara, índice `.frames.jsonl`, coordenadas, último JointState y métricas. El índice vincula `frame_id`, tiempo real de lectura de imagen y posición nominal en el MP4. La inferencia puede ser más lenta que los FPS de cámara: el MP4 a FPS constante no prueba el ritmo real. `mean_producer_ms` excluye Blender/pantalla y **no es latencia extremo a extremo**. Para esa medición usar el video conjunto, identificar el mismo gesto en persona y avatar, anotar ambos frames, FPS de grabación, diferencia y método; repetir al menos cinco veces. Registrar la incertidumbre de un frame y cualquier pérdida visible.

Prueba breve sin cámara: `bash run_mocap.sh --synthetic --seconds 10`. No utilizarla como demostración personal.

## Conservar la animación del Camino A

Desde `Camino_A/`, reemplazar `blender` por la ruta del ejecutable 5.2 (en este equipo `/opt/blender-lts/blender`):

```bash
blender -b robot_humanoide_mocap_ligero.blend --python-exit-code 1 -P bake_mocap_recording.py -- --recording datos/sesion_01.jsonl --fps 30 --output captura_01.blend
blender -b captura_01.blend --python-exit-code 1 -P extract_joint_angles.py -- --output datos/telemetria_01.csv
```

El horneado preserva la fuente, sesión y SHA-256 del registro en `.capture.json` y dentro del blend. Muestrea el último paquete disponible y mantiene la pose durante pérdidas; no inventa movimiento intermedio. Rechaza sesiones mezcladas, orden de frames inválido y retrocesos de reloj. No sobrescribe archivos. Abrir el blend, revisar las poses y guardar las correcciones en otra copia.

## Camino B: datos que hay que aportar

Grabar/procesar el movimiento personal en FreeMoCap y conservar proyecto, videos originales, versión y BVH/FBX exportado. Seguir el README de `Camino_B/` para mapear nombres y calibrar A/T. Los ejes, escala y frame de calibración deben corresponder al archivo real. El fixture incluido no demuestra compatibilidad con una exportación concreta de FreeMoCap.

Grabar 1–2 minutos mostrando fuente, mapa, pose de calibración, avatar animado y CSV. Conservar tiempos medidos de procesamiento y limitaciones observadas. La guía de defensa y el informe comparativo están en ambos paquetes.

## Evidencias para cerrar la práctica

| Evidencia | Estado |
|---|---|
| Código, receptor, avatar, ensayos y paquetes | Preparados y probados |
| Video simultáneo cámara + avatar, 1–2 min | Requiere grabación personal |
| JSONL, blend horneado y métricas de esa sesión | Comandos preparados; requieren la captura |
| Proyecto FreeMoCap y fuente real BVH/FBX | Requiere captura/procesamiento personal |
| Video Camino B, CSV y tiempos reales | Se generan con la fuente personal |
| Defensa y cambios en vivo | Ensayar personalmente con GUIA_DEFENSA.md |

Las métricas sintéticas y estáticas se mantienen separadas de estas evidencias.
