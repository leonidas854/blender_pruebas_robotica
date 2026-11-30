"""Modelo oficial de manos, versión fija y SHA-256 verificado."""
import hashlib
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
URL='https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task'
SHA256='fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1'


def main():
    path=ROOT/'models/hand_landmarker.task'
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest()==SHA256:
        print('Modelo de manos: verificado');return
    if path.exists():raise ValueError('Modelo existente no coincide; conservarlo y revisar su procedencia')
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.download')
    digest=hashlib.sha256()
    try:
        with urllib.request.urlopen(URL,timeout=120) as response, temp.open('wb') as output:
            while data:=response.read(65536):
                output.write(data);digest.update(data)
        if digest.hexdigest()!=SHA256:raise ValueError('SHA-256 incorrecto: descarga descartada')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    print('Modelo de manos instalado:',path)


if __name__=='__main__':main()
