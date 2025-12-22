# PEM Electrolyser Digital Twin

A physics-informed, reduced-order digital twin of a Proton Exchange Membrane (PEM) electrolyser stack for hydrogen production plants. This engineering-grade tool provides dynamic simulation capabilities with clear APIs for system analysis, optimization, and control design.

## Overview

This digital twin integrates electrochemical, thermal, and gas production models to accurately simulate PEM electrolyser behavior under transient and steady-state conditions. It is designed as a modular, extensible platform suitable for engineering analysis without proprietary dependencies.

### Key Features

- **Physics-informed modeling**: Based on established electrochemical theory (Nernst equation, Tafel kinetics, ohmic losses)
- **Dynamic simulation**: Time-resolved temperature evolution and transient response
- **Comprehensive outputs**: H₂/O₂ production rates, efficiency metrics, power consumption
- **Modular architecture**: Clear separation of models, simulation engine, and interfaces
- **Fully configurable**: All parameters adjustable via configuration files
- **Validation tools**: Built-in checks for physical consistency and energy balance

## Model Description

### Electrochemical Model

The cell voltage is decomposed into fundamental components:

```
V_cell = E_rev + η_act_anode + η_act_cathode + η_ohm + η_conc
```

**1. Reversible Voltage (Nernst Equation)**

Temperature and pressure-dependent thermodynamic potential:

```
E_rev(T,P) = 1.5184 - 1.5421×10⁻³·T + 9.523×10⁻⁵·T·ln(T) + 9.84×10⁻⁸·T²
            + (R·T)/(2·F) · ln(P/P_ref)
```

where:
- T: Temperature [K]
- P: Pressure [bar]
- R: Universal gas constant = 8.314 J/(mol·K)
- F: Faraday constant = 96485 C/mol

**2. Activation Overpotential (Tafel Equation)**

Kinetic losses at both electrodes:

```
η_act = b · log₁₀(i/i₀)
```

where:
- b: Tafel slope [V/decade] (different for anode OER and cathode HER)
- i: Current density [A/cm²]
- i₀: Exchange current density [A/cm²] (temperature-dependent)

**3. Ohmic Losses**

Resistance from membrane and contacts:

```
η_ohm = I · (R_membrane + R_contact)
```

Membrane resistance with temperature-dependent conductivity:

```
σ(T) = σ_ref · exp[1268 · (1/T_ref - 1/T)]
R_membrane = δ / (σ · A)
```

where:
- δ: Membrane thickness [m]
- A: Active cell area [m²]
- σ: Membrane conductivity [S/m]

**4. Mass Transport Losses**

Concentration overpotential (simplified):

```
η_conc = m · (i/i_lim)²
```

where i_lim is the limiting current density.

### Thermal Model

Lumped-parameter energy balance:

```
m_th · C_p · dT/dt = Q_gen - Q_loss
```

**Heat Generation:**

```
Q_gen = I · (V_cell - E_rev) · n_cells
```

**Heat Removal:**

```
Q_loss = Q_ambient + Q_coolant
Q_ambient = h_amb · (T_stack - T_amb)
Q_coolant = ṁ_coolant · C_p · (T_out - T_in)
```

### Gas Production Model

Based on Faraday's law of electrolysis:

**Hydrogen Production:**

```
ṅ_H₂ = (η_F · I) / (2 · F)  [mol/s]
ṁ_H₂ = ṅ_H₂ · M_H₂  [kg/s]
Q_H₂ = ṅ_H₂ · V_m · 3600  [Nm³/h]
```

**Oxygen Production:**

```
ṅ_O₂ = (η_F · I) / (4 · F)  [mol/s]
```

where:
- η_F: Faradaic efficiency (typically 0.96-0.99)
- M_H₂: Molar mass of H₂ = 2.016 g/mol
- V_m: Molar volume at STP = 22.414 L/mol

**Water Consumption:**

Stoichiometry: 2 H₂O → 2 H₂ + O₂

```
ṁ_H₂O = ṅ_H₂ · M_H₂O
```

### Efficiency Definitions

**Stack Efficiency:**

```
η_stack = E_rev / V_cell
```

**System Efficiency (LHV basis):**

