.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'

*post the results
*.option CAPTAB=1
.option post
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

* NEW OPTIMIZATION FOR ALL TRANSISTORS WIDTHS
.param w_m3 = 1.530u
.param w_m4 = 1.670u
.param w_m5 = 1.400u
.param w_m6 = 1.530u
.param w_m7 = 1.400u
.param w_m8 = 0.835u
.param w_m9 = 0.765u
.param w_m10 = 0.765u
.param w_m11 = 0.765u
.param w_m12 = 0.540u
.param w_m13 = 6.130u
.param w_m14 = 6.690u
.param w_m15 = 6.690u
.param w_m16 = 7.970u
.param w_m17 = 4.450u
.param w_m18 = 4.320u
.param w_m19 = 6.690u
.param w_m20 = 4.260u
.param w_m21 = 3.340u
.param w_m22 = 3.345u
.param w_m23 = 2.510u
.param w_m24 = 2.575u
.param w_m25 = 3.345u
.param w_m26 = 2.575u
.param w_m27 = 4.350u
.param w_m28 = 3.415u
.param w_m32 = 0.960u
.param w_m33 = 1.105u
.param w_m34 = 1.105u
.param w_m35 = 1.920u
.param w_m36 = 2.210u
.param w_m37 = 2.210u
.param w_m38 = 2.835u
.param w_m39 = 3.575u
.param w_m40 = 3.275u
.param w_m41 = 5.670u
.param w_m42 = 7.150u
.param w_m43 = 6.550u
.param w_m44 = 8.600u
.param w_m45 = 9.340u
.param w_m46 = 9.340u
.param w_m47 = 4.300u
.param w_m48 = 4.670u
.param w_m49 = 4.670u
.param w_m50 = 1.730u
.param w_m51 = 3.460u
.param w_m52 = 13.260u
.param w_m53 = 6.630u
.param w_m54 = 4.160u
.param w_m55 = 9.930u
.param w_m56 = 8.320u
.param w_m57 = 19.860u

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
m35 net196 net229 vdd vdd p105 w=w_m35 l=0.1u nf=1 m=1
m32 net196 net229 gnd_1 gnd_1 n105 w=w_m32 l=0.1u nf=1 m=1
m36 net200 net231 vdd vdd p105 w=w_m36 l=0.1u nf=1 m=1
m33 net200 net231 gnd_1 gnd_1 n105 w=w_m33 l=0.1u nf=1 m=1
m37 net204 net230 vdd vdd p105 w=w_m37 l=0.1u nf=1 m=1
m34 net204 net230 gnd_1 gnd_1 n105 w=w_m34 l=0.1u nf=1 m=1
m41 a_not net196 vdd vdd p105 w=w_m41 l=0.1u nf=1 m=1
m38 a_not net196 gnd_1 gnd_1 n105 w=w_m38 l=0.1u nf=1 m=1
m42 b_not net200 vdd vdd p105 w=w_m42 l=0.1u nf=1 m=1
m39 b_not net200 gnd_1 gnd_1 n105 w=w_m39 l=0.1u nf=1 m=1
m43 c_not net204 vdd vdd p105 w=w_m43 l=0.1u nf=1 m=1
m40 c_not net204 gnd_1 gnd_1 n105 w=w_m40 l=0.1u nf=1 m=1
m44 a a_not vdd vdd p105 w=w_m44 l=0.1u nf=1 m=1
m47 a a_not gnd_1 gnd_1 n105 w=w_m47 l=0.1u nf=1 m=1
m45 b b_not vdd vdd p105 w=w_m45 l=0.1u nf=1 m=1
m48 b b_not gnd_1 gnd_1 n105 w=w_m48 l=0.1u nf=1 m=1
m46 c c_not vdd vdd p105 w=w_m46 l=0.1u nf=1 m=1
m49 c c_not gnd_1 gnd_1 n105 w=w_m49 l=0.1u nf=1 m=1
m20 nety c_not net14_18_20 vdd p105 w=w_m20 l=0.1u nf=1 m=1
m19 nety c net15_17_19 vdd p105 w=w_m19 l=0.1u nf=1 m=1
m18 net14_18_20 b_not net_16_17_18 vdd p105 w=w_m18 l=0.1u nf=1 m=1
m17 net15_17_19 b net_16_17_18 vdd p105 w=w_m17 l=0.1u nf=1 m=1
m16 net_16_17_18 a_not vdd vdd p105 w=w_m16 l=0.1u nf=1 m=1
m15 net15_17_19 b_not net13_14_15 vdd p105 w=w_m15 l=0.1u nf=1 m=1
m14 net14_18_20 b net13_14_15 vdd p105 w=w_m14 l=0.1u nf=1 m=1
m13 net13_14_15 a vdd vdd p105 w=w_m13 l=0.1u nf=1 m=1
m28 net22_26_28 c_not gnd_1 gnd_1 n105 w=w_m28 l=0.1u nf=1 m=1
m27 net23_25_27 c gnd_1 gnd_1 n105 w=w_m27 l=0.1u nf=1 m=1
m26 net24_25_26 b_not net22_26_28 gnd_1 n105 w=w_m26 l=0.1u nf=1 m=1
m25 net24_25_26 b net23_25_27 gnd_1 n105 w=w_m25 l=0.1u nf=1 m=1
m24 nety a_not net24_25_26 gnd_1 n105 w=w_m24 l=0.1u nf=1 m=1
m23 net21_22_23 b_not net23_25_27 gnd_1 n105 w=w_m23 l=0.1u nf=1 m=1
m22 net21_22_23 b net22_26_28 gnd_1 n105 w=w_m22 l=0.1u nf=1 m=1
m21 nety a net21_22_23 gnd_1 n105 w=w_m21 l=0.1u nf=1 m=1
m7 netx c_not net6_7 vdd p105 w=w_m7 l=0.1u nf=1 m=1
m6 net6_7 a_not vdd vdd p105 w=w_m6 l=0.1u nf=1 m=1
m5 netx b_not net3_4_5 vdd p105 w=w_m5 l=0.1u nf=1 m=1
m4 net3_4_5 c_not vdd vdd p105 w=w_m4 l=0.1u nf=1 m=1
m3 net3_4_5 a_not vdd vdd p105 w=w_m3 l=0.1u nf=1 m=1
m12 net9_10_11_12 c_not gnd_1 gnd_1 n105 w=w_m12 l=0.1u nf=1 m=1
m11 net9_10_11_12 a_not gnd_1 gnd_1 n105 w=w_m11 l=0.1u nf=1 m=1
m10 net8_10 c_not gnd_1 gnd_1 n105 w=w_m10 l=0.1u nf=1 m=1
m9 netx b_not net9_10_11_12 gnd_1 n105 w=w_m9 l=0.1u nf=1 m=1
m8 netx a_not net8_10 gnd_1 n105 w=w_m8 l=0.1u nf=1 m=1
m56 net263 nety vdd vdd p105 w=w_m56 l=0.1u nf=1 m=1
m54 net263 nety gnd_1 gnd_1 n105 w=w_m54 l=0.1u nf=1 m=1
m57 y net263 vdd vdd p105 w=w_m57 l=0.1u nf=1 m=1
m55 y net263 gnd_1 gnd_1 n105 w=w_m55 l=0.1u nf=1 m=1
m51 net247 netx vdd vdd p105 w=w_m51 l=0.1u nf=1 m=1
m50 net247 netx gnd_1 gnd_1 n105 w=w_m50 l=0.1u nf=1 m=1
m52 x net247 vdd vdd p105 w=w_m52 l=0.1u nf=1 m=1
m53 x net247 gnd_1 gnd_1 n105 w=w_m53 l=0.1u nf=1 m=1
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
vinputa a_in gnd DC 0
vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
vinputc c_in gnd DC vdd

