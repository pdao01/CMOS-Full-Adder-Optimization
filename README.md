# CMOS Full-Adder Design & Transistor-Level Optimization

Transistor-level CMOS full-adder design, functional verification, and propagation-delay optimization using Synopsys Custom Compiler, HSPICE, and Python.

## Overview

This project focuses on the transistor-level design and timing optimization of a 3-input CMOS population counter, functionally equivalent to a 1-bit full adder.

The circuit processes three binary inputs and produces two outputs:
- **Sum (Y):** Parity of the three inputs.
- **Carry (X):** HIGH when at least two inputs are HIGH.

The primary objective is to minimize worst-case propagation delay while maintaining correct functionality and satisfying transistor-sizing and output-loading constraints.

The optimization workflow combines Python-based logical-effort modeling with HSPICE transient simulations. Python was used to identify promising initial configurations and automate parameter sweeps, while HSPICE provided transistor-level timing measurements for final optimization.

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
- Minimize propagation delay under the specified transistor-sizing and output-loading constraints.
- Optimize NMOS and PMOS transistor widths.
- Determine effective input and output buffer configurations.
- Characterize rise and fall delays across different input-switching conditions.
- Identify the worst-case timing path from primary inputs to outputs.

## Design & Simulation Tools

| Tool | Application |
|---|---|
| Synopsys Custom Compiler | Schematic capture and transistor-level circuit design |
| Synopsys HSPICE | Transient simulation, functional verification, and timing analysis |
| Python | Logical-effort modeling, automated netlist generation, transistor sizing, and parameter sweeps |
| SAED32 EDK | CMOS technology models used for circuit simulation |

## Optimization Methodology

The optimization process evolved through several stages, combining analytical modeling, systematic parameter sweeps, and transistor-level simulation.

### 1. Initial Logical-Effort Optimization

A Python-based logical-effort model was developed to estimate propagation delay and determine an initial transistor-sizing configuration.

The initial sweep produced a delay of **34.27 τ**, with both logic gates at their minimum permitted sizes.

Increasing the input-buffer sizing improved the estimated delay to **33.47 τ**.

The logical-effort model also provided insight into the number of buffer stages needed to drive the large output load.

### 2. HSPICE Validation

The initial optimized configuration was simulated in HSPICE to evaluate actual transistor-level timing.

The measured worst-case delay was **466.2754 ps**, establishing the baseline for further optimization.

HSPICE simulation was necessary because the analytical model does not fully capture effects such as input slew, internal gate capacitance, and transistor-level parasitics.

### 3. Iterative Parameter Sweeps

The built-in HSPICE optimizer did not consistently improve the circuit's delay. Instead, individual transistor widths were swept systematically to evaluate their effects on overall timing.

A custom Python script was then developed to fine-tune the sweep resolution for each parameter, producing a more refined configuration.

This reduced the worst-case delay to **464.2846 ps**.

### 4. Individual Transistor Width Optimization

In the final optimization stage, every transistor was assigned an independent width rather than sharing sizing parameters across groups.

A systematic HSPICE-based search was performed, changing individual widths and repeating the process until further improvements became negligible.

The final configuration achieved a worst-case propagation delay of **453.18 ps**, a **2.4% improvement** over the previous configuration.

This optimization was performed while preserving the existing circuit topology and buffer arrangement.

## Final Optimization Results

<badge color="success">Final optimized design</badge>

| Metric | Final Result |
|---|---|
| Worst-case propagation delay | **453.18 ps** |
| Critical input transition | B (input switching) |
| Critical output | X (Carry) |
| Critical path | B → X |
| Output loading | H = 128 |
| Input-buffer stages | 4 inverters per input |
| Sum output-buffer stages | 2 inverters |
| Carry output-buffer stages | 2 inverters |
| PMOS/NMOS width ratio in inverters | 2:1 |

### Critical Path and Timing Characterization

The final design was evaluated across **12 switching conditions**:

- Three possible switching inputs (A, B, and C).
- Four possible combinations of the other two static inputs for each switching input.

Both rising and falling output transitions were evaluated for the Sum and Carry outputs.

The worst-case propagation delay was measured from the **primary circuit inputs to the final outputs**, including all input and output buffering stages.

The critical transition occurs along the B → X path, with a measured delay of **453.18 ps**.

Additionally, the rise and fall delays of each output were balanced to within approximately **3%**, indicating relatively symmetric output timing.

### Final Buffer Configuration

The final circuit uses:

- **Four inverters on each primary input**, with the first two serving as the required input buffers.
- **Two additional inverters after the Sum logic gate.**
- **Two additional inverters after the Carry logic gate.**
- A PMOS-to-NMOS width ratio of 2:1 in every inverter, producing non-skewed inverter configurations.

