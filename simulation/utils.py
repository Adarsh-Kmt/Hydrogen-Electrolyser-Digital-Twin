"""Simulation utilities and validation functions."""

import numpy as np


def validate_inputs(current_A=None, voltage_V=None, temperature_C=None, 
                   pressure_bar=None, config=None):
    """
    Validate input parameters against physical limits.
    
    Args:
        current_A: Stack current [A]
        voltage_V: Stack voltage [V]
        temperature_C: Temperature [°C]
        pressure_bar: Pressure [bar]
        config: StackConfig instance
        
    Returns:
        dict: Validation results with warnings
    """
    warnings = []
    is_valid = True
    
    if config is not None:
        if current_A is not None:
            if current_A < config.min_current:
                warnings.append(f"Current {current_A} A below minimum {config.min_current} A")
                is_valid = False
            if current_A > config.max_current:
                warnings.append(f"Current {current_A} A exceeds maximum {config.max_current} A")
                is_valid = False
        
        if temperature_C is not None:
            if temperature_C < config.min_temperature:
                warnings.append(f"Temperature {temperature_C}°C below minimum {config.min_temperature}°C")
                is_valid = False
            if temperature_C > config.max_temperature:
                warnings.append(f"Temperature {temperature_C}°C exceeds maximum {config.max_temperature}°C")
                is_valid = False
        
        if pressure_bar is not None:
            if pressure_bar < config.min_pressure:
                warnings.append(f"Pressure {pressure_bar} bar below minimum {config.min_pressure} bar")
                is_valid = False
            if pressure_bar > config.max_pressure:
                warnings.append(f"Pressure {pressure_bar} bar exceeds maximum {config.max_pressure} bar")
                is_valid = False
    
    return {
        'valid': is_valid,
        'warnings': warnings
    }


def generate_current_ramp(t_start, t_end, I_start, I_end, n_points=100):
    """
    Generate a linear current ramp profile.
    
    Args:
        t_start: Start time [s]
        t_end: End time [s]
        I_start: Starting current [A]
        I_end: Ending current [A]
        n_points: Number of points
        
    Returns:
        tuple: (time_array, current_array)
    """
    time = np.linspace(t_start, t_end, n_points)
    current = np.linspace(I_start, I_end, n_points)
    
    return time, current


def generate_current_step(t_total, I_initial, I_step, t_step, n_points=100):
    """
    Generate a step change in current.
    
    Args:
        t_total: Total simulation time [s]
        I_initial: Initial current [A]
        I_step: Step current level [A]
        t_step: Time of step [s]
        n_points: Number of points
        
    Returns:
        tuple: (time_array, current_array)
    """
    time = np.linspace(0, t_total, n_points)
    current = np.where(time < t_step, I_initial, I_step)
    
    return time, current


def generate_current_cycle(t_total, I_min, I_max, period, n_points=100):
    """
    Generate a sinusoidal current cycling profile.
    
    Args:
        t_total: Total simulation time [s]
        I_min: Minimum current [A]
        I_max: Maximum current [A]
        period: Cycle period [s]
        n_points: Number of points
        
    Returns:
        tuple: (time_array, current_array)
    """
    time = np.linspace(0, t_total, n_points)
    I_mean = (I_max + I_min) / 2
    I_amp = (I_max - I_min) / 2
    current = I_mean + I_amp * np.sin(2 * np.pi * time / period)
    
    return time, current


def calculate_energy_metrics(simulation_results):
    """
    Calculate cumulative energy metrics from simulation results.
    
    Args:
        simulation_results: Dictionary from digital_twin.simulate()
        
    Returns:
        dict: Energy metrics
    """
    time = np.array(simulation_results['time'])
    results = simulation_results['results']
    
    # Extract time series
    P_elec = np.array([r['power']['electrical_power_kW'] for r in results])
    H2_rate = np.array([r['gas_production']['hydrogen']['mass_rate_kg_h'] for r in results])
    
    # Integrate over time
    dt = np.diff(time)
    
    # Energy consumption
    E_elec = np.sum((P_elec[:-1] + P_elec[1:]) / 2 * dt / 3600)  # kWh
    
    # Hydrogen production
    H2_total = np.sum((H2_rate[:-1] + H2_rate[1:]) / 2 * dt / 3600)  # kg
    
    # Average specific energy
    specific_energy = E_elec / H2_total if H2_total > 0 else 0
    
    # Average efficiency
    efficiencies = np.array([r['efficiency']['system_efficiency_LHV'] for r in results])
    avg_efficiency = np.mean(efficiencies)
    
    return {
        'total_energy_kWh': E_elec,
        'total_hydrogen_kg': H2_total,
        'specific_energy_kWh_kg': specific_energy,
        'average_efficiency': avg_efficiency
    }


class SensorDataGenerator:
    """
    Generate synthetic sensor data with noise and drift.
    
    Useful for testing digital twin with realistic imperfect measurements.
    """
    
    def __init__(self, noise_level=0.01, drift_rate=0.0):
        """
        Initialize sensor generator.
        
        Args:
            noise_level: Relative noise level (std dev as fraction of signal)
            drift_rate: Drift rate per time unit
        """
        self.noise_level = noise_level
        self.drift_rate = drift_rate
        self.time_offset = 0
    
    def add_noise(self, signal, seed=None):
        """
        Add Gaussian noise to signal.
        
        Args:
            signal: Clean signal (array or scalar)
            seed: Random seed for reproducibility
            
        Returns:
            Noisy signal
        """
        if seed is not None:
            np.random.seed(seed)
        
        signal = np.array(signal)
        noise = np.random.normal(0, self.noise_level * np.abs(signal))
        
        return signal + noise
    
    def add_drift(self, signal, time):
        """
        Add linear drift to signal.
        
        Args:
            signal: Clean signal
            time: Time vector
            
        Returns:
            Signal with drift
        """
        signal = np.array(signal)
        time = np.array(time)
        drift = self.drift_rate * (time - self.time_offset)
        
        return signal + drift
    
    def generate_sensor_data(self, signal, time, seed=None):
        """
        Generate realistic sensor data with noise and drift.
        
        Args:
            signal: True signal
            time: Time vector
            seed: Random seed
            
        Returns:
            Sensor measurement
        """
        noisy = self.add_noise(signal, seed)
        with_drift = self.add_drift(noisy, time)
        
        return with_drift
