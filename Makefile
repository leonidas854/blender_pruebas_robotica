SHELL := /bin/bash
.DEFAULT_GOAL := help

# ─── Herramientas y entorno ────────────────────────────────────────────────────
PYTHON       ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else command -v python3; fi)
BLENDER      ?= $(shell if [ -x /opt/blender-lts/blender ]; then echo /opt/blender-lts/blender; else command -v blender; fi)
BLENDER_GPU  := bash scripts/sistema/run_blender.sh
PYTHONPATH   := $(CURDIR)/src:$(CURDIR)/scripts
export PYTHONPATH

# ─── Escenas Blender principales ───────────────────────────────────────────────
BLEND_MOCAP_LIGERO := blender/activos/avatar_mocap_ligero.blend
BLEND_MOCAP_FISICA := blender/activos/avatar_mocap_fisica.blend
BLEND_MOCAP_EXPRESIVO := blender/activos/avatar_mocap_expresivo.blend
BLEND_MOCAP        := blender/activos/avatar_mocap.blend
BLEND_RETARGET     := blender/activos/avatar_retargeting.blend
BLEND_V2           := blender/activos/viajero_v2_esculpido.blend
BLEND_V1           := blender/activos/viajero_v1_final.blend

# ─── Parámetros configurables para Mocap y Retargeting ─────────────────────────
PORT        ?= 5005
ROS_PORT    ?= 5006
RIG         ?= RIG_Viajero
CAM         ?= 0
SECONDS     ?= 90
MIN_CUTOFF  ?= 1.5
BETA        ?= 1.0
VIDEO       ?= capturas/videos/captura_persona_01.mp4
SESSION_ID  := $(shell date +%Y%m%d_%H%M%S_%N)
RECORDING   ?= capturas/datos/$(SESSION_ID)/landmarks.jsonl
CAM_OUT     ?= capturas/videos/$(SESSION_ID)/camara.mp4
SAMPLE_OUT  ?= capturas/datos/$(SESSION_ID)/jointstate.json
REPORT_OUT  ?= capturas/datos/$(SESSION_ID)/metrics.json
PREVIEW_FLAGS ?=
OUT_BLEND   ?= blender/activos/captura_horneada_01.blend
FBX_SOURCE  ?= capturas/fbx/captura_rokoko_01.fbx
BVH_SOURCE  ?= capturas/bvh/source_SYNTHETIC_NOT_FREEMOCAP.bvh
MAP         ?= src/mocap/bone_map_rokoko.json
CAL_FRAME   ?= 1
SCALE       ?= 1.0
PROVENANCE  ?= captura_real_local
OUT_CSV     ?= capturas/datos/joint_telemetry_personal.csv

.PHONY: help check-env setup-venv test test-blender tree \
        blender-mocap blender-mocap-full blender-retarget blender-v2 blender-v1 \
        mocap-synthetic mocap-webcam mocap-video mocap-bake mocap-ros-bridge \
        retarget-fbx retarget-bvh extract-telemetry \
        validate-v1 validate-v1-exports validate-v2 reports presentation demo-video package-entregables verify-entregables zip-entregables clean

help: ## Mostrar esta ayuda con todos los comandos disponibles
	@echo "================================================================================"
	@echo "  Proyecto: Gemelo Digital & Mocap ROS 2 (Viajero entre Épocas)"
	@echo "================================================================================"
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'
	@echo ""
	@echo "  Variables útiles: CAM=$(CAM) SECONDS=$(SECONDS) VIDEO=... FBX_SOURCE=... MAP=..."
	@echo "================================================================================"

check-env: ## Verificar Python, MediaPipe, OpenCV, ReportLab, PyMuPDF, python-pptx, Blender y GPU NVIDIA
	@echo "[*] Python: $(PYTHON)"
	@$(PYTHON) -c "import sys, cv2, mediapipe, numpy, reportlab, pymupdf, pptx, PIL; print('[+] Deps Python OK:', sys.version.split()[0], '| mediapipe', mediapipe.__version__, '| cv2', cv2.__version__)"
	@echo "[*] Blender: $(BLENDER)"
	@$(BLENDER) --version | head -n 2
	@command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi --query-gpu=name,driver_version --format=csv,noheader || echo "[!] nvidia-smi no detectado"
	@bash scripts/sistema/run_ros2.sh ros2 --help >/dev/null 2>&1 && echo "[+] ROS 2 OK (local o ros2dev)" || echo "[!] ROS 2 no disponible (opcional para Camino 1 RViz)"

