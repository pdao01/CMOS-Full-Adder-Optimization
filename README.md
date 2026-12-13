# CMOS Full-Adder Design & Transistor-Level Optimization

Transistor-level CMOS full-adder design, functional verification, and propagation-delay optimization using Synopsys Custom Compiler, HSPICE, and Python.

## Overview

This project involves the design and optimization of a 3-input CMOS population counter, functionally equivalent to a 1-bit full adder. The circuit operates on three binary inputs and produces two outputs: a Sum output representing the parity of the inputs and a Carry output indicating whether at least two inputs are HIGH.

The design is implemented using transistor-level CMOS logic. HSPICE is used for circuit simulation, functional verification, and propagation-delay characterization, while Python scripts automate transistor sizing optimization, parameter sweeps, and simulation-based testing.

The primary objective is to minimize worst-case propagation delay while maintaining correct circuit functionality and satisfying transistor-sizing and output-loading constraints.

## Circuit Specifications

**Inputs**
- A: First binary input
- B: Second binary input
- C: Third binary input (carry-in)

**Outputs**
- Y: Sum output
- X: Carry output

### Functional Equations

The circuit implements the following Boolean functions:

\[
Y=A\oplus B\oplus C
\]

\[
X=AB+AC+BC
\]

The Sum output is HIGH when an odd number of inputs are HIGH, while the Carry output is HIGH when at least two inputs are HIGH.

## Design Objectives

- Implement a functional transistor-level CMOS full adder.
- Verify functionality across all eight possible input combinations.
- Minimize transistor count while satisfying circuit constraints.
- Optimize NMOS and PMOS transistor widths to reduce propagation delay.
- Characterize input-to-output timing across different switching conditions.
- Identify the critical timing path and worst-case propagation delay.
- Evaluate the effects of input and output buffering on circuit performance.

## Design & Simulation Tools

| Tool | Application |
|---|---|
| Synopsys Custom Compiler | Schematic capture and transistor-level circuit design |
| Synopsys HSPICE | Transient simulation, functional verification, and timing analysis |
| Python | Automated netlist generation, transistor sizing optimization, parameter sweeps, and verification |
| SAED32 EDK | CMOS technology models used for circuit simulation |

## Optimization Methodology

The optimization process combines transistor-level circuit design, analytical sizing exploration, and HSPICE-based performance evaluation.

### 1. Circuit Implementation
- Construct the Sum and Carry logic using CMOS transistor networks.
- Implement input and output buffering.
- Export transistor-level netlists for HSPICE simulation.

### 2. Functional Verification
- Evaluate all eight possible input combinations.
- Automate input-transition testing using Python.
- Verify output logic behavior and measure transient responses under different switching conditions.

### 3. Transistor Sizing Optimization
- Explore NMOS and PMOS width variations across the permitted sizing range.
- Investigate the effects of transistor sizing on drive strength, parasitic capacitance, and propagation delay.
- Optimize the Sum and Carry logic transistor widths.
- Evaluate additional input and output buffer sizing to improve overall timing performance.

### 4. Timing Characterization
- Measure propagation delays for different input-to-output transitions.
- Evaluate switching conditions and transition directions.
- Identify the worst-case delay and corresponding critical path.
- Use HSPICE simulation results to evaluate the final optimized configuration.

Python scripts automate the optimization and simulation workflow, enabling systematic exploration of transistor sizing configurations and switching conditions.

## Final Optimization Results

The final optimized design was evaluated using HSPICE transient simulations.

| Metric | Final Result |
|---|---|
| Worst-case propagation delay | **334.67 ps** |
| Critical input transition | C falling (1 → 0) |
| Critical output transition | X falling (1 → 0) |
| Critical input configuration | A = 0, B = 1 |
| Output loading | H = 128 |

### Critical Path Analysis

The worst-case measured transition occurs when:

- A = 0
- B = 1
- C transitions from 1 to 0
- Carry output X transitions from 1 to 0

Under this input configuration, the Carry function reduces to:

\[
X=AB+AC+BC=C
\]

Consequently, the falling transition at C propagates through the input buffer, Carry logic, and output inverter chain to produce the falling transition at X.

**Measured worst-case propagation delay: 334.67 ps.**

## Repository Structure

| File | Description |
|---|---|
| `fa_netlist.py` | Python-based netlist generation |
| `fa_opt.py` | Transistor sizing optimization |
| `hspice_search.py` | Automated HSPICE-based optimization search |
| `logic_tests.py` | Functional and waveform-quality verification |
| `run_all_cases.py` | Automated execution of test cases |
| `scaling_optimization.py` | Transistor sizing and scaling optimization |
| `sweep_scales.py` | Parameter sweep across sizing configurations |
| `full-adder.sp` | Initial HSPICE circuit netlist |
| `full-adder_opt.sp` | Optimized HSPICE circuit netlist |
| `full-adder_opt_test.sp` | Optimized design simulation and testbench |
| `mylibrary_full_adder.sp` | Custom full-adder transistor-level netlist |
| `all_cases.csv` | Functional verification results |
| `search_log.csv` | Optimization search results |

## Key Learning Outcomes

- Transistor-level CMOS combinational logic design.
- CMOS NMOS and PMOS transistor sizing.
- Logical-effort-based delay analysis and transistor sizing exploration.
- HSPICE transient simulation and propagation-delay measurement.
- Automated circuit optimization and functional verification using Python.
- Critical-path identification and timing characterization.
- Tradeoffs between transistor sizing, drive strength, parasitic capacitance, and circuit delay.

## Tools & Technologies

Synopsys Custom Compiler · Synopsys HSPICE · Python · CMOS · NMOS/PMOS · Transistor-Level Design · Circuit Optimization · Digital IC Design

## About

Developed as part of the EE103 VLSI Design coursework at Tufts University.

**Note:** Running the HSPICE simulations requires access to Synopsys HSPICE and the SAED32 technology libraries. Proprietary technology models and libraries are not included in this repository.