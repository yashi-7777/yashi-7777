"""Full hybrid: C1 quantum (Bell) padding -> C3 VQC key -> sort permutation -> AES-SIV (or AES-CTR nonce=H(plain)).
Header = padding metadata + SIV tag. Decrypt: AES-SIV decrypt (verifies tag) -> inverse sort-perm -> remove padding by position."""
import hashlib
import numpy as np
from Crypto.Cipher import AES
from src.aes_engine import sort_permutation

class AQPEFAesPipeline:
    def __init__(self, padding_layer, vqc_key_gen, use_padding=True, use_perm=True):
        self.pad, self.vqc, self.use_padding, self.use_perm = padding_layer, vqc_key_gen, use_padding, use_perm
    def derive_key(self, g=1.7, b=0.6, mode='HIGH'): return self.vqc.generate_key(g, b, mode)['key_bytes']
    def encrypt(self, image, key):
        meta = {}
        x = image
        if self.use_padding: x, meta = self.pad.apply_padding(image)
        shape = x.shape; flat = np.ascontiguousarray(x, dtype=np.uint8).ravel()
        if self.use_perm: flat = flat[sort_permutation(key, flat.size)]
        ct, tag = AES.new(hashlib.sha512(key).digest(), AES.MODE_SIV).encrypt_and_digest(flat.tobytes())
        return {'cipher_image': np.frombuffer(ct, np.uint8).reshape(shape).copy(), 'tag': tag, 'padding_meta': meta, 'shape': shape}
    def decrypt(self, pkg, key):
        raw = AES.new(hashlib.sha512(key).digest(), AES.MODE_SIV).decrypt_and_verify(pkg['cipher_image'].tobytes(), pkg['tag'])
        flat = np.frombuffer(raw, np.uint8)
        if self.use_perm:
            o = np.empty_like(flat); o[sort_permutation(key, flat.size)] = flat; flat = o
        x = flat.reshape(pkg['shape']).copy()
        return self.pad.remove_padding(x, pkg['padding_meta']) if self.use_padding else x
