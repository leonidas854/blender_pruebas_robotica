# Camino B - flujo industrial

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
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b robot_humanoide_base.blend --python-exit-code 1 -P retarget_industrial.py -- --source CAPTURA_REAL.bvh --map MAPA_REAL.json --calibration-frame 1 --axis-forward Y --axis-up Z --scale 1 --provenance FreeMoCap_VERSION_FECHA --output captura_personal_retargeting.blend
```

Los ejes/unidades deben corresponder a la fuente. Y/Z y escala 1 describen el BVH nativo de ensayo, no toda exportación. El algoritmo alinea además el marco corporal de calibración. Root motion queda desactivado salvo `--root-motion`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b captura_personal_retargeting.blend --python-exit-code 1 -P extract_joint_angles.py -- --output datos/joint_telemetry_personal.csv
```

## Repetir exactamente la prueba incluida

Usar `--source datos/source_SYNTHETIC_NOT_FREEMOCAP.bvh --map bone_map_viajero.json --calibration-frame 1 --provenance synthetic_fixture_NOT_FreeMoCap` y una salida nueva. El exportador de CSV exige hombros, codos, muslos y piernas del rig Viajero.

El texto INICIAR_MOCAP que puede aparecer en la copia base pertenece al flujo A y no se usa aquí. Trabajar con el importador B desde terminal. No se requiere instalar sockets ni MediaPipe dentro de Blender.
