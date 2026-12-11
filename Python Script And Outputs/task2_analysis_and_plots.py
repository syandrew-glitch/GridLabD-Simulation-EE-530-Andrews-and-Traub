r"""
================================================================================
PSU EE 5/430 - Term Project: Task 2 Post-Processing & Visualization
Script:      task2_analysis_and_plots.py
Environment: Python 3.x (numpy, pandas, matplotlib) | Spyder / CLI
AI Notice:   Post-processing and plotting script developed with assistance from Gemini.

Description:
  1. Loads the uniquely named GridLAB-D Task 2 recorder CSVs from:
       C:\Users\ewtra\Desktop\GridLab-D\GridLab-D Simulation\Output\Task2\<case>\
         task2_<case>_transformer.csv
         task2_<case>_xfmr_secondary_meter.csv
         task2_<case>_house1_meter.csv / house2_meter.csv / house3_meter.csv
         task2_<case>_house1_wh.csv / house2_wh.csv / house3_wh.csv
  2. Verifies source-to-service power balance, ANSI Range A voltage bounds
     (228-252 V L-L and 114-126 V L-N), conductor currents, and non-coincident
     vs. coincident peak demand.
  3. Compares all 4 ZIP load cases (Constant Power, Constant Current, Constant
     Impedance, Mixed ZIP) and exports 6 high-resolution PNG figures, 2 summary
     CSVs, and 1 numerical report to Python Script And Outputs.
================================================================================
"""

import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# ------------------------------------------------------------------------------
# 1. DIRECTORY CONFIGURATION
# ------------------------------------------------------------------------------
SIM_DIR = r"C:\Users\ewtra\Desktop\GridLab-D\GridLab-D Simulation"
OUT_DIR = r"C:\Users\ewtra\Desktop\GridLab-D\Python Script And Outputs"
os.makedirs(OUT_DIR, exist_ok=True)

CASES = [
    ("case1_const_power",     "Case 1: Constant Power (100% P)",     "#1f77b4"),
    ("case2_const_current",   "Case 2: Constant Current (100% I)",   "#ff7f0e"),
    ("case3_const_impedance", "Case 3: Constant Impedance (100% Z)", "#2ca02c"),
    ("case4_mixed_zip",       "Case 4: Mixed ZIP (40Z/30I/30P)",     "#d62728"),
]

# ------------------------------------------------------------------------------
# 2. PARSING HELPERS FOR GRIDLAB-D RECORDER CSVs (PANDAS 3.0 SAFE)
# ------------------------------------------------------------------------------
COMPLEX_RECT_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)([+-]\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)[ij]$")
COMPLEX_POLAR_RE = re.compile(r"^([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)([+-]\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)d$")


def parse_gld_complex(val):
    """Parse GridLAB-D complex string (rectangular a+bj or polar m+angd) into Python complex."""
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
    """Read a GridLAB-D tape recorder CSV, skipping '#' comment header lines."""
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
    """Convert a pandas Series of GridLAB-D complex strings into numpy complex128 array."""
    return np.array([parse_gld_complex(x) for x in series.tolist()], dtype=np.complex128)


def extract_float_series(series):
    """Convert a pandas Series to float64 numpy array."""
    return np.array([float(x) for x in series.tolist()], dtype=np.float64)


# ------------------------------------------------------------------------------
# 3. LOAD RAW INPUT PROFILES & ALL 4 SIMULATION CASES
# ------------------------------------------------------------------------------
raw_house = {}
raw_draw = {}
for idx, prof_id in enumerate([17, 64, 103], start=1):
    hp = pd.read_csv(os.path.join(SIM_DIR, "Input", f"house_profile_{prof_id}.csv"))
    hp["Time"] = pd.to_datetime(hp["Time"])
    raw_house[idx] = hp

    wd = pd.read_csv(
        os.path.join(SIM_DIR, "Input", f"water_draw_{prof_id}.csv"),
        header=None,
        names=["Time", "gpm"],
    )
    wd["Time"] = pd.to_datetime(wd["Time"])
    raw_draw[idx] = wd

