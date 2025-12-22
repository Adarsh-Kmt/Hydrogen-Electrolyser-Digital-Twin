"""
Interactive demonstration showing inputs → processing → outputs at each step.

This script shows the digital twin as a proper simulation with:
1. Input parameters
2. Real-time calculation at each timestep
3. Dynamic output tracking
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from simulation import ElectrolyserDigitalTwin, generate_current_ramp
import numpy as np


def print_header(text):
    """Print a formatted header."""
    print("\n" + "="*70)
    print(f"  {text}")
    print("="*70)


def print_step_outputs(step, time, result, show_all=False):
    """Print formatted output for a single simulation step."""
    
    inputs = result['inputs']
    gas = result['gas_production']
    eff = result['efficiency']
    power = result['power']
    
    # Compact format for scrolling display
    if not show_all:
        print(f"[{step:3d}] t={time:6.1f}s | I={inputs['current_A']:6.1f}A | "
              f"V={inputs['voltage_V']:6.2f}V | T={inputs['temperature_C']:5.1f}°C | "
              f"H₂={gas['hydrogen']['mass_rate_kg_h']:8.4f}kg/h | "
              f"Eff={eff['system_efficiency_LHV']*100:5.2f}%")
    
    # Detailed format
    else:
        print(f"\n{'─'*70}")
        print(f"TIMESTEP {step:3d} | Time = {time:.2f} seconds")
        print(f"{'─'*70}")
        
        print(f"\n📥 INPUTS:")
        print(f"   Current:        {inputs['current_A']:10.2f} A")
        print(f"   Temperature:    {inputs['temperature_C']:10.2f} °C")
        print(f"   Pressure:       {inputs['pressure_bar']:10.2f} bar")
        
        print(f"\n⚡ ELECTROCHEMISTRY:")
        print(f"   Stack voltage:  {inputs['voltage_V']:10.2f} V")
        print(f"   Cell voltage:   {result['electrochemistry']['V_cell']:10.4f} V")
        print(f"   Reversible V:   {result['electrochemistry']['E_rev']:10.4f} V")
        print(f"   Activation loss (A): {result['electrochemistry']['eta_act_anode']:10.4f} V")
        print(f"   Activation loss (C): {result['electrochemistry']['eta_act_cathode']:10.4f} V")
        print(f"   Ohmic loss:     {result['electrochemistry']['eta_ohm']:10.4f} V")
        
        print(f"\n💨 GAS PRODUCTION:")
        print(f"   H₂ mass rate:   {gas['hydrogen']['mass_rate_kg_h']:10.4f} kg/h")
        print(f"   H₂ volume rate: {gas['hydrogen']['volumetric_rate_Nm3_h']:10.2f} Nm³/h")
        print(f"   O₂ mass rate:   {gas['oxygen']['mass_rate_kg_h']:10.4f} kg/h")
        print(f"   Water consumed: {gas['water']['consumption_rate_kg_s']*1000:10.4f} g/s")
        
        print(f"\n⚙️  POWER BALANCE:")
        print(f"   Electrical in:  {power['electrical_power_kW']:10.2f} kW")
        print(f"   H₂ energy out:  {power['hydrogen_power_MW_LHV']*1000:10.2f} kW")
        print(f"   Heat generated: {power['heat_generation_kW']:10.2f} kW")
        
        print(f"\n📊 EFFICIENCY:")
        print(f"   Stack:          {eff['stack_efficiency']*100:10.2f} %")
        print(f"   System (LHV):   {eff['system_efficiency_LHV']*100:10.2f} %")
        print(f"   Specific energy:{eff['specific_energy_consumption_kWh_kg']:10.2f} kWh/kg H₂")
        
        print(f"{'─'*70}")


def demo_real_time_simulation():
    """Show real-time simulation with step-by-step output."""
    
    print_header("REAL-TIME SIMULATION - STEP-BY-STEP OUTPUTS")
    
    # Create digital twin
    print("\n1️⃣  INITIALIZING DIGITAL TWIN...")
    twin = ElectrolyserDigitalTwin()
    print(f"   ✓ Created with {twin.config.n_cells}-cell stack")
    print(f"   ✓ Cell area: {twin.config.cell_area*1e4:.1f} cm²")
    print(f"   ✓ Initial temperature: {twin.config.initial_temperature}°C")
    
    # Define simulation inputs
    print("\n2️⃣  DEFINING SIMULATION INPUTS...")
    t_duration = 120  # seconds
    I_start = 50      # A
    I_end = 250       # A
    n_steps = 15
    
    time, current = generate_current_ramp(0, t_duration, I_start, I_end, n_steps)
    
    print(f"   ✓ Simulation duration: {t_duration} s")
    print(f"   ✓ Current profile: {I_start} A → {I_end} A")
    print(f"   ✓ Number of steps: {n_steps}")
    
    # Run simulation with step-by-step display
    print("\n3️⃣  RUNNING SIMULATION...")
    print(f"\n{'STEP':>5} | {'TIME':>7} | {'CURRENT':>8} | {'VOLTAGE':>8} | "
          f"{'TEMP':>7} | {'H₂ RATE':>10} | {'EFFICIENCY':>11}")
    print(f"{'-'*5}-+-{'-'*7}-+-{'-'*8}-+-{'-'*8}-+-{'-'*7}-+-{'-'*10}-+-{'-'*11}")
    
    results = twin.simulate(time, current_profile=current)
    
    # Display each step
    for step in range(len(results['results'])):
        print_step_outputs(step, time[step], results['results'][step], show_all=False)
    
    # Show detailed output for final state
    print_header("FINAL STATE - DETAILED OUTPUT")
    final_result = results['results'][-1]
    print_step_outputs(len(results['results'])-1, time[-1], final_result, show_all=True)
    
    return results


def demo_steady_state_sweep():
    """Show steady-state outputs across a range of currents."""
    
    print_header("STEADY-STATE PARAMETER SWEEP")
    
    twin = ElectrolyserDigitalTwin()
    
    print("\n📊 Sweeping current from 50 A to 300 A...\n")
    
    # Fixed conditions
    temperature = 60  # °C
    pressure = 10     # bar
    
    print(f"{'CURRENT':>10} | {'VOLTAGE':>10} | {'H₂ RATE':>12} | {'POWER':>10} | "
          f"{'EFFICIENCY':>12} | {'SPECIFIC E':>11}")
    print(f"{'[A]':>10} | {'[V]':>10} | {'[kg/h]':>12} | {'[kW]':>10} | "
          f"{'[%]':>12} | {'[kWh/kg]':>11}")
    print("─"*75)
    
    currents = np.linspace(50, 300, 10)
    
    for current in currents:
        outputs = twin.calculate_outputs(
            current_A=current,
            temperature_C=temperature,
            pressure_bar=pressure
        )
        
        print(f"{current:10.1f} | {outputs['inputs']['voltage_V']:10.2f} | "
              f"{outputs['gas_production']['hydrogen']['mass_rate_kg_h']:12.4f} | "
              f"{outputs['power']['electrical_power_kW']:10.2f} | "
              f"{outputs['efficiency']['system_efficiency_LHV']*100:12.2f} | "
              f"{outputs['efficiency']['specific_energy_consumption_kWh_kg']:11.2f}")


def demo_interactive_inputs():
    """Show how to provide custom time-varying inputs."""
    
    print_header("CUSTOM TIME-VARYING INPUTS")
    
    twin = ElectrolyserDigitalTwin()
    
    # Example: Variable temperature control
    print("\n📝 Example: Temperature ramp with constant current\n")
    
    t_duration = 300
    n_steps = 30
    time = np.linspace(0, t_duration, n_steps)
    
    # Current: constant at 200 A
    current_profile = np.ones_like(time) * 200
    
    # Temperature: gradually increase from 50 to 70°C
    temperature_profile = 50 + (time / t_duration) * 20
    
    # Pressure: varying (e.g., from compressor control)
    pressure_profile = 10 + 5 * np.sin(2 * np.pi * time / t_duration)
    
    print(f"Inputs being provided to simulation:")
    print(f"  • Current: Constant {current_profile[0]:.0f} A")
    print(f"  • Temperature: Ramp from {temperature_profile[0]:.1f}°C to {temperature_profile[-1]:.1f}°C")
    print(f"  • Pressure: Varying from {pressure_profile.min():.1f} to {pressure_profile.max():.1f} bar")
    
    print(f"\n{'TIME':>7} | {'CURRENT':>9} | {'TEMP':>8} | {'PRESSURE':>10} | "
          f"{'VOLTAGE':>9} | {'H₂ RATE':>11}")
    print(f"{'[s]':>7} | {'[A]':>9} | {'[°C]':>8} | {'[bar]':>10} | "
          f"{'[V]':>9} | {'[kg/h]':>11}")
    print("─"*70)
    
    results = twin.simulate(
        time,
        current_profile=current_profile,
        pressure_profile=pressure_profile
    )
    
    for i in range(0, len(results['results']), 3):
        r = results['results'][i]
        print(f"{time[i]:7.1f} | {r['inputs']['current_A']:9.2f} | "
              f"{temperature_profile[i]:8.2f} | {pressure_profile[i]:10.2f} | "
              f"{r['inputs']['voltage_V']:9.2f} | "
              f"{r['gas_production']['hydrogen']['mass_rate_kg_h']:11.4f}")


def main():
    """Run all demonstrations."""
    
    print("\n" + "█"*70)
    print("█" + " "*68 + "█")
    print("█" + "  PEM ELECTROLYSER DIGITAL TWIN - INTERACTIVE DEMONSTRATION".center(68) + "█")
    print("█" + " "*68 + "█")
    print("█"*70)
    
    print("\nThis demonstrates how the digital twin:")
    print("  1️⃣  Takes input parameters (current, temperature, pressure, etc.)")
    print("  2️⃣  Processes through physics models")
    print("  3️⃣  Outputs dynamic results at each simulation timestep")
    
    try:
        # Demo 1: Real-time simulation
        demo_real_time_simulation()
        
        # Demo 2: Steady-state sweep
        demo_steady_state_sweep()
        
        # Demo 3: Custom inputs
        demo_interactive_inputs()
        
        # Summary
        print_header("SUMMARY")
        print("""
