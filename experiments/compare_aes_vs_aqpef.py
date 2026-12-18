"""Compare original AQPEF (perm+XOR) vs C3->AES variants on REAL images bundled with scikit-image.
All numbers are measured here; nothing hardcoded. Simulator-based C3, so not true quantum randomness."""
import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from skimage import data, color, transform
from scipy.stats import chi2 as chi2d
from src.quantum_padding import QuantumPaddingLayer
from src.qaoa_optimizer import QAOAMultiObjectiveOptimizer
from src.vqc_key_generator import VQCKeyGenerator
from src.encryption_engine import AQPEFEncryptionEngine
from src.aes_engine import AQPEFAesEngine

S = 128
def load():
    out = {}
    for n in ['camera', 'astronaut', 'coffee', 'chelsea']:
        im = getattr(data, n)()
        g = color.rgb2gray(im) if im.ndim == 3 else im / 255.0
        out[n] = (transform.resize(g, (S, S), anti_aliasing=True) * 255).astype(np.uint8)
    return out

def entropy(x):
    p = np.bincount(x.ravel(), minlength=256) / x.size; p = p[p > 0]
    return float(-(p * np.log2(p)).sum())
def chi2(x):
    o = np.bincount(x.ravel(), minlength=256); e = x.size / 256
    s = ((o - e) ** 2 / e).sum(); return float(s), float(1 - chi2d.cdf(s, 255))
def corr(x):
    a = x[:, :-1].ravel().astype(float); b = x[:, 1:].ravel().astype(float)
    return float(np.corrcoef(a, b)[0, 1])
def npcr_uaci(c1, c2):
    d = (c1 != c2).mean() * 100
    u = (np.abs(c1.astype(int) - c2.astype(int)) / 255).mean() * 100
    return float(d), float(u)

def flip(img, pos):
    m = img.copy(); m[pos] = (int(m[pos]) + 1) % 256; return m

def main():
    imgs = load(); res = {}
    vqc = VQCKeyGenerator()
    aq = AQPEFEncryptionEngine(QuantumPaddingLayer(), QAOAMultiObjectiveOptimizer(), vqc)
    aes = {m: AQPEFAesEngine(vqc, m) for m in ['CTR', 'CBC', 'GCM', 'ECB']}
    aes.update({'PERM+' + m: AQPEFAesEngine(vqc, m, use_perm=True) for m in ['CTR', 'CBC', 'GCM']})
    for name, im in imgs.items():
        r = {'plain_entropy': entropy(im), 'plain_corr': corr(im)}
        # original AQPEF
        t = time.perf_counter(); e = aq.encrypt(im, force_mode='HIGH'); t = time.perf_counter() - t
        enc = e['encrypted_image']
        dec = None
        try:
            hvi = e['qaoa_result']['qaoa_metrics']['hypervolume_indicator']
            dec = aq.decrypt(enc, e['padding_metadata'], np.pi * hvi, np.pi * (1 - hvi) / 2, e['encryption_mode'])
        except Exception as ex:
            dec = None; r['AQPEF_decrypt_error'] = str(ex)[:120]
        # differential: change 1 pixel in the middle, same key path
        e2 = aq.encrypt(flip(im, (S//2, S//2)), force_mode='HIGH')['encrypted_image']
        n, u = npcr_uaci(enc, e2)
        r['AQPEF'] = dict(entropy=entropy(enc), corr=corr(enc), chi2=chi2(enc)[0], chi2_p=chi2(enc)[1],
                          NPCR=n, UACI=u, time_s=t,
                          exact_decrypt=bool(dec is not None and dec.shape == im.shape and np.array_equal(dec, im)))
        # AES variants
        for m, eng in aes.items():
            key = eng.derive_key()
            p = eng.encrypt(im, key); c = p['encrypted_image']
            ok = np.array_equal(eng.decrypt(p, key), im)
            # differential with SAME key and SAME nonce (strict textbook test)
            p2 = eng.encrypt(flip(im, (S//2, S//2)), key, nonce=p['nonce'] or None)
            n, u = npcr_uaci(c, p2['encrypted_image'])
            # differential with fresh nonce (what real use looks like)
            p3 = eng.encrypt(flip(im, (S//2, S//2)), key); n3, u3 = npcr_uaci(c, p3['encrypted_image'])
            r['AES_' + m if not m.startswith('PERM') else 'SORTPERM_AES_' + m[5:]] = dict(entropy=entropy(c), corr=corr(c), chi2=chi2(c)[0], chi2_p=chi2(c)[1],
                                 NPCR_same_nonce=n, UACI_same_nonce=u, NPCR_fresh_nonce=n3, UACI_fresh_nonce=u3,
                                 time_s=p['time_s'], exact_decrypt=bool(ok))
        res[name] = r; print(name, 'done', flush=True)
    os.makedirs('results', exist_ok=True)
    json.dump(res, open('results/comparison.json', 'w'), indent=2)
    # markdown table
    L = ['| Image | Method | Entropy | Corr | chi2 p | NPCR% (same nonce) | UACI% (same nonce) | NPCR% (fresh nonce) | Time s | Decrypt OK |', '|---|---|---|---|---|---|---|---|---|---|']
    for n, r in res.items():
        for k, v in r.items():
            if isinstance(v, dict):
                L.append(f"| {n} | {k} | {v['entropy']:.4f} | {v['corr']:.4f} | {v['chi2_p']:.3f} | {v.get('NPCR_same_nonce', v.get('NPCR')):.2f} | {v.get('UACI_same_nonce', v.get('UACI')):.2f} | {v.get('NPCR_fresh_nonce', float('nan')):.2f} | {v['time_s']:.4f} | {v['exact_decrypt']} |")
    open('results/comparison.md', 'w').write('\n'.join(L)); print('\n'.join(L))
if __name__ == '__main__':
    main()


