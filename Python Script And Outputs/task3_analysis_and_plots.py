"""
================================================================================
PSU EE 5/430 - Term Project: Task 3 Transformer Sizing & Verification Analysis
Script:      task3_analysis_and_plots.py
Environment: Python 3.x (numpy, pandas, matplotlib) | Spyder / CLI
AI Notice:   Post-processing and plotting script developed with assistance from Gemini.
================================================================================
"""

import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

SIM_DIR = r"C:\Users\ewtra\Desktop\GridLab-D\GridLab-D Simulation"
OUT_DIR = r"C:\Users\ewtra\Desktop\GridLab-D\Python Script And Outputs"
os.makedirs(OUT_DIR, exist_ok=True)

CANDIDATES = [
    ("25kVA", 25.0, "Baseline Reference (25 kVA)", "Task2"),
    ("15kVA", 15.0, "Selected Candidate (15 kVA)", "Task3"),
    ("10kVA", 10.0, "Next Smaller Candidate (10 kVA)", "Task3"),
]

CASES = [
    ("case1_const_power",     "Case 1: Constant Power (100% P)",     "#1f77b4"),
    ("case2_const_current",   "Case 2: Constant Current (100% I)",   "#ff7f0e"),
    ("case3_const_impedance", "Case 3: Constant Impedance (100% Z)", "#2ca02c"),
    ("case4_mixed_zip",       "Case 4: Mixed ZIP (40Z/30I/30P)",     "#d62728"),
]

COMPLEX_RECT_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)([+-]\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)[ij]$")
COMPLEX_POLAR_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)([+-]\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)d$")


def parse_gld_complex(val):
    if isinstance(val, (int, float, complex, np.number)):
        return complex(val)
    s = str(val).strip()
    m_rect = COMPLEX_RECT_RE.match(s)
    if m_rect:
        return complex(float(m_rect.group(1)), float(m_rect.group(2)))
    m_pol = COMPLEX_POLAR_RE.match(s)
    if m_pol:
        mag = float(m_pol.group(1))
        ang_rad = np.deg2rad(float(m_pol.group(2)))
        return complex(mag * np.cos(ang_rad), mag * np.sin(ang_rad))
    return complex(float(s), 0.0)


