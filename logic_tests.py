#!/usr/bin/env python3
"""
logic_tests.py - automated functional and waveform-quality tests for the full adder, all in one HSPICE run per condition.
Every window applies one input transition (any state -> any other state, 56 aligned transitions) and, for 2- and 3-input
transitions, every ORDER of arrival (inputs spaced by `skew`), 152 windows in total.  For every window and output the
script measures: final value, max, min, and the times of the 1st / 2nd crossing of 50 %.  From these it reports
wrong final values, steady outputs that glitch (and by how much), non-monotonic transitions, and over/undershoot.
Run:   python3 logic_tests.py [design.json]       (default: best_design.json, else your current circuit)
"""
import os, sys, shutil, subprocess, itertools
from concurrent.futures import ThreadPoolExecutor
import fa_netlist as N

HSPICE, OUTDIR, N_JOBS = "hspice", "logic_runs", 3
# name, input rise/fall time, VDD, spacing between arrivals of skewed inputs, window length
CONDITIONS = [("nominal",    6e-12, 1.05,  30e-12, 1.0e-9),
              ("tight skew", 6e-12, 1.05,   4e-12, 1.0e-9),
              ("slow edges", 300e-12, 1.05, 150e-12, 2.5e-9),
              ("vdd -10%",   6e-12, 0.945,  30e-12, 1.0e-9),
              ("vdd +10%",   6e-12, 1.155,  30e-12, 1.0e-9)]
FINAL_TOL, GLITCH_WARN, OVERSHOOT_WARN = 0.10, 0.10, 0.05      # fractions of VDD
st = lambda s: f"a{N.bit(s,0)}b{N.bit(s,1)}c{N.bit(s,2)}"

def logic_edges(skew):
    edges = []
    for s, t in itertools.permutations(range(8), 2):
        flips = [i for i in range(3) if N.bit(s, i) != N.bit(t, i)]
        edges.append((s, t, {}))                                   # all changing inputs together
        if len(flips) > 1:                                         # every arrival order
            for perm in itertools.permutations(flips):
                edges.append((s, t, {'abc'[i]: r * skew for r, i in enumerate(perm)}))
    return N.euler_edges(edges)

def build(d, cond):
    name, trf, vdd, skew, tw = cond
    edges = logic_edges(skew)
    src, tend = N.pwl_sources(edges, trf, tw, vdd)
    L = [N.circuit(d, vdd=vdd), "*" * 80, f"* TESTBENCH '{name}': {len(edges)} transitions, window {tw*1e9:.2f} ns", "*" * 80]
    L += src + [".option nomod delmax=10p", f".tran 2p {tend:.6e}", ""]
    for k in range(len(edges)):
        t0 = (k + 1) * tw
        for o in 'xy':
            L += [f".measure tran fin_{o}_{k:03d} find v({o}) at={t0 + tw - 20e-12:.6e}",
                  f".measure tran mx_{o}_{k:03d} max v({o}) from={t0:.6e} to={t0 + tw:.6e}",
                  f".measure tran mn_{o}_{k:03d} min v({o}) from={t0:.6e} to={t0 + tw:.6e}",
                  f".measure tran c1_{o}_{k:03d} when v({o})='vdd*0.5' cross=1 td={t0:.6e}",
                  f".measure tran c2_{o}_{k:03d} when v({o})='vdd*0.5' cross=2 td={t0:.6e}"]
    return "\n".join(L) + "\n", edges

def run(netlist, folder):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "run.sp"), "w") as f:
        f.write(netlist + ".end\n")
    with open(os.path.join(folder, "view.sp"), "w") as f:          # same circuit, waveforms on, to open in WaveView
        f.write(netlist + ".option post\n.probe tran v(a_in) v(b_in) v(c_in) v(xfadder0.a) v(xfadder0.b) "
                          "v(xfadder0.c) v(x) v(y)\n.end\n")
    # subprocess.run([HSPICE, "-i", "run.sp", "-o", "run"], cwd=folder, stdout=subprocess.DEVNULL,
    #                stderr=subprocess.DEVNULL, timeout=7200)
    
    result = subprocess.run(
        [HSPICE, "-i", "run.sp", "-o", "run"],
        cwd=folder,
        timeout=7200
    )

    if result.returncode != 0:
        raise RuntimeError(f"HSPICE failed in {folder}. Check run.lis.")
    
    toks = []
    with open(os.path.join(folder, "run.mt0")) as f:
        for line in f:
            if not line.startswith(('$', '.')):
                toks += line.split()
    h = len(toks) // 2
    return dict(zip((t.lower() for t in toks[:h]), toks[h:]))

