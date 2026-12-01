"""Ejecutar desde Blender > Scripting, o con --python. Panel N > Mocap."""
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import bpy
from mathutils import Vector, Euler, Matrix
import math
HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'mocap').is_dir() else HERE.parents[1]
SRC_DIR=HERE if (HERE/'mocap').is_dir() else ROOT/'src'
if str(SRC_DIR) not in sys.path:sys.path.insert(0,str(SRC_DIR))
# INICIAR_MOCAP.py puede ejecutarse de nuevo en la misma ventana. Recargar
# también los módulos de cálculo, después de detener el receptor anterior.
if __name__=='__main__':
    import importlib
    old=getattr(bpy.types,'MOCAP_OT_start',None)
    if old and old._active:old.stop(bpy.context)
    for name in ('mocap.stability','mocap.core','mocap.face','mocap.face_retarget','mocap.hands','mocap.hand_retarget','mocap.physics','mocap.live_physics','mocap.diagnostics','mocap.blender_adapter'):
        importlib.reload(importlib.import_module(name))
from mocap.core import Receiver
from mocap.blender_adapter import Retargeter
from mocap.diagnostics import tracking_quality, read_status


def prepare_view(context, mode='MATERIAL'):
    """Encuadra el rig, sin usar cámaras/luces para calcular el tamaño de vista."""
    rig=bpy.data.objects.get(context.scene.mocap_rig)
    if rig is None or rig.type!='ARMATURE':raise ValueError('Rig no encontrado')
    rig.hide_set(False)
    rig.show_in_front=True
    rig.data.display_type='OCTAHEDRAL'
    for obj in context.selected_objects:obj.select_set(False)
    rig.select_set(True);context.view_layer.objects.active=rig
    points=[rig.matrix_world @ p for b in rig.pose.bones for p in (b.head,b.tail)]
    low=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    # WORKBENCH no ofrece MATERIAL en el enum del viewport.
    if mode=='RENDERED' or context.scene.render.engine=='BLENDER_WORKBENCH':
        context.scene.render.engine='BLENDER_EEVEE'
    for area in context.screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        space.shading.type='RENDERED' if mode=='RENDERED' else 'MATERIAL'
        space.shading.use_scene_lights=False
        space.shading.use_scene_world=False
        space.overlay.show_overlays=mode=='SKELETON'
        space.overlay.show_extras=False
        space.overlay.show_relationship_lines=False
        space.overlay.show_floor=False
        space.overlay.show_axis_x=False;space.overlay.show_axis_y=False
        space.overlay.show_cursor=False
        space.overlay.show_bones=mode=='SKELETON'
        space.overlay.show_text=True
        space.show_region_ui=True
        space.region_3d.view_perspective='ORTHO'
        space.region_3d.view_rotation=Euler((math.pi/2,0,0)).to_quaternion()
        space.region_3d.view_location=(low+high)/2
        space.region_3d.view_distance=max(2.8,(high-low).length*1.5)
        if hasattr(context.scene,'eevee'):context.scene.eevee.taa_samples=16
        area.tag_redraw()


class MOCAP_OT_view(bpy.types.Operator):
    bl_idname='mocap.view'
    bl_label='Encuadrar personaje'
    mode:bpy.props.EnumProperty(items=[('MATERIAL','Materiales','Vista iluminada de materiales'),
        ('SKELETON','Esqueleto','Huesos visibles a través del personaje'),
        ('RENDERED','Render EEVEE','Luces y materiales de la escena')])
    def execute(self,context):
        try:prepare_view(context,self.mode)
        except ValueError as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        return {'FINISHED'}