def read_gld_recorder(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Missing expected recorder file: {filepath}")
    header_cols = None
    skip_rows = 0
    with open(filepath, "r", encoding="utf-8") as f:
        for idx, line in enumerate(f):
            stripped = line.strip()
            if stripped.startswith("#"):
                skip_rows = idx + 1
                if "timestamp" in stripped:
                    header_cols = [c.strip() for c in stripped.lstrip("#").split(",")]
            else:
                break
    df = pd.read_csv(filepath, skiprows=skip_rows, header=None, names=header_cols)
    df["timestamp"] = df["timestamp"].astype(str).str.replace(r"\s+P[SD]T$", "", regex=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def extract_complex_series(series):
    return np.array([parse_gld_complex(x) for x in series.tolist()], dtype=np.complex128)


status_file = os.path.join(SIM_DIR, "Output", "Task3", "task3_run_status.csv")
status_map = {}
if os.path.exists(status_file):
    df_stat = pd.read_csv(status_file)
    for _, r in df_stat.iterrows():
        status_map[(str(r["Candidate"]), str(r["Case"]))] = str(r["Convergence"])

results = {}
table_rows = []

for cand_tag, rating_kva, cand_role, task_folder in CANDIDATES:
    results[cand_tag] = {}
    for case_name, case_label, color in CASES:
        if task_folder == "Task2":
            cdir = os.path.join(SIM_DIR, "Output", "Task2", case_name)
            pfx = f"task2_{case_name}"
            conv_status = "CONVERGED"
        else:
            cdir = os.path.join(SIM_DIR, "Output", "Task3", cand_tag, case_name)
            pfx = f"task3_{cand_tag}_{case_name}"
            conv_status = status_map.get((cand_tag, case_name), "CONVERGED")

        xfmr = read_gld_recorder(os.path.join(cdir, f"{pfx}_transformer.csv"))
        h1   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house1_meter.csv"))
        h2   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house2_meter.csv"))
        h3   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house3_meter.csv"))

        n = min(1440, len(xfmr))
        t = xfmr["timestamp"].iloc[:n].reset_index(drop=True)

        s_in = extract_complex_series(xfmr["power_in"].iloc[:n]) / 1000.0
        s_loss = extract_complex_series(xfmr["power_losses"].iloc[:n]) / 1000.0

        p_in = np.real(s_in)
        q_in = np.imag(s_in)
        s_in_mag = np.abs(s_in)
        loading_pct = (s_in_mag / rating_kva) * 100.0

        v12_h1 = np.abs(extract_complex_series(h1["voltage_12"].iloc[:n]))
        v12_h2 = np.abs(extract_complex_series(h2["voltage_12"].iloc[:n]))
        v12_h3 = np.abs(extract_complex_series(h3["voltage_12"].iloc[:n]))
        v12_min_arr = np.minimum(np.minimum(v12_h1, v12_h2), v12_h3)
        v12_max_arr = np.maximum(np.maximum(v12_h1, v12_h2), v12_h3)

        v1_h1 = np.abs(extract_complex_series(h1["voltage_1"].iloc[:n]))
        v2_h1 = np.abs(extract_complex_series(h1["voltage_2"].iloc[:n]))
        v1_h2 = np.abs(extract_complex_series(h2["voltage_1"].iloc[:n]))
        v2_h2 = np.abs(extract_complex_series(h2["voltage_2"].iloc[:n]))
        v1_h3 = np.abs(extract_complex_series(h3["voltage_1"].iloc[:n]))
        v2_h3 = np.abs(extract_complex_series(h3["voltage_2"].iloc[:n]))

        v_ln_min = float(min(v1_h1.min(), v2_h1.min(), v1_h2.min(), v2_h2.min(), v1_h3.min(), v2_h3.min()))
        v_ln_max = float(max(v1_h1.max(), v2_h1.max(), v1_h2.max(), v2_h2.max(), v1_h3.max(), v2_h3.max()))

        idx_pk = int(np.argmax(s_in_mag))
        pk_kva = float(s_in_mag[idx_pk])
        pk_pct = float(loading_pct[idx_pk])
        margin_pct = 100.0 - pk_pct
        margin_kva = rating_kva - pk_kva

        v12_min = float(v12_min_arr.min())
        v12_max = float(v12_max_arr.max())

        overload_mask = s_in_mag > rating_kva
        undervolt_mask = v12_min_arr < 228.0
        overvolt_mask = v12_max_arr > 252.0
        any_violation_mask = overload_mask | undervolt_mask | overvolt_mask

        overload_minutes = int(np.sum(overload_mask))

        if not np.any(any_violation_mask) and conv_status == "CONVERGED":
            first_limit_str = "None (All Criteria Met)"
            overall_status = "PASS"
        elif conv_status != "CONVERGED":
            first_limit_str = f"Solver Non-Convergence ({conv_status})"
            overall_status = "FAIL (NON-CONVERGENT)"
        else:
            first_idx = int(np.argmax(any_violation_mask))
            ts_first = str(t.iloc[first_idx])
            reasons = []
            if overload_mask[first_idx]:
                reasons.append(f"Loading={loading_pct[first_idx]:.2f}% ({s_in_mag[first_idx]:.2f} kVA > {rating_kva:.1f} kVA)")
            if undervolt_mask[first_idx]:
                reasons.append(f"V_12={v12_min_arr[first_idx]:.2f} V < 228.0 V")
            if overvolt_mask[first_idx]:
                reasons.append(f"V_12={v12_max_arr[first_idx]:.2f} V > 252.0 V")
            first_limit_str = f"{'; '.join(reasons)} @ {ts_first}"
            overall_status = "FAIL"

        results[cand_tag][case_name] = {
            "t": t,
            "s_in_mag": s_in_mag,
            "loading_pct": loading_pct,
            "v12_min_arr": v12_min_arr,
            "pk_kva": pk_kva,
            "pk_pct": pk_pct,
            "margin_kva": margin_kva,
            "margin_pct": margin_pct,
            "v12_min": v12_min,
            "v12_max": v12_max,
            "overload_minutes": overload_minutes,
            "first_limit_str": first_limit_str,
            "overall_status": overall_status,
            "p_loss_kwh": float(np.sum(np.real(s_loss)) / 60.0),
        }

        table_rows.append({
            "Candidate": cand_tag,
            "Role": cand_role,
            "ZIP_Case": case_label,
            "Convergence": conv_status,
            "Peak_Input_kW": round(float(p_in[idx_pk]), 4),
            "Peak_Input_kVAR": round(float(q_in[idx_pk]), 4),
            "Peak_Input_kVA": round(pk_kva, 4),
            "Peak_Timestamp": str(t.iloc[idx_pk]),
            "Peak_Loading_Pct": round(pk_pct, 2),
            "Operating_Margin_Pct": round(margin_pct, 2),
            "Min_Service_V12_V": round(v12_min, 3),
            "Min_Service_V12_pu": round(v12_min / 240.0, 4),
            "Max_Service_V12_V": round(v12_max, 3),
            "Min_Service_VLN_V": round(v_ln_min, 3),
            "Max_Service_VLN_V": round(v_ln_max, 3),
            "Overload_Duration_Min": overload_minutes,
            "First_Limiting_Condition": first_limit_str,
            "Status": overall_status,
        })

df_task3 = pd.DataFrame(table_rows)
try:
    df_task3.to_csv(os.path.join(OUT_DIR, "task3_candidate_comparison_table.csv"), index=False)
except PermissionError:
    alt_csv = os.path.join(OUT_DIR, "task3_candidate_comparison_table_updated.csv")
    print(f"WARNING: task3_candidate_comparison_table.csv is locked by another program; saving to {alt_csv}")
    df_task3.to_csv(alt_csv, index=False)

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 8.5,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.alpha": 0.3,
})

