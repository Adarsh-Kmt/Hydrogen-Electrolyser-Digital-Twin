"""
Example: Basic usage of PEM electrolyser digital twin.

This example demonstrates:
1. Creating a digital twin with default configuration
2. Running steady-state calculations
3. Dynamic simulation with current ramp
4. Analyzing results and efficiency
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from simulation import ElectrolyserDigitalTwin, generate_current_ramp, calculate_energy_metrics
from config import StackConfig
import numpy as np


def main():
    print("=" * 70)
    print("PEM ELECTROLYSER DIGITAL TWIN - EXAMPLE SIMULATION")
    print("=" * 70)
    
    # ===== 1. Create digital twin with configuration =====
    print("\n1. INITIALIZATION")
    print("-" * 70)
    
    config = StackConfig()
    print(f"Stack configuration:")
    print(f"  Number of cells: {config.n_cells}")
    print(f"  Cell area: {config.cell_area * 1e4:.1f} cm²")
    print(f"  Operating range: {config.min_current} - {config.max_current} A")
    print(f"  Temperature range: {config.min_temperature} - {config.max_temperature} °C")
    
    twin = ElectrolyserDigitalTwin(config)
    print(f"\n✓ Digital twin initialized")
    print(f"  Initial temperature: {twin.state['temperature_C']:.1f} °C")
    print(f"  Initial pressure: {twin.state['pressure_bar']:.1f} bar")
    
    # ===== 2. Steady-state analysis =====
    print("\n\n2. STEADY-STATE ANALYSIS")
    print("-" * 70)
    
    test_currents = [50, 100, 200, 300]
    
    print(f"\n{'Current':<12}{'Voltage':<12}{'H₂ Rate':<15}{'Efficiency':<12}{'Power':<12}")
    print(f"{'[A]':<12}{'[V]':<12}{'[kg/h]':<15}{'[%]':<12}{'[kW]':<12}")
    print("-" * 70)
    
    for current in test_currents:
        outputs = twin.calculate_outputs(
            current_A=current,
            temperature_C=60.0,
            pressure_bar=10.0
        )
        
        print(f"{current:<12.1f}"
              f"{outputs['inputs']['voltage_V']:<12.2f}"
              f"{outputs['gas_production']['hydrogen']['mass_rate_kg_h']:<15.4f}"
              f"{outputs['efficiency']['system_efficiency_LHV']*100:<12.2f}"
              f"{outputs['power']['electrical_power_kW']:<12.2f}")
    
    # ===== 3. Dynamic simulation with current ramp =====
    print("\n\n3. DYNAMIC SIMULATION - CURRENT RAMP")
    print("-" * 70)
    
    # Reset to initial conditions
    twin.reset()
    
    # Define current ramp profile
    t_duration = 600  # seconds (10 minutes)
    I_start = 50  # A
    I_end = 300  # A
    n_points = 200
    
    print(f"\nSimulation parameters:")
    print(f"  Duration: {t_duration} s ({t_duration/60:.1f} min)")
    print(f"  Current ramp: {I_start} A → {I_end} A")
    print(f"  Time points: {n_points}")
    
    time, current = generate_current_ramp(0, t_duration, I_start, I_end, n_points)
    
    print(f"\nRunning simulation...")
    results = twin.simulate(time, current_profile=current)
    
    print(f"✓ Simulation complete")
    
    # ===== 4. Analyze results =====
    print("\n\n4. RESULTS ANALYSIS")
    print("-" * 70)
    
    # Extract time series
    temperatures = np.array(results['history']['temperature'])
    voltages = np.array([r['inputs']['voltage_V'] for r in results['results']])
    H2_rates = np.array(results['history']['H2_rate'])
    efficiencies = np.array(results['history']['efficiency'])
    
    print(f"\nTemperature evolution:")
    print(f"  Initial: {temperatures[0]:.2f} °C")
    print(f"  Final: {temperatures[-1]:.2f} °C")
    print(f"  Change: {temperatures[-1] - temperatures[0]:+.2f} °C")
    print(f"  Maximum: {np.max(temperatures):.2f} °C")
    
    print(f"\nVoltage:")
    print(f"  Initial: {voltages[0]:.2f} V")
    print(f"  Final: {voltages[-1]:.2f} V")
    print(f"  Average: {np.mean(voltages):.2f} V")
    
    print(f"\nHydrogen production:")
    print(f"  Initial rate: {H2_rates[0]:.4f} kg/h")
    print(f"  Final rate: {H2_rates[-1]:.4f} kg/h")
    print(f"  Average rate: {np.mean(H2_rates):.4f} kg/h")
    
    print(f"\nEfficiency:")
    print(f"  Initial: {efficiencies[0]*100:.2f} %")
    print(f"  Final: {efficiencies[-1]*100:.2f} %")
    print(f"  Average: {np.mean(efficiencies)*100:.2f} %")
    
    # Calculate cumulative metrics
    energy_metrics = calculate_energy_metrics(results)
    
    print(f"\nCumulative metrics (over {t_duration/60:.1f} min):")
    print(f"  Total energy consumed: {energy_metrics['total_energy_kWh']:.3f} kWh")
    print(f"  Total hydrogen produced: {energy_metrics['total_hydrogen_kg']:.4f} kg")
    print(f"  Specific energy consumption: {energy_metrics['specific_energy_kWh_kg']:.2f} kWh/kg H₂")
    print(f"  Average system efficiency: {energy_metrics['average_efficiency']*100:.2f} %")
    
    # ===== 5. Validation checks =====
    print("\n\n5. VALIDATION CHECKS")
    print("-" * 70)
    
    final_state = results['results'][-1]
    
    # Check water supply
    water_status = final_state['water']
    print(f"\nWater supply validation:")
    print(f"  Required: {water_status['required_flow']:.6f} kg/s")
    print(f"  Recommended: {water_status['recommended_flow']:.6f} kg/s")
    print(f"  Actual: {water_status['actual_flow']:.6f} kg/s")
    print(f"  Status: {'✓ SUFFICIENT' if water_status['sufficient'] else '✗ INSUFFICIENT'}")
    if water_status['sufficient']:
        print(f"  Margin: {water_status['margin_percent']:.1f} %")
    
    # Check energy balance
    power_balance = final_state['thermal']
    print(f"\nPower balance:")
    print(f"  Electrical input: {power_balance['P_electrical']/1e3:.2f} kW")
    print(f"  Chemical output: {power_balance['P_chemical']/1e3:.2f} kW")
    print(f"  Heat generated: {power_balance['Q_generated']/1e3:.2f} kW")
    print(f"  Heat removed: {power_balance['Q_total_removal']/1e3:.2f} kW")
    
    balance_error = abs(power_balance['P_electrical'] - power_balance['P_chemical'] - 
                       power_balance['Q_generated']) / power_balance['P_electrical'] * 100
    print(f"  Balance error: {balance_error:.3f} %")
    
    if balance_error < 1.0:
        print(f"  ✓ Energy balance validated")
    else:
        print(f"  ⚠ Energy balance check failed")
    
    # Check physical limits
    print(f"\nPhysical limits:")
    T_max = np.max(temperatures)
    T_limit = config.max_temperature
    print(f"  Max temperature: {T_max:.1f} °C (limit: {T_limit:.1f} °C)")
    if T_max < T_limit:
        print(f"  ✓ Within temperature limits")
    else:
        print(f"  ✗ Temperature limit exceeded!")
    
    I_max = np.max(current)
    I_limit = config.max_current
    print(f"  Max current: {I_max:.1f} A (limit: {I_limit:.1f} A)")
    if I_max <= I_limit:
        print(f"  ✓ Within current limits")
    else:
        print(f"  ✗ Current limit exceeded!")
    
    # ===== 6. Summary =====
    print("\n\n6. SUMMARY")
    print("=" * 70)
    print(f"\n✓ Digital twin simulation completed successfully")
    print(f"\nKey Performance Indicators:")
    print(f"  • Hydrogen production rate: {H2_rates[-1]:.4f} kg/h @ {current[-1]:.0f} A")
    print(f"  • System efficiency (LHV): {efficiencies[-1]*100:.2f} %")
    print(f"  • Specific energy: {final_state['efficiency']['specific_energy_consumption_kWh_kg']:.2f} kWh/kg H₂")
    print(f"  • Operating temperature: {temperatures[-1]:.1f} °C")
    print(f"  • Stack voltage: {voltages[-1]:.2f} V")
    
    print(f"\nThe digital twin demonstrates:")
    print(f"  ✓ Physics-informed electrochemical modeling")
    print(f"  ✓ Dynamic thermal behavior")
    print(f"  ✓ Accurate gas production calculations")
    print(f"  ✓ Real-time efficiency tracking")
    print(f"  ✓ Physical constraint validation")
    
    print("\n" + "=" * 70)


if __name__ == '__main__':
    main()
