"""Lectura estricta de una sesión JSONL sin red; conserva tiempos y procedencia."""
import math
from pathlib import Path
from mocap.core import decode


def load_recording(path):
    packets=[]
    with Path(path).open('rb') as stream:
        for line_number,line in enumerate(stream,1):
            if not line.strip():continue
            try:
                packet=decode(line)
                if packets:
                    previous=packets[-1]
                    if packet['session_id']!=previous['session_id']:raise ValueError('Sesiones mezcladas')
                    if packet['source']!=previous['source']:raise ValueError('Fuente cambió')
                    if packet['frame_id']<=previous['frame_id']:raise ValueError('Frame fuera de orden')
                    if packet['timestamp_ms']<previous['timestamp_ms']:raise ValueError('Reloj retrocedió')
                packets.append(packet)
            except ValueError as exc:
                raise ValueError(f'Línea {line_number}: {exc}') from exc
    if not packets or not any(p['tracking'] for p in packets):raise ValueError('Sin pose válida')
    return packets


def sample_frames(packets,fps):
    """Muestreo causal: último paquete disponible; las pérdidas mantienen pose."""
    if not math.isfinite(fps) or not 1<=fps<=120:raise ValueError('FPS fuera de rango 1..120')
    start=packets[0]['timestamp_ms'];duration=(packets[-1]['timestamp_ms']-start)/1000
    index=0
    for frame in range(1,math.ceil(duration*fps)+2):
        stamp=start+(frame-1)*1000/fps
        while index+1<len(packets) and packets[index+1]['timestamp_ms']<=stamp:index+=1
        yield frame,packets[index]