def analyze(vals, edges, cond):
    name, trf, vdd, skew, tw = cond
    fails, warns, rows = [], [], []
    worst_gl, worst_ov = (0.0, ""), (0.0, "")
    num = lambda key: (lambda v: float(v) if v not in (None, 'failed') else None)(vals.get(key))
    for k, (s, t, off) in enumerate(edges):
        t0 = (k + 1) * tw
        t1 = t0 + tw
        tag = f"#{k:03d} {st(s)}->{st(t)}" + (" order " + ">".join(sorted(off, key=off.get)) if off else "") + f" @{t0*1e9:.2f}ns"
        for o, fn in (('x', N.COUT), ('y', N.SUMF)):
            e0, e1 = fn(s), fn(t)
            fin, mx, mn, c1, c2 = (num(f"{p}_{o}_{k:03d}") for p in ('fin', 'mx', 'mn', 'c1', 'c2'))
            rows.append((k, t0, st(s), st(t), ">".join(sorted(off, key=off.get)), o, e1, fin, mx, mn))
            if None in (fin, mx, mn):
                fails.append(f"{tag} {o}: measurement failed (simulation problem)")
                continue
            if abs(fin - e1 * vdd) > FINAL_TOL * vdd:
                fails.append(f"{tag} {o}: WRONG FINAL VALUE {fin:.3f} V, expected {e1}")
            if e0 == e1:                                           # steady output: any movement is a glitch
                dev = (vdd - mn) if e1 else mx
                if dev > worst_gl[0]:
                    worst_gl = (dev, f"{tag} {o}")
                if c1 is not None and c1 < t1:
                    fails.append(f"{tag} {o}: GLITCH crosses 50% ({dev*1e3:.0f} mV)")
                elif dev > GLITCH_WARN * vdd:
                    warns.append(f"{tag} {o}: glitch of {dev*1e3:.0f} mV on a steady output")
            else:                                                  # switching output
                over = max(mx - vdd, -mn)
                if over > worst_ov[0]:
                    worst_ov = (over, f"{tag} {o}")
                if c1 is None or c1 >= t1:
                    fails.append(f"{tag} {o}: output never switched")
                elif c2 is not None and c2 < t1:
                    fails.append(f"{tag} {o}: NON-MONOTONIC, crosses 50% twice")
                if over > OVERSHOOT_WARN * vdd:
                    warns.append(f"{tag} {o}: over/undershoot of {over*1e3:.0f} mV")
    return fails, warns, worst_gl, worst_ov, rows

def main():
    d = N.load_design(sys.argv[1] if len(sys.argv) > 1 else "best_design.json") or N.initial_design()
    os.makedirs(OUTDIR, exist_ok=True)
    jobs = []
    for cond in CONDITIONS:
        net, edges = build(d, cond)
        jobs.append((cond, net, edges, os.path.join(OUTDIR, cond[0].replace(' ', '_').replace('%', 'pct'))))
    with ThreadPoolExecutor(N_JOBS) as ex:
        runs = list(ex.map(lambda j: run(j[1], j[3]), jobs))
    total_fail = 0
    for (cond, net, edges, folder), vals in zip(jobs, runs):
        fails, warns, gl, ov, rows = analyze(vals, edges, cond)
        total_fail += len(fails)
        with open(os.path.join(folder, "results.csv"), "w") as f:
            f.write("window,t_start_s,from,to,arrival_order,output,expected,final_V,max_V,min_V\n")
            for r in rows:
                f.write(",".join(str(x) for x in r) + "\n")
        print(f"\n=== {cond[0]}: {len(edges)} transitions x 2 outputs -> {len(fails)} FAIL, {len(warns)} warnings")
        print(f"    worst glitch on a steady output : {gl[0]*1e3:6.1f} mV  {gl[1]}")
        print(f"    worst over/undershoot           : {ov[0]*1e3:6.1f} mV  {ov[1]}")
        for m in fails[:15]:
            print("    FAIL ", m)
        for m in warns[:10]:
            print("    warn ", m)
        print(f"    waveforms: hspice {folder}/view.sp   (window k starts at (k+1)*{cond[4]*1e9:.2f} ns)")
    print("\nOVERALL:", "PASS" if total_fail == 0 else f"{total_fail} FAILURES")

if __name__ == "__main__":
    main()