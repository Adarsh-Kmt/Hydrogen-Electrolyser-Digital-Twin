"""
Simple battery model: stores energy (kWh), supports charge/discharge with limits.
"""
class BatteryModel:
    def __init__(self, capacity_kWh=5.0, soc_init=0.5, max_charge_kW=10.0, max_discharge_kW=10.0, eff_roundtrip=0.95):
        self.capacity_kWh = capacity_kWh
        self.soc = max(0.0, min(1.0, soc_init))
        self.max_charge_kW = max_charge_kW
        self.max_discharge_kW = max_discharge_kW
        self.eff_roundtrip = eff_roundtrip

    @property
    def energy_kWh(self):
        return self.soc * self.capacity_kWh

    def charge(self, power_W, dt_s):
        """Charge battery with power_W > 0 (W) for dt_s seconds. Returns actual charged power (W)."""
        if power_W <= 0:
            return 0.0
        max_p = self.max_charge_kW * 1000.0
        p = min(power_W, max_p)
        # Convert W*s to kWh: 1 kWh = 3.6e6 J, so p*dt (W*s) / 3.6e6 -> kWh
        e_added_kWh = p * dt_s / 3600000.0 * self.eff_roundtrip
        e_available = self.capacity_kWh - self.energy_kWh
        e_added_kWh = min(e_added_kWh, e_available)
        self.soc += e_added_kWh / self.capacity_kWh if self.capacity_kWh > 0 else 0
        return p if e_added_kWh > 0 else 0.0

    def discharge(self, power_W, dt_s):
        """Discharge battery supplying up to power_W > 0 (W) for dt_s seconds. Returns actual delivered power (W)."""
        if power_W <= 0:
            return 0.0
        max_p = self.max_discharge_kW * 1000.0
        p = min(power_W, max_p)
        # Energy needed from battery in kWh (account for roundtrip efficiency)
        e_needed_kWh = p * dt_s / 3600000.0 / self.eff_roundtrip
        e_available_kWh = self.energy_kWh
        e_used_kWh = min(e_needed_kWh, e_available_kWh)
        # Convert used kWh back to W over dt: power = (e_used_kWh * 3.6e6 J) / dt_s
        power_delivered = e_used_kWh * 3600000.0 / dt_s * self.eff_roundtrip if dt_s > 0 else 0.0
        if self.capacity_kWh > 0:
            self.soc -= e_used_kWh / self.capacity_kWh
        return power_delivered
