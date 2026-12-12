"""NIST SP 800-22 subset implemented here (8 tests). p>=0.01 = pass. Own implementation, not the official suite."""
import numpy as np
from scipy.special import erfc, gammaincc
from scipy.stats import norm

def bits_of(arr): return np.unpackbits(np.ascontiguousarray(arr, dtype=np.uint8).ravel()).astype(np.int8)

def monobit(b):
    s = abs((2*b-1).sum())/np.sqrt(len(b)); return erfc(s/np.sqrt(2))
def block_freq(b, M=128):
    n=len(b)//M; pi=b[:n*M].reshape(n,M).mean(1); chi=4*M*((pi-.5)**2).sum(); return gammaincc(n/2, chi/2)
def runs(b):
    n=len(b); pi=b.mean()
    if abs(pi-.5) >= 2/np.sqrt(n): return 0.0
    v=1+(b[1:]!=b[:-1]).sum(); return erfc(abs(v-2*n*pi*(1-pi))/(2*np.sqrt(2*n)*pi*(1-pi)))
def longest_run(b, M=128):
    n=len(b)//M; blocks=b[:n*M].reshape(n,M); K=5; pis=[0.1174,0.2430,0.2493,0.1752,0.1027,0.1124]
    cnt=np.zeros(6)
    for row in blocks:
        best=cur=0
        for x in row:
            cur=cur+1 if x else 0; best=max(best,cur)
        cnt[min(max(best,4)-4,5)]+=1
    chi=((cnt-n*np.array(pis))**2/(n*np.array(pis))).sum(); return gammaincc(K/2, chi/2)
def cusum(b):
    x=2*b.astype(np.int64)-1; n=len(x); z=np.abs(np.cumsum(x)).max()
    k1=np.arange(int((-n/z+1)/4), int((n/z-1)/4)+1); k2=np.arange(int((-n/z-3)/4), int((n/z-1)/4)+1)
    s=np.sqrt(n)
    return 1-(norm.cdf((4*k1+1)*z/s)-norm.cdf((4*k1-1)*z/s)).sum()+(norm.cdf((4*k2+3)*z/s)-norm.cdf((4*k2+1)*z/s)).sum()
def dft(b):
    n=len(b); S=np.abs(np.fft.fft(2*b.astype(float)-1))[:n//2]; T=np.sqrt(np.log(1/0.05)*n)
    N0=0.95*n/2; N1=(S<T).sum(); d=(N1-N0)/np.sqrt(n*.95*.05/4); return erfc(abs(d)/np.sqrt(2))
def _phi(b,m):
    n=len(b); bb=np.concatenate([b,b[:m-1]]) if m>1 else b
    idx=np.zeros(n,dtype=np.int64)
    for i in range(m): idx=idx*2+bb[i:i+n]
    c=np.bincount(idx,minlength=2**m)/n; c=c[c>0]; return (c*np.log(c)).sum()
def approx_entropy(b,m=2):
    n=len(b); ap=_phi(b,m)-_phi(b,m+1); chi=2*n*(np.log(2)-ap); return gammaincc(2**(m-1), chi/2)
def serial(b,m=3):
    n=len(b)
    def psi(mm):
        if mm==0: return 0
        bb=np.concatenate([b,b[:mm-1]]); idx=np.zeros(n,dtype=np.int64)
        for i in range(mm): idx=idx*2+bb[i:i+n]
        c=np.bincount(idx,minlength=2**mm); return (2**mm/n)*(c**2).sum()-n
    d1=psi(m)-psi(m-1); return gammaincc(2**(m-2), d1/2)

TESTS={'monobit':monobit,'block_freq':block_freq,'runs':runs,'longest_run':longest_run,'cusum':cusum,'dft':dft,'approx_entropy':approx_entropy,'serial':serial}
def run_all(arr):
    b=bits_of(arr); out={}
    for k,f in TESTS.items():
        try: out[k]=float(f(b))
        except Exception: out[k]=float('nan')
    return out
