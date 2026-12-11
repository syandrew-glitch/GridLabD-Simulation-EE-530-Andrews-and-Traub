<#
================================================================================
PSU EE 5/430 - Term Project: Task 1 Validation & Baseline Simulation Runner
Script:      run_task1.ps1
Environment: Windows PowerShell 5.1 | GridLAB-D 5.3.0-20095 (64-bit Windows)
AI Notice:   Automation and GLM templates developed with assistance from Gemini.

Description:
  1. Audits the 6 raw CSV files (profiles 17, 64, 103) for row count (1,440)
     and missing/invalid values.
  2. Converts nominal household real power (kW) to apparent power (VA) at
     0.95 lagging power factor and writes headerless .player files to .\Input\.
  3. Generates task1_three_houses.glm and runs GridLAB-D, saving uniquely named
     outputs into .\Output\Task1\task1_*.csv.
================================================================================
#>

$ErrorActionPreference = "Stop"
$WorkDir = "C:\Users\ewtra\Desktop\GridLab-D\GridLab-D Simulation"
Set-Location $WorkDir

New-Item -ItemType Directory -Force -Path ".\Output\Task1" | Out-Null
# Clean up any legacy flat CSVs in .\Output\ root
Remove-Item -Force ".\Output\*.csv" -ErrorAction SilentlyContinue
Remove-Item -Force ".\Output\Task1\*.csv" -ErrorAction SilentlyContinue

Write-Host "Auditing Task 1 input datasets and generating VA .player files..." -ForegroundColor Cyan

foreach ($id in @(17, 64, 103)) {
    $houseCsv = ".\Input\house_profile_${id}.csv"
    $waterCsv = ".\Input\water_draw_${id}.csv"
    if (-not (Test-Path $houseCsv)) { throw "Missing $houseCsv" }
    if (-not (Test-Path $waterCsv)) { throw "Missing $waterCsv" }

    $rows = Import-Csv $houseCsv
    if ($rows.Count -ne 1440) {
        throw "Expected 1440 rows in $houseCsv, found $($rows.Count)"
    }

    $lines = foreach ($r in $rows) {
        $rawVal = $r.'house power (kW)'
        if ([string]::IsNullOrWhiteSpace($rawVal)) {
            throw "Missing value detected in $houseCsv at $($r.Time)"
        }
        $p_kw = [double]$rawVal
        if ($p_kw -lt 0 -or [double]::IsNaN($p_kw)) {
            throw "Invalid negative/NaN value in $houseCsv at $($r.Time)"
        }
        $s_va = ($p_kw * 1000.0) / 0.95
        "{0},{1:F6}" -f $r.Time, $s_va
    }
    [System.IO.File]::WriteAllLines("$WorkDir\Input\house_${id}_va.player", $lines)

    $wLines = Get-Content $waterCsv
    if ($wLines.Count -ne 1440) {
        throw "Expected 1440 rows in $waterCsv, found $($wLines.Count)"
    }
    Write-Host "  Verified Profile #${id}: 1,440 clean rows -> Input\house_${id}_va.player" -ForegroundColor Green
}

$glmTask1 = @"
// =========================================================================
// EE 5/430 Term Project - Task 1: Baseline Three-House Model
// Software: GridLAB-D 5.3.0-20095 (1b2e463:HEAD) 64-bit WINDOWS RELEASE
// Simulation Window: 2025-09-01 00:00:00 to 2025-09-02 00:00:00 (24 hours)
// =========================================================================

clock {
    timezone PST+8PDT;
    starttime '2025-09-01 00:00:00';
    stoptime '2025-09-02 00:00:00';
}

module powerflow {
    solver_method NR;
};
module residential {
    implicit_enduses NONE;
};
module tape;

// -------------------------------------------------------------------------
// 1. PRIMARY FEEDER SOURCE & SHARED CENTER-TAPPED TRANSFORMER
// -------------------------------------------------------------------------
object node {
    name primary_source;
    phases AN;
    bustype SWING;
    nominal_voltage 7200.0;
}

object transformer_configuration {
    name shared_xfmr_config;
    connect_type SINGLE_PHASE_CENTER_TAPPED;
    install_type POLETOP;
    power_rating 25.0 kVA;
    powerA_rating 25.0 kVA;
    primary_voltage 7200.0 V;
    secondary_voltage 120.0 V;
    impedance 0.01+0.06j;
}

object transformer {
    name shared_xfmr;
    phases AS;
    from primary_source;
    to xfmr_secondary;
    configuration shared_xfmr_config;
}

object triplex_meter {
    name xfmr_secondary;
    phases AS;
    nominal_voltage 120.0;
}

// -------------------------------------------------------------------------
// 2. HOUSE 1 SERVICE (Profiles #17)
// -------------------------------------------------------------------------
object triplex_meter {
    name house1_meter;
    parent xfmr_secondary;
    phases AS;
    nominal_voltage 120.0;
}

