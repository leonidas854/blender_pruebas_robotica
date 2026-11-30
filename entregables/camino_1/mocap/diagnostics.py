"""Indicadores de observación; presencia de persona no equivale a pose completa."""
import json
import time
from pathlib import Path


def tracking_quality(packet):
    landmarks = packet.get('landmarks', {})
    visible = {int(i) for i, p in landmarks.items() if p['visibility'] >= .6}
    regions = {
        'torso': {11, 12, 23, 24},
        'left_arm': {11, 13, 15}, 'right_arm': {12, 14, 16},
        'legs': {23, 24, 25, 26, 27, 28},
    }
    quality = {name: ids <= visible for name, ids in regions.items()}
    quality['visible'] = len(visible)
    quality['state'] = ('SIN POSE' if not packet.get('tracking') else
                        'OK' if all(quality[name] for name in regions) else 'PARCIAL')
    return quality


def write_status(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(dict(payload, updated_at=time.time()), allow_nan=False), encoding='utf8')
    temp.replace(path)


def read_status(path):
    try:
        data = json.loads(Path(path).read_text(encoding='utf8'))
        if time.time()-data['updated_at'] > 2 or data.get('stopped'):
            return None
        return data
    except (OSError, ValueError, KeyError, TypeError):
        return None
