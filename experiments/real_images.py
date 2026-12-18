"""Download standard test images (public GitHub mirrors) and return grayscale uint8 arrays.
Note: these are mirrors (OpenCV samples / skimage), NOT the original USC-SIPI TIFF files; JPEG-sourced for baboon/fruits."""
import os, urllib.request
import numpy as np
from PIL import Image
D = os.path.join(os.path.dirname(__file__), '..', 'data'); os.makedirs(D, exist_ok=True)
SRC = {'lena': 'https://raw.githubusercontent.com/mikolalysenko/lena/master/lena.png',
       'baboon': 'https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/baboon.jpg',
       'fruits': 'https://raw.githubusercontent.com/opencv/opencv/4.x/samples/data/fruits.jpg'}
def load_real(size=512):
    out = {}
    for n, u in SRC.items():
        p = os.path.join(D, os.path.basename(u))
        if not os.path.exists(p): urllib.request.urlretrieve(u, p)
        im = Image.open(p).convert('L'); w, h = im.size; s = min(w, h)
        im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s)).resize((size, size), Image.LANCZOS)
        out[n] = np.array(im, dtype=np.uint8)
    from skimage import data
    out['cameraman'] = np.array(Image.fromarray(data.camera()).resize((size, size), Image.LANCZOS), dtype=np.uint8)
    return out

