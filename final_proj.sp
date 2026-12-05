.lib '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/tech/hspice/saed32nm.lib' TT
.include '/usr/cots/synopsys/UniversityLibrary/SAED32_EDK/lib/stdcell_rvt/hspice/saed32nm_rvt.spf'

*post the results
.option post
.global vdd gnd

*define model
.model n105 nmos level=54
.model p105 pmos level=54

*source declaration
vvdd vdd 0 vdd *syntax:vname pos_node neg_node voltage_value
vgnd gnd 0 0v

*param definitions
.param vdd = 1.05
.param del = 0.1u *initial delay before the pulse starts, how long the signal stays at its initial voltage before the first rising edge
.param trf = 6p *rise time and fall time, how quickly the voltage transitions between LOW and HIGH
* .param pw_a = 1u  *pulse width
* .param pw_b = 2u
* .param pw_c = 4u
.param per_a = 2u  *period
.param per_b = 4u
.param per_c = 8u
.param pw_a = 'per_a/2 - 2*trf'  *pulse width
.param pw_b = 'per_b/2 - 2*trf'
.param pw_c = 'per_c/2 - 2*trf'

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
.subckt full_adder a b c gnd vdd x y
xi2 vdd c c_not gnd inverter
xi1 vdd b b_not gnd inverter
xi0 vdd a a_not gnd inverter
m20 y c_not net118 vdd p105 w=0.6u l=0.1u nf=1 m=1
m19 y c net72 vdd p105 w=0.6u l=0.1u nf=1 m=1
m18 net118 b_not net70 vdd p105 w=0.6u l=0.1u nf=1 m=1
m17 net72 b net70 vdd p105 w=0.6u l=0.1u nf=1 m=1
m16 net70 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m15 net72 b_not net58 vdd p105 w=0.6u l=0.1u nf=1 m=1
m14 net118 b net58 vdd p105 w=0.6u l=0.1u nf=1 m=1
m13 net58 a vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m7 x c_not net29 vdd p105 w=0.6u l=0.1u nf=1 m=1
m6 net29 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m5 x b_not net21 vdd p105 w=0.6u l=0.1u nf=1 m=1
m4 net21 c_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m3 net21 a_not vdd vdd p105 w=0.6u l=0.1u nf=1 m=1
m28 net108 c_not gnd gnd n105 w=0.3u l=0.1u nf=1 m=1
m27 net104 c gnd gnd n105 w=0.3u l=0.1u nf=1 m=1
m26 net102 b_not net108 gnd n105 w=0.3u l=0.1u nf=1 m=1
m25 net102 b net104 gnd n105 w=0.3u l=0.1u nf=1 m=1
m24 y a_not net102 gnd n105 w=0.3u l=0.1u nf=1 m=1
m23 net90 b_not net104 gnd n105 w=0.3u l=0.1u nf=1 m=1
m22 net90 b net108 gnd n105 w=0.3u l=0.1u nf=1 m=1
m21 y a net90 gnd n105 w=0.3u l=0.1u nf=1 m=1
m12 net49 c_not gnd gnd n105 w=0.3u l=0.1u nf=1 m=1
m11 net49 a_not gnd gnd n105 w=0.3u l=0.1u nf=1 m=1
m10 net41 c_not net49 gnd n105 w=0.3u l=0.1u nf=1 m=1
m9 x b_not net49 gnd n105 w=0.3u l=0.1u nf=1 m=1
m8 x a_not net41 gnd n105 w=0.3u l=0.1u nf=1 m=1
.ends full_adder

xfadder0 a b c gnd vdd x y full_adder

*define analysis voltage
*General syntax: 
*Vname N+ N- PULSE(V1 V2 TD TR TF PW PER)
*N+/N- pos/neg terminal  
*V1: initial low voltage; V2: HIGH voltage
*TD: initial delay; TR: Rise time; TF: fall time
*PW: pulse width; PER: period
vinputa a gnd pulse 0 vdd del trf trf pw_a per_a
* vinputb b gnd pulse 0 vdd del trf trf pw_b per_b
* vinputc c gnd pulse 0 vdd del trf trf pw_c per_c
vinputb b gnd DC 0
vinputc c gnd DC 'vdd'

*General syntax: .TRAN TSTEP TSTOP <TSTART> <TMAX>
*TSTEP: Suggested output time increment
*TSTOP: Simulation stopping time
*TSTART: Time to start saving output (optional)
*TMAX: Maximum internal timestep (optional)
.tran 1p 18u

*T_HIGH = TR + PW + TF 
*T_LOW = PER - TR - PW - TF

.measure tran outrise_x
+trig v(a) val='vdd*0.1' rise=2
+targ v(x) val='vdd*0.9' rise=2

.measure tran outfall_x
+trig v(a) val='vdd*0.9' fall=2
+targ v(x) val='vdd*0.1' fall=2

.measure tran tphl_x
+trig v(a) val='vdd*0.5' rise=2
+targ v(x) val='vdd*0.5' fall=2

.measure tran tplh_x
+trig v(a) val='vdd*0.5' fall=2
+targ v(x) val='vdd*0.5' rise=2

.measure tran tp_x PARAM='(tphl_x+tplh_x)/2'

.measure tran outrise_y
+trig v(a) val='vdd*0.1' rise=2
+targ v(y) val='vdd*0.9' rise=2

.measure tran outfall_y
+trig v(a) val='vdd*0.9' fall=2
+targ v(y) val='vdd*0.1' fall=2

.measure tran tphl_y
+trig v(a) val='vdd*0.5' rise=2
+targ v(y) val='vdd*0.5' fall=2

.measure tran tplh_y
+trig v(a) val='vdd*0.5' fall=2
+targ v(y) val='vdd*0.5' rise=2

.measure tran tp_y PARAM='(tphl_y+tplh_y)/2'

.probe tran v(a) v(b) v(c) v(x) v(y)

.end