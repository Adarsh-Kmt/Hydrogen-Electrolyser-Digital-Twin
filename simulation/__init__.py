"""Simulation package for PEM electrolyser digital twin."""

from .digital_twin import ElectrolyserDigitalTwin
from .utils import (
    validate_inputs,
    generate_current_ramp,
    generate_current_step,
    generate_current_cycle,
    calculate_energy_metrics,
    SensorDataGenerator
)

__all__ = [
    'ElectrolyserDigitalTwin',
    'validate_inputs',
    'generate_current_ramp',
    'generate_current_step',
    'generate_current_cycle',
    'calculate_energy_metrics',
    'SensorDataGenerator'
]