data = {}
for case_name, label, color in CASES:
    cdir = os.path.join(SIM_DIR, "Output", "Task2", case_name)
    pfx = f"task2_{case_name}"
    xfmr = read_gld_recorder(os.path.join(cdir, f"{pfx}_transformer.csv"))
    sec  = read_gld_recorder(os.path.join(cdir, f"{pfx}_xfmr_secondary_meter.csv"))
    h1   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house1_meter.csv"))
    h2   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house2_meter.csv"))
    h3   = read_gld_recorder(os.path.join(cdir, f"{pfx}_house3_meter.csv"))
    wh1  = read_gld_recorder(os.path.join(cdir, f"{pfx}_house1_wh.csv"))
    wh2  = read_gld_recorder(os.path.join(cdir, f"{pfx}_house2_wh.csv"))
    wh3  = read_gld_recorder(os.path.join(cdir, f"{pfx}_house3_wh.csv"))

    # Align to 1,440 1-minute intervals (drop final 24:00:00 boundary sample if 1,441 rows)
    n = min(1440, len(xfmr))
    t = xfmr["timestamp"].iloc[:n].reset_index(drop=True)

    s_in = extract_complex_series(xfmr["power_in"].iloc[:n]) / 1000.0        # kVA
    s_out = extract_complex_series(xfmr["power_out"].iloc[:n]) / 1000.0      # kVA
    s_loss = extract_complex_series(xfmr["power_losses"].iloc[:n]) / 1000.0  # kVA
    i_pri = np.abs(extract_complex_series(xfmr["current_in_A"].iloc[:n]))    # A (at 7.2 kV)

    p_h1 = extract_float_series(h1["measured_real_power"].iloc[:n]) / 1000.0
    q_h1 = extract_float_series(h1["measured_reactive_power"].iloc[:n]) / 1000.0
    p_h2 = extract_float_series(h2["measured_real_power"].iloc[:n]) / 1000.0
    q_h2 = extract_float_series(h2["measured_reactive_power"].iloc[:n]) / 1000.0
    p_h3 = extract_float_series(h3["measured_real_power"].iloc[:n]) / 1000.0
    q_h3 = extract_float_series(h3["measured_reactive_power"].iloc[:n]) / 1000.0

    s_h1 = np.hypot(p_h1, q_h1)
    s_h2 = np.hypot(p_h2, q_h2)
    s_h3 = np.hypot(p_h3, q_h3)

    v12_sec = np.abs(extract_complex_series(sec["voltage_12"].iloc[:n]))
    v12_h1  = np.abs(extract_complex_series(h1["voltage_12"].iloc[:n]))
    v12_h2  = np.abs(extract_complex_series(h2["voltage_12"].iloc[:n]))
    v12_h3  = np.abs(extract_complex_series(h3["voltage_12"].iloc[:n]))

    v1_h1 = np.abs(extract_complex_series(h1["voltage_1"].iloc[:n]))
    v2_h1 = np.abs(extract_complex_series(h1["voltage_2"].iloc[:n]))
    v1_h2 = np.abs(extract_complex_series(h2["voltage_1"].iloc[:n]))
    v2_h2 = np.abs(extract_complex_series(h2["voltage_2"].iloc[:n]))
    v1_h3 = np.abs(extract_complex_series(h3["voltage_1"].iloc[:n]))
    v2_h3 = np.abs(extract_complex_series(h3["voltage_2"].iloc[:n]))

    i1_sec = np.abs(extract_complex_series(sec["measured_current_1"].iloc[:n]))
    i2_sec = np.abs(extract_complex_series(sec["measured_current_2"].iloc[:n]))
    in_sec = np.abs(extract_complex_series(sec["measured_current_N"].iloc[:n]))

    p_wh1 = np.real(extract_complex_series(wh1["power"].iloc[:n]))
    p_wh2 = np.real(extract_complex_series(wh2["power"].iloc[:n]))
    p_wh3 = np.real(extract_complex_series(wh3["power"].iloc[:n]))

    t_wh1 = extract_float_series(wh1["temperature"].iloc[:n])
    t_wh2 = extract_float_series(wh2["temperature"].iloc[:n])
    t_wh3 = extract_float_series(wh3["temperature"].iloc[:n])

    d_wh1 = extract_float_series(wh1["water_demand"].iloc[:n])
    d_wh2 = extract_float_series(wh2["water_demand"].iloc[:n])
    d_wh3 = extract_float_series(wh3["water_demand"].iloc[:n])

    data[case_name] = {
        "label": label,
        "color": color,
        "t": t,
        "p_in": np.real(s_in),
        "q_in": np.imag(s_in),
        "s_in_mag": np.abs(s_in),
        "p_out": np.real(s_out),
        "q_out": np.imag(s_out),
        "p_loss": np.real(s_loss),
        "q_loss": np.imag(s_loss),
        "i_pri": i_pri,
        "p_h1": p_h1, "q_h1": q_h1, "s_h1": s_h1,
        "p_h2": p_h2, "q_h2": q_h2, "s_h2": s_h2,
        "p_h3": p_h3, "q_h3": q_h3, "s_h3": s_h3,
        "v12_sec": v12_sec, "v12_h1": v12_h1, "v12_h2": v12_h2, "v12_h3": v12_h3,
        "v_ln_min": min(v1_h1.min(), v2_h1.min(), v1_h2.min(), v2_h2.min(), v1_h3.min(), v2_h3.min()),
        "v_ln_max": max(v1_h1.max(), v2_h1.max(), v1_h2.max(), v2_h2.max(), v1_h3.max(), v2_h3.max()),
        "i1_sec": i1_sec, "i2_sec": i2_sec, "in_sec": in_sec,
        "p_wh1": p_wh1, "p_wh2": p_wh2, "p_wh3": p_wh3,
        "t_wh1": t_wh1, "t_wh2": t_wh2, "t_wh3": t_wh3,
        "d_wh1": d_wh1, "d_wh2": d_wh2, "d_wh3": d_wh3,
    }