object triplex_load {
    name house1_load;
    parent house1_meter;
    phases AS;
    nominal_voltage 120.0;
    power_fraction_12 1.0;
    current_fraction_12 0.0;
    impedance_fraction_12 0.0;
    power_pf_12 0.95;
    current_pf_12 0.95;
    impedance_pf_12 0.95;
    object player {
        property base_power_12;
        file "Input/house_17_va.player";
    };
}

object house {
    name house1_shell;
    parent house1_meter;
    heating_system_type NONE;
    auxiliary_system_type NONE;
    cooling_system_type NONE;
    fan_type NONE;
    system_mode OFF;
    thermostat_control NONE;

    object waterheater {
        name house1_wh;
        location INSIDE;
        tank_volume 50.0;
        tank_setpoint 120.0;
        thermostat_deadband 2.0;
        heating_element_capacity 4.5 kW;
        inlet_water_temperature 60.0;
        tank_UA 3.3;
        temperature 120.0;
        object player {
            property water_demand;
            file "Input/water_draw_17.csv";
        };
    };
}

// -------------------------------------------------------------------------
// 3. HOUSE 2 SERVICE (Profiles #64)
// -------------------------------------------------------------------------
object triplex_meter {
    name house2_meter;
    parent xfmr_secondary;
    phases AS;
    nominal_voltage 120.0;
}

object triplex_load {
    name house2_load;
    parent house2_meter;
    phases AS;
    nominal_voltage 120.0;
    power_fraction_12 1.0;
    current_fraction_12 0.0;
    impedance_fraction_12 0.0;
    power_pf_12 0.95;
    current_pf_12 0.95;
    impedance_pf_12 0.95;
    object player {
        property base_power_12;
        file "Input/house_64_va.player";
    };
}

object house {
    name house2_shell;
    parent house2_meter;
    heating_system_type NONE;
    auxiliary_system_type NONE;
    cooling_system_type NONE;
    fan_type NONE;
    system_mode OFF;
    thermostat_control NONE;

    object waterheater {
        name house2_wh;
        location INSIDE;
        tank_volume 50.0;
        tank_setpoint 120.0;
        thermostat_deadband 2.0;
        heating_element_capacity 4.5 kW;
        inlet_water_temperature 60.0;
        tank_UA 3.3;
        temperature 120.0;
        object player {
            property water_demand;
            file "Input/water_draw_64.csv";
        };
    };
}

// -------------------------------------------------------------------------
// 4. HOUSE 3 SERVICE (Profiles #103)
// -------------------------------------------------------------------------
object triplex_meter {
    name house3_meter;
    parent xfmr_secondary;
    phases AS;
    nominal_voltage 120.0;
}

object triplex_load {
    name house3_load;
    parent house3_meter;
    phases AS;
    nominal_voltage 120.0;
    power_fraction_12 1.0;
    current_fraction_12 0.0;
    impedance_fraction_12 0.0;
    power_pf_12 0.95;
    current_pf_12 0.95;
    impedance_pf_12 0.95;
    object player {
        property base_power_12;
        file "Input/house_103_va.player";
    };
}

object house {
    name house3_shell;
    parent house3_meter;
    heating_system_type NONE;
    auxiliary_system_type NONE;
    cooling_system_type NONE;
    fan_type NONE;
    system_mode OFF;
    thermostat_control NONE;

    object waterheater {
        name house3_wh;
        location INSIDE;
        tank_volume 50.0;
        tank_setpoint 120.0;
        thermostat_deadband 2.0;
        heating_element_capacity 4.5 kW;
        inlet_water_temperature 60.0;
        tank_UA 3.3;
        temperature 120.0;
        object player {
            property water_demand;
            file "Input/water_draw_103.csv";
        };
    };
}

// -------------------------------------------------------------------------
// 5. TASK 1 VERIFICATION RECORDERS -> Output\Task1\task1_*.csv
// -------------------------------------------------------------------------
object recorder {
    parent shared_xfmr;
    property power_in,power_out;
    interval 60;
    file "Output/Task1/task1_transformer_power.csv";
}

object recorder {
    parent house1_meter;
    property measured_real_power,measured_reactive_power,voltage_12;
    interval 60;
    file "Output/Task1/task1_house1_meter.csv";
}

object recorder {
    parent house2_meter;
    property measured_real_power,measured_reactive_power,voltage_12;
    interval 60;
    file "Output/Task1/task1_house2_meter.csv";
}

object recorder {
    parent house3_meter;
    property measured_real_power,measured_reactive_power,voltage_12;
    interval 60;
    file "Output/Task1/task1_house3_meter.csv";
}

object recorder {
    parent house1_shell;
    property total_load,hvac_load;
    interval 60;
    file "Output/Task1/task1_house1_shell_check.csv";
}
"@

[System.IO.File]::WriteAllText("$WorkDir\task1_three_houses.glm", $glmTask1)

Write-Host "`nRunning task1_three_houses.glm..." -ForegroundColor Cyan
gridlabd "task1_three_houses.glm"
if ($LASTEXITCODE -ne 0) {
    throw "GridLAB-D failed on task1_three_houses.glm with exit code $LASTEXITCODE"
}
Write-Host "Completed Task 1 successfully (Exit code: 0). Outputs saved in .\Output\Task1\" -ForegroundColor Green
