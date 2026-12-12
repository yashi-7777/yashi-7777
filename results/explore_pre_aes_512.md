| Pre-transform -> AES mode | Entropy | chi2 p (mean) | Corr | NPCR % | UACI % | NIST-lite (of 32) |
|---|---|---|---|---|---|---|
| none -> AES-ECB | 7.9993 | 0.680 | +0.0018 | 0.01 | 0.00 | 32/32 |
| none -> AES-CBC | 7.9993 | 0.369 | -0.0016 | 49.09 | 16.49 | 32/32 |
| none -> AES-CTR-H(plain) | 7.9993 | 0.457 | -0.0013 | 99.60 | 33.47 | 32/32 |
| sort-perm (logistic) -> AES-ECB | 7.9993 | 0.739 | +0.0019 | 0.01 | 0.00 | 32/32 |
| sort-perm (logistic) -> AES-CBC | 7.9993 | 0.646 | -0.0004 | 47.65 | 16.02 | 31/32 |
| sort-perm (logistic) -> AES-CTR-H(plain) | 7.9993 | 0.327 | +0.0028 | 99.61 | 33.46 | 31/32 |
| sort-perm (tent) -> AES-ECB | 7.9993 | 0.322 | -0.0002 | 0.01 | 0.00 | 31/32 |
| sort-perm (tent) -> AES-CBC | 7.9994 | 0.779 | -0.0006 | 45.50 | 15.28 | 32/32 |
| sort-perm (tent) -> AES-CTR-H(plain) | 7.9993 | 0.557 | +0.0016 | 99.61 | 33.47 | 32/32 |
| sort-perm (henon) -> AES-ECB | 7.9993 | 0.574 | +0.0024 | 0.01 | 0.00 | 31/32 |
| sort-perm (henon) -> AES-CBC | 7.9993 | 0.413 | -0.0002 | 52.85 | 17.76 | 32/32 |
| sort-perm (henon) -> AES-CTR-H(plain) | 7.9993 | 0.479 | +0.0005 | 99.61 | 33.45 | 32/32 |
| Arnold cat map -> AES-ECB | 7.9993 | 0.374 | +0.0002 | 0.01 | 0.00 | 32/32 |
| Arnold cat map -> AES-CBC | 7.9993 | 0.647 | +0.0005 | 51.72 | 17.38 | 32/32 |
| Arnold cat map -> AES-CTR-H(plain) | 7.9993 | 0.373 | -0.0001 | 99.61 | 33.45 | 32/32 |
| row+col shuffle -> AES-ECB | 7.9993 | 0.486 | -0.0003 | 0.01 | 0.00 | 31/32 |
| row+col shuffle -> AES-CBC | 7.9993 | 0.452 | -0.0010 | 50.41 | 16.94 | 32/32 |
| row+col shuffle -> AES-CTR-H(plain) | 7.9993 | 0.372 | +0.0008 | 99.61 | 33.46 | 32/32 |
| bit-level perm (all bits) -> AES-ECB | 7.9993 | 0.553 | +0.0003 | 0.01 | 0.00 | 32/32 |
| bit-level perm (all bits) -> AES-CBC | 7.9993 | 0.449 | -0.0001 | 59.97 | 20.14 | 32/32 |
| bit-level perm (all bits) -> AES-CTR-H(plain) | 7.9993 | 0.565 | +0.0002 | 99.61 | 33.47 | 32/32 |
| S-box substitution -> AES-ECB | 7.9992 | 0.288 | +0.0008 | 0.01 | 0.00 | 32/32 |
| S-box substitution -> AES-CBC | 7.9993 | 0.382 | -0.0008 | 49.09 | 16.49 | 31/32 |
| S-box substitution -> AES-CTR-H(plain) | 7.9993 | 0.254 | -0.0009 | 99.61 | 33.48 | 32/32 |
| keyed XOR stream -> AES-ECB | 7.9993 | 0.569 | -0.0000 | 0.01 | 0.00 | 32/32 |
| keyed XOR stream -> AES-CBC | 7.9993 | 0.433 | -0.0005 | 49.10 | 16.51 | 32/32 |
| keyed XOR stream -> AES-CTR-H(plain) | 7.9993 | 0.536 | +0.0000 | 99.61 | 33.48 | 32/32 |
| keyed ADD-chain (diffusion) -> AES-ECB | 7.9993 | 0.600 | +0.0006 | 49.10 | 16.48 | 32/32 |
| keyed ADD-chain (diffusion) -> AES-CBC | 7.9993 | 0.501 | -0.0017 | 49.09 | 16.49 | 32/32 |
| keyed ADD-chain (diffusion) -> AES-CTR-H(plain) | 7.9993 | 0.389 | +0.0009 | 99.61 | 33.49 | 32/32 |
| sort-perm + S-box -> AES-ECB | 7.9993 | 0.517 | +0.0004 | 0.01 | 0.00 | 32/32 |
| sort-perm + S-box -> AES-CBC | 7.9993 | 0.454 | +0.0006 | 47.65 | 16.01 | 32/32 |
| sort-perm + S-box -> AES-CTR-H(plain) | 7.9993 | 0.402 | +0.0009 | 99.61 | 33.48 | 32/32 |
| sort-perm + ADD-chain -> AES-ECB | 7.9993 | 0.305 | +0.0007 | 47.66 | 16.00 | 32/32 |
| sort-perm + ADD-chain -> AES-CBC | 7.9993 | 0.591 | +0.0004 | 47.66 | 16.01 | 32/32 |
| sort-perm + ADD-chain -> AES-CTR-H(plain) | 7.9993 | 0.457 | +0.0017 | 99.62 | 33.47 | 32/32 |
| bit-perm + S-box + ADD-chain -> AES-ECB | 7.9993 | 0.526 | -0.0011 | 59.97 | 20.16 | 31/32 |
| bit-perm + S-box + ADD-chain -> AES-CBC | 7.9993 | 0.510 | +0.0016 | 59.97 | 20.15 | 31/32 |
| bit-perm + S-box + ADD-chain -> AES-CTR-H(plain) | 7.9993 | 0.424 | +0.0014 | 99.61 | 33.47 | 32/32 |