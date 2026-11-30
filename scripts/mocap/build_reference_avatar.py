"""Reconstruye la variante de webcam sin modificar el activo físico fuente."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,default=ROOT/'blender/activos/avatar_mocap_fisica.blend');ap.add_argument('--output',type=Path,required=True);ap.add_argument('--blender',default=os.environ.get('BLENDER','/opt/blender-lts/blender'))
    args=ap.parse_args();args.output=args.output.resolve()
    if args.output==args.source.resolve():raise ValueError('La salida debe ser una copia distinta del original')
    with tempfile.TemporaryDirectory(prefix='viajero-build-') as work:
        work=Path(work);source=args.source.resolve()
        for i,(script,extra) in enumerate([
            ('prepare_realtime_avatar.py',[]),
            ('refine_live_layers.py',['--qa',str(ROOT/'scripts/mocap/reference_data/qa_initial_layers.json')]),
            ('refine_concept_avatar.py',[]),
            ('reconstruct_reference_face.py',[]),
            ('finish_reference_avatar.py',['--qa',str(ROOT/'scripts/mocap/reference_data/qa_final_seating.json')]),
        ]):
            out=work/f'{i}.blend'
            subprocess.run([args.blender,'-b',str(source),'-t','4','--python-exit-code','1','-P',str(ROOT/'scripts/mocap'/script),'--','--output',str(out),*extra],check=True,cwd=ROOT)
            source=out
        args.output.parent.mkdir(parents=True,exist_ok=True)
        # Publicar sólo después de que todos los pasos finalizaron correctamente.
        import shutil
        shutil.copy2(source,args.output)
    print(args.output)
if __name__=='__main__':main()
