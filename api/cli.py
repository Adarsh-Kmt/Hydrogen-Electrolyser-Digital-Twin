"""
Command-line interface for PEM electrolyser digital twin.

Provides easy access to simulation capabilities via CLI.
"""

import argparse
import json
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from simulation import ElectrolyserDigitalTwin, generate_current_ramp
from config import StackConfig
import numpy as np


def run_steady_state(args):
    """Run steady-state analysis."""
    print("=== PEM Electrolyser Digital Twin - Steady State Analysis ===\n")
    
    # Load configuration
    config = StackConfig()
    if args.config:
        with open(args.config, 'r') as f:
            config_dict = json.load(f)
            config = StackConfig.from_dict(config_dict)
    
    # Create digital twin
    twin = ElectrolyserDigitalTwin(config)
    
    # Calculate outputs
    outputs = twin.calculate_outputs(
        current_A=args.current,
        temperature_C=args.temperature,
        pressure_bar=args.pressure
    )
    
    # Display results
    print(f"Inputs:")
    print(f"  Current: {outputs['inputs']['current_A']:.2f} A")
    print(f"  Voltage: {outputs['inputs']['voltage_V']:.2f} V")
    print(f"  Temperature: {outputs['inputs']['temperature_C']:.1f} °C")
    print(f"  Pressure: {outputs['inputs']['pressure_bar']:.1f} bar")
    
    print(f"\nElectrochemistry:")
    print(f"  Cell voltage: {outputs['electrochemistry']['V_cell']:.4f} V")
    print(f"  Reversible voltage: {outputs['electrochemistry']['E_rev']:.4f} V")
    print(f"  Activation overpotential (anode): {outputs['electrochemistry']['eta_act_anode']:.4f} V")
    print(f"  Activation overpotential (cathode): {outputs['electrochemistry']['eta_act_cathode']:.4f} V")
    print(f"  Ohmic losses: {outputs['electrochemistry']['eta_ohm']:.4f} V")
    print(f"  Mass transport losses: {outputs['electrochemistry']['eta_conc']:.4f} V")
    
    print(f"\nHydrogen Production:")
    print(f"  Mass rate: {outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
    print(f"  Volumetric rate: {outputs['gas_production']['hydrogen']['volumetric_rate_Nm3_h']:.4f} Nm³/h")
    print(f"  Energy rate (LHV): {outputs['gas_production']['hydrogen']['energy_rate_MW_LHV']:.4f} MW")
    
    print(f"\nEfficiency:")
    print(f"  Stack efficiency: {outputs['efficiency']['stack_efficiency']*100:.2f} %")
    print(f"  System efficiency (LHV): {outputs['efficiency']['system_efficiency_LHV']*100:.2f} %")
    print(f"  Specific energy: {outputs['efficiency']['specific_energy_consumption_kWh_kg']:.2f} kWh/kg H₂")
    
    print(f"\nPower Balance:")
    print(f"  Electrical power: {outputs['power']['electrical_power_kW']:.2f} kW")
    print(f"  Hydrogen power (LHV): {outputs['power']['hydrogen_power_MW_LHV']*1000:.2f} kW")
    print(f"  Heat generation: {outputs['power']['heat_generation_kW']:.2f} kW")
    
    # Save outputs if requested
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(outputs, f, indent=2, default=float)
        print(f"\nResults saved to {args.output}")


def run_dynamic(args):
    """Run dynamic simulation."""
    print("=== PEM Electrolyser Digital Twin - Dynamic Simulation ===\n")
    
    # Load configuration
    config = StackConfig()
    if args.config:
        with open(args.config, 'r') as f:
            config_dict = json.load(f)
            config = StackConfig.from_dict(config_dict)
    
    # Create digital twin
    twin = ElectrolyserDigitalTwin(config)
    
    # Generate current profile
    print(f"Simulating current ramp: {args.current_start} A → {args.current_end} A over {args.duration} s")
    time, current = generate_current_ramp(0, args.duration, args.current_start, args.current_end, args.points)
    
    # Run simulation
    print("Running simulation...")
    results = twin.simulate(time, current_profile=current)
    
    # Extract key metrics
    final_outputs = results['results'][-1]
    
    print(f"\nFinal State:")
    print(f"  Time: {time[-1]:.1f} s")
    print(f"  Current: {final_outputs['inputs']['current_A']:.2f} A")
    print(f"  Voltage: {final_outputs['inputs']['voltage_V']:.2f} V")
    print(f"  Temperature: {twin.state['temperature_C']:.1f} °C")
    print(f"  H₂ production: {final_outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
    print(f"  Efficiency: {final_outputs['efficiency']['system_efficiency_LHV']*100:.2f} %")
    
    # Save results if requested
    if args.output:
        # Convert to serializable format
        output_data = {
            'time': time.tolist(),
            'current': [r['inputs']['current_A'] for r in results['results']],
            'voltage': [r['inputs']['voltage_V'] for r in results['results']],
            'temperature': results['history']['temperature'],
            'H2_rate': results['history']['H2_rate'],
            'efficiency': results['history']['efficiency']
        }
        
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nResults saved to {args.output}")


def export_config(args):
    """Export default configuration to file."""
    config = StackConfig()
    
    with open(args.output, 'w') as f:
        json.dump(config.to_dict(), f, indent=2)
    
    print(f"Default configuration exported to {args.output}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='PEM Electrolyser Digital Twin - Command Line Interface',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Steady-state analysis at 200 A
  python cli.py steady-state --current 200
  
  # Dynamic simulation with current ramp
  python cli.py dynamic --current-start 50 --current-end 300 --duration 600
  
  # Export default configuration
  python cli.py export-config --output config.json
  
  # Run with custom configuration
  python cli.py steady-state --current 200 --config config.json
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Steady-state command
    steady_parser = subparsers.add_parser('steady-state', help='Run steady-state analysis')
    steady_parser.add_argument('--current', type=float, required=True, help='Stack current [A]')
    steady_parser.add_argument('--temperature', type=float, default=60.0, help='Temperature [°C]')
    steady_parser.add_argument('--pressure', type=float, default=10.0, help='Pressure [bar]')
    steady_parser.add_argument('--config', type=str, help='Configuration file (JSON)')
    steady_parser.add_argument('--output', type=str, help='Output file for results (JSON)')
    
    # Dynamic command
    dynamic_parser = subparsers.add_parser('dynamic', help='Run dynamic simulation')
    dynamic_parser.add_argument('--current-start', type=float, required=True, help='Starting current [A]')
    dynamic_parser.add_argument('--current-end', type=float, required=True, help='Ending current [A]')
    dynamic_parser.add_argument('--duration', type=float, required=True, help='Simulation duration [s]')
    dynamic_parser.add_argument('--points', type=int, default=100, help='Number of time points')
    dynamic_parser.add_argument('--config', type=str, help='Configuration file (JSON)')
    dynamic_parser.add_argument('--output', type=str, help='Output file for results (JSON)')
    
    # Export config command
    export_parser = subparsers.add_parser('export-config', help='Export default configuration')
    export_parser.add_argument('--output', type=str, required=True, help='Output file (JSON)')
    
    args = parser.parse_args()
    
    if args.command == 'steady-state':
        run_steady_state(args)
    elif args.command == 'dynamic':
        run_dynamic(args)
    elif args.command == 'export-config':
        export_config(args)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
