.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'

*post the results
.option post
*.option CAPTAB=1 
.global vdd gnd

********************************************************************************
* 1. CIRCUIT DEFINITION
********************************************************************************
*define model
.model n105 nmos level=54
.model p105 pmos level=54

*source declaration
vvdd vdd 0 vdd *syntax:vname pos_node neg_node voltage_value
vgnd gnd 0 0v

*param definitions
.param vdd = 1.05

********************************************************************************
* DESIGN PARAMETERS (nmos widths; every pmos = rp * nmos width)
* Values below = widths of the Custom Compiler schematic (exported netlist)
********************************************************************************
.param rp = 2                                   * P/N width ratio of every gate

*Results from the first run
* .param wb2 = 1.014u            * inv2 (second inverter of the input buffer; its output is the buffer output)
* .param wb3 = 8.855u            * inv3 (complement signals a_not/b_not/c_not)
* .param wb4 = 5.750u            * inv4 (true signals a/b/c)

* .param wsn = 4.535u            * sum gate   (every nmos; output nety)
* .param wcn = 1.165u            * carry gate (every nmos; output netx)

* .param wy1 = 4.695u            * sum   output inverter 1
* .param wy2 = 10.560u           * sum   output inverter 2 (drives the load)
* .param wx1 = 1.815u            * carry output inverter 1
* .param wx2 = 6.830u            * carry output inverter 2 (drives the load)

*Python optimization
* .param wb2 = 1.014u            * inv2 (second inverter of the input buffer; its output is the buffer output)
* .param wb3 = 3.425u            * inv3 (complement signals a_not/b_not/c_not)
* .param wb4 = 4.551u            * inv4 (true signals a/b/c)

* .param wsn = 3.159u            * sum gate   (every nmos; output nety)
* .param wcn = 0.704u            * carry gate (every nmos; output netx)

* .param wy1 = 3.492u            * sum   output inverter 1
* .param wy2 = 11.58u           * sum   output inverter 2 (drives the load)
* .param wx1 = 1.681u            * carry output inverter 1
* .param wx2 = 8.035u            * carry output inverter 2 (drives the load)

*initial hspice coarse sweep
* .param wb2 = 1.014u            * inv2 (second inverter of the input buffer; its output is the buffer output)
* .param wb3 = 3.675u            * inv3 (complement signals a_not/b_not/c_not)
* .param wb4 = 4.1u            * inv4 (true signals a/b/c)

* .param wsn = 2.75u            * sum gate   (every nmos; output nety)
* .param wcn = 0.75u            * carry gate (every nmos; output netx)

* .param wy1 = 3.05u            * sum   output inverter 1
* .param wy2 = 12u           * sum   output inverter 2 (drives the load)
* .param wx1 = 1.8u            * carry output inverter 1
* .param wx2 = 6.5u            * carry output inverter 2 (drives the load)

*refined hspice sweep
.param wb2 = 1.014u
.param wb3 = 3.575u
.param wb4 = 4.670u
.param wsn = 3.345u
.param wcn = 0.765u
.param wy1 = 4.160u
.param wy2 = 9.930u
.param wx1 = 1.730u
.param wx2 = 7.235u


********************************************************************************
* Library          : mylibrary
* Cell             : inverter
* View             : schematic
* View Search List : hspice hspiceD cmos.sch cmos_sch schematic veriloga
* View Stop List   : hspice hspiceD veriloga
********************************************************************************
.subckt inverter vdd vin vout vss
m0 vout vin vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m1 vout vin vss vss n105 w=0.3u l=0.1u nf=1 m=1
.ends inverter

