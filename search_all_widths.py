#!/usr/bin/env python3
"""
Per-transistor width search driven by HSPICE (every transistor of the two gates and of the inverters can get its own width).

Objective: the WORST delay, measured from the PRIMARY INPUT to the outputs, over all 12 single-input-switching cases
(3 switching inputs x 4 values of the other two), times a penalty if the worst rising / worst falling delay of an output
differ by more than 10 %.

Search (coordinate sweep, repeated):
  for every variable in turn: sweep its width over a geometric grid around the current best (all other widths fixed),
  evaluate the grid in ONE hspice job per case (.data table), keep the best value.  After a pass, try random joint moves.
  If a pass finds nothing, the grid range shrinks.  To save time the grid is scored on the K_ACTIVE slowest cases only;
  the winner is then verified on all 12 cases and accepted only if the full score improves.

Usage:  python3 search_all_widths.py full_adder_cc.sp        (set HSPICE_CMD / JOBS if needed)
"""
import re, sys, os, math, random, subprocess, itertools, csv, time
from concurrent.futures import ThreadPoolExecutor

# ----------------------------------------------------------------------------- settings
HSPICE   = os.environ.get("HSPICE_CMD", "hspice")
JOBS     = int(os.environ.get("JOBS", "1"))          # parallel hspice jobs (mind your licences)
PI       = {'a': 'a_in', 'b': 'b_in', 'c': 'c_in'}   # delay is measured from the PRIMARY inputs
LO, HI   = 0.3e-6, 30e-6                             # allowed transistor width
GRID     = 0.005e-6                                  # widths are rounded to 5 nm
TIE_INVERTER_PN = True    # True: pmos of every inverter = rp * its nmos (keeps inverters non-skewed); False: every transistor free
G_POINTS = 7              # grid points per variable sweep (odd)
R0, SHRINK = 0.30, 0.6    # first sweep range +-30 %, shrink factor after a pass without improvement
PASSES   = int(os.environ.get('PASSES', 6))
N_RAND   = 30             # random joint moves per pass
K_ACTIVE = 4              # number of slowest cases used to screen candidates
SKEW     = 1.10           # allowed worst-rise / worst-fall ratio of each output
MIN_GAIN = 0.1e-12        # a change is accepted only if the score improves by more than this (simulation noise is ~0.1-0.3 ps)
WORKDIR  = 'search_all'
UNITS    = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, '': 1.0}
random.seed(1)

# ----------------------------------------------------------------------------- netlist handling
def parse_val(s):
    m = re.fullmatch(r'([0-9.]+(?:[eE][+-]?\d+)?)([a-zA-Z]*)', s.strip())
    if not m or m.group(2).lower() not in UNITS: return None
    return float(m.group(1)) * UNITS[m.group(2).lower()]

def read_params(text):
    p = {}
    for ln in text.splitlines():
        if ln.lstrip().startswith('*'): continue
        m = re.match(r'\s*\.param\s+(\w+)\s*=\s*([^\s*]+)', ln, re.I)
        if m and parse_val(m.group(2)) is not None: p[m.group(1).lower()] = parse_val(m.group(2))
    return p

def clean_template(text):
    out, skip = [], False
    for ln in text.splitlines():
        s = ln.strip().lower()
        if skip and s.startswith('+'): continue
        skip = False
        if s.startswith('.alter'): sys.exit("remove the .alter blocks first")
        if s.startswith('.measure'): skip = True; continue
        if re.match(r'\.tran\b', s) or s == '.end' or re.match(r'\.option\s+post\b', s) or re.match(r'vinput[abc]\b', s): continue
        out.append(ln)
    return out

TXRE = re.compile(r"^(m\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(p105|n105)\s+w=('[^']*'|\S+)\s+(.*)$", re.I)