✅ The digital twin demonstrates:

  INPUT HANDLING:
    • Single steady-state inputs (current, voltage, T, P)
    • Time-varying profiles (current ramps, cycling, etc.)
    • Custom environmental conditions

  OUTPUT TRACKING:
    • Real-time outputs at each simulation step
    • Complete voltage decomposition
    • Dynamic hydrogen production
    • Thermal response tracking
    • Efficiency metrics evolution

  SIMULATION FEATURES:
    • Forward Euler time-stepping
    • Automatic temperature evolution
    • Energy balance verification
    • Physical constraint enforcement
    • History recording for all variables

USE IT IN YOUR CODE:

  from simulation import ElectrolyserDigitalTwin
  
  twin = ElectrolyserDigitalTwin()
  
  # One-shot calculation
  outputs = twin.calculate_outputs(current_A=200)
  
  # Time-resolved simulation
  results = twin.simulate(time, current_profile=current)
  
  # Access step-by-step results
  for i, result in enumerate(results['results']):
      H2_rate = result['gas_production']['hydrogen']['mass_rate_kg_h']
      efficiency = result['efficiency']['system_efficiency_LHV']
        """)
        
        print("="*70)
        print("✓ Demonstration complete!")
        print("="*70 + "\n")
        
    except Exception as e:
        print(f"\n❌ Error during demonstration: {e}")
        raise


if __name__ == '__main__':
    main()
