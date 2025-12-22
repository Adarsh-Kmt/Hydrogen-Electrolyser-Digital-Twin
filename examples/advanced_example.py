"""
Example: Advanced simulation with multiple scenarios.

Demonstrates:
1. Step response analysis
2. Load cycling behavior  
3. Pressure effects on performance
4. Temperature control strategies
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from simulation import ElectrolyserDigitalTwin, generate_current_step, generate_current_cycle
from config import StackConfig
import numpy as np


def step_response_analysis():
    """Analyze step response characteristics."""
    print("\n" + "=" * 70)
    print("STEP RESPONSE ANALYSIS")
    print("=" * 70)
    
    twin = ElectrolyserDigitalTwin()
    
    # Step from low to high current
    time, current = generate_current_step(t_total=300, I_initial=50, I_step=250, t_step=50, n_points=150)
    
    print(f"\nSimulating step change: 50 A → 250 A at t = 50 s")
    results = twin.simulate(time, current_profile=current)
    
    temperatures = np.array(results['history']['temperature'])
    
    # Find 90% settling time
    T_initial = temperatures[np.where(time < 50)[0][-1]]
    T_final = temperatures[-1]
    T_delta = T_final - T_initial
    T_90 = T_initial + 0.9 * T_delta
    
    settling_idx = np.where(temperatures >= T_90)[0]
    if len(settling_idx) > 0:
        settling_time = time[settling_idx[0]] - 50
        print(f"\nThermal response:")
        print(f"  Initial temperature: {T_initial:.2f} °C")
        print(f"  Final temperature: {T_final:.2f} °C")
        print(f"  Temperature rise: {T_delta:.2f} °C")
        print(f"  90% settling time: {settling_time:.1f} s")
    
    print(f"\nFinal state:")
    final = results['results'][-1]
    print(f"  H₂ production: {final['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
    print(f"  Efficiency: {final['efficiency']['system_efficiency_LHV']*100:.2f} %")
    print(f"  Power: {final['power']['electrical_power_kW']:.2f} kW")


def load_cycling_analysis():
    """Analyze behavior under cyclic loading."""
    print("\n" + "=" * 70)
    print("LOAD CYCLING ANALYSIS")
    print("=" * 70)
    
    twin = ElectrolyserDigitalTwin()
    
    # Sinusoidal current cycling
    time, current = generate_current_cycle(t_total=600, I_min=100, I_max=300, period=120, n_points=300)
    
    print(f"\nSimulating cyclic load: 100-300 A, 120 s period, 5 cycles")
    results = twin.simulate(time, current_profile=current)
    
    temperatures = np.array(results['history']['temperature'])
    efficiencies = np.array(results['history']['efficiency'])
    
    print(f"\nTemperature variation:")
    print(f"  Mean: {np.mean(temperatures):.2f} °C")
    print(f"  Min: {np.min(temperatures):.2f} °C")
    print(f"  Max: {np.max(temperatures):.2f} °C")
    print(f"  Amplitude: {(np.max(temperatures) - np.min(temperatures))/2:.2f} °C")
    
    print(f"\nEfficiency variation:")
    print(f"  Mean: {np.mean(efficiencies)*100:.2f} %")
    print(f"  Min: {np.min(efficiencies)*100:.2f} %")
    print(f"  Max: {np.max(efficiencies)*100:.2f} %")
    
    # Calculate average hydrogen production
    H2_rates = np.array(results['history']['H2_rate'])
    H2_avg = np.mean(H2_rates)
    print(f"\nAverage H₂ production: {H2_avg:.4f} kg/h")


def pressure_effects_analysis():
    """Analyze pressure effects on performance."""
    print("\n" + "=" * 70)
    print("PRESSURE EFFECTS ANALYSIS")
    print("=" * 70)
    
    twin = ElectrolyserDigitalTwin()
    
    current = 200  # A
    temperature = 60  # °C
    pressures = [1, 5, 10, 20, 30]  # bar
    
    print(f"\nFixed conditions: I = {current} A, T = {temperature} °C")
    print(f"\n{'Pressure':<12}{'Voltage':<12}{'H₂ (kg/h)':<15}{'H₂ (Nm³/h)':<15}{'Efficiency':<12}")
    print(f"{'[bar]':<12}{'[V]':<12}{'':<15}{'':<15}{'[%]':<12}")
    print("-" * 70)
    
    for pressure in pressures:
        outputs = twin.calculate_outputs(
            current_A=current,
            temperature_C=temperature,
            pressure_bar=pressure
        )
        
        print(f"{pressure:<12.0f}"
              f"{outputs['inputs']['voltage_V']:<12.2f}"
              f"{outputs['gas_production']['hydrogen']['mass_rate_kg_h']:<15.4f}"
              f"{outputs['gas_production']['hydrogen']['volumetric_rate_Nm3_h']:<15.2f}"
              f"{outputs['efficiency']['system_efficiency_LHV']*100:<12.2f}")
    
    print(f"\nObservation: Higher pressure slightly increases voltage (Nernst effect)")
    print(f"but does not affect mass production rate (Faraday's law).")


def temperature_control_comparison():
    """Compare different coolant flow rates for temperature control."""
    print("\n" + "=" * 70)
    print("TEMPERATURE CONTROL COMPARISON")
    print("=" * 70)
    
    # Test different coolant flow rates
    coolant_flows = [0.05, 0.10, 0.20]  # kg/s
    
    print(f"\nSimulating current ramp with different coolant flows")
    print(f"\n{'Coolant Flow':<15}{'Final Temp':<15}{'Temp Rise':<15}{'Final Eff':<12}")
    print(f"{'[kg/s]':<15}{'[°C]':<15}{'[°C]':<15}{'[%]':<12}")
    print("-" * 70)
    
    from simulation import generate_current_ramp
    time, current = generate_current_ramp(0, 300, 50, 300, 100)
    
    for coolant_flow in coolant_flows:
        twin = ElectrolyserDigitalTwin()
        
        # Create coolant flow profile
        coolant_profile = np.ones_like(time) * coolant_flow
        
        results = twin.simulate(time, 
                              current_profile=current,
                              coolant_flow_profile=coolant_profile)
        
        T_initial = results['history']['temperature'][0]
        T_final = results['history']['temperature'][-1]
        eff_final = results['history']['efficiency'][-1]
        
        print(f"{coolant_flow:<15.2f}"
              f"{T_final:<15.2f}"
              f"{T_final - T_initial:<15.2f}"
              f"{eff_final*100:<12.2f}")
    
    print(f"\nObservation: Higher coolant flow maintains lower operating temperature,")
    print(f"which can improve membrane conductivity and reduce degradation.")


def main():
    print("=" * 70)
    print("PEM ELECTROLYSER DIGITAL TWIN - ADVANCED EXAMPLES")
    print("=" * 70)
    
    try:
        step_response_analysis()
        load_cycling_analysis()
        pressure_effects_analysis()
        temperature_control_comparison()
        
        print("\n" + "=" * 70)
        print("✓ All advanced simulations completed successfully")
        print("=" * 70 + "\n")
        
    except Exception as e:
        print(f"\n✗ Error during simulation: {e}")
        raise


if __name__ == '__main__':
    main()