def per_transistor(lines, params):
    """replace every w=... inside .subckt full_adder by its own parameter w_<name>; return new lines, device table, initial widths"""
    out, dev, init, in_fa = [], {}, {}, False
    for ln in lines:
        s = ln.strip().lower()
        if s.startswith('.subckt full_adder'): in_fa = True
        if s.startswith('.ends full_adder'): in_fa = False
        m = TXRE.match(ln.strip()) if in_fa else None
        if m:
            name, d, g, so, b, mod, w, rest = m.groups(); name = name.lower()
            init[name] = eval(w.strip("'").lower(), {}, params)
            dev[name] = dict(d=d, g=g, s=so, b=b, p=(mod.lower() == 'p105'))
            out.append(f"{name} {d} {g} {so} {b} {mod} w=w_{name} {rest}")
        else:
            out.append(ln)
    return out, dev, init

def build_variables(dev, init, rp):
    """variables = independent widths. tied inverter pairs share one variable (the nmos width)."""
    paired = {}
    if TIE_INVERTER_PN:
        for p, dp in dev.items():
            if not dp['p'] or dp['s'].lower() != 'vdd': continue
            for n, dn in dev.items():
                if not dn['p'] and dn['d'] == dp['d'] and dn['g'] == dp['g'] and dn['s'].lower().startswith('gnd'):
                    paired[p] = n; break
    var, used = [], set(paired.values()) | set(paired.keys())
    for n in sorted(dev, key=lambda x: int(x[1:])):
        if n in paired: continue
        if n in used and not dev[n]['p']:                          # nmos of a pair
            p = next(k for k, v in paired.items() if v == n)
            if abs(init[p] / init[n] - rp) > 0.02 * rp: print(f"warning: {p}/{n} initial ratio {init[p]/init[n]:.2f} != rp={rp}")
            var.append(dict(name=n, members=[(n, 1.0), (p, rp)], init=init[n], hi=min(HI, HI / rp)))
        elif n not in used:
            var.append(dict(name=n, members=[(n, 1.0)], init=init[n], hi=HI))
    return var

def expand(var, cand):
    w = {}
    for v in var:
        for dev_name, f in v['members']: w[dev_name] = cand[v['name']] * f
    return w

# ----------------------------------------------------------------------------- cases, testbench, measurements
CASES = []
for sw in 'abc':
    for vals in itertools.product((0, 1), repeat=2):
        o = [k for k in 'abc' if k != sw]
        CASES.append(dict(sw=sw, vals=vals, others=o, tag=f"{sw}_{o[0]}{vals[0]}_{o[1]}{vals[1]}",
                          x_toggles=vals[0] != vals[1], noninv=vals[0] == vals[1]))

def testbench(c, data=None, names=None):
    sw, vals, o = c['sw'], c['vals'], c['others']
    L = ["", f"********** generated case {c['tag']} **********", ".param pw_case = 'per_b/2 - 2*trf'", ".option measdgt=6"]
    for k in 'abc':
        L.append(f"vinput{k} {PI[k]} gnd pulse 0 vdd del trf trf pw_case per_b" if k == sw
                 else f"vinput{k} {PI[k]} gnd DC {'vdd' if vals[o.index(k)] else '0'}")
    for out in ['y'] + (['x'] if c['x_toggles'] else []):
        for n in (3, 4):
            L += [f".measure tran td{n}_{out}", f"+ trig v({PI[sw]}) val='vdd*0.5' cross={n}", f"+ targ v({out}) val='vdd*0.5' cross={n}"]
    if data is not None:
        L.append(".data pts")
        for i in range(0, len(names), 8): L.append("+ " + " ".join(names[i:i + 8]))
        for row in data:
            for i in range(0, len(row), 8): L.append("+ " + " ".join(f"{x:.6e}" for x in row[i:i + 8]))
        L.append(".enddata")
        L.append(".tran 1p 'del+2*per_b' sweep data=pts")
    else:
        L.append(".tran 1p 'del+2*per_b'")
    L.append(".end")
    return "\n".join(L) + "\n"

def is_num(t):
    try: float(t); return True
    except ValueError: return False