# ------------------------------------------------------------------------------
# 4. TASK 2.1 VALIDATION & PEAK METRICS (BASELINE CONSTANT POWER CASE)
# ------------------------------------------------------------------------------
c1 = data["case1_const_power"]
p_sum_service = c1["p_h1"] + c1["p_h2"] + c1["p_h3"]
q_sum_service = c1["q_h1"] + c1["q_h2"] + c1["q_h3"]

p_residual = np.max(np.abs((c1["p_in"] - p_sum_service) - c1["p_loss"]))
q_residual = np.max(np.abs((c1["q_in"] - q_sum_service) - c1["q_loss"]))

idx_pk_h1 = int(np.argmax(c1["s_h1"]))
idx_pk_h2 = int(np.argmax(c1["s_h2"]))
idx_pk_h3 = int(np.argmax(c1["s_h3"]))
idx_pk_xfmr = int(np.argmax(c1["s_in_mag"]))

sum_noncoinc_kva = c1["s_h1"][idx_pk_h1] + c1["s_h2"][idx_pk_h2] + c1["s_h3"][idx_pk_h3]
coinc_xfmr_kva = c1["s_in_mag"][idx_pk_xfmr]
coincidence_factor = coinc_xfmr_kva / sum_noncoinc_kva

val_rows = [
    {"Metric": "House 1 Non-Coincident Peak (Profile #17)", "Value_kW": c1["p_h1"][idx_pk_h1], "Value_kVAR": c1["q_h1"][idx_pk_h1], "Value_kVA": c1["s_h1"][idx_pk_h1], "Timestamp": str(c1["t"][idx_pk_h1])},
    {"Metric": "House 2 Non-Coincident Peak (Profile #64)", "Value_kW": c1["p_h2"][idx_pk_h2], "Value_kVAR": c1["q_h2"][idx_pk_h2], "Value_kVA": c1["s_h2"][idx_pk_h2], "Timestamp": str(c1["t"][idx_pk_h2])},
    {"Metric": "House 3 Non-Coincident Peak (Profile #103)", "Value_kW": c1["p_h3"][idx_pk_h3], "Value_kVAR": c1["q_h3"][idx_pk_h3], "Value_kVA": c1["s_h3"][idx_pk_h3], "Timestamp": str(c1["t"][idx_pk_h3])},
    {"Metric": "Sum of Non-Coincident House Peaks", "Value_kW": c1["p_h1"][idx_pk_h1] + c1["p_h2"][idx_pk_h2] + c1["p_h3"][idx_pk_h3], "Value_kVAR": c1["q_h1"][idx_pk_h1] + c1["q_h2"][idx_pk_h2] + c1["q_h3"][idx_pk_h3], "Value_kVA": sum_noncoinc_kva, "Timestamp": "Non-Coincident"},
    {"Metric": "Coincident Transformer Primary Peak", "Value_kW": c1["p_in"][idx_pk_xfmr], "Value_kVAR": c1["q_in"][idx_pk_xfmr], "Value_kVA": coinc_xfmr_kva, "Timestamp": str(c1["t"][idx_pk_xfmr])},
    {"Metric": "Transformer Coincidence Factor (Coincident / Sum Non-Coincident)", "Value_kW": np.nan, "Value_kVAR": np.nan, "Value_kVA": coincidence_factor, "Timestamp": str(c1["t"][idx_pk_xfmr])},
    {"Metric": "Max Real Power Balance Residual |(P_in - Sum P_serv) - P_loss| (kW)", "Value_kW": p_residual, "Value_kVAR": np.nan, "Value_kVA": np.nan, "Timestamp": "Full 24h"},
    {"Metric": "Max Reactive Power Balance Residual |(Q_in - Sum Q_serv) - Q_loss| (kVAR)", "Value_kW": np.nan, "Value_kVAR": q_residual, "Value_kVA": np.nan, "Timestamp": "Full 24h"},
]
df_val = pd.DataFrame(val_rows)
df_val.to_csv(os.path.join(OUT_DIR, "task2_validation_and_peaks_summary.csv"), index=False)

