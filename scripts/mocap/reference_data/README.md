# Superficie del boceto aprobado

`concept_face.json` contiene landmarks estimados exclusivamente en el boceto aprobado, recortado en [870,60,1045,250] y escalado a 700×760. No contiene fotografías personales. La profundidad monocular y el cráneo posterior son aproximaciones, no medidas fotogramétricas.

La conectividad y coordenadas canónicas proceden de [MediaPipe canonical_face_model.obj](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/modules/face_geometry/data/canonical_face_model.obj), bajo Apache-2.0 (LICENSE.mediapipe). Copyright The MediaPipe Authors. Las coordenadas finales, aperturas de ojos/boca, cráneo, cuello y expresiones se adaptan mediante reconstruct_reference_face.py.

`qa_initial_layers.json` documenta las posiciones iniciales de adornos que se asientan durante el refinamiento. El resultado final necesita su propia revisión; este archivo no certifica la escena nueva.
