"""
Physical and chemical constants for PEM electrolyser modeling.
All values in SI units unless otherwise specified.
"""

# Universal constants
R = 8.314  # Universal gas constant [J/(mol·K)]
F = 96485.0  # Faraday constant [C/mol]
T_REF = 298.15  # Reference temperature [K] (25°C)
P_REF = 1.01325  # Reference pressure [bar]

# Molecular properties
M_H2 = 2.016e-3  # Molar mass of H₂ [kg/mol]
M_O2 = 31.998e-3  # Molar mass of O₂ [kg/mol]
M_H2O = 18.015e-3  # Molar mass of H₂O [kg/mol]

# Thermodynamic properties
LHV_H2 = 120.0e6  # Lower heating value of H₂ [J/kg]
HHV_H2 = 142.0e6  # Higher heating value of H₂ [J/kg]

# Stoichiometric coefficients
n_e_H2 = 2  # Number of electrons per H₂ molecule
n_e_O2 = 4  # Number of electrons per O₂ molecule

# Standard molar volume at STP
V_m_STP = 22.414  # [L/mol] at 273.15 K and 1 atm
V_m_NTP = 24.465  # [L/mol] at 293.15 K (20°C) and 1 atm (Normal conditions)

# Water properties
CP_H2O = 4184.0  # Specific heat capacity of water [J/(kg·K)]
RHO_H2O = 1000.0  # Density of water [kg/m³]

# Standard enthalpy and entropy (for water splitting reaction at 25°C)
# H₂O(l) → H₂(g) + 0.5 O₂(g)
DELTA_H_0 = 285.83e3  # Standard enthalpy change [J/mol]
DELTA_S_0 = 163.2  # Standard entropy change [J/(mol·K)]
DELTA_G_0 = 237.2e3  # Standard Gibbs free energy [J/mol]

# Derived standard reversible voltage
E_REV_0 = DELTA_G_0 / (n_e_H2 * F)  # ≈ 1.229 V at 25°C, 1 bar
E_THERMO_0 = DELTA_H_0 / (n_e_H2 * F)  # ≈ 1.481 V (thermoneutral voltage)
