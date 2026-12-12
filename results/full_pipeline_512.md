| Pipeline | Decrypt exact | Cipher size | Entropy | Corr | NPCR % | UACI % | NIST-lite (of 32) | Time/img s |
|---|---|---|---|---|---|---|---|---|
| AES-SIV only | True | 512 | 7.9993 | +0.0010 | 99.61 | 33.46 | 32/32 | 0.02 |
| perm + AES-SIV | True | 512 | 7.9993 | +0.0006 | 99.62 | 33.46 | 32/32 | 0.05 |
| C1 padding + AES-SIV | True | 544 | 7.9994 | +0.0004 | 99.61 | 33.46 | 32/32 | 0.50 |
| C1 padding + perm + AES-SIV (full) | True | 544 | 7.9994 | +0.0015 | 99.61 | 33.45 | 32/32 | 0.64 |