class MOCAP_OT_start(bpy.types.Operator):
    bl_idname='mocap.start'
    bl_label='Iniciar UDP'
    _active=None
    _generation=0

    def execute(self,context):
        if getattr(context.screen,'is_animation_playing',False):
            self.report({'ERROR'},'Detener reproducción antes de iniciar captura');return {'CANCELLED'}
        if MOCAP_OT_start._active:
            self.report({'WARNING'},'Ya existe un receptor');return {'CANCELLED'}
        rig=bpy.data.objects.get(context.scene.mocap_rig)
        if rig is None or rig.type!='ARMATURE':
            self.report({'ERROR'},'Rig no encontrado');return {'CANCELLED'}
        try:
            rig['mocap_contact_mode']=context.scene.mocap_contact_mode
            retarget=Retargeter(rig,smoothing=True)
            receiver=Receiver(context.scene.mocap_port)
        except (OSError,ValueError) as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        previous_action=rig.animation_data.action if rig.animation_data else None
        previous_slot=rig.animation_data.action_slot if rig.animation_data else None
        previous_pose={b.name:(b.rotation_mode,b.matrix_basis.copy()) for b in rig.pose.bones}
        previous_nla=rig.animation_data.use_nla if rig.animation_data else True
        rig.animation_data_create();rig.animation_data.action=None
        rig.animation_data.use_nla=False
        # Las zonas inicialmente ocultas empiezan en reposo; no heredan una
        # pose de otra animación. stop() restaura la pose guardada arriba.
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        timer=context.window_manager.event_timer_add(1/30,window=context.window)
        MOCAP_OT_start._generation+=1;self._token=MOCAP_OT_start._generation
        MOCAP_OT_start._active=SimpleNamespace(receiver=receiver,retarget=retarget,timer=timer,
            previous_action=previous_action,previous_slot=previous_slot,previous_pose=previous_pose,previous_nla=previous_nla,
            last_ms=0.,last_count=0,token=self._token,events=0,timer_events=0,last_tick=0.,
            packet=None,quality=None,started=time.monotonic(),bridge=None,bridge_check=0.,last_redraw=0.)
        context.window_manager.modal_handler_add(self)
        context.scene.mocap_status='Esperando UDP'
        return {'RUNNING_MODAL'}

    def modal(self,context,event):
        run=MOCAP_OT_start._active
        if run is None or run.token!=self._token:return {'CANCELLED'}
        run.events+=1
        if event.type=='ESC':self.cancel(context);return {'CANCELLED'}
        if event.type!='TIMER':return {'PASS_THROUGH'}
        run.timer_events+=1
        # Blender 5.2 Event no expone event.timer. Limitar frecuencia si otros
        # operadores también generan TIMER, sin depender de una API inexistente.
        now=time.monotonic()
        if now-run.last_tick<1/35:return {'PASS_THROUGH'}
        dt=1/30 if not run.last_tick else now-run.last_tick
        run.last_tick=now
        start=time.perf_counter()
        try:
            packet=run.receiver.poll()
            if packet:
                run.packet=packet;run.quality=tracking_quality(packet)
            if packet:run.last_count=run.retarget.apply(packet,dt=dt)
            elif not run.receiver.stale:run.retarget.advance(dt)
            run.last_ms=(time.perf_counter()-start)*1000
            state='STALE: pose retenida' if run.receiver.stale else ('RECIBIENDO' if run.quality and run.quality['state']=='OK' else 'PARCIAL / SIN POSE')
            context.scene.mocap_status=f'{state} | {run.last_count} huesos | tick {run.last_ms:.1f} ms | rechazados {run.receiver.stats["rejected"]}'
            if now-run.bridge_check>.5:
                run.bridge=read_status(bpy.path.abspath(context.scene.mocap_bridge_status))
                run.bridge_check=now
        except Exception as exc:
            self.report({'ERROR'},str(exc));self.cancel(context)
            context.scene.mocap_status='ERROR: '+str(exc)
            return {'CANCELLED'}
        if not run.receiver.stale or now-run.last_redraw>.5:
            for area in context.screen.areas:
                if area.type=='VIEW_3D':area.tag_redraw()
            run.last_redraw=now
        return {'RUNNING_MODAL'}

    def cancel(self,context):
        run=MOCAP_OT_start._active
        if run and run.token==self._token:self.stop(context)

    @staticmethod
    def stop(context):
        run=MOCAP_OT_start._active
        if run is None:return
        run.receiver.close();context.window_manager.event_timer_remove(run.timer)
        MOCAP_OT_start._active=None
        run.retarget.face.restore()
        run.retarget.rig.animation_data.action=run.previous_action
        if run.previous_slot:run.retarget.rig.animation_data.action_slot=run.previous_slot
        run.retarget.rig.animation_data.use_nla=run.previous_nla
        for bone in run.retarget.rig.pose.bones:
            mode,matrix=run.previous_pose[bone.name];bone.rotation_mode=mode;bone.matrix_basis=matrix
        context.view_layer.update() if hasattr(context,'view_layer') else None
        context.scene.mocap_status='Detenido; acción anterior restaurada'

class MOCAP_OT_stop(bpy.types.Operator):
    bl_idname='mocap.stop'
    bl_label='Detener UDP'
    def execute(self,context):
        MOCAP_OT_start.stop(context)
        return {'FINISHED'}