*TEST 3: Only input C is switching, the other 2 stays low
* vinputa a_in gnd DC 0
* vinputc b_in gnd DC vdd
* vinputb c_in gnd pulse 0 vdd del trf trf pw_b per_b

********** generated case b_a0_c1 **********
* .param pw_case = 'per_b/2 - 2*trf'
* .option measdgt=6
* vinputa a_in gnd DC 0
* vinputb b_in gnd pulse 0 vdd del trf trf pw_case per_b
* vinputc c_in gnd DC vdd

********************************************************************************
* 3. MEASUREMENTS: ONLY INPUT B SWITCHING  (2nd edges, to skip start-up effects)
* Delay is measured from the OUTPUT NODE OF THE INPUT BUFFER (net200 = output of inv2 on input b,
* referenced from the top level as xfadder0.net200), NOT from the primary input b_in.
* (Net numbers come from the export: if you re-export the schematic, check they are still the same.)
********************************************************************************
* x = carry = b  (non-inverting) : b rise -> x rise, b fall -> x fall
* y = sum = NOT b (inverting)    : b rise -> y fall, b fall -> y rise

* .measure tran tplh_x
* + trig v(b_in) val='vdd*0.5' rise=2
* + targ v(x)               val='vdd*0.5' rise=2

* .measure tran tphl_x
* + trig v(b_in) val='vdd*0.5' fall=2
* + targ v(x)               val='vdd*0.5' fall=2

* .measure tran tphl_y
* + trig v(b_in) val='vdd*0.5' rise=2
* + targ v(y)               val='vdd*0.5' fall=2

* .measure tran tplh_y
* + trig v(b_in) val='vdd*0.5' fall=2
* + targ v(y)               val='vdd*0.5' rise=2

* .measure tran tp_x PARAM='(tphl_x+tplh_x)/2'
* .measure tran tp_y PARAM='(tphl_y+tplh_y)/2'

* * * Objective: the WORST of the four delays (used only when optimizing)
* .measure tran dmax PARAM='max(max(tphl_x,tplh_x),max(tphl_y,tplh_y))' GOAL=1p

.measure tran td3_y
+ trig v(b_in) val='vdd*0.5' cross=3
+ targ v(y) val='vdd*0.5' cross=3
.measure tran td4_y
+ trig v(b_in) val='vdd*0.5' cross=4
+ targ v(y) val='vdd*0.5' cross=4
.measure tran td3_x
+ trig v(b_in) val='vdd*0.5' cross=3
+ targ v(x) val='vdd*0.5' cross=3
.measure tran td4_x
+ trig v(b_in) val='vdd*0.5' cross=4
+ targ v(x) val='vdd*0.5' cross=4

********************************************************************************
* 4. ANALYSIS
********************************************************************************
.option delmax=2p

* Plain run: evaluates the design above (this is the active analysis)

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

.tran 1p 'del+2*per_b'

.end