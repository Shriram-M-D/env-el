"""
Rule-based battery controller
"""

import numpy as np
from typing import Tuple


def rule_based_controller(
    solar_t: float,
    load_t: float,
    soc_t: float,
    price_t: float,
    capacity: float = 10.0,
    max_power: float = 5.0,
    eff_charge: float = 0.95,
    eff_discharge: float = 0.95,
    soc_min: float = 0.1,
    soc_max: float = 0.9
) -> Tuple[float, float, float, float]:
    """
    Rule-based battery control logic
    
    Args:
        solar_t: Solar generation at time t (kW)
        load_t: Load demand at time t (kW)
        soc_t: Current state of charge (0-1)
        price_t: Current grid price ($/kWh)
        capacity: Battery capacity (kWh)
        max_power: Maximum charge/discharge power (kW)
        eff_charge: Charging efficiency (0-1)
        eff_discharge: Discharging efficiency (0-1)
        soc_min: Minimum SOC (0-1)
        soc_max: Maximum SOC (0-1)
        
    Returns:
        Tuple of (charge, discharge, grid_import, grid_export) in kW
    """
    charge = 0.0
    discharge = 0.0
    grid_import = 0.0
    grid_export = 0.0
    
    net_power = solar_t - load_t
    
    if net_power > 0:  # Excess solar
        # Try to charge battery
        max_charge_power = min(
            max_power,
            (soc_max - soc_t) * capacity,  # Space available
            net_power
        )
        charge = max(0, max_charge_power)
        
        # Export remaining to grid
        remaining = net_power - charge
        if remaining > 0:
            grid_export = remaining
            
    else:  # Deficit (load > solar)
        deficit = abs(net_power)
        
        # Try to discharge battery
        max_discharge_power = min(
            max_power,
            (soc_t - soc_min) * capacity,  # Energy available
            deficit
        )
        discharge = max(0, max_discharge_power)
        
        # Import remaining from grid
        remaining_deficit = deficit - discharge
        if remaining_deficit > 0:
            grid_import = remaining_deficit
    
    return charge, discharge, grid_import, grid_export


def simulate_rule_based(
    solar: np.ndarray,
    load: np.ndarray,
    prices: np.ndarray,
    capacity: float = 10.0,
    max_power: float = 5.0,
    eff_charge: float = 0.95,
    eff_discharge: float = 0.95,
    initial_soc: float = 0.5,
    soc_min: float = 0.1,
    soc_max: float = 0.9,
    timestep: float = 1.0
) -> dict:
    """
    Run full rule-based simulation
    
    Args:
        solar: Array of solar generation (kW)
        load: Array of load demand (kW)
        prices: Array of grid prices ($/kWh)
        capacity: Battery capacity (kWh)
        max_power: Maximum charge/discharge power (kW)
        eff_charge: Charging efficiency
        eff_discharge: Discharging efficiency
        initial_soc: Initial state of charge
        soc_min: Minimum SOC
        soc_max: Maximum SOC
        timestep: Time step in hours
        
    Returns:
        Dictionary with simulation results
    """
    n_steps = len(solar)
    
    # Initialize arrays
    soc = np.zeros(n_steps + 1)
    soc[0] = initial_soc
    
    charge = np.zeros(n_steps)
    discharge = np.zeros(n_steps)
    grid_import = np.zeros(n_steps)
    grid_export = np.zeros(n_steps)
    battery_energy = np.zeros(n_steps)
    
    # Simulate each timestep
    for t in range(n_steps):
        c, d, gi, ge = rule_based_controller(
            solar[t], load[t], soc[t], prices[t],
            capacity, max_power, eff_charge, eff_discharge,
            soc_min, soc_max
        )
        
        charge[t] = c
        discharge[t] = d
        grid_import[t] = gi
        grid_export[t] = ge
        
        # Update SOC
        energy_in = c * eff_charge * timestep
        energy_out = d / eff_discharge * timestep
        battery_energy[t] = energy_in - energy_out
        
        soc[t + 1] = soc[t] + (energy_in - energy_out) / capacity
        soc[t + 1] = np.clip(soc[t + 1], soc_min, soc_max)
    
    results = {
        'soc': soc,
        'charge': charge,
        'discharge': discharge,
        'grid_import': grid_import,
        'grid_export': grid_export,
        'battery_energy': battery_energy,
        'solar': solar,
        'load': load,
        'prices': prices
    }
    
    return results
