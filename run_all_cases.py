#!/usr/bin/env python3
"""
Run EVERY single-input-switching case of the full adder in HSPICE and print a delay table.
  3 switching inputs x 4 values of the other two inputs = 12 runs.
Usage:  python3 run_all_cases.py full-adder_opt_test.sp
Needs the 'hspice' command (or set HSPICE_CMD).  Your netlist is only READ; its sources, .measure lines, .tran
and .option post are replaced by the ones generated here, everything else (circuit, widths, load, params) is kept.
"""
import re, sys, os, subprocess, itertools, math, csv

HSPICE  = os.environ.get("HSPICE_CMD", "hspice")
# BUF_OUT = {'a': 'xfadder0.net196', 'b': 'xfadder0.net200', 'c': 'xfadder0.net204'}   # output of buffer inverter 2 of each input
BUF_OUT = {'a': 'a_in', 'b': 'b_in', 'c': 'c_in'}   # primary inputs
PIN     = {'a': 'a_in', 'b': 'b_in', 'c': 'c_in'}
WORKDIR = 'all_cases'
VDD     = 1.05                                  # supply voltage (only used to convert the glitch measurement)
SKEW    = 1.10                                  # allowed worst-rise / worst-fall ratio per output

def clean_template(text):
    out, skip = [], False
    for ln in text.splitlines():
        s = ln.strip().lower()
        if skip and s.startswith('+'):
            continue
        skip = False
        if s.startswith('.alter'):
            sys.exit("the netlist contains .alter blocks: remove them first")
        if s.startswith('.measure'):
            skip = True; continue                              # drop old measurements (and their '+' lines)
        if re.match(r'\.tran\b', s) or s == '.end' or re.match(r'\.option\s+post\b', s) or re.match(r'vinput[abc]\b', s):
            continue
        out.append(ln)
    return '\n'.join(out) + '\n'

def testbench(sw, vals):
    o = [k for k in 'abc' if k != sw]
    p, q = vals
    x_toggles = (p != q)                                       # carry depends on the switching input only if the others differ
    L = ["", "********** generated case: input %s switching, %s=%d %s=%d **********" % (sw, o[0], p, o[1], q),
         ".param pw_case = 'per_b/2 - 2*trf'", ".option measdgt=6"]
    for k in 'abc':
        if k == sw: L.append(f"vinput{k} {PIN[k]} gnd pulse 0 vdd del trf trf pw_case per_b")
        else:       L.append(f"vinput{k} {PIN[k]} gnd DC {'vdd' if vals[o.index(k)] else '0'}")
    outs = ['y'] + (['x'] if x_toggles else [])
    for out in outs:                                           # polarity-independent: n-th 50% crossing of input and output
        for n in (3, 4):                                       # 3 = 2nd rising edge of the input, 4 = 2nd falling edge
            L += [f".measure tran td{n}_{out}", f"+ trig v({BUF_OUT[sw]}) val='vdd*0.5' cross={n}",
                  f"+ targ v({out}) val='vdd*0.5' cross={n}"]
    if not x_toggles:                                          # X must stay constant: record the biggest excursion
        L.append(f".measure tran xglitch {'max' if p == 0 else 'min'} v(x) from='del' to='del+2*per_b'")
    L += [".tran 1p 'del+2*per_b'", ".end"]
    return '\n'.join(L) + '\n'

def is_num(t):
    try: float(t); return True
    except ValueError: return False

def parse_mt0(path):
    toks = []
    for ln in open(path):
        if ln.startswith('$') or ln.lower().startswith('.title'): continue
        toks += ln.split()
    low = [t.lower() for t in toks]
    if 'alter#' in low:
        k = low.index('alter#') + 1
        names, vals = low[:k], toks[k:]
    else:
        k = next(i for i, t in enumerate(toks) if is_num(t)); names, vals = low[:k], toks[k:]
    n = len(names)
    return {names[i]: (float(vals[i]) if is_num(vals[i]) else float('nan')) for i in range(min(n, len(vals)))}

