"""Ejecutar desde Blender > Scripting, o con --python. Panel N > Mocap."""
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import bpy
HERE=Path(__file__).resolve().parent
ROOT=HERE if (HERE/'mocap').is_dir() else HERE.parents[1]
SRC_DIR=HERE if (HERE/'mocap').is_dir() else ROOT/'src'
if str(SRC_DIR) not in sys.path:sys.path.insert(0,str(SRC_DIR))
from mocap.core import Receiver
from mocap.blender_adapter import Retargeter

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
            retarget=Retargeter(rig)
            receiver=Receiver(context.scene.mocap_port)
        except (OSError,ValueError) as exc:
            self.report({'ERROR'},str(exc));return {'CANCELLED'}
        previous_action=rig.animation_data.action if rig.animation_data else None
        previous_slot=rig.animation_data.action_slot if rig.animation_data else None
        previous_pose={b.name:(b.rotation_mode,b.matrix_basis.copy()) for b in rig.pose.bones}
        previous_nla=rig.animation_data.use_nla if rig.animation_data else True
        rig.animation_data_create();rig.animation_data.action=None
        rig.animation_data.use_nla=False
        timer=context.window_manager.event_timer_add(1/30,window=context.window)
        MOCAP_OT_start._generation+=1;self._token=MOCAP_OT_start._generation
        MOCAP_OT_start._active=SimpleNamespace(receiver=receiver,retarget=retarget,timer=timer,
            previous_action=previous_action,previous_slot=previous_slot,previous_pose=previous_pose,previous_nla=previous_nla,
            last_ms=0.,last_count=0,token=self._token,events=0,timer_events=0,last_tick=0.)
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
        run.last_tick=now
        start=time.perf_counter()
        try:
            packet=run.receiver.poll()
            if packet and packet['tracking']:run.last_count=run.retarget.apply(packet)
            run.last_ms=(time.perf_counter()-start)*1000
            state='STALE: pose retenida' if run.receiver.stale else 'RECIBIENDO'
            context.scene.mocap_status=f'{state} | {run.last_count} huesos | tick {run.last_ms:.1f} ms | rechazados {run.receiver.stats["rejected"]}'
        except Exception as exc:
            self.report({'ERROR'},str(exc));self.cancel(context);return {'CANCELLED'}
        for area in context.screen.areas:
            if area.type=='VIEW_3D':area.tag_redraw()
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
        col=self.layout.column();col.prop(context.scene,'mocap_rig');col.prop(context.scene,'mocap_port')
        col.operator('mocap.start');col.operator('mocap.stop')
        col.label(text=context.scene.mocap_status)
        col.label(text='Fuente: productor externo. ESC detiene.')

CLASSES=(MOCAP_OT_start,MOCAP_OT_stop,MOCAP_PT_panel)
def register():
    old=getattr(bpy.types,'MOCAP_OT_start',None)
    if old and old._active:old.stop(bpy.context)
    for cls in reversed(CLASSES):
        old=getattr(bpy.types,cls.__name__,None)
        if old:bpy.utils.unregister_class(old)
    bpy.types.Scene.mocap_rig=bpy.props.StringProperty(name='Armature',default='RIG_Viajero')
    bpy.types.Scene.mocap_port=bpy.props.IntProperty(name='Puerto',default=5005,min=1024,max=65535)
    bpy.types.Scene.mocap_status=bpy.props.StringProperty(default='Detenido')
    for cls in CLASSES:bpy.utils.register_class(cls)

if __name__=='__main__':register()
