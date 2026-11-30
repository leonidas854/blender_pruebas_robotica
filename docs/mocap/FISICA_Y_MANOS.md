# Manos y física para webcam

La variante `blender/activos/avatar_mocap_fisica.blend` se construye desde el avatar ligero. El archivo original se conserva. `make blender-mocap` abre esta variante y arranca el receptor; `make mocap-webcam` detecta cuerpo y dedos y guarda una sesión local nueva.

## Dedos

El modelo [Hand Landmarker de MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) aporta 21 puntos por mano. Las observaciones se asocian una sola vez a las muñecas de Pose por proximidad en imagen. El espejo de la ventana no modifica esa asociación. Las posiciones del modelo de manos están centradas en la mano: se usan direcciones relativas y un marco de palma, nunca se suman directamente a las coordenadas mundiales del cuerpo.

Se animan la palma y las tres falanges de pulgar, índice, medio, anular y meñique. Los huesos mantienen sus longitudes. La pronación se reparte entre antebrazo y muñeca y la flexión de muñeca se limita a 75 grados. Una mano ausente no genera puntos nuevos y conserva su última articulación; los puntos de Pose por sí solos no se presentan como seguimiento de dedos. Los pesos de la piel de las manos se restringen a una cadena de dedo y su transición a palma/muñeca para evitar arrastres entre dedos vecinos.

El campo opcional `hands` del paquete mantiene compatibilidad con JSONL anteriores. El receptor valida 21 puntos finitos por lado y el tamaño del datagrama. `handedness_score` representa la clasificación izquierda/derecha, no una confianza inventada para cada punto.

Modelo: `hand_landmarker/float16/1`, SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`. Se descarga y valida con `make mocap-models`. La inferencia y los videos permanecen locales.

## Física simplificada

- Torso y cabeza: volúmenes de colisión aproximados para corregir objetivos de muñeca y revisar las trayectorias de codo/antebrazo.
- Brazos entre sí: separación por profundidad y selección de un plano de codo libre. Si no se encuentra una solución válida se retiene el brazo.
- Abrigo, ribetes, bolsillos, cola de bufanda y bolso: huesos secundarios con resortes amortiguados, gravedad, longitud constante, límite angular y subpasos de hasta 1/120 s. Proxies de piernas y torso limitan parte de su penetración.
- Capas del outfit: mangas interiores cubiertas ocultas y máscara reversible de piel bajo prendas comprobadas por rayos. Pieza de pantalón entre perneras para cubrir el espacio que dejaba visible la piel.

La ropa ajustada sigue el rig con conservación de volumen. No se pone todo el personaje en modo ragdoll: eso competiría con el movimiento observado por la cámara. Los resortes necesitan el controlador Python; para exportarlos hay que muestrear y hornear sus resultados.

**Límites:** no es Cloth completo, no hay autocollision de cada pliegue o cada dedo, y los proxies no garantizan cero penetraciones en cualquier pose. No se simula equilibrio ni contacto exacto de los pies con el suelo. En el modo sin caderas, la inclinación del torso sigue siendo aproximada. El coste de captura se debe medir con la cámara y la escena elegidas; añadir física no convierte una entrada de 10 FPS en 30 FPS.

## Validación reproducible

```bash
make test
blender -b blender/activos/avatar_mocap_fisica.blend --python-exit-code 1 \
  -P scripts/mocap/validate_live_physics.py -- \
  --recording /ruta/a/una/sesion/con/manos.jsonl --output-dir /tmp/revision --qa
```

La validación comprueba falanges animadas, retención al perder manos, expulsión de objetivos de contacto, pesos secundarios, tiempos de actualización, valores finitos y renders frontal, lateral y de mano. El QA de malla conserva advertencias heredadas en accesorios pequeños (vértices duplicados, algunas caras degeneradas y UV de área cero), más de cuatro pesos en algunos vértices y UV superpuestas. Se aceptan para esta variante de Blender porque no se exporta a un motor con límite de cuatro pesos ni se hornean nuevas texturas. La revisión global de z-fighting y piezas sueltas se omite al exceder el límite de 300 000 triángulos del comprobador; las imágenes no sustituyen una comprobación exhaustiva de todas las poses.

## Videos de prueba

`.gitignore` excluye los MP4 y los índices `.frames.jsonl` de `capturas/videos/`. Las capturas antiguas de webcam `camara*.mp4` se retiraron del índice de Git con `git rm --cached`, conservando los archivos locales. El video de referencia `captura_persona_01.mp4` ya versionado no se modifica. No se publica ni se hace push como parte de esta revisión; el historial de Git existente no se reescribe.

## Seguimiento con encuadre parcial

Si ambos hombros y la muñeca son observables pero el codo queda fuera del encuadre, Blender resuelve el brazo con las longitudes del rig y el último plano de codo conocido (reposo al iniciar). El panel indica **Codo estimado**. No se modifica la confianza de los landmarks ni se presenta esta aproximación como una medición para ROS2. Sin muñeca observable se retiene el brazo; los dedos pueden seguir articulándose si Hand Landmarker los observa.

La webcam se lee continuamente en un hilo y la inferencia consume únicamente el último fotograma disponible. `skipped_camera_frames` cuenta los descartados; el MP4 conserva los fotogramas procesados con sus marcas reales en `.frames.jsonl`. Los videos de entrada se recorren completos. Este cambio evita acumular retraso de lectura, pero no garantiza una tasa de inferencia concreta.

Después de cambiar código hay que recargar `INICIAR_MOCAP.py` o abrir `make blender-mocap`: detener/iniciar UDP sin recargar Python no actualiza módulos ya importados. Debe haber un único receptor en el puerto 5005; dos ventanas del mismo archivo no comparten la pose.

Los dos detectores procesan el mismo fotograma en paralelo; se espera a ambos antes de asociar las manos. En una comparación local de 45 imágenes, la inferencia secuencial promedió 181,4 ms y la paralela 100,4 ms, con 26 detecciones de mano en cada ejecución (se excluyeron las tres primeras imágenes del promedio). La prueba completa del productor sobre 90 fotogramas conservó 90 poses y 28 fotogramas con dedos; el tiempo medio del productor fue 109,4 ms. Son mediciones de esta máquina y carga, no de latencia extremo a extremo.

Evidencia numérica: `docs/mocap/validation_hands_physics.json`. Los renders de revisión y las copias de seguridad de la sesión quedan en `/tmp/viajero_live_review_20261130/`; no contienen nuevos MP4 versionados.
