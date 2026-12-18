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

## All post-C3 algorithms tried (results/explore_post_aes.md)
`python experiments/explore_post_aes.py` - 18 variants, 4 real images, same key + same nonce, 1-pixel change at 5 positions, own 8-test NIST subset (`src/nist_lite.py`, not the official suite).
- NIST/entropy/correlation: every AES/ChaCha/Salsa variant passes about equally. Differences like 28/32 vs 32/32 are random noise (one key, 4 images), not real improvement. No layer after AES makes the ciphertext "more random", it is already random.
- NPCR/UACI: only NPCR is a real differentiator. Ideal ~99.6 / 33.46.
  - Reaches ideal: AES-SIV, nonce = hash(plaintext) (AES-CTR or ChaCha20), AES-CBC 2-pass, AES-CTR/CBC + forward-backward ADD/XOR chain (the chain layers overshoot, 99.8 / UACI 35.4-35.8).
  - Stays ~0: plain CTR, GCM, OFB, ChaCha20, Salsa20 (stream ciphers, no diffusion with fixed nonce).
  - ~46%: CBC, CFB, 3DES-CBC, double AES (forward-only diffusion).
- Caveat: NPCR for stream ciphers is only low because the test fixes the nonce. With a fresh nonce they all give ~99.6%. The chain-diffusion layers are keyless and add no secrecy, they only raise the NPCR number.

## 512x512 standard images (results/explore_post_aes_512.md)
Lena, Baboon, Fruits(peppers-like, centre-cropped), Cameraman, grayscale 512x512, via `experiments/real_images.py` (downloads from public GitHub mirrors; NOT the original USC-SIPI TIFFs; baboon/fruits are JPEG-sourced). Same conclusions as 128x128: NIST-lite and entropy (7.9993) identical across algorithms; NPCR/UACI ideal (99.6/33.46) only for SIV / plaintext-hash nonce / 2-pass CBC. Chain layers are not stable (ADD chain 89.7%, XOR chain UACI 0.15), so they are not recommended. Original AQPEF (perm+XOR) was not rerun at 512 (about 10 s at 128x128 in Python).

## Transforms BEFORE AES (results/explore_pre_aes_512.md)
`python experiments/explore_pre_aes.py`: 13 pre-transforms (sort-perm with logistic/tent/Henon, Arnold cat map, row+col shuffle, bit-level perm, S-box, keyed XOR, keyed ADD-chain, and combos) x AES-ECB/CBC/CTR(nonce=H(plain)), 512x512 Lena/Baboon/Fruits/Cameraman, all inverses verified exact.
- Entropy, chi-square, correlation, NIST-lite: identical to "no pre-transform" (31-32/32 everywhere; 31 vs 32 is noise). Nothing improves.
- NPCR/UACI: depends only on the AES mode. CTR(nonce=H(plain)) = 99.6/33.47 with or without pre-transform. CBC ~46-60% (random scatter depending on where the changed pixel lands; bit-perm gives 60%). ECB ~0 unless a keyed diffusion layer (ADD-chain) is placed before it (then ~49%, same as CBC).
- Statistical tests cannot see ECB's weakness on natural images, so ECB "passing" here does not make it safe (identical plaintext blocks give identical ciphertext blocks).
- Conclusion: pre-AES permutation/substitution adds no measurable gain. A keyed diffusion layer only matters if you use a weak mode. Keep it only as a design/novelty choice, not for better numbers.

## Full pipeline: C1 quantum padding -> C3 key -> sort-perm -> AES-SIV (results/full_pipeline_512.md)
`src/aqpef_aes_pipeline.py`, `python experiments/full_pipeline_test.py 512`. Lena/Baboon/Fruits/Cameraman 512x512, exact decryption on all, SIV tag verifies integrity.
All four configs (SIV only, +perm, +padding, +padding+perm) give the same entropy 7.999, NPCR 99.61, UACI 33.46, NIST-lite 32/32. Padding adds +32 px per side (cipher image 544x544, +12.8% data) and ~0.5 s (Bell circuits simulated in Python). Padding/perm are therefore design/novelty features here, not security gains. Note: the repo's C1 padding uses a 16-px border, whereas the paper/deck mention a 1-pixel frame - needs to be reconciled.


