# Quick Start Guide

## Installation (5 minutes)

```bash
# Navigate to project directory
cd Hydrogen-Electrolyser-Digital-Twin

# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Install dependencies
pip install -r requirements.txt
```

## Run Examples

### Basic Example (Complete demonstration)
```bash
python examples/basic_example.py
```

Shows:
- Steady-state analysis at multiple currents
- Dynamic simulation with current ramp
- Efficiency tracking
- Validation checks

### Advanced Example (Multiple scenarios)
```bash
python examples/advanced_example.py
```

Demonstrates:
- Step response analysis
- Load cycling behavior
- Pressure effects
- Temperature control

### Command-Line Interface

**Steady-state analysis:**
```bash
python api/cli.py steady-state --current 200 --temperature 60 --pressure 10
```

**Dynamic simulation:**
```bash
python api/cli.py dynamic --current-start 50 --current-end 300 --duration 600
```

**Export default configuration:**
```bash
python api/cli.py export-config --output config.json
```

## Python API Usage

### Minimal Example

```python
from simulation import ElectrolyserDigitalTwin

# Create digital twin
twin = ElectrolyserDigitalTwin()

# Calculate outputs at 200 A
outputs = twin.calculate_outputs(current_A=200)

# Access results
print(f"H₂ production: {outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
print(f"Stack voltage: {outputs['inputs']['voltage_V']:.2f} V")
print(f"Efficiency: {outputs['efficiency']['system_efficiency_LHV']*100:.2f} %")
```

### Dynamic Simulation

```python
from simulation import ElectrolyserDigitalTwin, generate_current_ramp
import numpy as np

# Create twin
twin = ElectrolyserDigitalTwin()

# Generate current ramp: 50 A → 300 A over 10 minutes
time, current = generate_current_ramp(0, 600, 50, 300, n_points=100)

# Run simulation
results = twin.simulate(time, current_profile=current)

# Extract time series
temperatures = np.array(results['history']['temperature'])
H2_rates = np.array(results['history']['H2_rate'])
efficiencies = np.array(results['history']['efficiency'])

# Plot or analyze results
import matplotlib.pyplot as plt  # If installed
plt.plot(time, temperatures)
plt.xlabel('Time [s]')
plt.ylabel('Temperature [°C]')
plt.show()
```

### Custom Configuration

```python
from config import StackConfig
from simulation import ElectrolyserDigitalTwin

# Create and customize configuration
config = StackConfig()
config.n_cells = 100  # 100-cell stack
config.cell_area = 0.05  # 500 cm² cells
config.max_current = 1000  # 1000 A maximum

# Create digital twin with custom config
twin = ElectrolyserDigitalTwin(config)

# Run simulation
outputs = twin.calculate_outputs(current_A=500)
```

## Key Outputs

Every calculation returns a dictionary with:

```python
outputs = {
    'inputs': {
        'current_A': ...,
        'voltage_V': ...,
        'temperature_C': ...,
        'pressure_bar': ...
    },
    'electrochemistry': {
        'V_cell': ...,              # Cell voltage [V]
        'E_rev': ...,                # Reversible voltage [V]
        'eta_act_anode': ...,        # Anode activation loss [V]
        'eta_act_cathode': ...,      # Cathode activation loss [V]
        'eta_ohm': ...,              # Ohmic loss [V]
        'eta_conc': ...              # Mass transport loss [V]
    },
    'gas_production': {
        'hydrogen': {
            'mass_rate_kg_s': ...,
            'mass_rate_kg_h': ...,
            'volumetric_rate_Nm3_h': ...,
            'energy_rate_MW_LHV': ...
        },
        'oxygen': {...},
        'water': {
            'consumption_rate_kg_s': ...
        }
    },
    'efficiency': {
        'stack_efficiency': ...,                    # E_rev / V_cell
        'system_efficiency_LHV': ...,               # H₂ energy / electrical power
        'specific_energy_consumption_kWh_kg': ...   # kWh per kg H₂
    },
    'power': {
        'electrical_power_kW': ...,
        'hydrogen_power_MW_LHV': ...,
        'heat_generation_kW': ...
    }
}
```

## Common Tasks

### 1. Polarization Curve
```python
from simulation import ElectrolyserDigitalTwin
import numpy as np

twin = ElectrolyserDigitalTwin()
currents = np.linspace(10, 500, 50)
voltages = []

for I in currents:
    outputs = twin.calculate_outputs(current_A=I)
    voltages.append(outputs['inputs']['voltage_V'])

# Plot I-V curve
import matplotlib.pyplot as plt
plt.plot(currents, voltages)
plt.xlabel('Current [A]')
plt.ylabel('Stack Voltage [V]')
plt.title('Polarization Curve')
plt.grid(True)
plt.show()
```

