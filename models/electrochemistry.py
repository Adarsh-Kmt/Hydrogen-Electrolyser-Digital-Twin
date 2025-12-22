"""
Electrochemical model for PEM electrolyser.

Implements:
- Nernst equation for reversible voltage (temperature and pressure dependent)
- Activation overpotential (Tafel equation for both electrodes)
- Ohmic losses (membrane resistance with temperature/hydration dependency)
- Mass transport losses (concentration overpotential)
"""

import numpy as np
from config import constants as const


class ElectrochemicalModel:
    """
    Physics-based electrochemical model for PEM water electrolysis.
    
    The model decomposes cell voltage into:
    V_cell = E_rev + η_act_anode + η_act_cathode + η_ohm + η_conc
    
    Where:
    - E_rev: Reversible (Nernst) voltage
    - η_act: Activation overpotential (anode and cathode)
    - η_ohm: Ohmic losses
    - η_conc: Mass transport/concentration losses
    """
    
    def __init__(self, config):
        """
        Initialize electrochemical model.
        
        Args:
            config: StackConfig instance with stack parameters
        """
        self.config = config
        
    def nernst_voltage(self, temperature_C, pressure_bar):
        """
        Calculate reversible cell voltage using Nernst equation.
        
        E_rev = E_0 + (R*T)/(n*F) * ln(P_H2 * P_O2^0.5 / a_H2O)
        
        Simplified for water electrolysis with pure water feed:
        E_rev(T,P) = 1.5184 - 1.5421e-3*T + 9.523e-5*T*ln(T) + 9.84e-8*T²
                     + (R*T)/(2*F) * ln(P)
        
        Args:
            temperature_C: Temperature [°C]
            pressure_bar: System pressure [bar]
            
        Returns:
            float: Reversible voltage [V]
        """
        T = temperature_C + 273.15  # Convert to Kelvin
        P = pressure_bar
        
        # Temperature-dependent component (empirical correlation)
        # Based on: O'Hayre et al., Fuel Cell Fundamentals
        E_T = 1.5184 - 1.5421e-3*T + 9.523e-5*T*np.log(T) + 9.84e-8*T**2
        
        # Pressure correction (assuming ideal gas behavior)
        # For H2O(l) → H2(g) + 0.5 O2(g)
        # Products at elevated pressure, reactant is liquid water (activity ≈ 1)
        E_P = (const.R * T) / (const.n_e_H2 * const.F) * np.log(P / const.P_REF)
        
        E_rev = E_T + E_P
        
        return E_rev
    
    def thermoneutral_voltage(self, temperature_C):
        """
        Calculate thermoneutral voltage (where heat generation = 0).
        
        V_tn = ΔH / (n*F)
        
        Args:
            temperature_C: Temperature [°C]
            
        Returns:
            float: Thermoneutral voltage [V]
        """
        # Simplified: assume ΔH is weakly temperature dependent
        T = temperature_C + 273.15
        
        # Temperature correction for enthalpy (approximate)
        delta_H = const.DELTA_H_0 - 0.5 * (T - const.T_REF)
        
        V_tn = delta_H / (const.n_e_H2 * const.F)
        
        return V_tn
    
    def activation_overpotential(self, current_density_A_cm2, temperature_C):
        """
        Calculate activation overpotential using Tafel equation.
        
        η_act = a + b * log10(i/i_0)
        
        Where:
        - a, b are Tafel parameters
        - i is current density
        - i_0 is exchange current density (temperature dependent)
        
        Args:
            current_density_A_cm2: Current density [A/cm²]
            temperature_C: Temperature [°C]
            
        Returns:
            tuple: (η_act_anode, η_act_cathode) [V]
        """
        T = temperature_C + 273.15
        
        # Exchange current density temperature dependence (Arrhenius-like)
        # i_0(T) = i_0_ref * exp[(E_a/R) * (1/T_ref - 1/T)]
        # Simplified: assume weak temperature dependence
        T_ref = 353.15  # 80°C reference
        alpha = 0.5  # Charge transfer coefficient
        
        # Temperature correction factor
        temp_factor = np.exp(3000 * (1/T_ref - 1/T))  # Approximate activation energy
        
        i_0_anode = self.config.exchange_current_density_anode * temp_factor
        i_0_cathode = self.config.exchange_current_density_cathode * temp_factor
        
        # Avoid log(0) by enforcing minimum current density
        i_min = 1e-6
        i = max(current_density_A_cm2, i_min)
        
        # Tafel equation
        if i > i_0_anode:
            eta_act_anode = self.config.tafel_slope_anode * np.log10(i / i_0_anode)
        else:
            eta_act_anode = 0.0
            
        if i > i_0_cathode:
            eta_act_cathode = self.config.tafel_slope_cathode * np.log10(i / i_0_cathode)
        else:
            eta_act_cathode = 0.0
        
        return eta_act_anode, eta_act_cathode
    
    def ohmic_losses(self, current_A, temperature_C):
        """
        Calculate ohmic voltage losses.
        
        η_ohm = I * R_total
        
        Where R_total includes:
        - Membrane resistance (temperature and hydration dependent)
        - Contact resistances
        - Electronic resistances (assumed negligible for PEM)
        
        Args:
            current_A: Stack current [A]
            temperature_C: Temperature [°C]
            
        Returns:
            float: Ohmic overpotential per cell [V]
        """
        T = temperature_C + 273.15
        
        # Membrane conductivity temperature dependence
        # σ(T) = σ_ref * exp[1268 * (1/303 - 1/T)]  (empirical for Nafion)
        T_ref = 353.15  # 80°C reference
        sigma_membrane = self.config.membrane_conductivity_ref * \
                         np.exp(1268 * (1/T_ref - 1/T))
        
        # Membrane resistance
        R_membrane = self.config.membrane_thickness / \
                     (sigma_membrane * self.config.cell_area)
        
        # Total resistance (membrane + contacts)
        R_contact = self.config.contact_resistance / self.config.cell_area
        R_total = R_membrane + R_contact
        
        # Ohmic loss per cell
        eta_ohm = current_A * R_total
        
        return eta_ohm
    
    def mass_transport_losses(self, current_density_A_cm2):
        """
        Calculate mass transport overpotential (concentration polarization).
        
        Simplified model:
        η_conc = m * exp(n * i)
        
        Or limiting current approach:
        η_conc = -(R*T)/(n*F) * ln(1 - i/i_lim)
        
        Args:
            current_density_A_cm2: Current density [A/cm²]
            
        Returns:
            float: Mass transport overpotential [V]
        """
        i = current_density_A_cm2
        i_lim = self.config.limiting_current_density
        
        # Avoid division by zero and negative logarithm
        if i >= 0.95 * i_lim:
            # Approaching limiting current - large losses
            eta_conc = self.config.mass_transport_coeff * 10
        elif i > 0:
            # Exponential-like increase
            eta_conc = self.config.mass_transport_coeff * (i / i_lim) ** 2
        else:
            eta_conc = 0.0
        
        return eta_conc
    
    def cell_voltage(self, current_A, temperature_C, pressure_bar):
        """
        Calculate total cell voltage from current and operating conditions.
        
        V_cell = E_rev + η_act_anode + η_act_cathode + η_ohm + η_conc
        
        Args:
            current_A: Stack current [A]
            temperature_C: Temperature [°C]
            pressure_bar: Pressure [bar]
            
        Returns:
            dict: Voltage breakdown with components
        """
        # Current density
        i_density = current_A / (self.config.cell_area * 1e4)  # Convert m² to cm²
        
        # Calculate voltage components
        E_rev = self.nernst_voltage(temperature_C, pressure_bar)
        eta_act_anode, eta_act_cathode = self.activation_overpotential(
            i_density, temperature_C
        )
        eta_ohm = self.ohmic_losses(current_A, temperature_C)
        eta_conc = self.mass_transport_losses(i_density)
        
        # Total cell voltage
        V_cell = E_rev + eta_act_anode + eta_act_cathode + eta_ohm + eta_conc
        
        return {
            'V_cell': V_cell,
            'E_rev': E_rev,
            'eta_act_anode': eta_act_anode,
            'eta_act_cathode': eta_act_cathode,
            'eta_ohm': eta_ohm,
            'eta_conc': eta_conc,
            'current_density': i_density
        }
    
    def stack_voltage(self, current_A, temperature_C, pressure_bar):
        """
        Calculate total stack voltage.
        
        V_stack = n_cells * V_cell
        
        Args:
            current_A: Stack current [A]
            temperature_C: Temperature [°C]
            pressure_bar: Pressure [bar]
            
        Returns:
            float: Stack voltage [V]
        """
        result = self.cell_voltage(current_A, temperature_C, pressure_bar)
        V_stack = self.config.n_cells * result['V_cell']
        
        return V_stack
    
    def current_from_voltage(self, V_stack, temperature_C, pressure_bar, 
                            tolerance=1e-3, max_iter=100):
        """
        Calculate stack current from specified stack voltage (inverse problem).
        
        Uses iterative Newton-Raphson method since V(I) is non-linear.
        
        Args:
            V_stack: Desired stack voltage [V]
            temperature_C: Temperature [°C]
            pressure_bar: Pressure [bar]
            tolerance: Convergence tolerance [V]
            max_iter: Maximum iterations
            
        Returns:
            float: Stack current [A]
        """
        # Initial guess: use approximate linear relationship
        I_guess = V_stack / (self.config.n_cells * 2.0)  # Rough estimate
        
        for iteration in range(max_iter):
            V_calc = self.stack_voltage(I_guess, temperature_C, pressure_bar)
            error = V_stack - V_calc
            
            if abs(error) < tolerance:
                return I_guess
            
            # Numerical derivative dV/dI
            dI = 0.01
            V_calc_plus = self.stack_voltage(I_guess + dI, temperature_C, pressure_bar)
            dV_dI = (V_calc_plus - V_calc) / dI
            
            # Newton-Raphson update
            if abs(dV_dI) > 1e-6:
                I_guess = I_guess + error / dV_dI
            else:
                I_guess = I_guess + error * 0.1  # Fallback to gradient descent
            
            # Enforce bounds
            I_guess = np.clip(I_guess, self.config.min_current, self.config.max_current)
        
        # If not converged, return best estimate
        return I_guess
