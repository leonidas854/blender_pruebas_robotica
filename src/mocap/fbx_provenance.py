"""Procedencia comprobable de los FBX locales; no infiere cómo se capturaron."""
import hashlib
from pathlib import Path


def inspect_rokoko_sources(root):
    root=Path(root)
    sources=[]
    for path in sorted((root/'capturas/fbx').glob('captura_rokoko_*.fbx')):
        data=path.read_bytes()
        if b'Rokoko FBX Export' not in data:
            raise ValueError(f'No se encontró la firma de exportación Rokoko en {path}')
        sources.append({'path':str(path.relative_to(root)),'sha256':hashlib.sha256(data).hexdigest(),'title':'Rokoko FBX Export','author':'Rokoko'})
    if not sources:raise FileNotFoundError('No hay fuentes FBX de Rokoko')
    return sources
