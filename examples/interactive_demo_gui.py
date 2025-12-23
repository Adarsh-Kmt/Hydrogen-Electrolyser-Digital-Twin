"""
Interactive GUI demo for the PEM Electrolyser Digital Twin.

This script provides a simple Matplotlib-based GUI that steps the
digital twin through a current ramp and updates plots (voltage,
temperature, hydrogen rate) in real time to create a presentation-ready
visualization for demonstrations.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from simulation import ElectrolyserDigitalTwin, generate_current_ramp


def run_gui_demo(t_duration=120, I_start=50, I_end=250, n_steps=60, interval_ms=300):
    twin = ElectrolyserDigitalTwin()

    # Generate a current profile
    time_vec, current_profile = generate_current_ramp(0, t_duration, I_start, I_end, n_steps)
    dt_array = np.diff(time_vec, prepend=time_vec[0])

    # Prepare history containers
    t_hist = []
    v_hist = []
    T_hist = []
    H2_hist = []
    I_hist = []

    # Set up figure
    fig, axes = plt.subplots(3, 1, figsize=(8, 8), sharex=True)
    ax_v, ax_T, ax_h2 = axes

    line_v, = ax_v.plot([], [], '-o', color='C0')
    ax_v.set_ylabel('Voltage [V]')
    ax_v.grid(True)

    line_T, = ax_T.plot([], [], '-o', color='C1')
    ax_T.set_ylabel('Temperature [°C]')
    ax_T.grid(True)

    line_h2, = ax_h2.plot([], [], '-o', color='C2')
    ax_h2.set_ylabel('H₂ rate [kg/h]')
    ax_h2.set_xlabel('Time [s]')
    ax_h2.grid(True)

    # Info text box
    info_ax = fig.add_axes([0.65, 0.72, 0.3, 0.18])
    info_ax.axis('off')
    info_text = info_ax.text(0, 1, '', va='top')

    # Initialize twin state for first frame
    twin.reset()

    def init():
        ax_v.set_xlim(0, t_duration)

        # Estimate expected ranges so small hydrogen rates are visible
        try:
            v_end = twin.calculate_outputs(current_A=I_end)['inputs']['voltage_V']
        except Exception:
            v_end = I_end * 0.6 + 50
        ax_v.set_ylim(0.8 * v_end, 1.2 * v_end)

        ax_T.set_ylim(twin.config.min_temperature - 5, twin.config.max_temperature + 10)

        # Estimate H2 range from gas model (kg/h)
        try:
            h2_max = twin.gas.gas_production_summary(I_end, twin.config.initial_temperature,
                                                     twin.config.initial_pressure)['hydrogen']['mass_rate_kg_h']
        except Exception:
            h2_max = 0.01
        ax_h2.set_ylim(0, max(1e-4, h2_max * 1.2))
        # Format H2 axis to show small decimals
        from matplotlib.ticker import FormatStrFormatter
        ax_h2.yaxis.set_major_formatter(FormatStrFormatter('%.5f'))
        return line_v, line_T, line_h2, info_text

    # Frame index tracker
    state = {'i': 0}

    def update(frame):
        i = state['i']
        dt = float(dt_array[i])
        I = float(current_profile[i])

        # Step the twin (first frame will use dt possibly 0)
        if i == 0:
            outputs = twin.calculate_outputs(current_A=I)
            # Set initial state values
            twin.state['current_A'] = outputs['inputs']['current_A']
            twin.state['voltage_V'] = outputs['inputs']['voltage_V']
        else:
            outputs = twin.step(dt, current_A=I)

        # Append histories
        t_hist.append(time_vec[i])
        v_hist.append(outputs['inputs']['voltage_V'])
        T_hist.append(outputs['inputs']['temperature_C'])
        H2_hist.append(outputs['gas_production']['hydrogen']['mass_rate_kg_h'])
        I_hist.append(outputs['inputs']['current_A'])

        # Update plot data
        line_v.set_data(t_hist, v_hist)
        line_T.set_data(t_hist, T_hist)
        line_h2.set_data(t_hist, H2_hist)

        # Adjust y-limits if needed
        ax_v.relim(); ax_v.autoscale_view(True, True, True)
        ax_h2.relim(); ax_h2.autoscale_view(True, True, True)

        # Update info text
        info_lines = [
            f"Time: {time_vec[i]:.1f} s",
            f"Current: {I:.1f} A",
            f"Voltage: {outputs['inputs']['voltage_V']:.2f} V",
            f"Temperature: {outputs['inputs']['temperature_C']:.1f} °C",
            f"H₂ rate: {outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h",
            f"Efficiency: {outputs['efficiency']['system_efficiency_LHV']*100:.2f} %",
        ]
        info_text.set_text('\n'.join(info_lines))

        state['i'] += 1
        return line_v, line_T, line_h2, info_text

    anim = FuncAnimation(fig, update, frames=n_steps, init_func=init,
                         interval=interval_ms, blit=False, repeat=False)

    plt.tight_layout(rect=[0, 0, 0.95, 1])
    plt.show()


if __name__ == '__main__':
    # Default demo parameters (presentation-friendly)
    run_gui_demo(t_duration=120, I_start=50, I_end=250, n_steps=60, interval_ms=300)