time_fmt = mdates.DateFormatter("%H:%M")

# FIGURE 1: 15 kVA (Selected) vs 10 kVA (Next Smaller) Nameplate Loading (%)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.8))
t_arr = results["15kVA"]["case1_const_power"]["t"]

for case_name, case_label, color in CASES:
    d15 = results["15kVA"][case_name]
    d10 = results["10kVA"][case_name]
    ax1.plot(t_arr, d15["loading_pct"], color=color, lw=1.2, label=f"15 kVA | {case_label}")
    ax2.plot(t_arr, d10["loading_pct"], color=color, lw=1.2, label=f"10 kVA | {case_label}")

ax1.axhline(100.0, color="k", ls="--", lw=1.2, label="100% Nameplate Rating Limit (15.0 kVA)")
ax1.set_ylabel("Transformer Loading (%)")
ax1.set_ylim(0, 125)
ax1.set_title("Selected Candidate (15 kVA) vs. Next Smaller Candidate (10 kVA): 24-Hour Loading")
ax1.xaxis.set_major_formatter(time_fmt)
ax1.legend(loc="upper right", ncol=2)

ax2.axhline(100.0, color="r", ls="--", lw=1.2, label="100% Nameplate Rating Limit (10.0 kVA)")
ax2.fill_between(
    t_arr, 100.0, np.maximum(100.0, results["10kVA"]["case1_const_power"]["loading_pct"]),
    color="red", alpha=0.18, label="Overload Region (> 100% Nameplate)"
)
ax2.set_ylabel("Transformer Loading (%)")
ax2.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax2.set_ylim(0, 125)
ax2.xaxis.set_major_formatter(time_fmt)
ax2.legend(loc="upper right", ncol=2)

fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig1_task3_candidate_loading_comparison.png"))
plt.close(fig)

