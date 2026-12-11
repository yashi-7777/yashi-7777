# AQPEF-AES: C3 quantum seed -> AES-256 (instead of permutation + XOR)

Experiment variant of AQPEF. C3 (16-qubit VQC, simulator) gives a 256-bit seed; that seed is the AES-256 key.
Nonce/IV is random per encryption and stored in the header. C1 (Bell padding) and C2 (QAOA) are not needed in this variant.

Run: `pip install -r requirements.txt && python experiments/compare_aes_vs_aqpef.py` -> `results/comparison.{md,json}`

Data: 4 real images bundled with scikit-image (camera, astronaut, coffee, chelsea), grayscale, resized to 128x128. All numbers are measured, nothing hardcoded. C3 runs on a classical simulator, so the seed is pseudo-random, not true quantum randomness.

## Honest findings (measured, see results/comparison.md)
1. Entropy ~7.99, correlation ~0, chi-square passes for BOTH AQPEF and AES-CTR/CBC/GCM. No meaningful difference, so "AES gives better entropy" is NOT supported.
2. Diffusion (NPCR/UACI, 1-pixel plaintext change, same key): original AQPEF ~0.00%, AES-CTR/GCM ~0.01% with the same nonce (stream modes have no diffusion), AES-CBC ~49% (partial, forward only). With a fresh nonce per message AES-CTR/GCM reach ~99.6%.
3. AES-ECB leaks image patterns (chi-square fails on astronaut) -> never use ECB.
4. Speed: AES ~1000x faster than the Python AQPEF pipeline (QAOA/padding/Hash_DRBG in Python).
5. GCM adds integrity (tamper detection), which AQPEF does not have.
6. BUG found in original `encryption_engine.py`: `decrypt()` applied XOR and inverse permutation in the wrong order, so decryption did not return the original image (99.6% pixels wrong). Fixed here. Also, encrypt() applies `argsort(perm)` after the XOR, so the permutation only reorders the keystream; the pixels are effectively just XORed (no real permutation, no diffusion).
7. Trade-off: AES variant removes the role of C1/C2 and is close to the "quantum RNG + AES" approach criticised in the paper's literature table, so novelty is lower.

## Sort-permutation + AES (added)
`AQPEFAesEngine(vqc, mode, use_perm=True)`: C3 key -> logistic-map orbit -> argsort permutation of pixels -> AES (CTR/CBC/GCM). Decryption is exact (all images). Results: entropy, correlation, chi-square are the same as AES alone (no gain). With the same key+nonce, NPCR is ~0.01% for CTR/GCM (permutation moves the changed pixel but still only 1 pixel changes) and ~37% for CBC (lower than plain CBC ~49%, because the changed pixel lands at a random position and CBC only spreads forward). With a fresh nonce all give ~99.6%. So the permutation adds no measurable security over AES; a real cipher already hides the pixels. It is only useful for keeping the "sort permutation" novelty claim.
