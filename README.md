# PSU EE 5/430 Term Project: Residential Loads Modeling & Transformer Sizing in GridLAB-D

## Overview
This repository contains the GridLAB-D distribution models, input load/water-draw profiles, PowerShell automation scripts, Python post-processing scripts, and verification outputs for the Portland State University **EE 5/430** term project (*Loads Modeling Using GridLAB-D*).

Three residential services (Profiles **17**, **64**, and **103**) served by a shared single-phase center-tapped distribution transformer (`7.2 kV` primary to `120 V / 240 V` split-phase secondary) are simulated over a 24-hour period (`2025-09-01 00:00:00` to `2025-09-02 00:00:00` PDT) at 1-minute resolution (`1,440` intervals).

## Software & Dependencies
* **GridLAB-D Version:** `GridLAB-D 5.3.0-20095 (1b2e463:HEAD) 64-bit WINDOWS RELEASE` (Newton-Raphson power-flow solver `NR`)
* **Shell Environment:** Windows PowerShell 5.1+
* **Python Environment:** Python 3.x with `numpy`, `pandas`, and `matplotlib`

## Simulation Cases
* **Task 1 (`task1_three_houses.glm`):** Three-house baseline verification model separating non-water-heating household demand (`triplex_load` @ `0.95` lagging power factor) from explicit electric water heaters (`waterheater`, `50 gal`, `120 °F` setpoint, `2 °F` deadband, `4.5 kW` element, `60 °F` inlet water, `3.3 Btu/(h·°F)` tank UA) with zero host-shell HVAC/implicit demand.
* **Task 2 (25 kVA Baseline Reference — 4 ZIP Cases):**
  * `case1_const_power`: Constant Power (`Z = 0.0, I = 0.0, P = 1.0`)
  * `case2_const_current`: Constant Current (`Z = 0.0, I = 1.0, P = 0.0`)
  * `case3_const_impedance`: Constant Impedance (`Z = 1.0, I = 0.0, P = 0.0`)
  * `case4_mixed_zip`: Mixed ZIP (`Z = 0.4, I = 0.3, P = 0.3`)
* **Task 3 (Transformer Sizing & Candidate Verification — 8 Runs):**
  * `15kVA` (Selected Candidate): Verified across `case1_const_power`, `case2_const_current`, `case3_const_impedance`, and `case4_mixed_zip` (**PASS** — `74.24%` max loading, `0` overload minutes).
  * `10kVA` (Next Smaller Candidate): Verified across all 4 ZIP cases (**FAIL** — `110.17%–110.93%` peak loading, `2` overload minutes starting at `2025-09-01 02:41:00 PDT`).

## Repository Structure
```text
├── GridLab-D Simulation/
│   ├── Input/
│   │   ├── house_profile_17.csv, house_profile_64.csv, house_profile_103.csv
│   │   ├── house_17_va.player, house_64_va.player, house_103_va.player
│   │   └── water_draw_17.csv, water_draw_64.csv, water_draw_103.csv
│   ├── run_task1.ps1
│   ├── run_task2.ps1
│   ├── run_task3.ps1
│   ├── task1_three_houses.glm
│   ├── task2_*.glm
│   └── task3_*.glm
└── Python Script And Outputs/
    ├── task2_analysis_and_plots.py
    ├── task3_analysis_and_plots.py
    ├── task2_validation_and_peaks_summary.csv
    ├── task2_zip_comparison_table.csv
    ├── task3_candidate_comparison_table.csv
    ├── task2_numerical_report.txt
    ├── task3_numerical_report.txt
    └── fig1–fig6 (Task 2) & fig1–fig3 (Task 3) PNG figures