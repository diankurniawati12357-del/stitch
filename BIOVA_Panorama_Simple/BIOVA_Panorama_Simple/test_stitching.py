from image_stitching import stitch_images, demo_paths, read_image
import cv2 as cv
for n in (2,3):
    pano = stitch_images([read_image(p) for p in demo_paths(n)])
    print(f'PASS {n} foto: {pano.shape[1]} x {pano.shape[0]}')
    assert cv.imwrite(f'result_{n}.jpg', pano)
