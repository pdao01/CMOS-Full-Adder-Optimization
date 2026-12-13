.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'

*post the results
.option post
.option CAPTAB=1 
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
xi29 vdd a_not a gnd_1 inverter
xi30 vdd b_not b gnd_1 inverter
xi31 vdd c_not c gnd_1 inverter
xi2 vdd c_in c_not gnd_1 inverter
xi1 vdd b_in b_not gnd_1 inverter
xi0 vdd a_in a_not gnd_1 inverter
m20 y c_not net14_18_20 vdd p105 w=0.6u l=0.1u nf=1 m=1
m19 y c net15_17_19 vdd p105 w=0.6u l=0.1u nf=1 m=1
m18 net14_18_20 b_not net_16_17_18 vdd p105 w=0.6u l=0.1u nf=1 m=1
m17 net15_17_19 b net_16_17_18 vdd p105 w=0.6u l=0.1u nf=1 m=1
m16 net_16_17_18 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m15 net15_17_19 b_not net13_14_15 vdd p105 w=0.6u l=0.1u nf=1 m=1
m14 net14_18_20 b net13_14_15 vdd p105 w=0.6u l=0.1u nf=1 m=1
m13 net13_14_15 a vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m7 x c_not net6_7 vdd p105 w=0.6u l=0.1u nf=1 m=1
m6 net6_7 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m5 x b_not net3_4_5 vdd p105 w=0.6u l=0.1u nf=1 m=1
m4 net3_4_5 c_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m3 net3_4_5 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m28 net22_26_28 c_not gnd_1 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m27 net23_25_27 c gnd_1 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m26 net24_25_26 b_not net22_26_28 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m25 net24_25_26 b net23_25_27 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m24 y a_not net24_25_26 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m23 net21_22_23 b_not net23_25_27 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m22 net21_22_23 b net22_26_28 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m21 y a net21_22_23 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m12 net9_10_11_12 c_not gnd_1 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m11 net9_10_11_12 a_not gnd_1 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m10 net8_10 c_not gnd_1 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m9 x b_not net9_10_11_12 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
m8 x a_not net8_10 gnd_1 n105 w=0.3u l=0.1u nf=1 m=1
.ends full_adder

xfadder0 a_in b_in c_in gnd vdd x y full_adder

********************************************************************************
* 2. TESTBENCH CONFIGURATION
********************************************************************************
.param del = 0.1u *initial delay before the pulse starts, how long the signal stays at its initial voltage before the first rising edge
.param trf = 6p *rise time and fall time, how quickly the voltage transitions between LOW and HIGH
.param per_a = 2u  *period
.param per_b = 4u
.param per_c = 8u
.param pw_a = 'per_a/2 - 2*trf'  *pulse width
.param pw_b = 'per_b/2 - 2*trf'
.param pw_c = 'per_c/2 - 2*trf'

* Set the load capacitance of the circuit (TODO: measure the input capacitance and fiz later)
cloadx x gnd 350.4512f
cloady y gnd 350.4512f

*define analysis voltage
*General syntax: 
*Vname N+ N- PULSE(V1 V2 TD TR TF PW PER)
*N+/N- pos/neg terminal  
*V1: initial low voltage; V2: HIGH voltage
*TD: initial delay; TR: Rise time; TF: fall time
*PW: pulse width; PER: period

*STEP 1: Test the circuit logic
* vinputa a_in gnd pulse 0 vdd del trf trf pw_a per_a
* vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
* vinputc c_in gnd pulse 0 vdd del trf trf pw_c per_c

* *STEP 2: Simulate such that only input B is switching
* vinputa a_in gnd DC 0
* vinputb b_in gnd pulse 0 vdd del trf trf pw_b per_b
* vinputc c_in gnd DC vdd

*TEST 3: Only input C is switching, the other 2 stays low
vinputa a_in gnd DC 0
vinputc b_in gnd DC vdd
vinputb c_in gnd pulse 0 vdd del trf trf pw_b per_b

*General syntax: .TRAN TSTEP TSTOP <TSTART> <TMAX>
*TSTEP: Suggested output time increment
*TSTOP: Simulation stopping time
*TSTART: Time to start saving output (optional)
*TMAX: Maximum internal timestep (optional)
.tran 1p 18u

********************************************************************************
* 3. MEASUREMENTS: ONLY INPUT B SWITCHING
* The delay is measured from the OUTPUT NODE OF THE INPUT BUFFER (node b, the output of
* xi30, inside the full_adder subcircuit -> referenced as xfadder0.b) to X / Y.
* With a=0, c=1:  x = carry = b (non-inverting),  y = sum = NOT b (inverting)
* (for a or c switching use v(xfadder0.a) / v(xfadder0.c))
********************************************************************************
* OUTPUT X
* B rising -> X rising
.measure tran tplh_x
+ trig v(xfadder0.c) val='vdd*0.5' rise=2
+ targ v(x) val='vdd*0.5' rise=2
* B falling -> X falling
.measure tran tphl_x
+ trig v(xfadder0.c) val='vdd*0.5' fall=2
+ targ v(x) val='vdd*0.5' fall=2

.measure tran tp_x PARAM='(tphl_x+tplh_x)/2'

* OUTPUT Y
* B rising -> Y falling
.measure tran tphl_y
+ trig v(xfadder0.c) val='vdd*0.5' rise=2
+ targ v(y) val='vdd*0.5' fall=2
* B falling -> Y rising
.measure tran tplh_y
+ trig v(xfadder0.c) val='vdd*0.5' fall=2
+ targ v(y) val='vdd*0.5' rise=2

.measure tran tp_y PARAM='(tphl_y+tplh_y)/2'

.probe tran v(a_in) v(b_in) v(c_in) v(xfadder0.b) v(x) v(y)

.end