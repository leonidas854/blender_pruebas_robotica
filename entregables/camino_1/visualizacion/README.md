# Visualización del personaje y brazos en ROS2

Este suplemento conserva la estructura del proyecto. Desde esta carpeta:

```bash
bash scripts/sistema/run_ros2.sh ros2 launch scripts/ros2/view.launch.py
bash scripts/sistema/run_ros2.sh python3 scripts/ros2/check_topics.py
```

El productor incluido en la carpeta superior envía al puerto 5006. Detener otros puentes antes de abrir este. Para abrir el avatar de generales con el panel actualizado, ejecutar Blender con `-P scripts/mocap/start_live.py`. La guía de docs explica los comandos make del repositorio completo. El archivo de validación identifica explícitamente la prueba sintética de ROS2.