# ------------------------------------------------------------------------------
# 5. TASK 2.2 & 2.3 FOUR-CASE ZIP COMPARISON TABLE
# ------------------------------------------------------------------------------
zip_rows = []
dt_hours = 1.0 / 60.0

for case_name, label, _ in CASES:
    d = data[case_name]
    idx_pk = int(np.argmax(d["s_in_mag"]))
    v12_min = min(d["v12_h1"].min(), d["v12_h2"].min(), d["v12_h3"].min())
    v12_max = max(d["v12_h1"].max(), d["v12_h2"].max(), d["v12_h3"].max())

    zip_rows.append({
        "Case": label,
        "Peak_Coincident_kW": round(float(d["p_in"][idx_pk]), 4),
        "Peak_Coincident_kVAR": round(float(d["q_in"][idx_pk]), 4),
        "Peak_Coincident_kVA": round(float(d["s_in_mag"][idx_pk]), 4),
        "Peak_Timestamp": str(d["t"][idx_pk]),
        "Peak_Xfmr_Loading_Pct_of_25kVA": round(float(d["s_in_mag"][idx_pk] / 25.0 * 100.0), 2),
        "Min_Service_V12_V": round(float(v12_min), 3),
        "Min_Service_V12_pu": round(float(v12_min / 240.0), 4),
        "Max_Service_V12_V": round(float(v12_max), 3),
        "Min_Service_VLN_V": round(float(d["v_ln_min"]), 3),
        "Max_Service_VLN_V": round(float(d["v_ln_max"]), 3),
        "Max_Primary_Current_A": round(float(d["i_pri"].max()), 3),
        "Max_Secondary_Leg_Current_A": round(float(max(d["i1_sec"].max(), d["i2_sec"].max())), 3),
        "Max_Secondary_Neutral_Current_A": round(float(d["in_sec"].max()), 4),
        "Daily_Total_Energy_kWh": round(float(np.sum(d["p_in"]) * dt_hours), 3),
        "Daily_Reactive_Energy_kVARh": round(float(np.sum(d["q_in"]) * dt_hours), 3),
        "Daily_Xfmr_Energy_Loss_kWh": round(float(np.sum(d["p_loss"]) * dt_hours), 4),
        "Daily_WH_Total_Energy_kWh": round(float(np.sum(d["p_wh1"] + d["p_wh2"] + d["p_wh3"]) * dt_hours), 3),
    })

