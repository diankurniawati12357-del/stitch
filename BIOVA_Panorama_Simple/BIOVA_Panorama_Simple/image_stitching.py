"""Adaptasi Chapter 5.7.1, Example 5.11 dan Exercise 5.17."""
from pathlib import Path
import argparse
import cv2 as cv
import numpy as np

ASSETS = Path(__file__).resolve().parent / 'assets' / 'stitching_demo'
ERRORS = {1: 'Tidak cukup kecocokan antarfoto.', 2: 'Posisi kamera tidak dapat diperkirakan.', 3: 'Parameter kamera tidak dapat diselaraskan.'}

def stitch_images(images):
    """Input: daftar gambar BGR. Output: panorama asli OpenCV."""
    if len(images) not in (2, 3):
        raise ValueError('Pilih dua atau tiga foto.')
    if any(im is None or im.ndim != 3 or im.shape[2] != 3 for im in images):
        raise ValueError('Ada foto yang tidak dapat dibaca.')
    # Algoritma inti sama dengan Example 5.11.
    modes = (cv.Stitcher_PANORAMA, cv.Stitcher_SCANS)
    stitcher = cv.Stitcher_create(modes[0])
    status, pano = stitcher.stitch(images)
    if status != cv.Stitcher_OK or pano is None:
        raise ValueError(f'OpenCV kode {status}: {ERRORS.get(status, "Stitching gagal.")}')
    # Tambahan kecil untuk BIOVA: jangan diam-diam melewatkan foto.
    if hasattr(stitcher, 'component') and len(stitcher.component()) != len(images):
        raise ValueError('Tidak semua foto berhasil disatukan.')
    return pano

def demo_paths(count):
    names = ['foto_1.jpg', 'foto_2.jpg'] if count == 2 else ['foto_1.jpg','foto_2.jpg','foto_3.jpg']
    return [ASSETS / name for name in names]

def read_image(path):
    return cv.imdecode(np.frombuffer(Path(path).read_bytes(), dtype=np.uint8), cv.IMREAD_COLOR)

def main():
    parser = argparse.ArgumentParser(description='Image Stitching Chapter 5')
    parser.add_argument('photos', nargs='*')
    parser.add_argument('--three', action='store_true')
    parser.add_argument('--output', default='result.jpg')
    args = parser.parse_args()
    paths = args.photos or demo_paths(3 if args.three else 2)
    try:
        pano = stitch_images([read_image(p) for p in paths])
        ok, data = cv.imencode('.jpg', pano)
        if not ok: raise ValueError('Gagal menyandikan gambar.')
        Path(args.output).write_bytes(data.tobytes())
        print(f'OpenCV OK | {pano.shape[1]} x {pano.shape[0]} | {args.output}')
    except (ValueError, OSError, cv.error) as exc:
        parser.exit(1, f'Gagal: {exc}\n')

if __name__ == '__main__':
    main()