********************************************************************************
* Library          : mylibrary
* Cell             : full_adder
* View             : schematic
* View Search List : hspice hspiceD cmos.sch cmos_sch schematic veriloga
* View Stop List   : hspice hspiceD veriloga
********************************************************************************
.subckt full_adder a_in b_in c_in gnd_1 vdd x y
xi0 vdd a_in net229 gnd_1 inverter
xi1 vdd b_in net231 gnd_1 inverter
xi2 vdd c_in net230 gnd_1 inverter
m35 net196 net229 vdd vdd p105 w='rp*wb2' l=0.1u nf=1 m=1
m32 net196 net229 gnd_1 gnd_1 n105 w=wb2 l=0.1u nf=1 m=1
m36 net200 net231 vdd vdd p105 w='rp*wb2' l=0.1u nf=1 m=1
m33 net200 net231 gnd_1 gnd_1 n105 w=wb2 l=0.1u nf=1 m=1
m37 net204 net230 vdd vdd p105 w='rp*wb2' l=0.1u nf=1 m=1
m34 net204 net230 gnd_1 gnd_1 n105 w=wb2 l=0.1u nf=1 m=1
m41 a_not net196 vdd vdd p105 w='rp*wb3' l=0.1u nf=1 m=1
m38 a_not net196 gnd_1 gnd_1 n105 w=wb3 l=0.1u nf=1 m=1
m42 b_not net200 vdd vdd p105 w='rp*wb3' l=0.1u nf=1 m=1
m39 b_not net200 gnd_1 gnd_1 n105 w=wb3 l=0.1u nf=1 m=1
m43 c_not net204 vdd vdd p105 w='rp*wb3' l=0.1u nf=1 m=1
m40 c_not net204 gnd_1 gnd_1 n105 w=wb3 l=0.1u nf=1 m=1
m44 a a_not vdd vdd p105 w='rp*wb4' l=0.1u nf=1 m=1
m47 a a_not gnd_1 gnd_1 n105 w=wb4 l=0.1u nf=1 m=1
m45 b b_not vdd vdd p105 w='rp*wb4' l=0.1u nf=1 m=1
m48 b b_not gnd_1 gnd_1 n105 w=wb4 l=0.1u nf=1 m=1
m46 c c_not vdd vdd p105 w='rp*wb4' l=0.1u nf=1 m=1
m49 c c_not gnd_1 gnd_1 n105 w=wb4 l=0.1u nf=1 m=1
m20 nety c_not net14_18_20 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
m19 nety c net15_17_19 vdd p105 w='rp*wsn' l=0.1u nf=1 m=1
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
m24 nety a_not net24_25_26 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m23 net21_22_23 b_not net23_25_27 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m22 net21_22_23 b net22_26_28 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m21 nety a net21_22_23 gnd_1 n105 w=wsn l=0.1u nf=1 m=1
m7 netx c_not net6_7 vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m6 net6_7 a_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m5 netx b_not net3_4_5 vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m4 net3_4_5 c_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m3 net3_4_5 a_not vdd vdd p105 w='rp*wcn' l=0.1u nf=1 m=1
m12 net9_10_11_12 c_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m11 net9_10_11_12 a_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m10 net8_10 c_not gnd_1 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m9 netx b_not net9_10_11_12 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m8 netx a_not net8_10 gnd_1 n105 w=wcn l=0.1u nf=1 m=1
m56 net263 nety vdd vdd p105 w='rp*wy1' l=0.1u nf=1 m=1
m54 net263 nety gnd_1 gnd_1 n105 w=wy1 l=0.1u nf=1 m=1
m57 y net263 vdd vdd p105 w='rp*wy2' l=0.1u nf=1 m=1
m55 y net263 gnd_1 gnd_1 n105 w=wy2 l=0.1u nf=1 m=1
m51 net247 netx vdd vdd p105 w='rp*wx1' l=0.1u nf=1 m=1
m50 net247 netx gnd_1 gnd_1 n105 w=wx1 l=0.1u nf=1 m=1
m52 x net247 vdd vdd p105 w='rp*wx2' l=0.1u nf=1 m=1
m53 x net247 gnd_1 gnd_1 n105 w=wx2 l=0.1u nf=1 m=1
.ends full_adder

xfadder0 a_in b_in c_in gnd vdd x y full_adder

********************************************************************************
* 2. TESTBENCH CONFIGURATION
********************************************************************************
.param del = 1n        *initial delay before the first edge
.param trf = 6p        *rise/fall time of the input
.param per_b = 20n     *period
.param pw_b = 'per_b/2 - 2*trf'

* .param del = 0.1u *initial delay before the pulse starts, how long the signal stays at its initial voltage before the first rising edge
* .param trf = 6p *rise time and fall time, how quickly the voltage transitions between LOW and HIGH
* .param per_a = 2u  *period
* .param per_b = 4u
* .param per_c = 8u
* .param pw_a = 'per_a/2 - 2*trf'  *pulse width
* .param pw_b = 'per_b/2 - 2*trf'
* .param pw_c = 'per_c/2 - 2*trf'

* Load = 128 x gate capacitance of the unit inverter (inv1: 0.3u/0.6u), same for x and y
cloadx x gnd 350.4512f
cloady y gnd 350.4512f

*TEST 1: Test the circuit logic
* vinputa a_in gnd pulse 0 vdd del trf trf pw_a per_a
* vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
* vinputc c_in gnd pulse 0 vdd del trf trf pw_c per_c

*TEST 2: only input B switching (a=0, c=1 -> sum = NOT b, carry = b, so both outputs toggle)
* vinputa a_in gnd DC vdd
* vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
* vinputc c_in gnd DC 0