df_zip = pd.DataFrame(zip_rows)
df_zip.to_csv(os.path.join(OUT_DIR, "task2_zip_comparison_table.csv"), index=False)

# ------------------------------------------------------------------------------
# 6. PLOTTING CONFIGURATION & 6 PUBLICATION-QUALITY FIGURES
# ------------------------------------------------------------------------------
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

# FIGURE 1: Input Profiles vs. Simulated Service Demand (3-panel stacked)
fig, axes = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)
house_specs = [
    (1, 17,  c1["p_h1"], c1["p_wh1"]),
    (2, 64,  c1["p_h2"], c1["p_wh2"]),
    (3, 103, c1["p_h3"], c1["p_wh3"]),
]
for ax, (hnum, pid, p_sim, p_wh) in zip(axes, house_specs):
    t_arr = c1["t"]
    p_raw = raw_house[hnum]["house power (kW)"].to_numpy()
    ax.plot(t_arr, p_sim, color="#1f77b4", lw=1.3, label="Total Simulated Service Meter Power (kW)")
    ax.plot(t_arr, p_raw, color="#2ca02c", lw=1.1, ls="--", label=f"Raw Input Base Profile #{pid} (kW)")
    ax.fill_between(t_arr, 0, p_wh, color="#ff7f0e", alpha=0.28, label="Explicit Water Heater Power (kW)")
    ax.set_ylabel("Real Power (kW)")
    ax.set_title(f"House {hnum} (Profile #{pid}): Raw Base Profile vs. Total Service Demand (Constant Power Case)")
    ax.legend(loc="upper right", ncol=3)
axes[-1].xaxis.set_major_formatter(time_fmt)
axes[-1].set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig1_task2_house_and_wh_profiles.png"))
plt.close(fig)

# FIGURE 2: Water-Heater Thermal-Electrical Dynamics (House 1 Representative)
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 8.0), sharex=True)
t_arr = c1["t"]
ax1.bar(t_arr, c1["d_wh1"], width=0.001, color="#1f77b4", label="Hot Water Draw (gpm)")
ax1.set_ylabel("Draw Rate (gpm)")
ax1.set_title("House 1 Water Heater Thermal-Electrical Coupling (50 gal, 120 deg F Setpoint, 2 deg F Deadband)")
ax1.legend(loc="upper right")

ax2.plot(t_arr, c1["t_wh1"], color="#d62728", lw=1.4, label="Tank Water Temperature (deg F)")
ax2.axhline(120.0, color="k", ls="--", lw=0.9, label="Setpoint (120.0 deg F)")
ax2.axhline(118.0, color="gray", ls=":", lw=1.0, label="Cut-in Threshold (118.0 deg F)")
ax2.set_ylabel("Temperature (deg F)")
ax2.legend(loc="lower right", ncol=3)

ax3.fill_between(t_arr, 0, c1["p_wh1"], color="#ff7f0e", alpha=0.45, label="Heating Element Power (kW)")
ax3.plot(t_arr, c1["p_wh1"], color="#ff7f0e", lw=1.1)
ax3.set_ylabel("Element Power (kW)")
ax3.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax3.xaxis.set_major_formatter(time_fmt)
ax3.legend(loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig2_task2_water_heater_physics.png"))
plt.close(fig)

# FIGURE 3: Source-to-Service Power Balance & Voltage/Current Verification
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 8.5), sharex=True)
ax1.plot(t_arr, c1["p_in"], color="#1f77b4", lw=1.3, label="Transformer Primary P_in (kW)")
ax1.plot(t_arr, p_sum_service, color="#2ca02c", lw=1.1, ls="--", label="Sum of 3 Service Meters P_serv (kW)")
ax1.set_ylabel("Real Power (kW)")
ax1.set_title("Source-to-Service Power Balance, Internal Transformer Losses & ANSI Voltage Compliance")
ax1.legend(loc="upper right")

