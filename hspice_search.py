#!/usr/bin/env python3
"""
Local random search that drives HSPICE.
Usage:  python3 hspice_search.py full_adder_opt.sp
Needs:  the 'hspice' command on the PATH (or set HSPICE_CMD), and the netlist below with PLAIN-NUMBER .param lines.
"""
import re, sys, os, random, math, subprocess, csv

HSPICE   = os.environ.get("HSPICE_CMD", "hspice")
PARAMS   = ['wb3', 'wb4', 'wsn', 'wcn', 'wy1', 'wy2', 'wx1', 'wx2']   # wb2 stays fixed
LO, HI   = 0.3e-6, 15e-6          # nmos width limits (pmos = rp*Wn <= 30u)
GRID     = 0.005e-6               # round widths to 5 nm
N_CAND   = 40                     # candidates per HSPICE run
ITERS    = 12                     # number of rounds
R0, SHRINK = 0.15, 0.6            # first search range (+-15 %), shrink factor when a round does not improve
SKEW_MAX = 1.10                   # allowed rise/fall ratio of each output
WORKDIR  = 'search_runs'
UNITS    = {'f': 1e-15, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, '': 1.0}

def parse_val(s):
    m = re.fullmatch(r'([0-9.]+(?:[eE][+-]?\d+)?)([a-zA-Z]*)', s.strip())
    if not m or m.group(2).lower() not in UNITS:
        return None                                   # expression such as 'per_b/2 - 2*trf' -> not a plain number
    return float(m.group(1)) * UNITS[m.group(2).lower()]

def read_start(text):
    p = {}
    for ln in text.splitlines():
        if ln.lstrip().startswith('*'):
            continue
        m = re.match(r'\s*\.param\s+(\w+)\s*=\s*([^\s*]+)', ln, re.I)
        if m:
            v = parse_val(m.group(2))
            if v is not None:                         # keep plain numbers only
                p[m.group(1).lower()] = v
    return p

def make_netlist(template, rows):
    out = []
    for ln in template.splitlines():
        s = ln.strip().lower()
        if re.match(r'\*?\s*\.tran', s) or re.match(r'\.option\s+post', s):
            continue                                   # drop old analyses and waveform output
        if s == '.end':
            out.append('.option measdgt=6')
            out.append('.data pts')
            out.append('+ ' + ' '.join(PARAMS))
            for r in rows:
                out.append('+ ' + ' '.join(f'{r[k]:.6e}' for k in PARAMS))
            out.append('.enddata')
            out.append(".tran 1p 'del+2*per_b' sweep data=pts")
        out.append(ln)
    return '\n'.join(out) + '\n'

def is_num(t):
    try: float(t); return True
    except ValueError: return False

def parse_mt0(path):
    toks = []
    for ln in open(path):
        if ln.startswith('$') or ln.lower().startswith('.title'):
            continue
        toks += ln.split()
    i, names = 0, []
    while i < len(toks) and not is_num(toks[i]):
        names.append(toks[i].lower()); i += 1
    vals = [float(t) if is_num(t) else float('nan') for t in toks[i:]]
    n = len(names)
    return [dict(zip(names, vals[k:k + n])) for k in range(0, len(vals) - n + 1, n)]

def score(r):
    d = [r.get(k, float('nan')) for k in ('tplh_x', 'tphl_x', 'tphl_y', 'tplh_y')]
    if any((x != x) or x <= 0 for x in d):
        return 1.0                                      # failed run -> huge score
    skew = max(max(d[0], d[1]) / min(d[0], d[1]), max(d[2], d[3]) / min(d[2], d[3]))
    return max(d) * (1 + 10 * max(0.0, skew - SKEW_MAX))

def run_batch(template, rows, tag):
    os.makedirs(WORKDIR, exist_ok=True)
    with open(f'{WORKDIR}/{tag}.sp', 'w') as f:
        f.write(make_netlist(template, rows))
    subprocess.run([HSPICE, '-i', f'{tag}.sp', '-o', tag], cwd=WORKDIR,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    res = parse_mt0(f'{WORKDIR}/{tag}.mt0')
    if len(res) != len(rows):
        sys.exit(f'{tag}: expected {len(rows)} result rows, got {len(res)} (check {WORKDIR}/{tag}.lis)')
    return res

def candidates(best, r):
    rows = []
    for _ in range(N_CAND):
        k = random.choice([1, 2, len(PARAMS)])           # perturb 1, 2 or all parameters
        pick = set(random.sample(PARAMS, k))
        c = {}
        for p in PARAMS:
            v = best[p] * math.exp(random.uniform(-r, r)) if p in pick else best[p]
            v = min(max(v, LO), HI)
            c[p] = round(v / GRID) * GRID
        rows.append(c)
    return rows

if __name__ == '__main__':
    template = open(sys.argv[1]).read()
    start = read_start(template)
    best = {p: start[p] for p in PARAMS}
    log = open('search_log.csv', 'w', newline=''); w = csv.writer(log)
    w.writerow(['round'] + PARAMS + ['dmax_ps', 'score_ps'])
    res = run_batch(template, [best], 'baseline')
    best_score, best_res = score(res[0]), res[0]
    print(f"baseline: dmax = {best_res['dmax']*1e12:.3f} ps  (score {best_score*1e12:.3f})")
    r = R0
    for it in range(1, ITERS + 1):
        rows = candidates(best, r)
        res = run_batch(template, rows, f'round{it}')
        for row, rr in zip(rows, res):
            w.writerow([it] + [f'{row[p]:.4e}' for p in PARAMS] + [f"{rr['dmax']*1e12:.3f}", f'{score(rr)*1e12:.3f}'])
        i = min(range(len(rows)), key=lambda j: score(res[j]))
        if score(res[i]) < best_score - 0.05e-12:
            best, best_score, best_res = rows[i], score(res[i]), res[i]
        else:
            r *= SHRINK
        print(f"round {it:2d}: best dmax = {best_res['dmax']*1e12:.3f} ps   range = +-{r*100:.0f}%")
    log.close()
    print('\n--- final: paste into the netlist ---')
    for p in PARAMS:
        print(f'.param {p} = {best[p]*1e6:.3f}u')
    print('\nfinal delays (ps):', {k: round(best_res[k] * 1e12, 2) for k in ('tplh_x', 'tphl_x', 'tphl_y', 'tplh_y', 'dmax')})