```
η_sys_LHV = (ṁ_H₂ · LHV_H₂) / P_elec
```

where LHV_H₂ = 120 MJ/kg (Lower Heating Value)

**Specific Energy Consumption:**

```
SEC = P_elec / ṁ_H₂  [kWh/kg]
```

Theoretical minimum: ~39 kWh/kg (at 100% efficiency, LHV basis)

## Project Structure

```
Hydrogen-Electrolyser-Digital-Twin/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── config/                           # Configuration and constants
│   ├── __init__.py
│   ├── constants.py                  # Physical constants
│   └── stack_config.py               # Stack parameters
├── models/                           # Physics models
│   ├── __init__.py
│   ├── electrochemistry.py          # Electrochemical model
│   ├── thermal.py                   # Thermal model
│   └── gas_production.py            # Gas production model
├── simulation/                       # Simulation engine
│   ├── __init__.py
│   ├── digital_twin.py              # Main digital twin class
│   └── utils.py                     # Utilities and validation
├── api/                             # Interfaces
│   ├── __init__.py
│   └── cli.py                       # Command-line interface
└── examples/                        # Example scripts
    ├── basic_example.py             # Basic usage demonstration
    └── advanced_example.py          # Advanced scenarios
```

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. Clone or download this repository:

```bash
cd Hydrogen-Electrolyser-Digital-Twin
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

That's it! The digital twin is ready to use.

## Quick Start

### Python API

```python
from simulation import ElectrolyserDigitalTwin
from config import StackConfig

# Create digital twin with default configuration
twin = ElectrolyserDigitalTwin()

# Calculate steady-state outputs at 200 A
outputs = twin.calculate_outputs(
    current_A=200,
    temperature_C=60,
    pressure_bar=10
)