The buffer arrangement was selected to progressively increase drive strength while avoiding excessive loading on preceding stages.

## Key Engineering Insights

### 1. Output Load Determines Buffer Requirements

The output load was 128 times the unit inverter load, requiring significant signal amplification between the primary inputs and final outputs.

The optimal design used approximately seven inverter stages along the input-to-output path. This is consistent with the principle that each stage should increase its electrical effort by approximately 3–4 times.

Adding too many stages introduces unnecessary inverter delay, while too few stages place excessive loading on individual transistors.

### 2. Input Buffering and Logic Gate Sizing Must Be Optimized Together

Increasing the Sum and Carry gate sizes improves their drive strength but also increases the capacitive load seen by the preceding input buffers.

This creates a tradeoff between logic-gate drive strength and the delay of upstream stages.

Adding appropriate input-buffer stages allows larger logic gates to drive the output without excessively loading the primary inputs.

### 3. Logical-Effort Modeling vs. Transistor-Level Simulation

The Python logical-effort model provided an effective starting point for estimating buffer sizing and identifying promising configurations.

However, HSPICE was essential for final optimization because it captures transistor-level effects, including input slew and internal gate capacitance.

The HSPICE automatic optimizer was not consistently effective for this circuit, where delay improvements from individual sizing changes were relatively small. Systematic parameter sweeps provided more reliable results.

### 4. Diminishing Returns from Individual Transistor Sizing

Allowing every transistor to have an independent width improved the worst-case delay by only 2.4%.

This suggests that the logical-effort-guided design was already relatively close to the best configuration achievable with the existing circuit topology.

An exhaustive search was impractical: 52 independently sized transistors would create an enormous combinatorial search space. Instead, an iterative coordinate-wise search was used to refine individual transistor widths.

### 5. Worst-Case Timing Requires Comprehensive Input Testing

Propagation delay depends on which input switches and the static values of the other inputs.

Consequently, evaluating only one representative input transition can miss the actual critical path.

Testing all 12 switching conditions and measuring both rise and fall delays provided a more complete characterization of circuit timing.

## Limitations and Future Improvements

- **Optimization scope:** The search starts from a logical-effort-guided design and primarily explores transistor widths. It identifies a locally optimized configuration rather than proving a global minimum. Alternative buffer counts, placements, or logic topologies could produce better results.
- **Layout parasitics:** The current results are based on schematic-level transistor simulations. Physical layout and extracted interconnect parasitics could increase the actual propagation delay.
- **Sum-gate input capacitance:** The B input of the Sum gate presents the heaviest load. Exploring alternative Sum-gate topologies with lower input capacitance at B could provide further timing improvements.
- **Optimization strategy:** More advanced optimization methods could explore interactions between transistor widths more efficiently than coordinate-wise searches.

## Repository Structure

| File | Description |
|---|---|
| `fa_netlist.py` | Python-based netlist generation |
| `fa_opt.py` | Transistor sizing optimization |
| `hspice_search.py` | Automated HSPICE-based optimization search |
| `logic_tests.py` | Functional and waveform-quality verification |
| `run_all_cases.py` | Automated execution of test cases |
| `scaling_optimization.py` | Transistor sizing and scaling optimization |
| `sweep_scales.py` | Parameter sweeps across sizing configurations |
| `full-adder.sp` | Initial HSPICE circuit netlist |
| `full-adder_opt.sp` | Optimized HSPICE circuit netlist |
| `full-adder_opt_test.sp` | Optimized design simulation and testbench |
| `mylibrary_full_adder.sp` | Custom full-adder transistor-level netlist |
| `all_cases.csv` | Functional verification results |
| `search_log.csv` | Optimization search results |

## Key Learning Outcomes

- Transistor-level CMOS combinational logic design.
- Logical-effort-based buffer sizing and delay optimization.
- NMOS and PMOS transistor sizing and drive-strength optimization.
- HSPICE transient simulation and propagation-delay characterization.
- Python automation for transistor sizing and simulation-based optimization.
- Critical-path identification across multiple input-switching conditions.
- Tradeoffs between transistor drive strength, parasitic capacitance, buffering, and propagation delay.

## Tools & Technologies

Synopsys Custom Compiler · Synopsys HSPICE · Python · CMOS · NMOS/PMOS · Logical Effort · Transistor-Level Design · Digital IC Design · Circuit Optimization

## About

Developed as part of the EE103 VLSI Design coursework at Tufts University.

**Note:** Running the HSPICE simulations requires access to Synopsys HSPICE and the SAED32 technology libraries. Proprietary technology models and libraries are not included in this repository.