setup-venv: ## Crear entorno virtual .venv e instalar dependencias de config/
	@if command -v uv >/dev/null 2>&1; then \
		[ -d .venv ] || uv venv .venv --python 3.11; \
		uv pip install --python .venv/bin/python -r config/requirements-mocap.txt -r config/requirements-report.txt; \
	else \
		python3 -m venv .venv; \
		.venv/bin/python -m pip install --upgrade pip; \
		.venv/bin/python -m pip install -r config/requirements-mocap.txt -r config/requirements-report.txt; \
	fi

test: ## Ejecutar pruebas unitarias Python de Mocap (Camino 1 + protocolo UDP)
	$(PYTHON) -m unittest discover -s tests -p 'test_mocap*.py' -v

test-blender: $(BLEND_MOCAP_EXPRESIVO) ## Ejecutar pruebas headless en Blender (modal UDP, grabación y retargeting Camino 2)
	mkdir -p tmp/mocap
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_modal_headless.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_recording_blender.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_RETARGET) -P scripts/mocap/test_retarget_rokoko.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_live_view.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_contact_blender.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_upper_body_blender.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_LIGERO) -P scripts/mocap/test_finger_retarget_blender.py
	$(BLENDER) -b --python-exit-code 1 $(BLEND_MOCAP_EXPRESIVO) -P scripts/mocap/test_expressive_blender.py

tree: ## Mostrar vista rápida de carpetas principales y archivos .blend
	@find blender capturas src scripts docs media entregables -maxdepth 2 -not -path '*/__pycache__*' | sort

blender-mocap: $(BLEND_MOCAP_EXPRESIVO) ## Abrir avatar optimizado con expresiones, ropa y contacto suave
	$(BLENDER_GPU) $(BLEND_MOCAP_EXPRESIVO) -P scripts/mocap/start_live.py