ax2.plot(t_arr, c1["p_loss"] * 1000.0, color="#d62728", lw=1.2, label="Real Loss P_in - Sum(P_serv) (W)")
ax2.plot(t_arr, c1["q_loss"] * 1000.0, color="#9467bd", lw=1.2, label="Reactive Loss Q_in - Sum(Q_serv) (VAR)")
ax2.set_ylabel("Transformer Loss (W / VAR)")
ax2.legend(loc="upper right")

ax3.plot(t_arr, c1["v12_h1"], label="House 1 V_12 (V)", lw=1.1)
ax3.plot(t_arr, c1["v12_h2"], label="House 2 V_12 (V)", lw=1.1)
ax3.plot(t_arr, c1["v12_h3"], label="House 3 V_12 (V)", lw=1.1)
ax3.axhline(240.0, color="k", ls="--", lw=0.8, label="Nominal 240 V")
ax3.axhline(228.0, color="r", ls=":", lw=1.0, label="ANSI Lower Limit (228 V / 0.95 p.u.)")
ax3.set_ylabel("Line-to-Line Voltage (V)")
ax3.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax3.xaxis.set_major_formatter(time_fmt)
ax3.legend(loc="lower right", ncol=3)
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig3_task2_source_to_service_balance.png"))
plt.close(fig)

# FIGURE 4: Coincident vs. Non-Coincident Peak Demand
fig, ax = plt.subplots(figsize=(11, 5.2))
ax.plot(t_arr, c1["s_h1"], lw=1.1, alpha=0.85, label=f"House 1 Apparent Power (Peak: {c1['s_h1'][idx_pk_h1]:.2f} kVA @ {c1['t'][idx_pk_h1].strftime('%H:%M')})")
ax.plot(t_arr, c1["s_h2"], lw=1.1, alpha=0.85, label=f"House 2 Apparent Power (Peak: {c1['s_h2'][idx_pk_h2]:.2f} kVA @ {c1['t'][idx_pk_h2].strftime('%H:%M')})")
ax.plot(t_arr, c1["s_h3"], lw=1.1, alpha=0.85, label=f"House 3 Apparent Power (Peak: {c1['s_h3'][idx_pk_h3]:.2f} kVA @ {c1['t'][idx_pk_h3].strftime('%H:%M')})")
ax.plot(t_arr, c1["s_in_mag"], color="k", lw=1.6, label=f"Coincident Transformer Primary (Peak: {coinc_xfmr_kva:.2f} kVA @ {c1['t'][idx_pk_xfmr].strftime('%H:%M')})")
ax.axhline(sum_noncoinc_kva, color="#d62728", ls="--", lw=1.2, label=f"Sum of Non-Coincident Peaks = {sum_noncoinc_kva:.2f} kVA (CF = {coincidence_factor:.3f})")
ax.set_ylabel("Apparent Power (kVA)")
ax.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax.set_title("Diversity Effect: Individual House Non-Coincident Peaks vs. Coincident Transformer Demand")
ax.xaxis.set_major_formatter(time_fmt)
ax.legend(loc="upper left", fontsize=8.5)
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig4_task2_coincident_vs_noncoincident.png"))
plt.close(fig)

# FIGURE 5: 4-Case ZIP Load Comparison Profiles
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.5))
for case_name, label, color in CASES:
    d = data[case_name]
    ax1.plot(d["t"], d["s_in_mag"], color=color, lw=1.2, label=label)
    ax2.plot(d["t"], d["v12_h3"], color=color, lw=1.2, label=label)

ax1.set_ylabel("Transformer Primary kVA")
ax1.set_title("ZIP Load Model Comparison: Transformer Apparent Power & Service Voltage (24 Hours)")
ax1.xaxis.set_major_formatter(time_fmt)
ax1.legend(loc="upper left", ncol=2)

