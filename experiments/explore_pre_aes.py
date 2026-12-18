"""Pre-AES transforms (scramble/diffuse) in front of AES-ECB / AES-CBC / AES-CTR(nonce=H(plain)). 512x512 standard images,
same key, 1-pixel change at 5 positions, own NIST subset. All measured. Every transform is invertible (checked)."""
import sys, os, json, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from src.vqc_key_generator import VQCKeyGenerator
from src.nist_lite import run_all
from experiments.compare_aes_vs_aqpef import entropy, corr, npcr_uaci, chi2
from experiments.real_images import load_real

def rng(key, tag): return np.random.default_rng(int.from_bytes(hashlib.sha256(key + tag).digest()[:8], 'big'))
def chaotic_perm(key, n, kind):
    x = (int.from_bytes(key[:8], 'big') / 2**64) * .98 + .01; y = .3
    o = np.empty(n)
    for i in range(1200 + n):
        if kind == 'logistic': x = 3.99 * x * (1 - x); v = x
        elif kind == 'tent': x = 1.99 * min(x, 1 - x); v = x
        else: x, y = 1 - 1.4 * x * x + y, 0.3 * x; v = x; x = x if abs(x) < 10 else .1
        if i >= 1200: o[i - 1200] = v
    return np.argsort(o, kind='stable')
def keyed_stream(key, n): return np.frombuffer(hashlib.shake_256(key + b'ks').digest(n), np.uint8)

# each: (forward(img,key)->img, inverse)
def t_none(): return (lambda im, k: im, lambda im, k: im)
def t_perm(kind):
    f = lambda im, k: im.ravel()[chaotic_perm(k, im.size, kind)].reshape(im.shape)
    def g(im, k):
        p = chaotic_perm(k, im.size, kind); o = np.empty(im.size, np.uint8); o[p] = im.ravel(); return o.reshape(im.shape)
    return f, g
def _cat(im, k, inv=False, it=None):
    n = im.shape[0]; it = it or 3 + k[0] % 5; y, x = np.indices(im.shape); out = im
    for _ in range(it):
        if not inv: ny, nx = (x + y) % n, (x + 2 * y) % n; o = np.empty_like(out); o[ny, nx] = out
        else: ny, nx = (x + y) % n, (x + 2 * y) % n; o = out[ny, nx]
        out = o
    return out
def t_cat(): return (lambda im, k: _cat(im, k), lambda im, k: _cat(im, k, True))
def t_rowcol():
    def f(im, k): r = rng(k, b'r'); return im[r.permutation(im.shape[0])][:, r.permutation(im.shape[1])]
    def g(im, k):
        r = rng(k, b'r'); a = r.permutation(im.shape[0]); b = r.permutation(im.shape[1]); o = np.empty_like(im); o[np.ix_(a, b)] = im; return o
    return f, g
def t_bitperm():     # permute ALL bits of the image (changes histogram too)
    def f(im, k): b = np.unpackbits(im.ravel()); p = rng(k, b'b').permutation(b.size); return np.packbits(b[p]).reshape(im.shape)
    def g(im, k):
        b = np.unpackbits(im.ravel()); p = rng(k, b'b').permutation(b.size); o = np.empty_like(b); o[p] = b; return np.packbits(o).reshape(im.shape)
    return f, g
def t_sbox():
    def f(im, k): return rng(k, b's').permutation(256).astype(np.uint8)[im]
    def g(im, k): inv = np.argsort(rng(k, b's').permutation(256)).astype(np.uint8); return inv[im]
    return f, g
def t_xor():
    return (lambda im, k: (im.ravel() ^ keyed_stream(k, im.size)).reshape(im.shape), lambda im, k: (im.ravel() ^ keyed_stream(k, im.size)).reshape(im.shape))