def run_case(template, sw, vals, tag):
    os.makedirs(WORKDIR, exist_ok=True)
    open(f'{WORKDIR}/{tag}.sp', 'w').write(template + testbench(sw, vals))
    subprocess.run([HSPICE, '-i', f'{tag}.sp', '-o', tag], cwd=WORKDIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f = f'{WORKDIR}/{tag}.mt0'
    return parse_mt0(f) if os.path.exists(f) else None

if __name__ == '__main__':
    template = clean_template(open(sys.argv[1]).read())
    entries, rows = [], []                                     # entries: (sw, others, out, out_edge, in_edge, delay_ps)
    for sw in 'abc':
        o = [k for k in 'abc' if k != sw]
        for vals in itertools.product((0, 1), repeat=2):
            tag = f"in_{sw}_{o[0]}{vals[0]}_{o[1]}{vals[1]}"
            r = run_case(template, sw, vals, tag)
            lab = f"{o[0]}={vals[0]} {o[1]}={vals[1]}"
            if r is None:
                print(f"{sw:>3}  {lab:8s}  RUN FAILED (see {WORKDIR}/{tag}.lis)"); continue
            noninv = vals[0] == vals[1]
            row = dict(sw=sw, others=lab)
            for out in ('y', 'x'):
                for n, in_edge in ((3, 'rise'), (4, 'fall')):
                    d = r.get(f'td{n}_{out}')
                    if d is None or d != d or d <= 0: continue
                    oe = ('rise' if in_edge == 'rise' else 'fall') if (out == 'x' or noninv) else ('fall' if in_edge == 'rise' else 'rise')
                    entries.append((sw, lab, out.upper(), oe, in_edge, d * 1e12)); row[f'{out}_{in_edge}'] = (d * 1e12, oe)
            if 'xglitch' in r:
                row['glitch'] = (r['xglitch'] if vals[0] == 0 else VDD - r['xglitch']) * 1e3
            rows.append(row)
    f = lambda v: f"{v[0]:7.1f} ({v[1][0]})" if v else "      --     "
    print("\nDelays in ps, measured from the input-buffer output; (r)/(f) = output edge")
    print("input  others    | Y  input rises | Y  input falls | X  input rises | X  input falls | X glitch (mV)")
    for r in rows:
        g = f"{r['glitch']:.0f}" if 'glitch' in r else "--"
        print(f"{r['sw']:>3}    {r['others']:8s} | {f(r.get('y_rise'))} | {f(r.get('y_fall'))} | {f(r.get('x_rise'))} | {f(r.get('x_fall'))} | {g:>8}")
    if not entries: sys.exit("no results")
    w = max(entries, key=lambda e: e[5])
    ing = {'rise': 'rising', 'fall': 'falling'}
    print(f"\nWORST-CASE DELAY = {w[5]:.1f} ps : output {w[2]} {ing[w[3]]}, input {w[0]} {ing[w[4]]}, others {w[1]}")
    print("\nworst delay per switching input:", {k: round(max(e[5] for e in entries if e[0] == k), 1) for k in 'abc'})
    print("\nnon-skew check (worst rising-output delay / worst falling-output delay):")
    for out in ('Y', 'X'):
        rs = [e[5] for e in entries if e[2] == out and e[3] == 'rise']; fs = [e[5] for e in entries if e[2] == out and e[3] == 'fall']
        if rs and fs:
            ratio = max(rs) / max(fs)
            print(f"   {out}: rise {max(rs):.1f} ps / fall {max(fs):.1f} ps = {ratio:.3f}   {'OK' if 1/SKEW <= ratio <= SKEW else 'CHECK (outside +-10 %)'}")
    with open('all_cases.csv', 'w', newline='') as fh:
        wr = csv.writer(fh); wr.writerow(['input', 'others', 'output', 'output_edge', 'input_edge', 'delay_ps'])
        wr.writerows([(*e[:5], f'{e[5]:.2f}') for e in entries])
    print("\nsaved: all_cases.csv, netlists/results in", WORKDIR)