$(BLEND_MOCAP_EXPRESIVO): $(BLEND_MOCAP_FISICA) $(wildcard scripts/mocap/*avatar.py) scripts/mocap/reconstruct_reference_face.py
	$(PYTHON) scripts/mocap/build_reference_avatar.py --blender "$(BLENDER)" --source "$(BLEND_MOCAP_FISICA)" --output "$@"

$(BLEND_MOCAP_FISICA):
	$(BLENDER) -b $(BLEND_MOCAP_LIGERO) --python-exit-code 1 -P scripts/mocap/prepare_live_physics.py -- --output "$@"

.PHONY: mocap-models
mocap-models: ## Descargar/verificar modelo oficial de 21 puntos por mano
	$(PYTHON) scripts/mocap/download_hand_model.py

blender-mocap-full: ## Abrir avatar completo detallado en Blender con GPU RTX 4070
	$(BLENDER_GPU) $(BLEND_MOCAP)

blender-retarget: ## Abrir escena de retargeting Camino 2 en Blender
	$(BLENDER_GPU) $(BLEND_RETARGET)

blender-v2: ## Abrir escultura artística Viajero v2 en Blender
	$(BLENDER_GPU) $(BLEND_V2)

blender-v1: ## Abrir personaje original Viajero v1 en Blender
	$(BLENDER_GPU) $(BLEND_V1)

mocap-synthetic: ## Enviar stream UDP sintético de prueba (10 s) hacia Blender
	$(PYTHON) src/camino_1/mocap_producer.py --synthetic --seconds 10 --port $(PORT) --ros-port $(ROS_PORT)

.PHONY: mocap-contact-test
mocap-contact-test: ## Demostración sintética de manos al pecho en Blender y ROS2 (16 s, sin cámara)
	$(PYTHON) src/camino_1/mocap_producer.py --synthetic --exercise chest --seconds 16 --port $(PORT) --ros-port $(ROS_PORT)

mocap-webcam: mocap-models ## Captura en vivo desde webcam (CAM=0, SECONDS=90) hacia Blender + registro JSONL
	$(PYTHON) src/camino_1/mocap_producer.py --camera $(CAM) --seconds $(SECONDS) --port $(PORT) --ros-port $(ROS_PORT) \
		--min-cutoff $(MIN_CUTOFF) --beta $(BETA) \
		--record "$(RECORDING)" --camera-output "$(CAM_OUT)" --sample "$(SAMPLE_OUT)" --report "$(REPORT_OUT)" $(PREVIEW_FLAGS)

mocap-video: mocap-models ## Procesar video pregrabado (VIDEO=...) hacia Blender UDP
	$(PYTHON) src/camino_1/mocap_producer.py --video "$(VIDEO)" --port $(PORT) --ros-port $(ROS_PORT) \
		--min-cutoff $(MIN_CUTOFF) --beta $(BETA)

mocap-bake: ## Hornear archivo JSONL (RECORDING=...) sobre avatar ligero (OUT_BLEND=...)
	$(BLENDER) -b $(BLEND_MOCAP_LIGERO) --python-exit-code 1 -P src/camino_1/bake_mocap_recording.py -- \
		--recording "$(RECORDING)" --fps 30 --rig $(RIG) --output "$(OUT_BLEND)"

mocap-ros-bridge: ## Iniciar puente UDP 5006 -> JointState JSONL (o BRIDGE_FLAGS=--ros para ROS 2)
	$(PYTHON) src/camino_1/ros2_bridge.py --port $(ROS_PORT) $(BRIDGE_FLAGS) --output capturas/datos/$(SESSION_ID)/joint_states_bridge.jsonl

.PHONY: ros2-view ros2-check ros2-test
ros2-view: ## Mostrar brazos articulados en RViz + puente ROS2 real (detener primero puente JSON)
	bash scripts/sistema/run_ros2.sh ros2 launch "$(CURDIR)/scripts/ros2/view.launch.py" port:=$(ROS_PORT) $(ROS_FLAGS)

ros2-check: ## Verificar mensajes reales /joint_states y transformaciones /tf (con ros2-view abierto)
	bash scripts/sistema/run_ros2.sh python3 "$(CURDIR)/scripts/ros2/check_topics.py"

ros2-test: ## Prueba ROS2 automática con movimiento sintético y detección de pérdida de señal
	$(PYTHON) scripts/ros2/test_pipeline.py

retarget-fbx: ## Retargeting Camino 2 desde FBX (FBX_SOURCE=..., MAP=..., CAL_FRAME=1)
	$(BLENDER) -b $(BLEND_MOCAP) --python-exit-code 1 -P src/camino_2/retarget_industrial.py -- \
		--source "$(FBX_SOURCE)" --map "$(MAP)" --calibration-frame $(CAL_FRAME) --scale $(SCALE) \
		--align-rest-directions --overwrite --provenance "$(PROVENANCE)" --output "$(OUT_BLEND)"

retarget-bvh: ## Retargeting Camino 2 desde BVH (BVH_SOURCE=..., MAP=..., CAL_FRAME=1)
	$(BLENDER) -b $(BLEND_MOCAP) --python-exit-code 1 -P src/camino_2/retarget_industrial.py -- \
		--source "$(BVH_SOURCE)" --map "$(MAP)" --calibration-frame $(CAL_FRAME) --scale $(SCALE) \
		--axis-forward Y --axis-up Z --provenance "$(PROVENANCE)" --output "$(OUT_BLEND)"

extract-telemetry: ## Extraer CSV de telemetría articular ROS 2 desde BLEND_RETARGET (o OUT_BLEND=...)
	$(BLENDER) -b "$(BLEND_RETARGET)" --python-exit-code 1 -P src/camino_2/extract_joint_angles.py -- \
		--rig $(RIG) --output "$(OUT_CSV)"

validate-v2: ## Validar escena escultórica Viajero v2 en Blender headless
	$(BLENDER) -b --python-exit-code 1 -P scripts/viajero_v2/validate_viajero_v2.py

validate-v1: ## Validar escena Viajero v1 en Blender headless
	$(BLENDER) -b --python-exit-code 1 -P scripts/viajero_v1/validate_viajero.py

validate-v1-exports: ## Validar reimportación de exportaciones GLB/FBX de Viajero v1
	$(BLENDER) -b --python-exit-code 1 -P scripts/viajero_v1/validate_exports_viajero.py

reports: ## Regenerar gráficos y PDFs técnicos (Informe_Camino_A, reporte_herramienta, Guia_de_Defensa)
	$(PYTHON) scripts/reportes/build_mocap_reports.py

presentation: ## Regenerar presentación oral de defensa (PPTX + PDF) en entregables/generales/
	$(PYTHON) scripts/reportes/build_presentation.py

demo-video: ## Regenerar video demostrativo split-screen MP4 en entregables/generales/
	$(PYTHON) scripts/reportes/build_demo_video.py

package-entregables: ## Construir y actualizar carpeta entregables/ según docs/consigna/entregables.pdf
	$(PYTHON) scripts/reportes/package_entregables.py

verify-entregables: ## Verificar integridad SHA-256 y checklist de entregables obligatorios
	$(PYTHON) scripts/reportes/package_entregables.py --verify

zip-entregables: ## Empaquetar entregables/ en entregables_entrega_ing.zip y verificar integridad
	$(PYTHON) scripts/reportes/package_entregables.py --zip entregables_entrega_ing.zip

clean: ## Limpiar temporales (tmp/, __pycache__, *.pyc, *.blend1) sin tocar blender/ ni entregables/
	rm -rf tmp
	find . -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} +
	find . -type f \( -name "*.pyc" -o -name "*.blend1" -o -name "*.blend2" \) -not -path "./.venv/*" -delete
	@echo "[+] Temporales limpiados."
