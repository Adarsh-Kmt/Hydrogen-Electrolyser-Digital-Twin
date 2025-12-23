"""
System-level demo that connects the electrolyser to a fuel cell, battery and a propeller load.

This script models the architecture shown in the provided image: an electrolyser
produces H₂ which feeds a fuel cell; the fuel cell and battery supply an electrical
propeller load; ammeter/voltmeter readings and H₂ sensor outputs are printed.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np

from simulation import ElectrolyserDigitalTwin, generate_current_ramp
from models import FuelCellModel, BatteryModel, ElectricalSystem


def main():
    print("System demo: Electrolyser → H2 → Fuel cell → Battery → Propeller")

    # Create electrolyser twin
    twin = ElectrolyserDigitalTwin()

    # Create fuel cell and battery models
    fc = FuelCellModel(efficiency=0.50)
    batt = BatteryModel(capacity_kWh=10.0, soc_init=0.5, max_charge_kW=5.0, max_discharge_kW=5.0)

    # Electrical system (400 V DC bus)
    esys = ElectricalSystem(fuel_cell=fc, battery=batt, bus_voltage_V=400.0)

    # Create current ramp for electrolyser (H2 producer)
    t_total = 300
    n_steps = 30
    time_vec, current_profile = generate_current_ramp(0, t_total, 50, 300, n_steps)

    # Propeller load: assume constant mechanical load (approx 20 kW at full speed)
    propeller_power_W = 20000.0

    print(f"Running simulation for {t_total}s with {n_steps} steps")

    results = twin.simulate(time_vec, current_profile=current_profile)

    # Step through results and route H2 to fuel cell
    for i, r in enumerate(results['results']):
        h2_mass_rate_kg_h = r['gas_production']['hydrogen']['mass_rate_kg_h']
        h2_mass_flow_kg_s = h2_mass_rate_kg_h / 3600.0

        # For demonstration, use full propeller load always
        load_W = propeller_power_W
        dt = time_vec[i] - time_vec[i-1] if i > 0 else (time_vec[1]-time_vec[0])

        esys_res = esys.step(h2_mass_flow_kg_s, load_W, max(dt, 1e-6))

        print(f"t={time_vec[i]:6.1f}s | I_elec={r['inputs']['current_A']:6.1f}A | V_stack={r['inputs']['voltage_V']:6.1f}V | H2_rate={h2_mass_rate_kg_h:7.4f}kg/h | FC_P={esys_res['P_fuel_cell_W']/1e3:6.2f}kW | Batt_SOC={esys_res['battery_soc']*100:5.1f}% | Ammeter={esys_res['ammeter_A']:6.2f}A")

    print("Simulation complete")


if __name__ == '__main__':
    main()
