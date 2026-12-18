"""Try many ciphers / layers after C3 seed. Same key AND same nonce for NPCR (strict), 1-pixel change at 5 positions.
NIST = own 8-test subset (src/nist_lite.py). Everything measured."""
import sys, os, json, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from Crypto.Cipher import AES, ChaCha20, Salsa20, DES3
from Crypto.Util.Padding import pad
from src.vqc_key_generator import VQCKeyGenerator
from src.aes_engine import sort_permutation
from src.nist_lite import run_all
from experiments.compare_aes_vs_aqpef import entropy, corr, npcr_uaci
from experiments.real_images import load_real as load

def H(*a): return hashlib.sha256(b''.join(a)).digest()
FIXED = b'\x00' * 16

# ---- keyless/keyed diffusion layers (invertible, vectorised via cumulative ops) ----
def diffuse_xor_fb(c):          # forward then backward cumulative XOR chain
    f = np.bitwise_xor.accumulate(c)
    return np.bitwise_xor.accumulate(f[::-1])[::-1].copy()
def diffuse_add_fb(c):          # forward then backward cumulative ADD mod 256
    f = (np.cumsum(c.astype(np.uint64)) % 256).astype(np.uint8)
    return (np.cumsum(f[::-1].astype(np.uint64)) % 256).astype(np.uint8)[::-1].copy()

def aes_ctr(key, raw, nonce): return AES.new(key, AES.MODE_CTR, nonce=nonce[:8]).encrypt(raw)
def aes_cbc(key, raw, iv): return AES.new(key, AES.MODE_CBC, iv=iv).encrypt(pad(raw, 16))[:len(raw)]

def algos(key):
    def siv(raw):                                   # AES-SIV (deterministic, IV derived from plaintext)
        k64 = hashlib.sha512(key).digest()
        c, _ = AES.new(k64, AES.MODE_SIV).encrypt_and_digest(raw); return c
    def ph_ctr(raw): return aes_ctr(key, raw, H(key, raw)[:8])         # nonce = hash(plaintext)
    def ph_chacha(raw): return ChaCha20.new(key=key, nonce=H(key, raw)[:12]).encrypt(raw)
    return {
     'AES-CTR':            lambda raw, p: aes_ctr(key, raw, FIXED),
     'AES-CBC':            lambda raw, p: aes_cbc(key, raw, FIXED),
     'AES-GCM':            lambda raw, p: AES.new(key, AES.MODE_GCM, nonce=FIXED[:12]).encrypt(raw),
     'AES-OFB':            lambda raw, p: AES.new(key, AES.MODE_OFB, iv=FIXED).encrypt(raw),
     'AES-CFB':            lambda raw, p: AES.new(key, AES.MODE_CFB, iv=FIXED).encrypt(raw),
     'ChaCha20':           lambda raw, p: ChaCha20.new(key=key, nonce=FIXED[:12]).encrypt(raw),
     'Salsa20':            lambda raw, p: Salsa20.new(key=key, nonce=FIXED[:8]).encrypt(raw),
     '3DES-CBC':           lambda raw, p: DES3.adjust_key_parity(key[:24]) and DES3.new(DES3.adjust_key_parity(key[:24]), DES3.MODE_CBC, iv=FIXED[:8]).encrypt(pad(raw, 8))[:len(raw)],
     'AES-SIV':            lambda raw, p: siv(raw),
     'AES-CTR(nonce=H(plain))':  lambda raw, p: ph_ctr(raw),
     'ChaCha20(nonce=H(plain))': lambda raw, p: ph_chacha(raw),
     'perm+AES-CBC':       lambda raw, p: aes_cbc(key, raw, FIXED),   # perm handled in wrapper
     'AES-CTR + XOR-chain diffusion (fwd+bwd)': lambda raw, p: diffuse_xor_fb(np.frombuffer(aes_ctr(key, raw, FIXED), np.uint8)).tobytes(),
     'AES-CTR + ADD-chain diffusion (fwd+bwd)': lambda raw, p: diffuse_add_fb(np.frombuffer(aes_ctr(key, raw, FIXED), np.uint8)).tobytes(),
     'AES-CBC + XOR-chain diffusion (fwd+bwd)': lambda raw, p: diffuse_xor_fb(np.frombuffer(aes_cbc(key, raw, FIXED), np.uint8)).tobytes(),
     'AES-CBC fwd then CBC on reversed (2-pass)': lambda raw, p: aes_cbc(key, aes_cbc(key, raw, FIXED)[::-1], FIXED)[:len(raw)],
     'AES-CTR then AES-CBC (double AES)': lambda raw, p: aes_cbc(key[::-1], aes_ctr(key, raw, FIXED), FIXED),
     'AES-CTR(nonce=H(plain)) + ChaCha20': lambda raw, p: ChaCha20.new(key=H(key, b'2'), nonce=FIXED[:12]).encrypt(ph_ctr(raw)),
    }

def enc_img(name, fn, key, img):
    flat = img.ravel()
    if name.startswith('perm+'):
        flat = flat[sort_permutation(key, flat.size)]
    out = np.frombuffer(fn(flat.tobytes(), None), np.uint8)[:img.size].copy()
    return out.reshape(img.shape)

def main():
    imgs = load(512); vqc = VQCKeyGenerator(); rows = {}
    keys = {n: vqc.generate_key(1.7, 0.6, 'HIGH')['key_bytes'] for n in imgs}
    S = next(iter(imgs.values())).shape[0]
    pos = [(10, 10), (40, 90), (S//2, S//2), (100, 20), (S-2, S-2)]
    for n, im in imgs.items():
        al = algos(keys[n])
        for a, fn in al.items():
            c = enc_img(a, fn, keys[n], im); nn = []; uu = []
            for p in pos:
                m = im.copy(); m[p] = (int(m[p]) + 1) % 256
                x, y = npcr_uaci(c, enc_img(a, fn, keys[n], m)); nn.append(x); uu.append(y)
            nist = run_all(c)
            rows.setdefault(a, []).append(dict(img=n, entropy=entropy(c), corr=corr(c), NPCR=float(np.mean(nn)), UACI=float(np.mean(uu)),
                                               nist_pass=sum(v >= 0.01 for v in nist.values()), nist_total=len(nist), nist=nist))
        print(n, 'done', flush=True)
    os.makedirs('results', exist_ok=True); json.dump(rows, open('results/explore_post_aes_512.json', 'w'), indent=1)
    L = ['| Algorithm | Entropy | Corr | NPCR % | UACI % | NIST-lite pass (of 32) |', '|---|---|---|---|---|---|']
    for a, r in sorted(rows.items(), key=lambda kv: -np.mean([x['NPCR'] for x in kv[1]])):
        L.append(f"| {a} | {np.mean([x['entropy'] for x in r]):.4f} | {np.mean([x['corr'] for x in r]):+.4f} | {np.mean([x['NPCR'] for x in r]):.2f} | {np.mean([x['UACI'] for x in r]):.2f} | {sum(x['nist_pass'] for x in r)}/{sum(x['nist_total'] for x in r)} |")
    open('results/explore_post_aes_512.md', 'w').write('\n'.join(L)); print('\n'.join(L))
if __name__ == '__main__':
    main()


