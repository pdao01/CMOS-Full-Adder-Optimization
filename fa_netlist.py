#!/usr/bin/env python3
"""
fa_netlist.py - builds the full_adder netlist in the same format and syntax as your hand-written one.
Transistor widths are .param values (like your old w0..w28 params), so only the .param block changes
between designs.  Both fa_opt.py (timing optimizer) and logic_tests.py (functional tests) import this file.
"""
import itertools, json

VDD_V          = 1.05
WN_REF, WP_REF = 0.3, 0.6            # um: balanced inverter from the previous lab
WMIN, WMAX     = 0.3, 30.0           # um
LOAD_MODE      = 'cap'               # 'cap': cloadx/cloady = LOAD_CAP (your netlist) | 'inv': input of an m=128 inverter
LOAD_CAP       = '350.4512f'         # = 128 x gate capacitance you measured (check your TODO!)
LOAD_M         = 128

LIB = """.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'
"""

# series depth of every device role (sets the width: N = 0.3*depth*scale, P = 0.6*depth*scale)
DEPTH = {'c_ac': 2, 'c_b': 2, 'c_par': 2, 's_a': 3, 's_b': 3, 's_c': 3}
ROLE_LIMITS = {r: (WMIN / (WN_REF * k), WMAX / (WP_REF * k)) for r, k in DEPTH.items()}

# (name, drain, gate, source, type, role) - copied from your netlist (m10 source at gnd_1)
CARRY = [('m7', 'x', 'c_not', 'net6_7', 'p', 'c_ac'), ('m6', 'net6_7', 'a_not', 'vdd', 'p', 'c_ac'),
         ('m5', 'x', 'b_not', 'net3_4_5', 'p', 'c_b'),
         ('m4', 'net3_4_5', 'c_not', 'vdd', 'p', 'c_par'), ('m3', 'net3_4_5', 'a_not', 'vdd', 'p', 'c_par'),
         ('m12', 'net9_10_11_12', 'c_not', 'gnd_1', 'n', 'c_par'),
         ('m11', 'net9_10_11_12', 'a_not', 'gnd_1', 'n', 'c_par'),
         ('m10', 'net8_10', 'c_not', 'gnd_1', 'n', 'c_ac'),
         ('m9', 'x', 'b_not', 'net9_10_11_12', 'n', 'c_b'), ('m8', 'x', 'a_not', 'net8_10', 'n', 'c_ac')]
SUM = [('m20', 'y', 'c_not', 'net14_18_20', 'p', 's_c'), ('m19', 'y', 'c', 'net15_17_19', 'p', 's_c'),
       ('m18', 'net14_18_20', 'b_not', 'net_16_17_18', 'p', 's_b'),
       ('m17', 'net15_17_19', 'b', 'net_16_17_18', 'p', 's_b'),
       ('m16', 'net_16_17_18', 'a_not', 'vdd', 'p', 's_a'),
       ('m15', 'net15_17_19', 'b_not', 'net13_14_15', 'p', 's_b'),
       ('m14', 'net14_18_20', 'b', 'net13_14_15', 'p', 's_b'),
       ('m13', 'net13_14_15', 'a', 'vdd', 'p', 's_a'),
       ('m28', 'net22_26_28', 'c_not', 'gnd_1', 'n', 's_c'), ('m27', 'net23_25_27', 'c', 'gnd_1', 'n', 's_c'),
       ('m26', 'net24_25_26', 'b_not', 'net22_26_28', 'n', 's_b'),
       ('m25', 'net24_25_26', 'b', 'net23_25_27', 'n', 's_b'),
       ('m24', 'y', 'a_not', 'net24_25_26', 'n', 's_a'),
       ('m23', 'net21_22_23', 'b_not', 'net23_25_27', 'n', 's_b'),
       ('m22', 'net21_22_23', 'b', 'net22_26_28', 'n', 's_b'),
       ('m21', 'y', 'a', 'net21_22_23', 'n', 's_a')]

bit  = lambda s, i: (s >> i) & 1
COUT = lambda s: int(bin(s).count('1') >= 2)
SUMF = lambda s: bin(s).count('1') & 1

def clipw(w): return min(max(w, WMIN), WMAX)

def initial_design():
    """your current circuit: all logic at 0.6/0.3, inverter 2 at 0.6/0.3, no added inverters"""
    return dict(s2=1.0, roles={r: (0.5 if r[0] == 'c' else 1/3) for r in DEPTH}, chx=[], chy=[])

def widths(d):
    w = {}
    for role, k in DEPTH.items():
        g = d['roles'][role]
        w[f'w_{role}_p'] = clipw(WP_REF * k * g)
        w[f'w_{role}_n'] = clipw(WN_REF * k * g)
    w['wp_i2'], w['wn_i2'] = clipw(WP_REF * d['s2']), clipw(WN_REF * d['s2'])
    for tag, key in (('x', 'chx'), ('y', 'chy')):
        for j, s in enumerate(d[key], 1):
            w[f'wp_{tag}{j}'], w[f'wn_{tag}{j}'] = clipw(WP_REF * s), clipw(WN_REF * s)
    return w

def header(post=False, vdd=VDD_V):
    s = LIB + "\n"
    if post:
        s += "*post the results\n.option post\n.option CAPTAB=1 \n"
    s += (".global vdd gnd\n\n*define model\n.model n105 nmos level=54\n.model p105 pmos level=54\n\n"
          "*source declaration\nvvdd vdd 0 vdd *syntax:vname pos_node neg_node voltage_value\nvgnd gnd 0 0v\n\n"
          f"*param definitions\n.param vdd = {vdd}\n")
    return s

