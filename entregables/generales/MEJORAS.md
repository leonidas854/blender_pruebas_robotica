# Viajero: rostro, webcam y entrega privada

Actualización local del 30 de noviembre de 2026. No se subieron fotografías ni videos.

## Archivos para usar

- `make blender-mocap`: abre `blender/activos/avatar_mocap_expresivo.blend` mediante el lanzador NVIDIA y arranca el receptor.
- En otra terminal, `make mocap-webcam`: cuerpo, 21 puntos por mano y rostro. El panel muestra manos, cara y backend de inferencia.
- `blender/activos/viajero_refinado_detalle.blend`: copia con Multires de tres niveles sólo en la cara, para continuar esculpiendo. La versión para webcam mantiene menos geometría.
- `make retarget-fbx FBX_SOURCE=capturas/fbx/captura_rokoko_01.fbx`: Camino 2. También se entrega `captura_rokoko_02.fbx`.

## Qué cambió en el modelo

La cara se reconstruyó con la conectividad facial canónica de MediaPipe y puntos estimados en el **boceto aprobado**, con ajuste de profundidad, simetría y volumen. Se reemplazaron nariz, mejillas, labios y mandíbula, se cerró el cráneo posterior y se añadió volumen a cuello y orejas. Se conservaron vestuario, gafas y accesorios del personaje. Hay materiales procedurales de relieve fino, sin fotografías personales proyectadas.

Esto **no es fotogrametría**: el boceto no contiene mediciones multivista del objeto. La profundidad posterior es inferida. El resultado mejora el volumen facial, pero conserva un acabado estilizado; no constituye una réplica fotorrealista ni certifica semejanza exacta con el dibujo. El peinado conserva mechones de la malla original; no es un sistema de cabellos individuales.

La captura transmite 15 expresiones (mandíbula, sonrisa, comisuras, labios, parpadeo, cejas y entrecerrado) y orientación de cabeza. Al perder la cara vuelve suavemente a neutral. La malla antigua del cuerpo no se recalcula para expresar la cara cuando existe la superficie facial nueva.

Se articulan seis zonas de cabello con raíces sujetas y resortes amortiguados. Ropa, bufanda y bolso usan física simplificada. El contacto SOFT corrige el objetivo de muñeca y conserva movimiento aun cuando no encuentra una pose perfectamente libre. OFF permite desactivar esa corrección. No hay colisión exacta de cada falange, tela continua ni garantías de ausencia de penetración en cualquier gesto.

## Rendimiento medido y sus límites

Ensayo headless con cuatro hilos, 40 poses sintéticas, descartando las cinco primeras:

| Medida | Activo físico previo | Activo refinado |
|---|---:|---:|
| Triángulos base (incluidos objetos ocultos) | 367 960 | 231 440 |
| Aplicación del retarget | 8,58 ms | 5,62 ms |
| Actualización de escena | 47,99 ms | 27,48 ms |

Las cifras son coste de CPU en ese ensayo, **no FPS garantizados de ventana ni latencia extremo a extremo**. Se redujeron objetos y detalles costosos de accesorios sin subdividir el cuerpo completo. No todos los cálculos de Blender se ejecutan en la GPU.

El visor abierto también confirmó `NVIDIA GeForce RTX 4070 Laptop GPU/PCIe/SSE2`. La inferencia GPU se comprobó en la RTX 4070. En el mismo clip local de 60 frames, con cuerpo, manos y cara, dio 45,81 ms estables por frame frente a 46,47 ms en CPU: no se observó una ventaja grande. El modo auto intenta GPU y vuelve a CPU con diagnóstico si falla. `PREVIEW_FLAGS=--no-face` permite reducir carga cuando no se necesitan expresiones; `--no-hands` desactiva manos. `--delegate cpu` fuerza CPU.

## Verificación

- 38 pruebas unitarias Python pasan (`make test`).
- Pruebas Blender de torso parcialmente visible, dedos, contacto de pecho y expresiones pasan.
- 15 expresiones con geometría no nula; pérdida de rostro retorna a neutral.
- Seis zonas de pelo responden al movimiento, mantienen longitudes y valores finitos.
- Cuatro objetivos junto a la cabeza: sin brazo retenido; error de muñeca menor que 0,035 m. En la zona posterior se observó aproximadamente 0,025 m por la protección de contacto.
- `asset_qa.json`: cero errores en el perfil render, incluidos chequeos de caras coplanares y piezas sueltas; revisión frontal, lateral, expresión, partes y alambre en `review/`.

Se aceptan advertencias heredadas de UV superpuestas, UV degeneradas y pequeños vértices duplicados en accesorios porque usan materiales procedurales y esta variante no se utiliza para hornear un atlas único. También quedan pesos con más de cuatro influencias, admitidos por Blender. Hay además caras internas opuestas en cejas/capas y piezas completamente contenidas: se conservan para mantener las deformaciones y accesorios; no produjeron parpadeo visible en la revisión. El cuello usa coordenadas procedurales sin UV; un atlas de exportación requiere desplegarlo. Los bordes abiertos corresponden a ojos, boca, piel oculta y prendas; no es una malla de impresión 3D. Las superficies internas de ojos y boca son intencionales. El QA neutral no sustituye revisar cada pose extrema.

## Privacidad y Rokoko

La decisión inicial de retirar fotos se actualizó por autorización del usuario: las fotos originales de `referencias/fotografias_originales/`, el archivo `privado_local/` y los informes históricos se publican para revisión del ingeniero. Se recuperan las fotos de frente/perfil y la demostración oficial en `entregables/generales/`. El maestro conserva sus referencias originales; las variantes expresiva y de escultura siguen sin fotografías incrustadas. Los MP4 de pruebas permanecen excluidos.

Los dos FBX contienen `Title: Rokoko FBX Export` y `Author: Rokoko`. Se corrigió su atribución anterior y se renombraron sin modificar bytes. Sus SHA-256 figuran en `docs/mocap/validation_camino2_rokoko.json`. Se entregan los FBX originales de Rokoko, las escenas de retargeting y la telemetría. No se infiere si se capturaron con video, traje o guantes. Las curvas comparadas no son una prueba sincronizada de exactitud entre sistemas. FreeMoCap no se usó en estas capturas.

## Reconstrucción y fuentes

`scripts/mocap/build_reference_avatar.py` reproduce optimización, capas, cabello, cara y acabado desde el activo físico. `prepare_sculpt_detail.py` prepara la copia de escultura. Las referencias y licencias de la topología facial están en `scripts/mocap/reference_data/README.md` y `LICENSE.mediapipe`.