def parse_mt0_rows(path):
    toks = []
    for ln in open(path):
        if ln.startswith('$') or ln.lower().startswith('.title'): continue
        toks += ln.split()
    low = [t.lower() for t in toks]
    k = low.index('alter#') + 1
    names, vals = low[:k], toks[k:]
    n = len(names)
    return [{names[i]: (float(vals[j + i]) if is_num(vals[j + i]) else float('nan')) for i in range(n)}
            for j in range(0, len(vals) - n + 1, n)]

_job = [0]
def run_job(head, c, rows, names, devnames):
    _job[0] += 1
    tag = f"j{_job[0]}_{c['tag']}"
    os.makedirs(WORKDIR, exist_ok=True)
    data = [[row[d] for d in devnames] for row in rows]
    open(f"{WORKDIR}/{tag}.sp", "w").write(head + testbench(c, data, names))
    subprocess.run([HSPICE, '-i', f'{tag}.sp', '-o', tag], cwd=WORKDIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f = f"{WORKDIR}/{tag}.mt0"
    if not os.path.exists(f): return [None] * len(rows)
    res = parse_mt0_rows(f)
    if len(res) != len(rows): return [None] * len(rows)
    for ext in ('sp', 'mt0', 'lis', 'tr0', 'ac0', 'sw0', 'ic', 'st0', 'pa0', 'valog'):
        try: os.remove(f"{WORKDIR}/{tag}.{ext}")
        except OSError: pass
    return res

def entries_of(c, r):
    if r is None: return None
    ent = []
    for out in ['y'] + (['x'] if c['x_toggles'] else []):
        for n, in_edge in ((3, 'rise'), (4, 'fall')):
            d = r.get(f"td{n}_{out}", float('nan'))
            if d != d or d <= 0: return None
            oe = in_edge if (out == 'x' or c['noninv']) else ('fall' if in_edge == 'rise' else 'rise')
            ent.append((out.upper(), oe, d))
    return ent

# ----------------------------------------------------------------------------- evaluation and score
class Evaluator:
    def __init__(self, head, var, dev):
        self.head, self.var = head, var
        self.devnames = sorted(dev, key=lambda x: int(x[1:])); self.names = [f"w_{d}" for d in self.devnames]
        self.sims = 0
    def evaluate(self, cands, cases):
        rows = [expand(self.var, cd) for cd in cands]
        with ThreadPoolExecutor(max_workers=JOBS) as ex:
            futs = [ex.submit(run_job, self.head, c, rows, self.names, self.devnames) for c in cases]
            outs = [f.result() for f in futs]
        self.sims += len(rows) * len(cases)
        return [{c['tag']: entries_of(c, outs[ci][k]) for ci, c in enumerate(cases)} for k in range(len(cands))]

def score(res):
    ent = []
    for tag, e in res.items():
        if e is None: return (1.0, 1.0, 9.9)
        ent += e
    worst, skew = max(d for _, _, d in ent), 1.0
    for out in ('Y', 'X'):
        r = [d for o, e, d in ent if o == out and e == 'rise']; f = [d for o, e, d in ent if o == out and e == 'fall']
        if r and f: skew = max(skew, max(r) / max(f), max(f) / max(r))
    return (worst * (1 + 10 * max(0.0, skew - SKEW)), worst, skew)

def slowest_cases(res, k):
    per = {t: max(d for _, _, d in e) for t, e in res.items() if e}
    tags = sorted(per, key=per.get, reverse=True)[:k]
    return [c for c in CASES if c['tag'] in tags]

def q(x): return min(max(round(x / GRID) * GRID, LO), HI)

def write_best(path, head_lines, var, best, dev):
    w = expand(var, best)
    L = list(head_lines)
    L += [f".param w_{d} = {w[d] * 1e6:.3f}u" for d in sorted(dev, key=lambda x: int(x[1:]))]
    L.append(testbench(next(c for c in CASES if c['tag'] == 'b_a0_c1')))
    open(path, "w").write("\n".join(L) + "\n")

# ----------------------------------------------------------------------------- main
if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit("usage: python3 search_all_widths.py <netlist.sp>")
    text = open(sys.argv[1]).read(); params = read_params(text)
    lines, dev, init = per_transistor(clean_template(text), params)
    var = build_variables(dev, init, params.get('rp', 2.0))
    head_lines = lines
    head = "\n".join(lines) + "\n" + "\n".join(f".param w_{d} = {init[d]:.6e}" for d in sorted(dev, key=lambda x: int(x[1:]))) + "\n"
    ev = Evaluator(head, var, dev)
    best = {v['name']: v['init'] for v in var}
    print(f"{len(dev)} transistors, {len(var)} independent widths (TIE_INVERTER_PN={TIE_INVERTER_PN}), {len(CASES)} cases")
    print(f"approx. simulations per pass: {len(var) * (G_POINTS * K_ACTIVE + len(CASES)) + N_RAND * (K_ACTIVE + len(CASES))}")
    t0 = time.time()
    full = ev.evaluate([best], CASES)[0]; bs = score(full)
    active = slowest_cases(full, K_ACTIVE)
    print(f"start: worst = {bs[1]*1e12:.2f} ps   skew = {bs[2]:.3f}   (slowest cases: {[c['tag'] for c in active]})")
    log = csv.writer(open('search_all_log.csv', 'w', newline=''))
    log.writerow(['pass', 'variable', 'worst_ps', 'skew'] + [v['name'] for v in var])
    r = R0
    for ps in range(1, PASSES + 1):
        improved = False
        order = var[:]; random.shuffle(order)
        for v in order:                                              # ---- coordinate sweep of one variable
            vals = {q(min(best[v['name']] * math.exp(((2 * i / (G_POINTS - 1)) - 1) * math.log(1 + r)), v['hi'])) for i in range(G_POINTS)}
            vals.add(best[v['name']])
            cands = [dict(best, **{v['name']: x}) for x in sorted(vals)]
            res = ev.evaluate(cands, active)
            k = min(range(len(cands)), key=lambda j: score(res[j])[0])
            if cands[k][v['name']] == best[v['name']]: continue
            f = ev.evaluate([cands[k]], CASES)[0]; s = score(f)       # verify on ALL cases
            if s[0] < bs[0] - MIN_GAIN:
                best, bs, full, improved = cands[k], s, f, True
                active = slowest_cases(full, K_ACTIVE)
                log.writerow([ps, v['name'], f"{bs[1]*1e12:.3f}", f"{bs[2]:.3f}"] + [f"{best[x['name']]*1e6:.4f}" for x in var])
        cands = []                                                    # ---- random joint moves
        for _ in range(N_RAND):
            pick = random.sample(var, random.choice([2, 3, 5]))
            cd = dict(best)
            for v in pick: cd[v['name']] = q(min(best[v['name']] * math.exp(random.uniform(-r, r)), v['hi']))
            cands.append(cd)
        res = ev.evaluate(cands, active)
        k = min(range(len(cands)), key=lambda j: score(res[j])[0])
        f = ev.evaluate([cands[k]], CASES)[0]; s = score(f)
        if s[0] < bs[0] - MIN_GAIN:
            best, bs, full, improved = cands[k], s, f, True; active = slowest_cases(full, K_ACTIVE)
        if not improved: r *= SHRINK
        write_best('best_design.sp', head_lines, var, best, dev)
        print(f"pass {ps}: worst = {bs[1]*1e12:.2f} ps  skew = {bs[2]:.3f}  range = +-{r*100:.0f}%  sims so far {ev.sims}  ({(time.time()-t0)/60:.1f} min)")
    w = expand(var, best)
    print("\nfinal widths (um):")
    for d in sorted(dev, key=lambda x: int(x[1:])): print(f"   {d:4s} {'pmos' if dev[d]['p'] else 'nmos'}  gate={dev[d]['g']:7s} W = {w[d]*1e6:.3f}")
    print(f"\nWORST-CASE DELAY (primary input -> output, all 12 cases) = {bs[1]*1e12:.2f} ps, rise/fall skew = {bs[2]:.3f}")
    print("netlist with the final widths: best_design.sp   |   accepted steps: search_all_log.csv")