"""
Digital twin of PEM electrolyser stack.

This module integrates electrochemical, thermal, and gas production models
to provide a complete dynamic simulation of a PEM electrolyser.
"""

import numpy as np
from models import ElectrochemicalModel, ThermalModel, GasProductionModel
from config import StackConfig, constants as const


class ElectrolyserDigitalTwin:
    """
    Complete digital twin of a PEM electrolyser stack.
    
    Integrates:
    - Electrochemical model (voltage-current relationship)
    - Thermal model (temperature dynamics)
    - Gas production model (H₂ and O₂ generation)
    
    Provides methods for:
    - Dynamic simulation with time-stepping
    - Steady-state calculations
    - Efficiency metrics
    """
    
    def __init__(self, config=None):
        """
        Initialize digital twin.
        
        Args:
            config: StackConfig instance. If None, uses default configuration.
        """
        if config is None:
            config = StackConfig()
        
        config.validate()
        self.config = config
        
        # Initialize sub-models
        self.electrochem = ElectrochemicalModel(config)
        self.thermal = ThermalModel(config)
        self.gas = GasProductionModel(config)
        
        # State variables
        self.state = {
            'temperature_C': config.initial_temperature,
            'pressure_bar': config.initial_pressure,
            'current_A': 0.0,
            'voltage_V': 0.0,
            'time_s': 0.0
        }
        
        # History for tracking
        self.history = {
            'time': [],
            'current': [],
            'voltage': [],
            'temperature': [],
            'pressure': [],
            'H2_rate': [],
            'efficiency': []
        }
    
    def reset(self):
        """Reset digital twin to initial conditions."""
        self.state = {
            'temperature_C': self.config.initial_temperature,
            'pressure_bar': self.config.initial_pressure,
            'current_A': 0.0,
            'voltage_V': 0.0,
            'time_s': 0.0
        }
        
        self.history = {
            'time': [],
            'current': [],
            'voltage': [],
            'temperature': [],
            'pressure': [],
            'H2_rate': [],
            'efficiency': []
        }
    
    def calculate_outputs(self, current_A=None, voltage_V=None, 
                         temperature_C=None, pressure_bar=None,
                         water_flow_rate_kg_s=None):
        """
        Calculate all outputs for given inputs.
        
        Can specify either current or voltage (the other is calculated).
        
        Args:
            current_A: Stack current [A]
            voltage_V: Stack voltage [V]
            temperature_C: Stack temperature [°C]
            pressure_bar: System pressure [bar]
            water_flow_rate_kg_s: Water flow rate [kg/s]
            
        Returns:
            dict: Complete system outputs
        """
        # Use current state if inputs not specified
        if temperature_C is None:
            temperature_C = self.state['temperature_C']
        if pressure_bar is None:
            pressure_bar = self.state['pressure_bar']
        
        # Determine current and voltage
        if current_A is not None and voltage_V is None:
            # Current specified, calculate voltage
            I = current_A
            V = self.electrochem.stack_voltage(I, temperature_C, pressure_bar)
        elif voltage_V is not None and current_A is None:
            # Voltage specified, calculate current
            V = voltage_V
            I = self.electrochem.current_from_voltage(V, temperature_C, pressure_bar)
        elif current_A is not None and voltage_V is not None:
            # Both specified (for validation)
            I = current_A
            V = voltage_V
        else:
            # Neither specified, use current state
            I = self.state['current_A']
            V = self.state['voltage_V']
        
        # Electrochemical calculations
        cell_voltage = self.electrochem.cell_voltage(I, temperature_C, pressure_bar)
        
        # Gas production
        gas_summary = self.gas.gas_production_summary(I, temperature_C, pressure_bar)
        
        # Thermal calculations
        power_balance = self.thermal.power_balance(
            I, cell_voltage['V_cell'], cell_voltage['E_rev'], 
            temperature_C, self.config.coolant_flow_rate
        )
        
        # Water validation
        if water_flow_rate_kg_s is None:
            water_flow_rate_kg_s = gas_summary['water']['consumption_rate_kg_s'] * 2
        water_validation = self.gas.validate_water_supply(I, water_flow_rate_kg_s)
        
        # Efficiency calculations
        efficiency_stack = cell_voltage['E_rev'] / cell_voltage['V_cell'] \
                          if cell_voltage['V_cell'] > 0 else 0
        
        P_elec = I * V
        P_H2_LHV = gas_summary['hydrogen']['energy_rate_MW_LHV'] * 1e6
        efficiency_system_LHV = P_H2_LHV / P_elec if P_elec > 0 else 0
        
        # Energy consumption per kg H2
        specific_energy_kWh_kg = (P_elec / 1e3) / (gas_summary['hydrogen']['mass_rate_kg_h']) \
                                if gas_summary['hydrogen']['mass_rate_kg_h'] > 0 else 0
        
        return {
            'inputs': {
                'current_A': I,
                'voltage_V': V,
                'temperature_C': temperature_C,
                'pressure_bar': pressure_bar,
                'water_flow_rate_kg_s': water_flow_rate_kg_s
            },
            'electrochemistry': cell_voltage,
            'gas_production': gas_summary,
            'thermal': power_balance,
            'water': water_validation,
            'efficiency': {
                'stack_efficiency': efficiency_stack,
                'system_efficiency_LHV': efficiency_system_LHV,
                'system_efficiency_HHV': efficiency_system_LHV * const.LHV_H2 / const.HHV_H2,
                'specific_energy_consumption_kWh_kg': specific_energy_kWh_kg
            },
            'power': {
                'electrical_power_kW': P_elec / 1e3,
                'hydrogen_power_MW_LHV': gas_summary['hydrogen']['energy_rate_MW_LHV'],
                'heat_generation_kW': power_balance['Q_generated'] / 1e3
            }
        }
    
    def step(self, dt, current_A=None, voltage_V=None, pressure_bar=None,
            water_flow_rate_kg_s=None, coolant_flow_rate_kg_s=None):
        """
        Advance simulation by one time step.
        
        Updates temperature based on thermal dynamics.
        
        Args:
            dt: Time step [s]
            current_A: Stack current [A]
            voltage_V: Stack voltage [V]
            pressure_bar: System pressure [bar]
            water_flow_rate_kg_s: Water flow rate [kg/s]
            coolant_flow_rate_kg_s: Coolant flow rate [kg/s]
            
        Returns:
            dict: System outputs after time step
        """
        # Update pressure if specified
        if pressure_bar is not None:
            self.state['pressure_bar'] = np.clip(pressure_bar,
                                                 self.config.min_pressure,
                                                 self.config.max_pressure)
        
        # Calculate outputs at current state
        outputs = self.calculate_outputs(
            current_A=current_A,
            voltage_V=voltage_V,
            temperature_C=self.state['temperature_C'],
            pressure_bar=self.state['pressure_bar'],
            water_flow_rate_kg_s=water_flow_rate_kg_s
        )
        
        # Update state variables
        self.state['current_A'] = outputs['inputs']['current_A']
        self.state['voltage_V'] = outputs['inputs']['voltage_V']
        
        # Update temperature using thermal model
        if coolant_flow_rate_kg_s is None:
            coolant_flow_rate_kg_s = self.config.coolant_flow_rate
        
        Q_gen = outputs['thermal']['Q_generated']
        self.state['temperature_C'] = self.thermal.update_temperature(
            self.state['temperature_C'],
            Q_gen,
            dt,
            coolant_flow_rate_kg_s
        )
        
        # Update time
        self.state['time_s'] += dt
        
        # Store history
        self.history['time'].append(self.state['time_s'])
        self.history['current'].append(self.state['current_A'])
        self.history['voltage'].append(self.state['voltage_V'])
        self.history['temperature'].append(self.state['temperature_C'])
        self.history['pressure'].append(self.state['pressure_bar'])
        self.history['H2_rate'].append(outputs['gas_production']['hydrogen']['mass_rate_kg_h'])
        self.history['efficiency'].append(outputs['efficiency']['system_efficiency_LHV'])
        
        return outputs
    
    def simulate(self, time_vector, current_profile=None, voltage_profile=None,
                pressure_profile=None, water_flow_profile=None,
                coolant_flow_profile=None):
        """
        Run simulation over time vector with specified profiles.
        
        Args:
            time_vector: Array of time points [s]
            current_profile: Array of current values [A]
            voltage_profile: Array of voltage values [V]
            pressure_profile: Array of pressure values [bar]
            water_flow_profile: Array of water flow rates [kg/s]
            coolant_flow_profile: Array of coolant flow rates [kg/s]
            
        Returns:
            dict: Complete simulation history
        """
        self.reset()
        
        n_steps = len(time_vector)
        results = []
        
        for i in range(n_steps):
            if i == 0:
                dt = 0
            else:
                dt = time_vector[i] - time_vector[i-1]
            
            # Get inputs for this time step
            current = current_profile[i] if current_profile is not None else None
            voltage = voltage_profile[i] if voltage_profile is not None else None
            pressure = pressure_profile[i] if pressure_profile is not None else None
            water_flow = water_flow_profile[i] if water_flow_profile is not None else None
            coolant_flow = coolant_flow_profile[i] if coolant_flow_profile is not None else None
            
            # Step simulation
            if i == 0:
                # First step: just calculate, don't integrate temperature
                outputs = self.calculate_outputs(current, voltage, 
                                                self.state['temperature_C'],
                                                pressure if pressure else self.state['pressure_bar'],
                                                water_flow)
                self.state['current_A'] = outputs['inputs']['current_A']
                self.state['voltage_V'] = outputs['inputs']['voltage_V']
                if pressure is not None:
                    self.state['pressure_bar'] = pressure
            else:
                outputs = self.step(dt, current, voltage, pressure, 
                                   water_flow, coolant_flow)
            
            results.append(outputs)
        
        return {
            'time': time_vector,
            'results': results,
            'history': self.history
        }
    
    def get_state(self):
        """Get current state of the digital twin."""
        return self.state.copy()
    
    def set_state(self, state):
        """Set state of the digital twin."""
        self.state.update(state)