# Print hydrogen production
print(f"H₂ production: {outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
print(f"Efficiency: {outputs['efficiency']['system_efficiency_LHV']*100:.2f} %")
```

### Dynamic Simulation

```python
from simulation import generate_current_ramp
import numpy as np

# Define current ramp
time, current = generate_current_ramp(0, 600, 50, 300, 100)

# Run simulation
results = twin.simulate(time, current_profile=current)

# Extract results
temperatures = np.array(results['history']['temperature'])
H2_rates = np.array(results['history']['H2_rate'])
```

### Command-Line Interface

**Steady-state analysis:**

```bash
python api/cli.py steady-state --current 200 --temperature 60 --pressure 10
```

**Dynamic simulation:**

```bash
python api/cli.py dynamic --current-start 50 --current-end 300 --duration 600 --output results.json
```

**Export configuration:**

```bash
python api/cli.py export-config --output my_config.json
```

## Running Examples

### Basic Example

Demonstrates fundamental usage with validation:

```bash
python examples/basic_example.py
```

This example shows:
- Initialization and configuration
- Steady-state calculations at multiple currents
- Dynamic simulation with current ramp
- Results analysis and validation
- Energy balance checks

### Advanced Example

Explores complex scenarios:

```bash
python examples/advanced_example.py
```

This example demonstrates:
- Step response analysis
- Load cycling behavior
- Pressure effects on performance
- Temperature control strategies

## Configuration

### Default Stack Parameters

The default configuration represents a 50-cell PEM stack:

- **Number of cells**: 50
- **Cell area**: 250 cm² (0.025 m²)
- **Current range**: 0 - 500 A
- **Temperature range**: 20 - 90 °C
- **Pressure range**: 1 - 30 bar
- **Membrane**: 180 μm thick (Nafion-like)
- **Faradaic efficiency**: 98%

### Customizing Configuration

Create a custom configuration file:

```python
from config import StackConfig

config = StackConfig()

# Modify parameters
config.n_cells = 100
config.cell_area = 0.05  # 500 cm²
config.max_current = 1000  # A
config.thermal_mass = 10000  # J/K

# Validate
config.validate()

# Use in digital twin
twin = ElectrolyserDigitalTwin(config)
```

Or load from JSON:

```python
import json
from config import StackConfig

with open('my_config.json', 'r') as f:
    config_dict = json.load(f)
    config = StackConfig.from_dict(config_dict)
```

## Assumptions and Limitations

### Assumptions

1. **Lumped parameters**: No spatial resolution within cells
2. **Uniform conditions**: Temperature and current density uniform across stack
3. **Ideal gas behavior**: For gas production calculations
4. **Single-phase flow**: No bubble dynamics modeling
5. **Perfect humidification**: Membrane always adequately hydrated
6. **Negligible degradation**: No long-term aging effects
7. **Isothermal cells**: All cells at same temperature

### Limitations

1. **Not CFD**: No computational fluid dynamics or detailed spatial resolution
2. **No multiphysics coupling**: Simplified coupling between thermal and electrochemical domains
3. **Empirical parameters**: Some parameters (Tafel slopes, etc.) are literature-based estimates
4. **No transient electrochemistry**: Electrochemical response assumed instantaneous
5. **No gas crossover**: Membrane assumed perfectly selective
6. **No OEM-specific tuning**: Generic PEM stack, not calibrated to specific hardware

### Validity Range

The model is most accurate within:
- Current density: 0.2 - 2.5 A/cm²
- Temperature: 50 - 80 °C
- Pressure: 5 - 30 bar

Outside these ranges, extrapolation may introduce errors.

## Validation

The digital twin includes built-in validation:

### Physical Consistency Checks

- Current and voltage within operational limits
- Temperature within safe range
- Water supply sufficient for electrolysis
- Energy balance closure

### Sanity Checks

```python
from simulation import validate_inputs

validation = validate_inputs(
    current_A=200,
    temperature_C=60,
    pressure_bar=10,
    config=config
)

if not validation['valid']:
    print("Warnings:", validation['warnings'])
```

### Energy Balance Verification

Every simulation result includes power balance:

```python
power_balance = outputs['thermal']
error = abs(power_balance['P_electrical'] - 
           power_balance['P_chemical'] - 
           power_balance['Q_generated'])
```

## Performance Benchmarks

Typical performance on modern hardware:

- Steady-state calculation: < 1 ms
- 100-point dynamic simulation: ~10-50 ms
- 1000-point simulation: ~100-500 ms

Memory usage: < 100 MB for typical simulations

## Use Cases

### Research and Development

- Evaluate different stack designs
- Optimize operating strategies
- Study transient behavior
- Analyze control schemes

### System Integration

- Size auxiliary components (power supply, cooling)
- Design control algorithms
- Predict system-level performance
- Interface with plant models

### Education

- Understand PEM electrolysis physics
- Explore electrochemical engineering
- Learn system modeling techniques
- Develop intuition for stack behavior

## References

### Key Publications

1. **Electrochemistry fundamentals:**
   - O'Hayre, R., et al. "Fuel Cell Fundamentals" (3rd ed., 2016)

2. **PEM electrolysis modeling:**
   - Carmo, M., et al. "A comprehensive review on PEM water electrolysis" 
     International Journal of Hydrogen Energy, 38(12), 2013

3. **Nernst equation and thermodynamics:**
   - Atrens, A., et al. "The standard hydrogen electrode and the reference potential" 
     Materials & Corrosion, 2010

4. **Tafel kinetics:**
   - Bockris, J. O'M., et al. "Modern Electrochemistry" (Vol. 2A, 2000)

5. **Membrane properties:**
   - Springer, T. E., et al. "Polymer electrolyte fuel cell model"
     Journal of the Electrochemical Society, 138(8), 1991

### Standards and Codes

- IEC 62282-3-201: Fuel cell technologies - Stationary fuel cell power systems - Performance test methods
- ISO 22734: Hydrogen generators using water electrolysis

## Contributing

This is a standalone engineering prototype. To extend or modify:

1. Models are in `models/` directory - each is self-contained
2. Add new models by inheriting from or wrapping existing classes
3. Configuration parameters in `config/stack_config.py`
4. Update documentation to reflect changes

## License

This code is provided as-is for engineering and educational purposes. 

## Contact and Support

For questions about the model physics, refer to the references section.
For code issues, check the validation functions in `simulation/utils.py`.

---

**Version**: 1.0.0  
**Last Updated**: December 2025  
**Python**: 3.8+  
**Dependencies**: numpy, scipy
