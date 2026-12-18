import sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import numpy as np
from src.quantum_padding import QuantumPaddingLayer
from src.vqc_key_generator import VQCKeyGenerator
from src.aqpef_aes_pipeline import AQPEFAesPipeline
from src.nist_lite import run_all
from experiments.compare_aes_vs_aqpef import entropy, corr, npcr_uaci
from experiments.real_images import load_real
S = int(sys.argv[1]) if len(sys.argv) > 1 else 512
imgs = load_real(S); vqc = VQCKeyGenerator(); key = vqc.generate_key(1.7, .6, 'HIGH')['key_bytes']
cfgs = {'AES-SIV only': (False, False), 'perm + AES-SIV': (False, True), 'C1 padding + AES-SIV': (True, False), 'C1 padding + perm + AES-SIV (full)': (True, True)}
rows = {}
for name, (up, upm) in cfgs.items():
    pl = AQPEFAesPipeline(QuantumPaddingLayer(), vqc, up, upm); res = []
    for n, im in imgs.items():
        t = time.perf_counter(); p = pl.encrypt(im, key); te = time.perf_counter() - t
        ok = np.array_equal(pl.decrypt(p, key), im); c = p['cipher_image']
        nn, uu = [], []
        for pos in [(20, 20), (S // 2, S // 2), (S - 20, S - 20), (50, S - 50), (S - 50, 50)]:
            m = im.copy(); m[pos] = (int(m[pos]) + 1) % 256
            c2 = pl.encrypt(m, key)['cipher_image']
            if c2.shape == c.shape: a, b = npcr_uaci(c, c2); nn.append(a); uu.append(b)
        nist = run_all(c)
        res.append(dict(ok=ok, shape=c.shape[0], entropy=entropy(c), corr=corr(c), NPCR=np.mean(nn), UACI=np.mean(uu), nist=sum(v >= .01 for v in nist.values()), t=te))
    rows[name] = dict(exact_decrypt=all(r['ok'] for r in res), cipher_size=res[0]['shape'], entropy=float(np.mean([r['entropy'] for r in res])),
                      corr=float(np.mean([r['corr'] for r in res])), NPCR=float(np.mean([r['NPCR'] for r in res])), UACI=float(np.mean([r['UACI'] for r in res])),
                      nist=int(sum(r['nist'] for r in res)), time_s=float(np.mean([r['t'] for r in res])))
    print(name, rows[name], flush=True)
os.makedirs('results', exist_ok=True); json.dump(rows, open(f'results/full_pipeline_{S}.json', 'w'), indent=1)
L = ['| Pipeline | Decrypt exact | Cipher size | Entropy | Corr | NPCR % | UACI % | NIST-lite (of 32) | Time/img s |', '|---|---|---|---|---|---|---|---|---|']
for k, v in rows.items(): L.append(f"| {k} | {v['exact_decrypt']} | {v['cipher_size']} | {v['entropy']:.4f} | {v['corr']:+.4f} | {v['NPCR']:.2f} | {v['UACI']:.2f} | {v['nist']}/32 | {v['time_s']:.2f} |")
open(f'results/full_pipeline_{S}.md', 'w').write('\n'.join(L)); print('\n'.join(L))


