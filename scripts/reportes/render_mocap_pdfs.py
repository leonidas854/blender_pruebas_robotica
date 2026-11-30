from pathlib import Path
import subprocess
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / "tmp/pdfs"
out.mkdir(parents=True, exist_ok=True)
files = list((ROOT / "docs/mocap/pdf").glob("*.pdf")) + [
    ROOT / "docs/consigna/rubrica_evaluacion_mocap_retargeting.pdf"
]

try:
    import pymupdf as fitz
except ImportError:
    try:
        import fitz
    except ImportError:
        fitz = None

for f in files:
    if not f.is_file():
        continue
    pages = []
    if fitz is not None:
        doc = fitz.open(f)
        for i, p in enumerate(doc):
            pix = p.get_pixmap(matrix=fitz.Matrix(1.3, 1.3))
            path = out / f"{f.stem}_{i + 1}.png"
            pix.save(path)
            pages.append(path)
    else:
        prefix = out / f.stem
        subprocess.run(["pdftoppm", "-png", "-r", "110", str(f), str(prefix)], check=True)
        pages = sorted(out.glob(f"{f.stem}-*.png"))
    thumbs = []
    for path in pages:
        im = Image.open(path).convert("RGB")
        im.thumbnail((600, 850))
        thumbs.append(im)
    for j in range(0, len(thumbs), 2):
        sheet = Image.new("RGB", (1220, 870), (220, 220, 220))
        for k, im in enumerate(thumbs[j : j + 2]):
            sheet.paste(im, (10 + 610 * k, 10))
        sheet.save(out / f"{f.stem}_sheet_{j // 2}.png")
    print(f.name, len(pages), "pages")