def t_addchain():    # keyed cumulative chain: c[i] = sum(p[:i+1] + ks[:i+1]) mod 256 (diffusion forward)
    def f(im, k): ks = keyed_stream(k, im.size); return (np.cumsum(im.ravel().astype(np.uint64) + ks) % 256).astype(np.uint8).reshape(im.shape)
    def g(im, k): ks = keyed_stream(k, im.size); c = im.ravel().astype(np.int64); d = np.diff(c, prepend=0) % 256; return ((d - ks) % 256).astype(np.uint8).reshape(im.shape)
    return f, g
def compose(*ts):
    return (lambda im, k: __import__('functools').reduce(lambda a, t: t[0](a, k), ts, im),
            lambda im, k: __import__('functools').reduce(lambda a, t: t[1](a, k), reversed(ts), im))

PRE = {'none': t_none(), 'sort-perm (logistic)': t_perm('logistic'), 'sort-perm (tent)': t_perm('tent'), 'sort-perm (henon)': t_perm('henon'),
       'Arnold cat map': t_cat(), 'row+col shuffle': t_rowcol(), 'bit-level perm (all bits)': t_bitperm(), 'S-box substitution': t_sbox(),
       'keyed XOR stream': t_xor(), 'keyed ADD-chain (diffusion)': t_addchain(),
       'sort-perm + S-box': compose(t_perm('logistic'), t_sbox()), 'sort-perm + ADD-chain': compose(t_perm('logistic'), t_addchain()),
       'bit-perm + S-box + ADD-chain': compose(t_bitperm(), t_sbox(), t_addchain())}

def aes(mode, key):
    def f(raw):
        if mode == 'ECB': return AES.new(key, AES.MODE_ECB).encrypt(pad(raw, 16))[:len(raw)]
        if mode == 'CBC': return AES.new(key, AES.MODE_CBC, iv=b'\0' * 16).encrypt(pad(raw, 16))[:len(raw)]
        n = hashlib.sha256(key + raw).digest()[:8]; return AES.new(key, AES.MODE_CTR, nonce=n).encrypt(raw)
    return f

def main():
    imgs = load_real(512); vqc = VQCKeyGenerator(); key = vqc.generate_key(1.7, .6, 'HIGH')['key_bytes']
    S = 512; pos = [(10, 10), (40, 400), (256, 256), (480, 20), (S - 2, S - 2)]; rows = {}
    for pn, (fw, bw) in PRE.items():
        for mode in ['ECB', 'CBC', 'CTR-H(plain)']:
            a = aes(mode.split('-')[0], key); res = []
            for n, im in imgs.items():
                assert np.array_equal(bw(fw(im, key), key), im), pn
                E = lambda x: np.frombuffer(a(fw(x, key).tobytes()), np.uint8)[:x.size].reshape(x.shape)
                c = E(im); nn = []; uu = []
                for p in pos:
                    m = im.copy(); m[p] = (int(m[p]) + 1) % 256; x, y = npcr_uaci(c, E(m)); nn.append(x); uu.append(y)
                nist = run_all(c)
                res.append(dict(entropy=entropy(c), chi2_p=chi2(c)[1], corr=corr(c), NPCR=np.mean(nn), UACI=np.mean(uu), nist=sum(v >= .01 for v in nist.values())))
            rows[f'{pn} -> AES-{mode}'] = {k: float(np.mean([r[k] for r in res])) if k != 'nist' else int(sum(r[k] for r in res)) for k in res[0]}
        print(pn, 'done', flush=True)
    os.makedirs('results', exist_ok=True); json.dump(rows, open('results/explore_pre_aes_512.json', 'w'), indent=1)
    L = ['| Pre-transform -> AES mode | Entropy | chi2 p (mean) | Corr | NPCR % | UACI % | NIST-lite (of 32) |', '|---|---|---|---|---|---|---|']
    for k, v in rows.items():
        L.append(f"| {k} | {v['entropy']:.4f} | {v['chi2_p']:.3f} | {v['corr']:+.4f} | {v['NPCR']:.2f} | {v['UACI']:.2f} | {v['nist']}/32 |")
    open('results/explore_pre_aes_512.md', 'w').write('\n'.join(L)); print('\n'.join(L))
if __name__ == '__main__':
    main()

