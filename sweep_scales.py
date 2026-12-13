#!/usr/bin/env python3
"""
Full-adder delay sizing (logical-effort model, delays in tau, capacitances in C0 = 0.9 um).

Fix vs. the original script: the input buffer is now a chain of n inverters with FREE
scales b2..bn (inverter 1 stays at scale 1, since H=128 is defined relative to it).
In the old model the sum/carry gate pins hung directly on the unit inverter 1, so every
increase of ss/sc was charged 1:1 to that fixed inverter and the optimum was pinned to the
lower width bounds. Now the buffer can taper up and the gates can be sized properly.
"""
import math, random
import numpy as np
from scipy.optimize import minimize

LOAD = 128.0
P_INV, P_SUM, P_CAR = 1.0, 6.0, 4.0
B_SS = (0.3/0.9, 30/1.8)     # sum gate scale   (N=0.9*s>=0.3um, P=1.8*s<=30um)
B_SC = (0.3/0.6, 30/1.2)     # carry gate scale (N=0.6*s>=0.3um, P=1.2*s<=30um)
B_INV = (1.0, 50.0)          # any inverter     (Wn=0.3*s>=0.3um, Wp=0.6*s<=30um)
KS = (0, 2, 4, 6, 8)         # even number of added output inverters (keeps polarity)

def chain(sg, K):
    if K == 0: return []
    f = (LOAD/sg)**(1/(K+1))
    return [min(max(sg*f**j, B_INV[0]), B_INV[1]) for j in range(1, K+1)]

def phi(sg, K, p):
    """gate + K added inverters driving the load; d = C_out/(C0*s) + p per stage"""
    ch = chain(sg, K); caps = ch + [LOAD]
    d = caps[0]/sg + p
    for j, s in enumerate(ch): d += caps[j+1]/s + P_INV
    return d

def best_K(sg, p): return min((phi(sg, K, p), K) for K in KS)

def worst(bs, ss, sc):
    """bs = [1, b2, ..., bn] buffer inverter scales (n even). Stage n-1 drives stage n + complement
    pins of both gates; stage n drives the true pins of the sum gate."""
    n = len(bs)
    py, ky = best_K(ss, P_SUM); px, kx = best_K(sc, P_CAR)
    w, which = 0.0, None
    for name, gs, gc in (('a/c', 3.0, 4.0), ('b', 6.0, 2.0)):
        pre = sum(bs[i+1]/bs[i] + P_INV for i in range(n-2))
        d_nm1 = (bs[n-1] + gs*ss + gc*sc)/bs[n-2] + P_INV
        d_n = gs*ss/bs[n-1] + P_INV
        for out, d in (('Y', py+pre+d_nm1+d_n), ('X', px+pre+d_nm1)):
            if d > w: w, which = d, f"{name}->{out}"
    return w, which, kx, ky

def solve(n, trials=80, seed=1):
    random.seed(seed)
    lo = [0.0]*(n-1) + [math.log(B_SS[0]), math.log(B_SC[0])]
    hi = [math.log(B_INV[1])]*(n-1) + [math.log(B_SS[1]), math.log(B_SC[1])]
    def f(x):
        e = np.exp(np.clip(x, lo, hi))
        return worst([1.0]+list(e[:n-1]), e[n-1], e[n])[0]
    best = None
    for _ in range(trials):
        x0 = [random.uniform(l, h) for l, h in zip(lo, hi)]
        r = minimize(f, x0, method='Nelder-Mead', options=dict(xatol=1e-7, fatol=1e-10, maxiter=4000))
        r = minimize(f, r.x, method='Nelder-Mead', options=dict(xatol=1e-7, fatol=1e-10, maxiter=4000))
        if best is None or r.fun < best[0]:
            best = (r.fun, np.exp(np.clip(r.x, lo, hi)))
    return best

if __name__ == "__main__":
    results = []
    for n in (2, 4, 6):                       # number of input-buffer inverters
        w, e = solve(n)
        bs, ss, sc = [1.0]+list(e[:n-1]), e[n-1], e[n]
        results.append((w, n, bs, ss, sc))
        print(f"buffer inverters n={n}: worst = {w:.2f} tau")
    w, n, bs, ss, sc = min(results, key=lambda r: r[0])
    _, which, kx, ky = worst(bs, ss, sc)
    print(f"\nBEST: n={n}, worst = {w:.2f} tau on {which}")
    for i, b in enumerate(bs, 1):
        print(f"buffer inv{i}: Wn={0.3*b:.3f} Wp={0.6*b:.3f} um")
    print(f"sum gate  : N={0.9*ss:.3f} P={1.8*ss:.3f} um, then Ky={ky} inverters")
    print(f"carry gate: N={0.6*sc:.3f} P={1.2*sc:.3f} um, then Kx={kx} inverters")
    for tag, sg, K in (("Y chain", ss, ky), ("X chain", sc, kx)):
        ch = chain(sg, K)
        print(tag, "Wn", [round(0.3*s, 3) for s in ch], "Wp", [round(0.6*s, 3) for s in ch])
