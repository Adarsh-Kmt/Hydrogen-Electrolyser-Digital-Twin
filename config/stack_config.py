"""
Configuration parameters for the PEM electrolyser stack.
All parameters are configurable and documented.
"""

class StackConfig:
    """
    Configuration for a PEM electrolyser stack.
    
    This class contains all tunable parameters for the digital twin,
    including geometric, electrochemical, and thermal properties.
    """
    
    def __init__(self):
        # ===== Stack Geometry =====
        self.n_cells = 50  # Number of cells in stack [-]
        self.cell_area = 0.025  # Active cell area [m²] (e.g., 50 cm²)
        
        # ===== Electrochemical Parameters =====
        # Activation overpotential (Tafel equation)
        # η_act = a + b * log10(i)
        self.tafel_slope_anode = 0.075  # Tafel slope for anode (OER) [V/decade]
        self.tafel_slope_cathode = 0.090  # Tafel slope for cathode (HER) [V/decade]
        self.exchange_current_density_anode = 1e-7  # Exchange current density anode [A/cm²]
        self.exchange_current_density_cathode = 1e-3  # Exchange current density cathode [A/cm²]
        
        # Ohmic resistance
        self.membrane_thickness = 180e-6  # Membrane thickness [m] (e.g., Nafion 117)
        self.membrane_conductivity_ref = 10.0  # Reference conductivity at 80°C, fully hydrated [S/m]
        self.contact_resistance = 50e-6  # Contact resistance [Ω·m²]
        
        # Mass transport
        self.limiting_current_density = 3.0  # Limiting current density [A/cm²]
        self.mass_transport_coeff = 0.05  # Mass transport coefficient [V]
        
        # ===== Thermal Parameters =====
        self.thermal_mass = 5000.0  # Stack thermal mass [J/K]
        self.heat_transfer_coeff = 50.0  # Heat transfer coefficient to ambient [W/K]
        self.coolant_flow_rate = 0.1  # Coolant flow rate [kg/s]
        self.coolant_specific_heat = 4184.0  # Coolant specific heat [J/(kg·K)]
        self.ambient_temperature = 25.0  # Ambient temperature [°C]
        
        # ===== Operating Limits =====
        self.min_current = 0.0  # Minimum operating current [A]
        self.max_current = 500.0  # Maximum operating current [A]
        self.min_voltage = 0.0  # Minimum cell voltage [V]
        self.max_voltage = 3.0  # Maximum cell voltage [V]
        self.min_temperature = 20.0  # Minimum operating temperature [°C]
        self.max_temperature = 90.0  # Maximum operating temperature [°C]
        self.min_pressure = 1.0  # Minimum operating pressure [bar]
        self.max_pressure = 30.0  # Maximum operating pressure [bar]
        
        # ===== Faradaic Efficiency =====
        self.faradaic_efficiency = 0.98  # Faradaic efficiency [-] (accounts for parasitic reactions)
        
        # ===== Initial Conditions =====
        self.initial_temperature = 60.0  # Initial stack temperature [°C]
        self.initial_pressure = 10.0  # Initial system pressure [bar]
        
    def validate(self):
        """
        Validate configuration parameters for physical consistency.
        
        Returns:
            bool: True if valid
            
        Raises:
            ValueError: If parameters are physically inconsistent
        """
        if self.n_cells <= 0:
            raise ValueError("Number of cells must be positive")
        if self.cell_area <= 0:
            raise ValueError("Cell area must be positive")
        if not 0 < self.faradaic_efficiency <= 1.0:
            raise ValueError("Faradaic efficiency must be between 0 and 1")
        if self.max_current <= self.min_current:
            raise ValueError("Max current must exceed min current")
        if self.max_temperature <= self.min_temperature:
            raise ValueError("Max temperature must exceed min temperature")
        if self.thermal_mass <= 0:
            raise ValueError("Thermal mass must be positive")
        
        return True
    
    def to_dict(self):
        """Export configuration as dictionary."""
        return {k: v for k, v in self.__dict__.items() if not k.startswith('_')}
    
    @classmethod
    def from_dict(cls, config_dict):
        """Load configuration from dictionary."""
        config = cls()
        for key, value in config_dict.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.validate()
        return config
