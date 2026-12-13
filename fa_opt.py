#!/usr/bin/env python3
"""
fa_opt.py - HSPICE-in-the-loop sizing optimizer for the full adder.
  Phase 1: start from the closed-form model (sweep_scales.py), simulate its best designs (and the
           neighbouring numbers of added inverters Kx, Ky) in HSPICE, keep the best.
  Phase 2: pattern search in HSPICE on every free width scale (inverter 2, 6 gate roles, every added inverter).
  Phase 3: write best_design.json + full_adder_final.sp (your netlist format) + full_adder_all_cases.sp.
Run:  python3 fa_opt.py          (needs hspice in PATH; keep fa_netlist.py and sweep_scales.py next to it)
"""
import os, sys, math, shutil, subprocess, threading, itertools
from concurrent.futures import ThreadPoolExecutor
import fa_netlist as N
import sweep_scales as M

HSPICE  = "hspice"
WORKDIR = "fa_runs"
N_JOBS  = 4                 # parallel HSPICE runs (use 1 if the licence allows only one)
T_WIN   = 1.5e-9            # settling window per transition
TRF     = 6e-12             # input rise/fall time (as in your netlist)
W_WHOLE = 0.0               # objective = worst delay from buffer output + W_WHOLE * worst delay from the input
INF     = 1e9

# ------------------------------- testbench (all 24 single-input transitions in one run) -------------------------------
EDGES = N.euler_edges(N.single_bit_edges())          # 24 transitions, each exactly once, chained

def testbench(vdd=N.VDD_V, post=False):
    src, tend = N.pwl_sources(EDGES, TRF, T_WIN, vdd)
    L = ["*" * 80, "* 2. TESTBENCH: every single-input transition (other inputs steady), one run", "*" * 80]
    L += src + [".option nomod delmax=5p", f".tran 1p {tend:.6e}", "",
                "*" * 80, "* 3. MEASUREMENTS: db = from the output node of the input buffer, di = from the input", "*" * 80]
    meas = []
    for k, (s, t, _) in enumerate(EDGES):
        t0 = (k + 1) * T_WIN
        flip = (s ^ t).bit_length() - 1
        inp = 'abc'[flip]
        ie = 'rise' if N.bit(t, flip) else 'fall'
        for o, fn in (('x', N.COUT), ('y', N.SUMF)):
            if fn(s) != fn(t):
                oe = 'rise' if fn(t) else 'fall'
                for tag, node in (('db', f"xfadder0.{inp}"), ('di', f"{inp}_in")):
                    name = f"{tag}{k:02d}_{o}"
                    L.append(f".measure tran {name} trig v({node}) val='vdd*0.5' td={t0:.6e} {ie}=1 "
                             f"targ v({o}) val='vdd*0.5' td={t0:.6e} {oe}=1")
                    meas.append((name, tag, o, oe))
    if post:
        L += ["", ".probe tran v(a_in) v(b_in) v(c_in) v(xfadder0.a) v(xfadder0.b) v(xfadder0.c) v(x) v(y)"]
    return "\n".join(L) + "\n", meas

TB, MEAS = testbench()

# ------------------------------------------ run HSPICE and score ------------------------------------------
_cnt, _lock = itertools.count(), threading.Lock()

