"""
Thermal model for PEM electrolyser stack.

Implements:
- Heat generation from electrochemical inefficiencies
- Lumped thermal mass energy balance
- Heat removal via coolant and ambient losses
- Dynamic temperature evolution
"""

import numpy as np
from config import constants as const


class ThermalModel:
    """
    Lumped-parameter thermal model for PEM electrolyser stack.
    
    Energy balance:
    m_th * C_p * dT/dt = Q_gen - Q_loss
    
    Where:
    - Q_gen: Heat generation from inefficiencies
    - Q_loss: Heat removal (coolant + ambient)
    """
    
    def __init__(self, config):
        """
        Initialize thermal model.
        
        Args:
            config: StackConfig instance
        """
        self.config = config
        
    def heat_generation(self, current_A, V_cell, E_rev):
        """
        Calculate heat generation rate in the stack.
        
        Heat is generated from:
        1. Irreversible losses: Q_irr = I * (V_cell - E_rev) * n_cells
        2. Reversible heat (entropy): Q_rev = I * T * ΔS / (n*F)
        
        For V_cell > V_thermoneutral: Heat is generated
        For V_cell < V_thermoneutral: Heat might be absorbed (rare)
        
        Simplified:
        Q_gen = I * (V_cell - E_rev) * n_cells
        
        Args:
            current_A: Stack current [A]
            V_cell: Cell voltage [V]
            E_rev: Reversible voltage [V]
            
        Returns:
            float: Heat generation rate [W]
        """
        # Irreversible heat from overpotentials
        Q_irr = current_A * (V_cell - E_rev) * self.config.n_cells
        
        # Total heat generation
        # Note: Reversible heat is absorbed during electrolysis but is small
        # compared to irreversible losses at typical operating conditions
        Q_gen = Q_irr
        
        return max(0, Q_gen)  # Heat generation cannot be negative
    
    def heat_removal_ambient(self, T_stack_C):
        """
        Calculate heat loss to ambient via natural convection and radiation.
        
        Q_amb = h_amb * A * (T_stack - T_amb)
        
        Args:
            T_stack_C: Stack temperature [°C]
            
        Returns:
            float: Heat removal rate [W]
        """
        Q_amb = self.config.heat_transfer_coeff * \
                (T_stack_C - self.config.ambient_temperature)
        
        return Q_amb
    
    def heat_removal_coolant(self, T_stack_C, coolant_flow_rate_kg_s, 
                           T_coolant_inlet_C=None):
        """
        Calculate heat removal by coolant flow.
        
        Q_coolant = m_dot * C_p * (T_outlet - T_inlet)
        
        Assumes T_outlet = (T_stack + T_inlet) / 2 for lumped model
        
        Args:
            T_stack_C: Stack temperature [°C]
            coolant_flow_rate_kg_s: Coolant mass flow rate [kg/s]
            T_coolant_inlet_C: Coolant inlet temperature [°C], 
                              defaults to ambient
            
        Returns:
            float: Heat removal rate [W]
        """
        if T_coolant_inlet_C is None:
            T_coolant_inlet_C = self.config.ambient_temperature
        
        if coolant_flow_rate_kg_s <= 0:
            return 0.0
        
        # Lumped assumption: outlet temperature between inlet and stack
        # More accurate would require heat exchanger model
        effectiveness = 0.7  # Heat exchanger effectiveness
        T_coolant_outlet_C = T_coolant_inlet_C + \
                            effectiveness * (T_stack_C - T_coolant_inlet_C)
        
        Q_coolant = coolant_flow_rate_kg_s * \
                   self.config.coolant_specific_heat * \
                   (T_coolant_outlet_C - T_coolant_inlet_C)
        
        return max(0, Q_coolant)
    
    def temperature_derivative(self, T_stack_C, Q_gen, coolant_flow_rate_kg_s=None):
        """
        Calculate rate of temperature change.
        
        dT/dt = (Q_gen - Q_loss) / (m * C_p)
        
        Args:
            T_stack_C: Current stack temperature [°C]
            Q_gen: Heat generation rate [W]
            coolant_flow_rate_kg_s: Coolant flow rate [kg/s]
            
        Returns:
            float: Temperature derivative [°C/s]
        """
        if coolant_flow_rate_kg_s is None:
            coolant_flow_rate_kg_s = self.config.coolant_flow_rate
        
        # Heat losses
        Q_amb = self.heat_removal_ambient(T_stack_C)
        Q_coolant = self.heat_removal_coolant(T_stack_C, coolant_flow_rate_kg_s)
        Q_loss = Q_amb + Q_coolant
        
        # Net heat
        Q_net = Q_gen - Q_loss
        
        # Temperature derivative
        dT_dt = Q_net / self.config.thermal_mass
        
        return dT_dt
    
    def update_temperature(self, T_stack_C, Q_gen, dt, coolant_flow_rate_kg_s=None):
        """
        Update stack temperature using forward Euler integration.
        
        T(t+dt) = T(t) + dT/dt * dt
        
        Args:
            T_stack_C: Current stack temperature [°C]
            Q_gen: Heat generation rate [W]
            dt: Time step [s]
            coolant_flow_rate_kg_s: Coolant flow rate [kg/s]
            
        Returns:
            float: Updated temperature [°C]
        """
        dT_dt = self.temperature_derivative(T_stack_C, Q_gen, coolant_flow_rate_kg_s)
        T_new = T_stack_C + dT_dt * dt
        
        # Enforce temperature limits
        T_new = np.clip(T_new, 
                       self.config.min_temperature, 
                       self.config.max_temperature)
        
        return T_new
    
    def steady_state_temperature(self, Q_gen, coolant_flow_rate_kg_s=None,
                                tolerance=0.1, max_iter=1000):
        """
        Calculate steady-state temperature for given heat generation.
        
        At steady state: Q_gen = Q_loss
        
        Args:
            Q_gen: Heat generation rate [W]
            coolant_flow_rate_kg_s: Coolant flow rate [kg/s]
            tolerance: Temperature convergence tolerance [°C]
            max_iter: Maximum iterations
            
        Returns:
            float: Steady-state temperature [°C]
        """
        if coolant_flow_rate_kg_s is None:
            coolant_flow_rate_kg_s = self.config.coolant_flow_rate
        
        # Initial guess
        T_stack = 60.0  # °C
        
        for i in range(max_iter):
            Q_amb = self.heat_removal_ambient(T_stack)
            Q_coolant = self.heat_removal_coolant(T_stack, coolant_flow_rate_kg_s)
            Q_loss = Q_amb + Q_coolant
            
            error = Q_gen - Q_loss
            
            if abs(error) < tolerance * self.config.thermal_mass:
                break
            
            # Update temperature (damped for stability)
            dT = error / (self.config.thermal_mass * 10)
            T_stack = T_stack + dT
            
            # Enforce limits
            T_stack = np.clip(T_stack,
                            self.config.min_temperature,
                            self.config.max_temperature)
        
        return T_stack
    
    def power_balance(self, current_A, V_cell, E_rev, T_stack_C, 
                     coolant_flow_rate_kg_s=None):
        """
        Calculate complete power/energy balance for the stack.
        
        Args:
            current_A: Stack current [A]
            V_cell: Cell voltage [V]
            E_rev: Reversible voltage [V]
            T_stack_C: Stack temperature [°C]
            coolant_flow_rate_kg_s: Coolant flow rate [kg/s]
            
        Returns:
            dict: Power balance components [W]
        """
        if coolant_flow_rate_kg_s is None:
            coolant_flow_rate_kg_s = self.config.coolant_flow_rate
        
        # Electrical power input
        P_elec = current_A * V_cell * self.config.n_cells
        
        # Chemical power (useful output)
        P_chem = current_A * E_rev * self.config.n_cells
        
        # Heat generation
        Q_gen = self.heat_generation(current_A, V_cell, E_rev)
        
        # Heat removal
        Q_amb = self.heat_removal_ambient(T_stack_C)
        Q_coolant = self.heat_removal_coolant(T_stack_C, coolant_flow_rate_kg_s)
        Q_total = Q_amb + Q_coolant
        
        return {
            'P_electrical': P_elec,
            'P_chemical': P_chem,
            'Q_generated': Q_gen,
            'Q_ambient_loss': Q_amb,
            'Q_coolant_removal': Q_coolant,
            'Q_total_removal': Q_total,
            'efficiency': P_chem / P_elec if P_elec > 0 else 0
        }
