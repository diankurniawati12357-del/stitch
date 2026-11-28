
"""Logika Image Stitching BIOVA."""

from pathlib import Path
import argparse
import cv2 as cv
import numpy as np


ASSETS = Path(__file__).resolve().parent / "assets" / "stitching_demo"

ERRORS = {
    1: "Tidak cukup kecocokan antarfoto.",
    2: "Posisi kamera tidak dapat diperkirakan.",
    3: "Parameter kamera tidak dapat diselaraskan."
}


def prepare_image(image, max_size=1800):

    h, w = image.shape[:2]

    scale = min(1.0, max_size / max(h, w))

    if scale < 1.0:
        image = cv.resize(
            image,
            (round(w * scale), round(h * scale)),
            interpolation=cv.INTER_AREA
        )

    return np.ascontiguousarray(image)


def improve_contrast(image):

    lab = cv.cvtColor(image, cv.COLOR_BGR2LAB)

    l, a, b = cv.split(lab)

    clahe = cv.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    l = clahe.apply(l)

    return cv.cvtColor(
        cv.merge((l, a, b)),
        cv.COLOR_LAB2BGR
    )


def validate_panorama(pano, images):

    if pano is None or pano.size == 0:
        return False

    h, w = pano.shape[:2]

    if h < 100 or w < 100:
        return False

    ratio = w / h

    if ratio < 0.5 or ratio > 12:
        return False

    mask = np.any(pano > 0, axis=2)

    coverage = np.count_nonzero(mask) / mask.size

    if coverage < 0.60:
        return False

    widest_input = max(im.shape[1] for im in images)

    if w < widest_input * 1.05:
        return False

    return True


def try_stitch(images, confidence=1.0):

    stitcher = cv.Stitcher_create(
        cv.Stitcher_PANORAMA
    )

    stitcher.setPanoConfidenceThresh(confidence)

    stitcher.setRegistrationResol(0.8)

    stitcher.setSeamEstimationResol(0.2)

    stitcher.setCompositingResol(-1)

    status, pano = stitcher.stitch(images)

    if status != cv.Stitcher_OK or pano is None:
        raise ValueError(
            ERRORS.get(status, "Stitching gagal.")
        )

    if hasattr(stitcher, "component"):

        components = stitcher.component()

        if len(components) != len(images):

            raise ValueError(
                "Tidak semua foto berhasil digabungkan."
            )

    if not validate_panorama(pano, images):

        raise ValueError(
            "Hasil panorama memiliki distorsi "
            "atau area kosong yang berlebihan."
        )

    return pano


def stitch_images(images):

    if len(images) not in (2, 3):
        raise ValueError("Pilih dua atau tiga foto.")

    if any(
        im is None
        or im.ndim != 3
        or im.shape[2] != 3
        for im in images
    ):
        raise ValueError(
            "Ada foto yang tidak dapat dibaca."
        )

    images = [
        prepare_image(im)
        for im in images
    ]

    enhanced = [
        improve_contrast(im)
        for im in images
    ]

    attempts = [
        (images, 1.0),
        (images, 0.8),
        (images, 0.6),
        (enhanced, 0.8),
        (enhanced, 0.6)
    ]

    errors = []

    for input_images, confidence in attempts:

        try:

            return try_stitch(
                input_images,
                confidence
            )

        except (ValueError, cv.error) as exc:

            errors.append(
                f"Confidence {confidence}: {exc}"
            )

    raise ValueError(
        "Foto belum dapat disatukan dengan baik.\n"
        + "\n".join(errors)
    )


def demo_paths(count):

    return [
        ASSETS / f"foto_{i + 1}.jpg"
        for i in range(count)
    ]


def read_image(path):

    return cv.imdecode(
        np.frombuffer(
            Path(path).read_bytes(),
            dtype=np.uint8
        ),
        cv.IMREAD_COLOR
    )


def main():

    parser = argparse.ArgumentParser(
        description="BIOVA Image Stitching"
    )

    parser.add_argument("photos", nargs="*")

    parser.add_argument(
        "--three",
        action="store_true"
    )

    parser.add_argument(
        "--output",
        default="result.jpg"
    )

    args = parser.parse_args()

    paths = args.photos or demo_paths(
        3 if args.three else 2
    )

    try:

        images = [
            read_image(path)
            for path in paths
        ]

        pano = stitch_images(images)

        ok, data = cv.imencode(".jpg", pano)

        if not ok:
            raise ValueError(
                "Gagal menyimpan panorama."
            )

        Path(args.output).write_bytes(
            data.tobytes()
        )

        print(
            f"OpenCV OK | "
            f"{pano.shape[1]} x {pano.shape[0]}"
            f" | {args.output}"
        )

    except (ValueError, OSError, cv.error) as exc:

        parser.exit(
            1,
            f"Gagal: {exc}\n"
        )


if __name__ == "__main__":
    main()