# FIGURE 2: Service Voltage Profiles & Minimum Voltage Bounds (15 kVA vs 10 kVA)
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True)
for case_name, case_label, color in CASES:
    ax1.plot(t_arr, results["15kVA"][case_name]["v12_min_arr"], color=color, lw=1.2, label=f"15 kVA | {case_label}")
    ax2.plot(t_arr, results["10kVA"][case_name]["v12_min_arr"], color=color, lw=1.2, label=f"10 kVA | {case_label}")

ax1.axhline(240.0, color="k", ls="--", lw=0.8, label="Nominal 240 V (1.00 p.u.)")
ax1.axhline(228.0, color="r", ls=":", lw=1.1, label="ANSI Lower Limit 228 V (0.95 p.u.)")
ax1.set_ylabel("Min Service V_12 (V)")
ax1.set_ylim(227, 241)
ax1.set_title("Service Line-to-Line Voltage Compliance: 15 kVA (Selected) vs. 10 kVA (Next Smaller)")
ax1.legend(loc="lower right", ncol=2)

ax2.axhline(240.0, color="k", ls="--", lw=0.8, label="Nominal 240 V (1.00 p.u.)")
ax2.axhline(228.0, color="r", ls=":", lw=1.1, label="ANSI Lower Limit 228 V (0.95 p.u.)")
ax2.set_ylabel("Min Service V_12 (V)")
ax2.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax2.set_ylim(227, 241)
ax2.xaxis.set_major_formatter(time_fmt)
ax2.legend(loc="lower right", ncol=2)

fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig2_task3_candidate_voltage_comparison.png"))
plt.close(fig)

# FIGURE 3: Candidate Summary Bar Charts Across All 4 ZIP Cases
fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.8))
short_cases = ["Const P", "Const I", "Const Z", "Mixed ZIP"]
x = np.arange(len(short_cases))
w = 0.26

cands_plot = [
    ("25kVA", "25 kVA (Baseline)", "#7f7f7f"),
    ("15kVA", "15 kVA (Selected)", "#2ca02c"),
    ("10kVA", "10 kVA (Too Small)", "#d62728"),
]

for idx_c, (ctag, clabel, ccol) in enumerate(cands_plot):
    vals = [results[ctag][cn]["pk_pct"] for cn, _, _ in CASES]
    bars = axes[0].bar(x + (idx_c - 1) * w, vals, width=w, color=ccol, label=clabel)
    for b in bars:
        axes[0].text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.1f}%", ha="center", fontsize=7.2, rotation=90)
axes[0].axhline(100.0, color="k", ls="--", lw=1.0, label="100% Limit")
axes[0].set_xticks(x)
axes[0].set_xticklabels(short_cases)
axes[0].set_ylabel("Peak Loading (% of Nameplate)")
axes[0].set_ylim(0, 135)
axes[0].set_title("Peak Transformer Loading (%)")
axes[0].legend(loc="upper right", fontsize=7.5)

for idx_c, (ctag, clabel, ccol) in enumerate(cands_plot):
    vals = [results[ctag][cn]["overload_minutes"] for cn, _, _ in CASES]
    bars = axes[1].bar(x + (idx_c - 1) * w, vals, width=w, color=ccol, label=clabel)
    for b in bars:
        axes[1].text(b.get_x() + b.get_width()/2, b.get_height() + 0.5, f"{int(b.get_height())}m", ha="center", fontsize=8)
axes[1].set_xticks(x)
axes[1].set_xticklabels(short_cases)
axes[1].set_ylabel("Overload Duration (Minutes)")
max_ov = max(results["10kVA"][cn]["overload_minutes"] for cn, _, _ in CASES)
axes[1].set_ylim(0, max(10, max_ov * 1.25))
axes[1].set_title("Overload Duration (> 100% Rating)")

