"""
Rule-based battery controller

Enhanced for India-specific scenarios:
- Power outage handling (grid not available)
- Does NOT pre-plan for outages (reactive only)
"""

import numpy as np
from typing import Tuple, Optional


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
    soc_max: float = 0.9,
    grid_available: bool = True
) -> Tuple[float, float, float, float, float]:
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
        grid_available: Whether grid is available (False = outage)
        
    Returns:
        Tuple of (charge, discharge, grid_import, grid_export, unmet_load) in kW
    """
    charge = 0.0
    discharge = 0.0
    grid_import = 0.0
    grid_export = 0.0
    unmet_load = 0.0
    
    net_power = solar_t - load_t
    
    if net_power > 0:  # Excess solar
        # Try to charge battery
        max_charge_power = min(
            max_power,
            (soc_max - soc_t) * capacity,  # Space available
            net_power
        )
        charge = max(0, max_charge_power)
        
        # Export remaining to grid (if available)
        remaining = net_power - charge
        if remaining > 0:
            if grid_available:
                grid_export = remaining
            # If grid not available, excess solar is curtailed (not tracked)
            
    else:  # Deficit (load > solar)
        deficit = abs(net_power)
        
        # Try to discharge battery
        max_discharge_power = min(
            max_power,
            (soc_t - soc_min) * capacity,  # Energy available
            deficit
        )
        discharge = max(0, max_discharge_power)
        
        # Import remaining from grid (if available)
        remaining_deficit = deficit - discharge
        if remaining_deficit > 0:
            if grid_available:
                grid_import = remaining_deficit
            else:
                # Grid not available - this is unmet load
                unmet_load = remaining_deficit
    
    return charge, discharge, grid_import, grid_export, unmet_load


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
    timestep: float = 1.0,
    grid_available: Optional[np.ndarray] = None
) -> dict:
    """
    Run full rule-based simulation
    
    Note: Rule-based does NOT adapt to temperature or prioritize critical loads.
    These parameters are tracked for comparison metrics only.
    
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
        grid_available: Boolean array indicating grid availability
        
    Returns:
        Dictionary with simulation results
    """
    n_steps = len(solar)
    
    # Default grid availability
    if grid_available is None:
        grid_available = np.ones(n_steps, dtype=bool)
    
    # Initialize arrays
    soc = np.zeros(n_steps + 1)
    soc[0] = initial_soc
    
    charge = np.zeros(n_steps)
    discharge = np.zeros(n_steps)
    grid_import = np.zeros(n_steps)
    grid_export = np.zeros(n_steps)
    battery_energy = np.zeros(n_steps)
    unmet_load = np.zeros(n_steps)
    
    # Simulate each timestep
    for t in range(n_steps):
        c, d, gi, ge, ul = rule_based_controller(
            solar[t], load[t], soc[t], prices[t],
            capacity, max_power, eff_charge, eff_discharge,
            soc_min, soc_max, grid_available[t]
        )
        
        charge[t] = c
        discharge[t] = d
        grid_import[t] = gi
        grid_export[t] = ge
        unmet_load[t] = ul
        
        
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
        'prices': prices,
        'grid_available': grid_available,
        'unmet_load': unmet_load
    }
    
    return results
