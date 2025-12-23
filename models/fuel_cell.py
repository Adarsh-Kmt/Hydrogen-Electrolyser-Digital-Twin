"""
Simple fuel cell model that consumes hydrogen and produces electrical power.

This model is intentionally simple for demonstration: electrical power is
calculated from the hydrogen mass flow using the LHV and an efficiency.
"""
from config import constants as const


class FuelCellModel:
    def __init__(self, efficiency=0.5, max_power_W=None):
        """Create a fuel cell model.

        Args:
            efficiency: conversion efficiency from H2 LHV to electrical power [-]
            max_power_W: optional maximum electrical power output [W]
        """
        self.efficiency = efficiency
        self.max_power_W = max_power_W

    def electrical_power_from_H2(self, mass_flow_kg_s):
        """Return electrical power [W] produced from H2 mass flow [kg/s]."""
        P = mass_flow_kg_s * const.LHV_H2 * self.efficiency
        if self.max_power_W is not None:
            return min(P, self.max_power_W)
        return P

    def hydrogen_required_for_power(self, power_W):
        """Return hydrogen mass flow [kg/s] required to supply power_W."""
        if self.efficiency <= 0:
            return 0.0
        return power_W / (const.LHV_H2 * self.efficiency)