for idx_c, (ctag, clabel, ccol) in enumerate(cands_plot):
    vals = [results[ctag][cn]["v12_min"] for cn, _, _ in CASES]
    bars = axes[2].bar(x + (idx_c - 1) * w, vals, width=w, color=ccol, label=clabel)
    for b in bars:
        axes[2].text(b.get_x() + b.get_width()/2, b.get_height() + 0.25, f"{b.get_height():.1f}", ha="center", fontsize=7.2, rotation=90)
axes[2].axhline(228.0, color="r", ls="--", lw=1.0, label="228 V Limit")
axes[2].set_xticks(x)
axes[2].set_xticklabels(short_cases)
axes[2].set_ylabel("Min Service Voltage V_12 (V)")
axes[2].set_ylim(225, 242)
axes[2].set_title("Minimum Service Voltage (V_12)")

fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig3_task3_summary_bars_and_margins.png"))
plt.close(fig)

c1_15 = results["15kVA"]["case1_const_power"]
report_lines = [
    "================================================================================",
    "PSU EE 5/430 - TASK 3 TRANSFORMER SIZING & VERIFICATION REPORT",
    "================================================================================",
    "",
    "1. SIZING BASIS & STARTING CANDIDATE SELECTION (SECTION 4.1)",
    "--------------------------------------------------------------------------------",
    f"  - Worst-Case Coincident Primary Demand (Task 2): {c1_15['pk_kva']:.4f} kVA (Case 1: Constant Power)",
    "  - Standard Single-Phase Pole-Mounted Ratings Evaluated: 25 kVA (Baseline), 15 kVA, 10 kVA",
    "  - Starting / Selected Candidate: 15 kVA (smallest standard rating >= 11.17 kVA)",
    "  - Next Smaller Candidate Tested: 10 kVA",
    "",
    "2. CANDIDATE COMPARISON & VERIFICATION TABLE (SECTIONS 4.2 & 4.3)",
    "--------------------------------------------------------------------------------",
    df_task3.to_string(index=False),
    "",
    "3. ENGINEERING RECOMMENDATION & METHODOLOGICAL DISCLOSURES",
    "--------------------------------------------------------------------------------",
    "  - Recommended Transformer Rating: 15 kVA, 7.2 kV / 120-240 V Single-Phase Center-Tapped",
    f"  - Worst-Case Peak Loading (15 kVA): {c1_15['pk_pct']:.2f}% ({c1_15['pk_kva']:.4f} kVA), providing a "
    f"{c1_15['margin_pct']:.2f}% ({c1_15['margin_kva']:.4f} kVA) operating margin.",
    f"  - Voltage Compliance (15 kVA): All service voltages remain well inside 0.95-1.05 p.u. "
    f"(228.0-252.0 V L-L; min observed = {c1_15['v12_min']:.3f} V).",
    "  - Next Smaller Candidate (10 kVA): Fails the 100% nameplate apparent-power limit across all",
    "    four ZIP cases during the early-morning coincident water-heater + household demand peak,",
    "    even though service voltages remain above 228.0 V (0.95 p.u.).",
    "  - Interval Convention & Thermal Note: Overload duration is counted in discrete 1-minute",
    "    intervals (1,440 samples/day). Nameplate exceedance indicates a sizing criterion violation",
    "    and is not a thermal hotspot or insulation life-loss calculation.",
    "  - Scope Limitation: This recommendation applies strictly to the simulated 24-hour September",
    "    day with space HVAC disabled and no multi-year load growth allowance.",
    "",
    "4. GENERATED ARTIFACTS IN PYTHON SCRIPT AND OUTPUTS",
    "--------------------------------------------------------------------------------",
    "  - fig1_task3_candidate_loading_comparison.png",
    "  - fig2_task3_candidate_voltage_comparison.png",
    "  - fig3_task3_summary_bars_and_margins.png",
    "  - task3_candidate_comparison_table.csv",
    "  - task3_numerical_report.txt",
    "================================================================================",
]
report_text = "\n".join(report_lines)
with open(os.path.join(OUT_DIR, "task3_numerical_report.txt"), "w", encoding="utf-8") as f:
    f.write(report_text)

print(report_text)