def run_hspice(netlist):
    with _lock:
        n = next(_cnt)
    d = os.path.join(WORKDIR, f"r{n}"); os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "run.sp"), "w") as f:
        f.write(netlist)
    vals = {}
    try:
        subprocess.run([HSPICE, "-i", "run.sp", "-o", "run"], cwd=d, timeout=1800,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        toks = []
        with open(os.path.join(d, "run.mt0")) as f:
            for line in f:
                if line.startswith(('$', '.')):
                    continue
                toks += line.split()
        h = len(toks) // 2
        vals = dict(zip((t.lower() for t in toks[:h]), toks[h:]))
    except Exception:
        pass
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return vals

_cache = {}
def evaluate(d):
    """returns dict(obj, db, di, skew) in seconds; obj = INF if any measurement failed"""
    key = repr(sorted(N.widths(d).items()))
    if key in _cache:
        return _cache[key]
    vals = run_hspice(N.circuit(d) + TB + ".end\n")
    dl = {'x': {'rise': [], 'fall': []}, 'y': {'rise': [], 'fall': []}}
    db, di, bad = [], [], False
    for name, tag, o, oe in MEAS:
        try:
            v = float(vals[name])
        except (KeyError, ValueError):
            bad = True
            break
        (db if tag == 'db' else di).append(v)
        if tag == 'db':
            dl[o][oe].append(v)
    if bad:
        res = dict(obj=INF, db=INF, di=INF, skew=INF)
    else:
        skew = max(abs(sum(dl[o]['rise']) / len(dl[o]['rise']) - sum(dl[o]['fall']) / len(dl[o]['fall'])) /
                   (0.5 * (sum(dl[o]['rise']) / len(dl[o]['rise']) + sum(dl[o]['fall']) / len(dl[o]['fall'])))
                   for o in dl)
        res = dict(obj=max(db) + W_WHOLE * max(di), db=max(db), di=max(di), skew=skew)
    _cache[key] = res
    return res

def parallel(f, items):
    with ThreadPoolExecutor(N_JOBS) as ex:
        return list(ex.map(f, items))

# ------------------------------------------ phase 1: model candidates ------------------------------------------
def design_from_model(s2, ss, sc, Kx, Ky):
    roles = {r: (sc if r[0] == 'c' else ss) for r in N.DEPTH}
    return dict(s2=s2, roles=roles, chx=M.chain(sc, Kx), chy=M.chain(ss, Ky))

def candidates():
    out = []
    _, v = M.optimize(1.0)
    _, _, kx0, ky0 = M.worst(v['s2'], v['ss'], v['sc'], 1.0)
    for kx in sorted({max(0, kx0 - 2), kx0, kx0 + 2}):          # Kx and Ky are varied independently
        for ky in sorted({max(0, ky0 - 2), ky0, ky0 + 2}):
            out.append((f"alpha=1.00 Kx={kx} Ky={ky}", design_from_model(v['s2'], v['ss'], v['sc'], kx, ky),
                        M.worst_fixed(v['s2'], v['ss'], v['sc'], kx, ky, 1.0)[0]))
    for alpha in (0.5, 0.25):                                    # more aggressive upsizing of the gates
        _, v = M.optimize(alpha)
        _, _, kx, ky = M.worst(v['s2'], v['ss'], v['sc'], alpha)
        out.append((f"alpha={alpha:.2f} Kx={kx} Ky={ky}", design_from_model(v['s2'], v['ss'], v['sc'], kx, ky),
                    M.worst_fixed(v['s2'], v['ss'], v['sc'], kx, ky, 1.0)[0]))
    return out

# ------------------------------------------ phase 2: pattern search ------------------------------------------
def to_vec(d):
    v = {'s2': d['s2']}
    v.update({'r_' + r: g for r, g in d['roles'].items()})
    v.update({f'cx{j}': s for j, s in enumerate(d['chx'])})
    v.update({f'cy{j}': s for j, s in enumerate(d['chy'])})
    return v

def to_design(v, Kx, Ky):
    return dict(s2=v['s2'], roles={r: v['r_' + r] for r in N.DEPTH},
                chx=[v[f'cx{j}'] for j in range(Kx)], chy=[v[f'cy{j}'] for j in range(Ky)])

def limits(v):
    lo, hi = {}, {}
    for k in v:
        if k.startswith('r_'):
            lo[k], hi[k] = N.ROLE_LIMITS[k[2:]]
        else:
            lo[k], hi[k] = 1.0, 50.0                             # inverters: 0.3/0.6 um ... 15/30 um
    return lo, hi

def pattern_search(f, x0, lo, hi, step=1.5, min_step=1.03, max_iter=40):
    x, fx = dict(x0), f(x0)
    for it in range(1, max_iter + 1):
        if step <= min_step:
            break
        cands = []
        for k in x:
            for m in (step, 1 / step):
                y = dict(x); y[k] = min(max(x[k] * m, lo[k]), hi[k])
                if y[k] != x[k]:
                    cands.append(y)
        vals = parallel(f, cands)
        j = min(range(len(vals)), key=vals.__getitem__)
        if vals[j] < fx - 1e-15:
            x, fx = cands[j], vals[j]
        else:
            step = math.sqrt(step)
        print(f"  [refine] iter {it:2d}  objective = {fx*1e12:8.2f} ps   step = {step:.3f}")
    return x, fx

# ------------------------------------------ outputs ------------------------------------------
LAB_TB = """
********************************************************************************
* 2. TESTBENCH CONFIGURATION
********************************************************************************
.param del = 0.1u *initial delay before the pulse starts
.param trf = 6p *rise time and fall time
.param per_a = 2u  *period
.param per_b = 4u
.param per_c = 8u
.param pw_a = 'per_a/2 - 2*trf'  *pulse width
.param pw_b = 'per_b/2 - 2*trf'
.param pw_c = 'per_c/2 - 2*trf'

*STEP 2: Simulate such that only input B is switching
vinputa a_in gnd DC 0
vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
vinputc c_in gnd DC vdd
.tran 1p 18u

********************************************************************************
* 3. MEASUREMENTS: ONLY INPUT B SWITCHING (delay from the output node of the input buffer, xfadder0.b)
********************************************************************************
.measure tran tphl_x trig v(xfadder0.b) val='vdd*0.5' rise=2 targ v(x) val='vdd*0.5' fall=2
.measure tran tplh_x trig v(xfadder0.b) val='vdd*0.5' fall=2 targ v(x) val='vdd*0.5' rise=2
.measure tran tp_x PARAM='(tphl_x+tplh_x)/2'
.measure tran tphl_y trig v(xfadder0.b) val='vdd*0.5' rise=2 targ v(y) val='vdd*0.5' fall=2
.measure tran tplh_y trig v(xfadder0.b) val='vdd*0.5' fall=2 targ v(y) val='vdd*0.5' rise=2
.measure tran tp_y PARAM='(tphl_y+tplh_y)/2'
.probe tran v(a_in) v(b_in) v(c_in) v(xfadder0.b) v(x) v(y)
"""

def write_outputs(d, info):
    N.save_design(d, "best_design.json", dict(db_ps=info['db'] * 1e12, di_ps=info['di'] * 1e12))
    with open("full_adder_final.sp", "w") as f:
        f.write(N.circuit(d, post=True) + LAB_TB + "\n.end\n")
    tb, _ = testbench(post=True)
    with open("full_adder_all_cases.sp", "w") as f:
        f.write(N.circuit(d, post=True) + tb + ".end\n")

def print_widths(d):
    W = N.widths(d)
    print("\nlogic transistors (um):")
    for name, _, _, _, kind, role in N.CARRY + N.SUM:
        print(f"  {name:4s} {'PMOS' if kind == 'p' else 'NMOS'}  W = {W[f'w_{role}_{kind}']:.4f}")
    print(f"  inverter 2 (xi29-xi31): Wn = {W['wn_i2']:.4f}  Wp = {W['wp_i2']:.4f}")
    for tag in 'xy':
        for j in range(1, len(d['ch' + tag]) + 1):
            print(f"  added inverter {tag}{j}: Wn = {W[f'wn_{tag}{j}']:.4f}  Wp = {W[f'wp_{tag}{j}']:.4f}")

# ------------------------------------------ main ------------------------------------------
def main():
    os.makedirs(WORKDIR, exist_ok=True)
    print("PHASE 1: HSPICE check of the model's best designs")
    cands = candidates()
    res = parallel(lambda c: evaluate(c[1]), cands)
    print(f"{'candidate':26s} {'model(tau)':>10s} {'HSPICE buf(ps)':>15s} {'HSPICE in(ps)':>14s} {'skew':>6s}")
    for (label, d, m), r in zip(cands, res):
        print(f"{label:26s} {m:10.2f} {r['db']*1e12:15.2f} {r['di']*1e12:14.2f} {r['skew']:6.2f}")
    i = min(range(len(res)), key=lambda j: res[j]['obj'])
    if res[i]['obj'] >= INF:
        sys.exit("all HSPICE runs failed - run one by hand: cd into a run folder (comment out the rmtree) and read run.lis")
    d0 = cands[i][1]
    Kx, Ky = len(d0['chx']), len(d0['chy'])
    print(f"\nbest start: {cands[i][0]}  ({res[i]['db']*1e12:.2f} ps)")
    print("\nPHASE 2: pattern search on every free width scale")
    v0 = to_vec(d0)
    lo, hi = limits(v0)
    v, fv = pattern_search(lambda v: evaluate(to_design(v, Kx, Ky))['obj'], v0, lo, hi)
    d = to_design(v, Kx, Ky)
    info = evaluate(d)
    print(f"\nFINAL: Kx={Kx} Ky={Ky}  worst delay from buffer output = {info['db']*1e12:.2f} ps, "
          f"from input = {info['di']*1e12:.2f} ps, rise/fall skew = {info['skew']:.2f}")
    print_widths(d)
    write_outputs(d, info)
    print("\nwrote best_design.json, full_adder_final.sp (your netlist format), full_adder_all_cases.sp (all 24 transitions, waveforms on)")

if __name__ == "__main__":
    main()