*TEST 3: Only input C is switching, the other 2 stays low
vinputa a_in gnd DC 0
vinputc b_in gnd DC vdd
vinputb c_in gnd pulse 0 vdd del trf trf pw_b per_b

* To check the other inputs afterwards, use one of these instead (only one input switches):
*  A switching:  va a_in = pulse, vb b_in = DC 0,   vc c_in = DC vdd   (and trigger from v(xfadder0.net196))
*  C switching:  va a_in = DC 0,  vb b_in = DC vdd, vc c_in = pulse    (and trigger from v(xfadder0.net204))

********************************************************************************
* 3. MEASUREMENTS: ONLY INPUT B SWITCHING  (2nd edges, to skip start-up effects)
* Delay is measured from the OUTPUT NODE OF THE INPUT BUFFER (net200 = output of inv2 on input b,
* referenced from the top level as xfadder0.net200), NOT from the primary input b_in.
* (Net numbers come from the export: if you re-export the schematic, check they are still the same.)
********************************************************************************
* x = carry = b  (non-inverting) : b rise -> x rise, b fall -> x fall
* y = sum = NOT b (inverting)    : b rise -> y fall, b fall -> y rise

.measure tran tplh_x
+ trig v(c_in) val='vdd*0.5' rise=2
+ targ v(x)               val='vdd*0.5' rise=2

.measure tran tphl_x
+ trig v(c_in) val='vdd*0.5' fall=2
+ targ v(x)               val='vdd*0.5' fall=2

.measure tran tphl_y
+ trig v(c_in) val='vdd*0.5' rise=2
+ targ v(y)               val='vdd*0.5' fall=2

.measure tran tplh_y
+ trig v(c_in) val='vdd*0.5' fall=2
+ targ v(y)               val='vdd*0.5' rise=2

.measure tran tp_x PARAM='(tphl_x+tplh_x)/2'
.measure tran tp_y PARAM='(tphl_y+tplh_y)/2'

* Objective: the WORST of the four delays (used only when optimizing)
.measure tran dmax PARAM='max(max(tphl_x,tplh_x),max(tphl_y,tplh_y))' GOAL=1p


********************************************************************************
* 3. MEASUREMENTS: ONLY INPUT B SWITCHING (a=0, c=1: Y = NOT b, X = b)
*    cross=3 -> 2nd rising edge of the input, cross=4 -> 2nd falling edge
*    (works for any polarity, and skips the start-up edges)
********************************************************************************
* .measure tran td3_y_pi  trig v(b_in) val='vdd*0.5' cross=3
* +                       targ v(y)    val='vdd*0.5' cross=3
* .measure tran td4_y_pi  trig v(b_in) val='vdd*0.5' cross=4
* +                       targ v(y)    val='vdd*0.5' cross=4
* .measure tran td3_x_pi  trig v(b_in) val='vdd*0.5' cross=3
* +                       targ v(x)    val='vdd*0.5' cross=3
* .measure tran td4_x_pi  trig v(b_in) val='vdd*0.5' cross=4
* +                       targ v(x)    val='vdd*0.5' cross=4

* * ---- worst of the four delays for each definition
* * .measure tran dmax_buf PARAM='max(max(td3_y_buf,td4_y_buf),max(td3_x_buf,td4_x_buf))'
* .measure tran dmax_pi  PARAM='max(max(td3_y_pi,td4_y_pi),max(td3_x_pi,td4_x_pi))'


********************************************************************************
* 4. ANALYSIS
********************************************************************************
.option delmax=2p

* Plain run: evaluates the design above (this is the active analysis)
.tran 1p 'del+2*per_b'

* Manual sweep
* .tran 1p 'del+2*per_b' sweep wx2 lin 9 5u 9u
* .tran 1p 'del+2*per_b' sweep wx1 lin 9 1.2u 2.4u
* .tran 1p 'del+2*per_b' sweep wcn lin 9 0.5u 0.9u
* .tran 1p 'del+2*per_b' sweep wy2 lin 9 9u 15u
* .tran 1p 'del+2*per_b' sweep wy1 lin 9 2.6u 4.4u
* .tran 1p 'del+2*per_b' sweep wsn lin 9 2.6u 3.8u
* .tran 1p 'del+2*per_b' sweep wb3 lin 9 2.8u 4.2u
* .tran 1p 'del+2*per_b' sweep wb4 lin 9 3.6u 5.6u

* .probe tran v(a_in) v(b_in) v(c_in) v(xfadder0.net200) v(x) v(y)

.end