class MOCAP_PT_panel(bpy.types.Panel):
    bl_label='Viajero / captura local'
    bl_idname='MOCAP_PT_panel'
    bl_space_type='VIEW_3D';bl_region_type='UI';bl_category='Mocap'
    def draw(self,context):
        col=self.layout.column()
        col.label(text='1. Ver personaje',icon='HIDE_OFF')
        for mode,label,icon in [('MATERIAL','Materiales / encuadrar','MATERIAL'),('SKELETON','Esqueleto superpuesto','ARMATURE_DATA'),('RENDERED','Render en vivo (EEVEE)','SHADING_RENDERED')]:
            col.operator('mocap.view',text=label,icon=icon).mode=mode
        col.separator();col.label(text='2. Captura',icon='CAMERA_DATA')
        col.prop(context.scene,'mocap_rig');col.prop(context.scene,'mocap_port')
        col.prop(context.scene,'mocap_contact_mode')
        row=col.row(align=True);row.operator('mocap.start');row.operator('mocap.stop')
        run=MOCAP_OT_start._active
        box=col.box()
        if run:
            box.label(text='STALE: pose retenida' if run.receiver.stale else 'UDP recibido',icon='ERROR' if run.receiver.stale else 'CHECKMARK')
            box.label(text=f'{run.last_count} huesos | actualización {run.last_ms:.1f} ms')
            if run.retarget.held_arms:
                box.label(text='Brazo retenido: '+', '.join(run.retarget.held_arms),icon='ERROR')
            if run.retarget.estimated_arms:
                box.label(text='Codo estimado: '+', '.join(run.retarget.estimated_arms),icon='INFO')
            box.label(text='Dedos observados: '+(', '.join(run.retarget.tracked_hands) or 'ninguno'))
            box.label(text='Expresiones: '+('recibiendo' if run.retarget.face.observed else 'sin rostro'))
            box.label(text='Física en vivo: colisiones + resortes')
            if run.retarget.physics.contacts:
                box.label(text='Contacto: '+', '.join(sorted(set(run.retarget.physics.contacts))))
            if run.retarget.limited:box.label(text='Suavizando movimiento rápido')
            if run.retarget.contact_adjusted:box.label(text='Mano ajustada al torso: '+', '.join(run.retarget.contact_adjusted))
            box.label(text=f"Paquetes {run.receiver.stats['received']} | rechazados {run.receiver.stats['rejected']}")
            if run.packet:
                box.label(text='Fuente: '+run.packet['source'][:32])
                age=max(0,time.time()*1000-run.packet['timestamp_ms'])
                box.label(text=f'Edad del paquete: {age:.0f} ms')
            if run.quality:
                box.label(text=f"{run.quality['state']} | visibles {run.quality['visible']}/33")
                if run.quality['arm_reference']=='shoulders':
                    box.label(text='Medio cuerpo: referencia de hombros',icon='INFO')
                    box.label(text='Torso retenido; inclinación aproximada')
                for name,label in [('torso','Torso'),('left_arm','Brazo izquierdo'),('right_arm','Brazo derecho'),('legs','Piernas')]:
                    box.label(text=label+(': OK' if run.quality[name] else ': oculto / baja confianza'))
            bridge=run.bridge
        else:
            box.label(text=context.scene.mocap_status);bridge=None
        col.separator();box=col.box();box.label(text='3. ROS2 / brazos',icon='CONSTRAINT_BONE')
        if bridge:
            box.label(text='ROS2: /joint_states' if bridge['mode']=='ros2' else 'Solo JSON (ROS2 apagado)')
            box.label(text=f"{bridge['state']} | mensajes {bridge['published']}")
            box.label(text=f"Suscriptores ROS: {bridge.get('subscribers',0)}")
            if bridge.get('held_arms'):box.label(text='ROS: brazo sin observación; pose retenida')
            for name,value in bridge.get('positions',{}).items():
                short=name.replace('left_','I ').replace('right_','D ').replace('shoulder_','hombro ').replace('elbow_flex','codo').replace('twist','giro')
                box.label(text=f'{short}: {value:.2f} rad')
            if bridge.get('clamped'):box.label(text='Límite aplicado: '+', '.join(bridge['clamped']))
        else:box.label(text='Sin señal del puente')
        col.prop(context.scene,'mocap_bridge_status',text='Estado puente')
        col.label(text='Webcam: make mocap-webcam')
        col.label(text='Brazos: make ros2-view')
        col.label(text='ESC detiene UDP; Q cierra webcam.')

CLASSES=(MOCAP_OT_view,MOCAP_OT_start,MOCAP_OT_stop,MOCAP_PT_panel)
def update_contact(scene,context):
    rig=bpy.data.objects.get(scene.mocap_rig)
    if rig:rig['mocap_contact_mode']=scene.mocap_contact_mode

def register():
    old=getattr(bpy.types,'MOCAP_OT_start',None)
    if old and old._active:old.stop(bpy.context)
    for cls in reversed(CLASSES):
        old=getattr(bpy.types,cls.__name__,None)
        if old:bpy.utils.unregister_class(old)
    bpy.types.Scene.mocap_rig=bpy.props.StringProperty(name='Armature',default='RIG_Viajero')
    bpy.types.Scene.mocap_port=bpy.props.IntProperty(name='Puerto',default=5005,min=1024,max=65535)
    bpy.types.Scene.mocap_status=bpy.props.StringProperty(default='Detenido')
    bpy.types.Scene.mocap_contact_mode=bpy.props.EnumProperty(name='Contacto',items=[
        ('SOFT','Suave','Corregir contactos conservando el movimiento observado'),
        ('OFF','Libre','Seguir el gesto sin correcciones de contacto de brazos')],default='SOFT',update=update_contact)
    bpy.types.Scene.mocap_bridge_status=bpy.props.StringProperty(name='Estado puente',subtype='FILE_PATH',default=str(ROOT/'tmp/mocap/bridge_status.json'))
    for cls in CLASSES:bpy.utils.register_class(cls)

if __name__=='__main__':register()
