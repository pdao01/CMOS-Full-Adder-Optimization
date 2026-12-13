.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'

*.option post
*.option CAPTAB=1 
.global vdd gnd

********************************************************************************
* 1. CIRCUIT DEFINITION
********************************************************************************
.model n105 nmos level=54
.model p105 pmos level=54

vvdd vdd 0 vdd
vgnd gnd 0 0v
.param vdd = 1.05

********************************************************************************
* DESIGN PARAMETERS: start = python result; HSPICE refines them.
* Syntax: .param name = OPTw(initial, min, max)
********************************************************************************
.param rp = 2                                   * P/N ratio of every gate (not optimized)

.param wb2 = 1.014u                             * buffer inverter 2: FIXED (its delay is not counted)
.param wb3 = OPTw(3.425u, 1.0u, 10u)            * inverter 3 (drives complement pins)
.param wb4 = OPTw(4.551u, 1.5u, 12u)            * inverter 4 (drives true pins)

.param wsn = OPTw(3.159u, 1.0u, 9u)             * sum gate nmos width (pmos = rp*wsn)
.param wcn = OPTw(0.704u, 0.3u, 2u)             * carry gate nmos width (pmos = rp*wcn)

.param wy1 = OPTw(3.492u, 1.0u, 10u)            * sum   output inverter 1
.param wy2 = OPTw(11.58u, 4.0u, 15u)            * sum   output inverter 2
.param wx1 = OPTw(1.681u, 0.5u, 5u)             * carry output inverter 1
.param wx2 = OPTw(8.035u, 3.0u, 15u)            * carry output inverter 2

********************************************************************************
.subckt inverter vdd vin vout vss wn=0.3u wp=0.6u
m0 vout vin vdd vdd p105 w=wp l=0.1u nf=1 m=1
m1 vout vin vss vss n105 w=wn l=0.1u nf=1 m=1
.ends inverter

********************************************************************************
.subckt full_adder a_in b_in c_in gnd_1 vdd x y
* inv1 + inv2 = input buffer (output node x_b2); inv3 (x_not) and inv4 (x) are added
xia1 vdd a_in a_b1  gnd_1 inverter
xia2 vdd a_b1 a_b2  gnd_1 inverter wn=wb2 wp='rp*wb2'
xia3 vdd a_b2 a_not gnd_1 inverter wn=wb3 wp='rp*wb3'
xia4 vdd a_not a    gnd_1 inverter wn=wb4 wp='rp*wb4'

xib1 vdd b_in b_b1  gnd_1 inverter
xib2 vdd b_b1 b_b2  gnd_1 inverter wn=wb2 wp='rp*wb2'
xib3 vdd b_b2 b_not gnd_1 inverter wn=wb3 wp='rp*wb3'
xib4 vdd b_not b    gnd_1 inverter wn=wb4 wp='rp*wb4'

xic1 vdd c_in c_b1  gnd_1 inverter
xic2 vdd c_b1 c_b2  gnd_1 inverter wn=wb2 wp='rp*wb2'
xic3 vdd c_b2 c_not gnd_1 inverter wn=wb3 wp='rp*wb3'
xic4 vdd c_not c    gnd_1 inverter wn=wb4 wp='rp*wb4'

* ---- sum gate (output y_g)
m20 y_g c_not net14_18_20 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m19 y_g c net15_17_19 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m18 net14_18_20 b_not net_16_17_18 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m17 net15_17_19 b net_16_17_18 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m16 net_16_17_18 a_not vdd vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m15 net15_17_19 b_not net13_14_15 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m14 net14_18_20 b net13_14_15 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m13 net13_14_15 a vdd vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m28 net22_26_28 c_not gnd_1 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m27 net23_25_27 c gnd_1 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m26 net24_25_26 b_not net22_26_28 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m25 net24_25_26 b net23_25_27 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m24 y_g a_not net24_25_26 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m23 net21_22_23 b_not net23_25_27 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m22 net21_22_23 b net22_26_28 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m21 y_g a net21_22_23 gnd_1 n105 w=wsn l=0.1u nf=1 m=1

* ---- carry gate (output x_g)
m7 x_g c_not net6_7 vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m6 net6_7 a_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m5 x_g b_not net3_4_5 vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m4 net3_4_5 c_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m3 net3_4_5 a_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m12 net9_10_11_12 c_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m11 net9_10_11_12 a_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m10 net8_10 c_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m9 x_g b_not net9_10_11_12 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m8 x_g a_not net8_10 gnd_1 n105 w=wcn l=0.1u nf=1 m=1

* ---- added output inverters
xiy1 vdd y_g y_m gnd_1 inverter wn=wy1 wp='rp*wy1'
xiy2 vdd y_m y   gnd_1 inverter wn=wy2 wp='rp*wy2'
xix1 vdd x_g x_m gnd_1 inverter wn=wx1 wp='rp*wx1'
xix2 vdd x_m x   gnd_1 inverter wn=wx2 wp='rp*wx2'
.ends full_adder

xfadder0 a_in b_in c_in gnd vdd x y full_adder

********************************************************************************
* 2. TESTBENCH
********************************************************************************
.param del = 1n
.param trf = 6p
.param per_b = 20n
.param pw_b = 'per_b/2 - 2*trf'

cloadx x gnd 350.4512f
cloady y gnd 350.4512f

* only input B switching (a=0, c=1 -> carry = b, sum = NOT b)
vinputa a_in gnd DC 0
vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
vinputc c_in gnd DC vdd

********************************************************************************
* 3. MEASUREMENTS (from the input-buffer output node b_b2 to the outputs)
********************************************************************************
.measure tran tplh_x
+ trig v(xfadder0.b_b2) val='vdd*0.5' rise=2
+ targ v(x)             val='vdd*0.5' rise=2

.measure tran tphl_x
+ trig v(xfadder0.b_b2) val='vdd*0.5' fall=2
+ targ v(x)             val='vdd*0.5' fall=2

.measure tran tphl_y
+ trig v(xfadder0.b_b2) val='vdd*0.5' rise=2
+ targ v(y)             val='vdd*0.5' fall=2

.measure tran tplh_y
+ trig v(xfadder0.b_b2) val='vdd*0.5' fall=2
+ targ v(y)             val='vdd*0.5' rise=2

.measure tran tp_x PARAM='(tphl_x+tplh_x)/2'
.measure tran tp_y PARAM='(tphl_y+tplh_y)/2'

* objective: worst of the four delays (unreachable goal -> optimizer keeps minimizing)
.measure tran dmax PARAM='max(max(tphl_x,tplh_x),max(tphl_y,tplh_y))' GOAL=1p

********************************************************************************
* 4. OPTIMIZATION
********************************************************************************
.option delmax=2p
.model optmod opt itropt=100 relin=1e-5 relout=1e-6 difsiz=1e-2 close=1

.tran 1p 'del+2*per_b' sweep optimize=OPTw results=dmax model=optmod

.end