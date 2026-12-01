# Mano al pecho y recuperación del seguimiento

Actualización del 30 de noviembre de 2026. Se modificó el retargeting y la visualización; las mallas, los pesos y los archivos maestros se conservan.

## Qué fallaba

- El URDF y la salida JointState tenían solo dos ejes de hombro: faltaba el giro que cambia el plano de flexión del codo. En la captura `20261130_022039_542957148`, el error de representación de la dirección del antebrazo tenía mediana de 20,2° y percentil 95 de 77,0°, comparado con los mismos landmarks detectados.
- Blender copiaba direcciones de segmentos. Las proporciones de antebrazo del avatar son diferentes de las humanas; en el ejercicio analítico de contacto, la muñeca quedaba 9,1 cm fuera del objetivo corporal.
- Corregir solo la muñeca todavía metía la mano dentro del chaleco. Había que respetar también el volumen del torso vestido.
- No había un límite de salto por actualización, y el filtro de captura con beta=0.03 respondía poco a los movimientos rápidos.

## Qué cambia

**Blender:** resolución de la posición de muñeca en relación con el torso y de los dos segmentos del brazo, respetando longitudes del rig. El codo conserva el plano observado. Para la zona frontal del torso se consulta una envolvente de cuerpo, camisa, chaleco y abrigo en reposo y se reserva 4,5 cm para la mano. Ese ajuste no es un detector general de colisiones: quedan fuera, entre otros, manos entre sí, prendas sueltas y posiciones detrás del cuerpo.

**ROS2:** ocho articulaciones, con `left_shoulder_twist` y `right_shoulder_twist`. La cinemática representa la dirección del antebrazo observada. El giro se conserva cuando el brazo está casi recto, porque entonces su plano no es observable. Esta versión sigue siendo el modelo didáctico de brazos; no añade piernas ni control físico.

**Estabilidad:** se descartan longitudes de segmentos incoherentes antes de introducirlas al One Euro Filter. Una muñeca oculta retiene toda la cadena de ese brazo. Blender interpola los objetivos en sus ticks y limita la velocidad a 10 rad/s en extremidades y 4 rad/s en torso/cabeza; ROS2 limita las articulaciones a 8 rad/s. La recuperación tras oclusión es gradual. En captura, los valores por defecto son min_cutoff=1.5 y beta=1.0. Las protecciones añaden algo de retraso frente a un salto abrupto deliberadamente.

No se reduce el umbral de confianza para simular un seguimiento que no existe. Si la mano queda totalmente oculta, la información de una sola webcam no basta para conocer su posición. El panel señala la retención.

## Prueba reproducible

1. En Blender, volver a ejecutar `INICIAR_MOCAP.py`. Esta operación recarga también los módulos de cálculo. Abrir **N → Mocap**, encuadrar e iniciar UDP.
2. Detener la versión anterior de ROS2 con Ctrl+C y ejecutar `make ros2-view`. El URDF se carga al iniciar; una ventana antigua conserva el modelo de seis articulaciones.
3. Con la webcam detenida, ejecutar `make mocap-contact-test`. Durante 16 segundos se envía un gesto analítico de ambas manos hacia el pecho, identificado como `synthetic_fixture_chest`.
4. Volver a `make mocap-webcam` y ensayar una mano al pecho, la otra y movimientos progresivamente más rápidos, con cabeza, caderas y pies visibles. Observar los mensajes de retención antes de atribuir un brazo quieto a un fallo de ROS2.

Para verificar automáticamente: `make test`, `make test-blender`, `make ros2-test`.

## Evidencia

- [Antes del ajuste](charts/contact_before.png): las manos quedan ocultas dentro del cuerpo.
- [Después del ajuste](charts/contact_after.png): gesto controlado delante del pecho vestido. Es una pose sintética para comprobar la geometría, no una nueva captura personal.
- [Prueba Blender](validation_contact_blender.json): posición lateral/vertical de las muñecas, margen frontal, límite del primer salto, longitudes conservadas y malla finita.
- [Reproducción de tu captura](validation_contact_replay.json): 888 paquetes, 1742 ticks simulados de 30 Hz; máximo aproximado de 19,10° por tick, seis comprobaciones de malla finita. En 496 ticks se retuvo al menos un brazo por falta de observación. Esa captura no activó el ajuste frontal; la prueba de contacto se realiza por separado con el fixture.
- [Comparación de cinemática ROS2](validation_contact_ros_mapping.json): 1333 muestras observables; el eje nuevo elimina el error de representación del plano del antebrazo, antes del suavizado. No mide el error de MediaPipe respecto al cuerpo real.
- [Integración ROS2](validation_ros2_live.json): mensajes reales, movimiento bilateral de codos/giro axial, límites, ocho transformaciones y detección de fin de señal.

La malla finita y las longitudes constantes no certifican ausencia de toda penetración ni calidad artística de todos los gestos. Falta una nueva captura personal para evaluar el resultado visible con esta versión.
