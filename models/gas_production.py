"""
Gas production model for PEM electrolyser.

Implements:
- Hydrogen and oxygen production via Faraday's law
- Faradaic efficiency accounting
- Gas flow rate calculations (mass and volumetric)
- Pressure effects on gas density
"""

import numpy as np
from config import constants as const


class GasProductionModel:
    """
    Gas production model based on Faraday's law of electrolysis.
    
    For water electrolysis:
    2 H₂O → 2 H₂ + O₂
    
    Each H₂ molecule requires 2 electrons
    Each O₂ molecule requires 4 electrons
    """
    
    def __init__(self, config):
        """
        Initialize gas production model.
        
        Args:
            config: StackConfig instance
        """
        self.config = config
        
    def hydrogen_production_rate_mol_s(self, current_A):
        """
        Calculate hydrogen molar production rate using Faraday's law.
        
        n_dot_H2 = (η_F * I) / (n_e * F)
        
        Where:
        - η_F: Faradaic efficiency
        - I: Stack current
        - n_e: Number of electrons per molecule (2 for H₂)
        - F: Faraday constant
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: H₂ molar production rate [mol/s]
        """
        n_dot_H2 = (self.config.faradaic_efficiency * current_A) / \
                   (const.n_e_H2 * const.F)
        
        return n_dot_H2
    
    def oxygen_production_rate_mol_s(self, current_A):
        """
        Calculate oxygen molar production rate using Faraday's law.
        
        n_dot_O2 = (η_F * I) / (n_e * F)
        
        Where n_e = 4 for O₂
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: O₂ molar production rate [mol/s]
        """
        n_dot_O2 = (self.config.faradaic_efficiency * current_A) / \
                   (const.n_e_O2 * const.F)
        
        return n_dot_O2
    
    def hydrogen_mass_flow_rate(self, current_A):
        """
        Calculate hydrogen mass flow rate.
        
        m_dot_H2 = n_dot_H2 * M_H2
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: H₂ mass flow rate [kg/s]
        """
        n_dot_H2 = self.hydrogen_production_rate_mol_s(current_A)
        m_dot_H2 = n_dot_H2 * const.M_H2
        
        return m_dot_H2
    
    def oxygen_mass_flow_rate(self, current_A):
        """
        Calculate oxygen mass flow rate.
        
        m_dot_O2 = n_dot_O2 * M_O2
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: O₂ mass flow rate [kg/s]
        """
        n_dot_O2 = self.oxygen_production_rate_mol_s(current_A)
        m_dot_O2 = n_dot_O2 * const.M_O2
        
        return m_dot_O2
    
    def hydrogen_volumetric_flow_rate_Nm3_h(self, current_A):
        """
        Calculate hydrogen volumetric flow rate at normal conditions.
        
        Normal conditions: 0°C (273.15 K), 1 atm (1.01325 bar)
        
        Q_H2 = n_dot_H2 * V_m * 3600  [Nm³/h]
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: H₂ volumetric flow rate [Nm³/h]
        """
        n_dot_H2 = self.hydrogen_production_rate_mol_s(current_A)
        Q_H2 = n_dot_H2 * const.V_m_STP * 3600  # Convert to Nm³/h
        
        return Q_H2
    
    def oxygen_volumetric_flow_rate_Nm3_h(self, current_A):
        """
        Calculate oxygen volumetric flow rate at normal conditions.
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: O₂ volumetric flow rate [Nm³/h]
        """
        n_dot_O2 = self.oxygen_production_rate_mol_s(current_A)
        Q_O2 = n_dot_O2 * const.V_m_STP * 3600  # Convert to Nm³/h
        
        return Q_O2
    
    def hydrogen_volumetric_flow_rate_actual(self, current_A, temperature_C, 
                                            pressure_bar):
        """
        Calculate hydrogen volumetric flow rate at actual conditions.
        
        Uses ideal gas law: PV = nRT
        Q = n_dot * R * T / P
        
        Args:
            current_A: Stack current [A]
            temperature_C: Gas temperature [°C]
            pressure_bar: Gas pressure [bar]
            
        Returns:
            float: H₂ volumetric flow rate at actual conditions [m³/s]
        """
        T = temperature_C + 273.15  # K
        P = pressure_bar * 1e5  # Convert bar to Pa
        
        n_dot_H2 = self.hydrogen_production_rate_mol_s(current_A)
        Q_H2 = n_dot_H2 * const.R * T / P
        
        return Q_H2
    
    def oxygen_volumetric_flow_rate_actual(self, current_A, temperature_C, 
                                          pressure_bar):
        """
        Calculate oxygen volumetric flow rate at actual conditions.
        
        Args:
            current_A: Stack current [A]
            temperature_C: Gas temperature [°C]
            pressure_bar: Gas pressure [bar]
            
        Returns:
            float: O₂ volumetric flow rate at actual conditions [m³/s]
        """
        T = temperature_C + 273.15  # K
        P = pressure_bar * 1e5  # Convert bar to Pa
        
        n_dot_O2 = self.oxygen_production_rate_mol_s(current_A)
        Q_O2 = n_dot_O2 * const.R * T / P
        
        return Q_O2
    
    def water_consumption_rate(self, current_A):
        """
        Calculate water consumption rate.
        
        Stoichiometry: 2 H₂O → 2 H₂ + O₂
        n_dot_H2O = n_dot_H2
        
        Args:
            current_A: Stack current [A]
            
        Returns:
            float: Water consumption rate [kg/s]
        """
        n_dot_H2O = self.hydrogen_production_rate_mol_s(current_A)
        m_dot_H2O = n_dot_H2O * const.M_H2O
        
        return m_dot_H2O
    
    def validate_water_supply(self, current_A, water_flow_rate_kg_s):
        """
        Check if water supply is sufficient for electrolysis.
        
        Args:
            current_A: Stack current [A]
            water_flow_rate_kg_s: Water supply flow rate [kg/s]
            
        Returns:
            dict: Validation result with status and margins
        """
        m_dot_required = self.water_consumption_rate(current_A)
        
        # Add safety margin (typically need excess for cooling)
        safety_factor = 1.5  # 50% excess recommended
        m_dot_min = m_dot_required * safety_factor
        
        is_sufficient = water_flow_rate_kg_s >= m_dot_min
        margin = (water_flow_rate_kg_s - m_dot_min) / m_dot_min if m_dot_min > 0 else np.inf
        
        return {
            'sufficient': is_sufficient,
            'required_flow': m_dot_required,
            'recommended_flow': m_dot_min,
            'actual_flow': water_flow_rate_kg_s,
            'margin_percent': margin * 100
        }
    
    def gas_production_summary(self, current_A, temperature_C, pressure_bar):
        """
        Calculate comprehensive gas production metrics.
        
        Args:
            current_A: Stack current [A]
            temperature_C: Temperature [°C]
            pressure_bar: Pressure [bar]
            
        Returns:
            dict: Complete gas production data
        """
        # Hydrogen
        H2_mol_s = self.hydrogen_production_rate_mol_s(current_A)
        H2_kg_s = self.hydrogen_mass_flow_rate(current_A)
        H2_Nm3_h = self.hydrogen_volumetric_flow_rate_Nm3_h(current_A)
        H2_actual_m3_s = self.hydrogen_volumetric_flow_rate_actual(
            current_A, temperature_C, pressure_bar
        )
        
        # Oxygen
        O2_mol_s = self.oxygen_production_rate_mol_s(current_A)
        O2_kg_s = self.oxygen_mass_flow_rate(current_A)
        O2_Nm3_h = self.oxygen_volumetric_flow_rate_Nm3_h(current_A)
        O2_actual_m3_s = self.oxygen_volumetric_flow_rate_actual(
            current_A, temperature_C, pressure_bar
        )
        
        # Water
        H2O_kg_s = self.water_consumption_rate(current_A)
        
        # Energy content
        H2_energy_rate_MW = H2_kg_s * const.LHV_H2 / 1e6  # MW (LHV basis)
        
        return {
            'hydrogen': {
                'molar_rate_mol_s': H2_mol_s,
                'mass_rate_kg_s': H2_kg_s,
                'mass_rate_kg_h': H2_kg_s * 3600,
                'volumetric_rate_Nm3_h': H2_Nm3_h,
                'volumetric_rate_actual_m3_s': H2_actual_m3_s,
                'energy_rate_MW_LHV': H2_energy_rate_MW
            },
            'oxygen': {
                'molar_rate_mol_s': O2_mol_s,
                'mass_rate_kg_s': O2_kg_s,
                'mass_rate_kg_h': O2_kg_s * 3600,
                'volumetric_rate_Nm3_h': O2_Nm3_h,
                'volumetric_rate_actual_m3_s': O2_actual_m3_s
            },
            'water': {
                'consumption_rate_kg_s': H2O_kg_s,
                'consumption_rate_L_min': H2O_kg_s * 60  # Approximate L/min
            }
        }
