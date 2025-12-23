"""
System-level interactive GUI demo.

Shows the full architecture: electrolyser producing H2, fuel cell consuming H2,
battery buffering, and a propeller electrical load. Live plots and numeric
readouts are animated for presentation.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from simulation import ElectrolyserDigitalTwin, generate_current_ramp
from models import FuelCellModel, BatteryModel, ElectricalSystem


def run_system_gui(t_total=300, n_steps=60, I_start=50, I_end=300, propeller_power_W=20000.0, interval_ms=300):
    # Create models
    twin = ElectrolyserDigitalTwin()
    fc = FuelCellModel(efficiency=0.5)
    batt = BatteryModel(capacity_kWh=10.0, soc_init=0.6, max_charge_kW=5.0, max_discharge_kW=5.0)
    esys = ElectricalSystem(fuel_cell=fc, battery=batt, bus_voltage_V=400.0)

    # Generate electrolyser profile and run simulation to get H2 production
    time_vec, current_profile = generate_current_ramp(0, t_total, I_start, I_end, n_steps)
    results = twin.simulate(time_vec, current_profile=current_profile)

    # Prepare figure with 2x2 layout
    fig, axs = plt.subplots(2, 2, figsize=(10, 6))
    ax_v = axs[0, 0]; ax_T = axs[0, 1]
    ax_h2 = axs[1, 0]; ax_power = axs[1, 1]

    line_v, = ax_v.plot([], [], '-o', color='C0')
    ax_v.set_title('Stack Voltage (V)')
    ax_v.set_xlabel('Time [s]')

    line_T, = ax_T.plot([], [], '-o', color='C1')
    ax_T.set_title('Stack Temperature (°C)')

    line_h2, = ax_h2.plot([], [], '-o', color='C2')
    ax_h2.set_title('H₂ production (kg/h)')

    # Bars: Fuel cell power (kW) and battery power (kW, positive=charging, negative=discharging)
    bar_fc = ax_power.bar(['Fuel Cell (kW)', 'Battery (kW)'], [0, 0], color=['C3','C4'])
    ax_power.set_ylim(-propeller_power_W/1000.0*0.6, propeller_power_W/1000.0*1.2)
    ax_power.set_title('Power (kW) and Battery SOC (numeric)')
    # Battery SOC shown as text in the power panel
    batt_soc_text = ax_power.text(0.5, 0.95, f'SOC: {batt.soc*100:.1f}%', transform=ax_power.transAxes, ha='center', va='top', fontsize=10, bbox=dict(facecolor='white', alpha=0.7))

    # Info text
    info_text = fig.text(0.02, 0.95, '', fontsize=10, va='top')

    # Histories
    t_hist = []; v_hist = []; T_hist = []; h2_hist = []; fc_p_hist = []; batt_soc_hist = []

    # Precompute dt array
    dt_array = np.diff(time_vec, prepend=time_vec[0])

    state = {'i': 0}

    def init():
        ax_v.set_xlim(0, t_total)
        ax_T.set_xlim(0, t_total)
        ax_h2.set_xlim(0, t_total)
        return line_v, line_T, line_h2

    def update(frame):
        i = state['i']
        r = results['results'][i]
        t = time_vec[i]
        dt = max(1e-6, float(dt_array[i]))

        # H2 mass flow kg/s
        h2_kg_h = r['gas_production']['hydrogen']['mass_rate_kg_h']
        h2_kg_s = h2_kg_h / 3600.0

        # Step electrical system: propeller load fixed
        esys_res = esys.step(h2_kg_s, propeller_power_W, dt)

        # Append history
        t_hist.append(t); v_hist.append(r['inputs']['voltage_V']); T_hist.append(r['inputs']['temperature_C'])
        h2_hist.append(h2_kg_h); fc_p_hist.append(esys_res['P_fuel_cell_W']/1e3); batt_soc_hist.append(esys_res['battery_soc']*100)

        # Update plots
        line_v.set_data(t_hist, v_hist); ax_v.relim(); ax_v.autoscale_view()
        line_T.set_data(t_hist, T_hist); ax_T.relim(); ax_T.autoscale_view()
        line_h2.set_data(t_hist, h2_hist); ax_h2.relim(); ax_h2.autoscale_view()


        # Battery power: charged positive (W), discharged positive in returned fields
        # We'll display net battery power where charging is positive, discharging negative
        p_batt_charge_W = esys_res.get('P_battery_charged_W', 0.0)
        p_batt_discharge_W = esys_res.get('P_battery_discharged_W', 0.0)
        # net displayed as charge minus discharge (kW): positive => charging, negative => discharging
        p_batt_display_kW = (p_batt_charge_W - p_batt_discharge_W) / 1000.0

        # Update bar: fuel cell power (kW) and battery power (kW)
        bar_fc[0].set_height(fc_p_hist[-1]); bar_fc[1].set_height(p_batt_display_kW)
        # update SOC text
        batt_soc_text.set_text(f'SOC: {esys_res.get("battery_soc", batt.soc)*100:.1f}%')

        # (Schematic overlay removed) Debug prints removed for cleaner UI

        info = [
            f"t = {t:.1f} s",
            f"Electrolyser I = {r['inputs']['current_A']:.1f} A",
            f"Stack V = {r['inputs']['voltage_V']:.2f} V",
            f"H2 rate = {h2_hist[-1]:.5f} kg/h",
            f"Fuel cell P = {fc_p_hist[-1]:.2f} kW",
            f"Battery SOC = {batt_soc_hist[-1]:.1f} %",
        ]
        info_text.set_text('\n'.join(info))

        state['i'] += 1
        return line_v, line_T, line_h2, bar_fc

    anim = FuncAnimation(fig, update, frames=len(time_vec), init_func=init, interval=interval_ms, blit=False, repeat=False)

    plt.tight_layout()
    plt.show()


if __name__ == '__main__':
    run_system_gui(t_total=300, n_steps=60, I_start=50, I_end=300, propeller_power_W=20000.0, interval_ms=300)
