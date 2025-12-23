"""
Electrical system model connecting fuel cell, battery and a DC load (propeller).

This module provides a very small energy management strategy: the fuel cell
supplies load first; surplus charges battery; deficit is drawn from battery.
"""
from .fuel_cell import FuelCellModel
from .battery import BatteryModel


class ElectricalLoad:
    def __init__(self, static_power_W=0.0):
        self.static_power_W = static_power_W

    def power(self, demand_factor=1.0):
        return self.static_power_W * demand_factor


class ElectricalSystem:
    def __init__(self, fuel_cell=None, battery=None, bus_voltage_V=400.0):
        self.fuel_cell = fuel_cell or FuelCellModel()
        self.battery = battery or BatteryModel()
        self.bus_voltage_V = bus_voltage_V

    def step(self, h2_mass_flow_kg_s, load_power_W, dt_s):
        """Simulate one electrical step.

        Returns a dict with produced power, battery interactions, and meter readings.
        """
        # Fuel cell produces power from H2
        P_fc = self.fuel_cell.electrical_power_from_H2(h2_mass_flow_kg_s)

        # Net after supplying load
        if P_fc >= load_power_W:
            surplus = P_fc - load_power_W
            # charge battery with surplus
            charged = self.battery.charge(surplus, dt_s)
            discharged = 0.0
            grid_draw = 0.0
        else:
            deficit = load_power_W - P_fc
            # discharge battery to meet deficit
            discharged = self.battery.discharge(deficit, dt_s)
            charged = 0.0
            grid_draw = max(0.0, deficit - discharged)

        # Ammeter reading approximated from bus voltage
        bus_voltage = self.bus_voltage_V
        current_A = load_power_W / bus_voltage if bus_voltage > 0 else 0.0

        return {
            'P_fuel_cell_W': P_fc,
            'P_load_W': load_power_W,
            'P_battery_charged_W': charged,
            'P_battery_discharged_W': discharged,
            'P_grid_draw_W': grid_draw,
            'bus_voltage_V': bus_voltage,
            'ammeter_A': current_A,
            'battery_soc': self.battery.soc
        }
