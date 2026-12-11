"""AQPEF-AES: C3 (VQC 256-bit quantum seed) -> AES-256 instead of permutation + XOR.

Key   = 32-byte C3 seed (VQCKeyGenerator.generate_key)
Nonce = fresh random per encryption, stored in header (not secret)
Modes : CTR (no padding, same size), CBC (diffusion forward), GCM (+auth tag), ECB (baseline, leaks patterns)
C1 padding / C2 QAOA are NOT needed here (AES has no boundary issue, mode is fixed).
"""
import os, time
import numpy as np
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad


def sort_permutation(key: bytes, n: int) -> np.ndarray:
    """Sort-permutation: logistic-map orbit seeded from the C3 key, argsort gives the permutation."""
    x = (int.from_bytes(key[:8], 'big') / 2**64) * 0.98 + 0.01
    r = 3.99
    for _ in range(1000):          # burn-in
        x = r * x * (1 - x)
    orbit = np.empty(n)
    for i in range(n):
        x = r * x * (1 - x); orbit[i] = x
    return np.argsort(orbit, kind='stable')


class AQPEFAesEngine:
    def __init__(self, vqc_key_gen, mode='CTR', use_perm=False):
        assert mode in ('CTR', 'CBC', 'GCM', 'ECB')
        self.vqc, self.mode, self.use_perm = vqc_key_gen, mode, use_perm

    def derive_key(self, gamma=1.0, beta=0.5, vqc_mode='HIGH'):
        return self.vqc.generate_key(gamma, beta, vqc_mode)['key_bytes']

    def encrypt(self, image, key, nonce=None):
        flat = np.ascontiguousarray(image, dtype=np.uint8).ravel()
        if self.use_perm:
            flat = flat[sort_permutation(key, flat.size)]
        raw = flat.tobytes()
        t0 = time.perf_counter(); tag = b''
        if self.mode == 'CTR':
            nonce = nonce or os.urandom(8)
            ct = AES.new(key, AES.MODE_CTR, nonce=nonce).encrypt(raw)
        elif self.mode == 'GCM':
            nonce = nonce or os.urandom(12)
            ct, tag = AES.new(key, AES.MODE_GCM, nonce=nonce).encrypt_and_digest(raw)
        elif self.mode == 'CBC':
            nonce = nonce or os.urandom(16)
            ct = AES.new(key, AES.MODE_CBC, iv=nonce).encrypt(pad(raw, 16))
        else:
            nonce = b''
            ct = AES.new(key, AES.MODE_ECB).encrypt(pad(raw, 16))
        dt = time.perf_counter() - t0
        enc = np.frombuffer(ct[:image.size], dtype=np.uint8).reshape(image.shape).copy()
        return {'encrypted_image': enc, 'ciphertext': ct, 'nonce': nonce, 'tag': tag,
                'shape': image.shape, 'time_s': dt}

    def decrypt(self, pkg, key):
        ct, nonce, tag, shape = pkg['ciphertext'], pkg['nonce'], pkg['tag'], pkg['shape']
        if self.mode == 'CTR':
            raw = AES.new(key, AES.MODE_CTR, nonce=nonce).decrypt(ct)
        elif self.mode == 'GCM':
            raw = AES.new(key, AES.MODE_GCM, nonce=nonce).decrypt_and_verify(ct, tag)
        elif self.mode == 'CBC':
            raw = unpad(AES.new(key, AES.MODE_CBC, iv=nonce).decrypt(ct), 16)
        else:
            raw = unpad(AES.new(key, AES.MODE_ECB).decrypt(ct), 16)
        flat = np.frombuffer(raw, dtype=np.uint8)
        if self.use_perm:
            out = np.empty_like(flat); out[sort_permutation(key, flat.size)] = flat; flat = out
        return flat.reshape(shape).copy()
