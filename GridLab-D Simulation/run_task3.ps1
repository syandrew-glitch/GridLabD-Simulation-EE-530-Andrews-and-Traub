$ErrorActionPreference = "Stop"
$WorkDir = "C:\Users\ewtra\Desktop\GridLab-D\GridLab-D Simulation"
Set-Location $WorkDir

foreach ($id in @(17, 64, 103)) {
    if (-not (Test-Path ".\Input\house_${id}_va.player")) {
        throw "Missing .\Input\house_${id}_va.player. Run .\run_task1.ps1 first."
    }
    if (-not (Test-Path ".\Input\water_draw_${id}.csv")) {
        throw "Missing .\Input\water_draw_${id}.csv."
    }
}

New-Item -ItemType Directory -Force -Path ".\Output\Task3" | Out-Null

$Candidates = @(
    @{ Tag = "15kVA"; Rating = "15.0"; Role = "Starting / Selected Candidate (15 kVA)" },
    @{ Tag = "10kVA"; Rating = "10.0"; Role = "Next Smaller Candidate (10 kVA)" }
)

$Cases = @(
    @{ Name = "case1_const_power";     Label = "Constant Power (100% P)";          Z = "0.0"; I = "0.0"; P = "1.0" },
    @{ Name = "case2_const_current";   Label = "Constant Current (100% I)";        Z = "0.0"; I = "1.0"; P = "0.0" },
    @{ Name = "case3_const_impedance"; Label = "Constant Impedance (100% Z)";      Z = "1.0"; I = "0.0"; P = "0.0" },
    @{ Name = "case4_mixed_zip";       Label = "Mixed ZIP (40% Z / 30% I / 30% P)"; Z = "0.4"; I = "0.3"; P = "0.3" }
)

$StatusLog = @()

foreach ($cand in $Candidates) {
    $CandTag = $cand.Tag
    $Rating  = $cand.Rating

    foreach ($c in $Cases) {
        $CaseName = $c.Name
        $OutSub   = "Output/Task3/$CandTag/$CaseName"
        $Prefix   = "task3_${CandTag}_${CaseName}"

        New-Item -ItemType Directory -Force -Path ".\Output\Task3\$CandTag\$CaseName" | Out-Null
        Remove-Item -Force ".\Output\Task3\$CandTag\$CaseName\*.csv" -ErrorAction SilentlyContinue

        $glmContent = @"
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

object node {
    name primary_source;
    phases AN;
    bustype SWING;
    nominal_voltage 7200.0;
}

object transformer_configuration {
    name candidate_xfmr_config;
    connect_type SINGLE_PHASE_CENTER_TAPPED;
    install_type POLETOP;
    power_rating $Rating kVA;
    powerA_rating $Rating kVA;
    primary_voltage 7200.0 V;
    secondary_voltage 120.0 V;
    impedance 0.01+0.06j;
}

object transformer {
    name shared_xfmr;
    phases AS;
    from primary_source;
    to xfmr_secondary;
    configuration candidate_xfmr_config;
}

object triplex_meter {
    name xfmr_secondary;
    phases AS;
    nominal_voltage 120.0;
}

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
    power_fraction_12 $($c.P);
    current_fraction_12 $($c.I);
    impedance_fraction_12 $($c.Z);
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
    power_fraction_12 $($c.P);
    current_fraction_12 $($c.I);
    impedance_fraction_12 $($c.Z);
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
    power_fraction_12 $($c.P);
    current_fraction_12 $($c.I);
    impedance_fraction_12 $($c.Z);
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

object recorder {
    parent shared_xfmr;
    property power_in,power_out,power_losses,current_in_A;
    interval 60;
    file "$OutSub/${Prefix}_transformer.csv";
}

object recorder {
    parent xfmr_secondary;
    property measured_real_power,measured_reactive_power,voltage_12,voltage_1,voltage_2,measured_current_1,measured_current_2,measured_current_N;
    interval 60;
    file "$OutSub/${Prefix}_xfmr_secondary_meter.csv";
}

object recorder {
    parent house1_meter;
    property measured_real_power,measured_reactive_power,voltage_12,voltage_1,voltage_2,measured_current_1,measured_current_2,measured_current_N;
    interval 60;
    file "$OutSub/${Prefix}_house1_meter.csv";
}

object recorder {
    parent house2_meter;
    property measured_real_power,measured_reactive_power,voltage_12,voltage_1,voltage_2,measured_current_1,measured_current_2,measured_current_N;
    interval 60;
    file "$OutSub/${Prefix}_house2_meter.csv";
}

object recorder {
    parent house3_meter;
    property measured_real_power,measured_reactive_power,voltage_12,voltage_1,voltage_2,measured_current_1,measured_current_2,measured_current_N;
    interval 60;
    file "$OutSub/${Prefix}_house3_meter.csv";
}

object recorder {
    parent house1_wh;
    property power,temperature,water_demand;
    interval 60;
    file "$OutSub/${Prefix}_house1_wh.csv";
}

object recorder {
    parent house2_wh;
    property power,temperature,water_demand;
    interval 60;
    file "$OutSub/${Prefix}_house2_wh.csv";
}

object recorder {
    parent house3_wh;
    property power,temperature,water_demand;
    interval 60;
    file "$OutSub/${Prefix}_house3_wh.csv";
}
"@

        $GlmFile = "task3_${CandTag}_${CaseName}.glm"
        [System.IO.File]::WriteAllText("$WorkDir\$GlmFile", $glmContent)

        Write-Host "`nRunning $CandTag | $CaseName ($($c.Label))..." -ForegroundColor Cyan
        $ErrorActionPreference = "Continue"
        gridlabd $GlmFile
        $code = $LASTEXITCODE
        $ErrorActionPreference = "Stop"

        $convStatus = if ($code -eq 0) { "CONVERGED" } else { "NON_CONVERGENT (Exit $code)" }
        $StatusLog += [PSCustomObject]@{
            Candidate = $CandTag
            Rating_kVA = $Rating
            Case = $CaseName
            ExitCode = $code
            Convergence = $convStatus
        }

        if ($code -ne 0) {
            Write-Warning "GridLAB-D exited with code $code on $GlmFile ($convStatus)"
        } else {
            Write-Host "Completed $CandTag | $CaseName -> Output\Task3\$CandTag\$CaseName\${Prefix}_*.csv" -ForegroundColor Green
        }
    }
}

$StatusLog | Export-Csv -Path ".\Output\Task3\task3_run_status.csv" -NoTypeInformation
Write-Host "`nAll Task 3 candidate simulations finished!" -ForegroundColor Green