### 2. Efficiency Map
```python
from simulation import ElectrolyserDigitalTwin
import numpy as np

twin = ElectrolyserDigitalTwin()

currents = np.linspace(50, 300, 10)
temperatures = np.linspace(50, 80, 10)

efficiency_map = np.zeros((len(temperatures), len(currents)))

for i, T in enumerate(temperatures):
    for j, I in enumerate(currents):
        outputs = twin.calculate_outputs(current_A=I, temperature_C=T)
        efficiency_map[i, j] = outputs['efficiency']['system_efficiency_LHV']

# Create contour plot
import matplotlib.pyplot as plt
plt.contourf(currents, temperatures, efficiency_map * 100, levels=20)
plt.colorbar(label='Efficiency [%]')
plt.xlabel('Current [A]')
plt.ylabel('Temperature [°C]')
plt.title('Efficiency Map')
plt.show()
```

### 3. Step Response
```python
from simulation import generate_current_step

twin = ElectrolyserDigitalTwin()

# Step from 50 A to 250 A at t = 100 s
time, current = generate_current_step(
    t_total=300,
    I_initial=50,
    I_step=250,
    t_step=100,
    n_points=150
)

results = twin.simulate(time, current_profile=current)

# Analyze settling time
temperatures = np.array(results['history']['temperature'])
# ... settling time calculation
```

### 4. Load Following
```python
from simulation import generate_current_cycle

twin = ElectrolyserDigitalTwin()

# Sinusoidal load cycling
time, current = generate_current_cycle(
    t_total=600,
    I_min=100,
    I_max=300,
    period=120,  # 2-minute cycles
    n_points=300
)

results = twin.simulate(time, current_profile=current)
```

## Troubleshooting

### Import Error
```
ModuleNotFoundError: No module named 'numpy'
```
**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Virtual Environment Not Activated
If imports fail, ensure virtual environment is active:
```bash
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows
```

### Parameter Out of Range
```
ValueError: Current 600 A exceeds maximum 500 A
```
**Solution**: Either reduce input or increase limit in configuration
```python
config = StackConfig()
config.max_current = 1000
twin = ElectrolyserDigitalTwin(config)
```

### Low Efficiency Values
The default model uses conservative parameters. See `TUNING_NOTES.md` for calibration guidance.

## Next Steps

1. **Run examples**: Start with `basic_example.py`
2. **Explore parameters**: Modify `config/stack_config.py`
3. **Read documentation**: Review `README.md` for model equations
4. **Calibrate model**: Follow `TUNING_NOTES.md` for performance tuning
5. **Integrate**: Use the digital twin in your own scripts/applications

## Support

- **Model equations**: See README.md "Model Description"
- **Configuration options**: See config/stack_config.py with inline comments
- **Example usage**: See examples/ directory
- **Calibration**: See TUNING_NOTES.md

## Project Structure Reference

```
Hydrogen-Electrolyser-Digital-Twin/
├── README.md              # Complete documentation
├── QUICKSTART.md         # This file
├── TUNING_NOTES.md       # Calibration guide
├── requirements.txt      # Dependencies
├── config/               # Configuration
│   ├── constants.py      # Physical constants
│   └── stack_config.py   # Tunable parameters
├── models/               # Physics models
│   ├── electrochemistry.py
│   ├── thermal.py
│   └── gas_production.py
├── simulation/           # Simulation engine
│   ├── digital_twin.py
│   └── utils.py
├── api/                  # Interfaces
│   └── cli.py
└── examples/            # Usage examples
    ├── basic_example.py
    └── advanced_example.py
```

## Minimal Working Example

Save as `test.py`:

```python
from simulation import ElectrolyserDigitalTwin

twin = ElectrolyserDigitalTwin()
outputs = twin.calculate_outputs(current_A=200)

print(f"✓ Digital twin working!")
print(f"  Voltage: {outputs['inputs']['voltage_V']:.1f} V")
print(f"  H₂ rate: {outputs['gas_production']['hydrogen']['mass_rate_kg_h']:.4f} kg/h")
print(f"  Efficiency: {outputs['efficiency']['system_efficiency_LHV']*100:.1f} %")
```

Run:
```bash
python test.py
```

Expected output:
```
✓ Digital twin working!
  Voltage: 131.5 V
  H₂ rate: 0.0074 kg/h
  Efficiency: 0.9 %
```

---

**Ready to start?** Run `python examples/basic_example.py` to see the full capabilities!