ax2.axhline(228.0, color="k", ls=":", lw=1.0, label="ANSI 0.95 p.u. Limit (228 V)")
ax2.set_ylabel("House 3 Voltage V_12 (V)")
ax2.set_xlabel("Simulation Time (2025-09-01, HH:MM PDT)")
ax2.xaxis.set_major_formatter(time_fmt)
ax2.legend(loc="lower left", ncol=2)
fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig5_task2_zip_comparison_profiles.png"))
plt.close(fig)

# FIGURE 6: 4-Case ZIP Summary Bar Charts
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.5))
short_labels = ["Const P\n(100% P)", "Const I\n(100% I)", "Const Z\n(100% Z)", "Mixed ZIP\n(40/30/30)"]
colors = [c[2] for c in CASES]

pk_kvas = df_zip["Peak_Coincident_kVA"].to_numpy()
energies = df_zip["Daily_Total_Energy_kWh"].to_numpy()
min_vs = df_zip["Min_Service_V12_V"].to_numpy()

bars1 = axes[0].bar(short_labels, pk_kvas, color=colors)
axes[0].set_title("Peak Coincident Demand (kVA)")
axes[0].set_ylabel("kVA")
axes[0].set_ylim(0, max(pk_kvas) * 1.18)
for b in bars1:
    axes[0].text(b.get_x() + b.get_width()/2, b.get_height() + 0.25, f"{b.get_height():.2f}", ha="center", fontsize=8.5)

bars2 = axes[1].bar(short_labels, energies, color=colors)
axes[1].set_title("24-Hour Total Energy (kWh)")
axes[1].set_ylabel("kWh")
axes[1].set_ylim(0, max(energies) * 1.18)
for b in bars2:
    axes[1].text(b.get_x() + b.get_width()/2, b.get_height() + 1.5, f"{b.get_height():.2f}", ha="center", fontsize=8.5)

bars3 = axes[2].bar(short_labels, min_vs, color=colors)
axes[2].set_title("Minimum Service Voltage V_12 (V)")
axes[2].set_ylabel("Volts (L-L)")
axes[2].set_ylim(225, 241)
axes[2].axhline(228.0, color="r", ls="--", lw=1.0, label="228 V Limit")
for b in bars3:
    axes[2].text(b.get_x() + b.get_width()/2, b.get_height() + 0.2, f"{b.get_height():.2f}", ha="center", fontsize=8.5)

fig.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "fig6_task2_zip_summary_bars.png"))
plt.close(fig)

# ------------------------------------------------------------------------------
# 7. WRITE HUMAN-READABLE NUMERICAL REPORT TO PYTHON SCRIPT AND OUTPUTS
# ------------------------------------------------------------------------------
report_lines = [
    "================================================================================",
    "PSU EE 5/430 - TASK 2 NUMERICAL SIMULATION & VALIDATION REPORT",
    "================================================================================",
    "",
    "1. BASELINE (CASE 1: CONSTANT POWER) VALIDATION & PEAK SUMMARY",
    "--------------------------------------------------------------------------------",
    df_val.to_string(index=False),
    "",
    "2. FOUR-CASE ZIP LOAD MODEL COMPARISON SUMMARY",
    "--------------------------------------------------------------------------------",
    df_zip.to_string(index=False),
    "",
    "3. GENERATED ARTIFACTS IN PYTHON SCRIPT AND OUTPUTS",
    "--------------------------------------------------------------------------------",
    "  - fig1_task2_house_and_wh_profiles.png",
    "  - fig2_task2_water_heater_physics.png",
    "  - fig3_task2_source_to_service_balance.png",
    "  - fig4_task2_coincident_vs_noncoincident.png",
    "  - fig5_task2_zip_comparison_profiles.png",
    "  - fig6_task2_zip_summary_bars.png",
    "  - task2_validation_and_peaks_summary.csv",
    "  - task2_zip_comparison_table.csv",
    "  - task2_numerical_report.txt",
    "================================================================================",
]
report_text = "\n".join(report_lines)
with open(os.path.join(OUT_DIR, "task2_numerical_report.txt"), "w", encoding="utf-8") as f:
    f.write(report_text)

print(report_text)