def circuit(d, post=False, vdd=VDD_V, load_mode=None):
    """header + widths + subcircuits + instance + output loads (no testbench)"""
    load_mode = load_mode or LOAD_MODE
    Kx, Ky = len(d['chx']), len(d['chy'])
    xn = 'x_int' if Kx else 'x'
    yn = 'y_int' if Ky else 'y'
    node = lambda n: {'x': xn, 'y': yn}.get(n, n)
    W = widths(d)
    L = [header(post, vdd), "* transistor widths (set by the optimizer)"]
    L += [f".param {k}={v:.4f}u" for k, v in W.items()]
    L += ["", "*" * 80, "* Cell: inverter (fixed first inverter of every input buffer)", "*" * 80,
          ".subckt inverter vdd vin vout vss",
          "m0 vout vin vdd vdd p105 w=0.6u l=0.1u nf=1 m=1",
          "m1 vout vin vss vss n105 w=0.3u l=0.1u nf=1 m=1", ".ends inverter", "",
          "* sized inverter (second buffer inverter and added inverters)",
          ".subckt inverter_w vdd vin vout vss wn=0.3u wp=0.6u",
          "m0 vout vin vdd vdd p105 w=wp l=0.1u nf=1 m=1",
          "m1 vout vin vss vss n105 w=wn l=0.1u nf=1 m=1", ".ends inverter_w", ""]
    if load_mode == 'inv':
        L += ["* load = input of an m=128 inverter", ".subckt inverter_m vdd vin vout vss mm=1",
              "m0 vout vin vdd vdd p105 w=0.6u l=0.1u nf=1 m=mm",
              "m1 vout vin vss vss n105 w=0.3u l=0.1u nf=1 m=mm", ".ends inverter_m", ""]
    L += ["*" * 80, "* Cell: full_adder", "*" * 80,
          ".subckt full_adder a_in b_in c_in gnd_1 vdd x y",
          "xi29 vdd a_not a gnd_1 inverter_w wn=wn_i2 wp=wp_i2",
          "xi30 vdd b_not b gnd_1 inverter_w wn=wn_i2 wp=wp_i2",
          "xi31 vdd c_not c gnd_1 inverter_w wn=wn_i2 wp=wp_i2",
          "xi2 vdd c_in c_not gnd_1 inverter", "xi1 vdd b_in b_not gnd_1 inverter",
          "xi0 vdd a_in a_not gnd_1 inverter"]
    for name, dr, ga, so, kind, role in SUM + CARRY:
        model = 'p105' if kind == 'p' else 'n105'
        body = 'vdd' if kind == 'p' else 'gnd_1'
        L.append(f"{name} {node(dr)} {ga} {so} {body} {model} w=w_{role}_{kind} l=0.1u nf=1 m=1")
    for tag, src, K in (('x', xn, Kx), ('y', yn, Ky)):          # added inverter chains
        nodes = [src] + [f"k{tag}{j}" for j in range(1, K)] + [tag]
        for j in range(1, K + 1):
            L.append(f"xk{tag}{j} vdd {nodes[j-1]} {nodes[j]} gnd_1 inverter_w wn=wn_{tag}{j} wp=wp_{tag}{j}")
    L += [".ends full_adder", "", "xfadder0 a_in b_in c_in gnd vdd x y full_adder", ""]
    if load_mode == 'inv':
        L += [f"xloadx vdd x ldx gnd inverter_m mm={LOAD_M}", f"xloady vdd y ldy gnd inverter_m mm={LOAD_M}"]
    else:
        L += [f"cloadx x gnd {LOAD_CAP}", f"cloady y gnd {LOAD_CAP}"]
    return "\n".join(L) + "\n"

# ----------------------------- stimulus helpers -----------------------------
def euler_edges(edges, start=0):
    """order directed edges (s, t, tag) into one continuous walk that uses every edge exactly once"""
    adj = {}
    for e in edges:
        adj.setdefault(e[0], []).append(e)
    stack, out = [(start, None)], []
    while stack:
        v, e = stack[-1]
        if adj.get(v):
            ne = adj[v].pop()
            stack.append((ne[1], ne))
        else:
            stack.pop(); out.append(e)
    return out[::-1][1:]

def single_bit_edges():
    return [(s, s ^ (1 << k), {}) for s in range(8) for k in range(3)]

def pwl_sources(windows, trf, t_win, vdd):
    """windows: list of (state_from, state_to, offsets{input: seconds}); window k starts at (k+1)*t_win"""
    pts = {i: [(0.0, vdd * bit(windows[0][0], b))] for b, i in enumerate('abc')}
    for k, (s, t, off) in enumerate(windows):
        t0 = (k + 1) * t_win
        for b, i in enumerate('abc'):
            if bit(s, b) != bit(t, b):
                ts = t0 + off.get(i, 0.0)
                pts[i] += [(ts, vdd * bit(s, b)), (ts + trf, vdd * bit(t, b))]
    tend = (len(windows) + 1) * t_win
    lines = []
    for i in 'abc':
        pts[i].append((tend, pts[i][-1][1]))
        ch = [" ".join(f"{t:.6e} {v:.4f}" for t, v in pts[i][j:j + 4]) for j in range(0, len(pts[i]), 4)]
        lines.append(f"vinput{i} {i}_in gnd pwl(\n+ " + "\n+ ".join(ch) + ")")
    return lines, tend

def save_design(d, path="best_design.json", extra=None):
    with open(path, "w") as f:
        json.dump(dict(design=d, **(extra or {})), f, indent=1)

def load_design(path="best_design.json"):
    try:
        with open(path) as f:
            return json.load(f)['design']
    except FileNotFoundError:
        return None