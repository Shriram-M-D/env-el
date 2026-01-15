"""
Model Predictive Control (MPC) for battery optimization

Enhanced for India-specific scenarios:
- Power outage handling (grid_available constraint)
- Emergency reserve (pre-charge before outages)
- Battery health optimization (healthy SoC range penalties)
"""

import numpy as np
import cvxpy as cp
from typing import Tuple, Optional, Dict


def mpc_optimize(
    solar_forecast: np.ndarray,
    load_forecast: np.ndarray,
    soc_init: float,
    prices: np.ndarray,
    capacity: float = 10.0,
    max_power: float = 5.0,
    eff_charge: float = 0.95,
    eff_discharge: float = 0.95,
    soc_min: float = 0.1,
    soc_max: float = 0.9,
    timestep: float = 1.0,
    degradation_cost: float = 0.001,
    horizon: Optional[int] = None,
    grid_available: Optional[np.ndarray] = None,
    emergency_reserve_soc: float = 0.0,
    battery_health_mode: bool = False,
    soc_healthy_min: float = 0.2,
    soc_healthy_max: float = 0.8
) -> Tuple[float, float, Dict]:
    """
    MPC optimization for battery control with India-specific enhancements
    
    Args:
        solar_forecast: Forecasted solar generation (kW)
        load_forecast: Forecasted load demand (kW)
        soc_init: Initial state of charge
        prices: Grid prices ($/kWh)
        capacity: Battery capacity (kWh)
        max_power: Maximum charge/discharge power (kW)
        eff_charge: Charging efficiency
        eff_discharge: Discharging efficiency
        soc_min: Minimum SOC (hard limit)
        soc_max: Maximum SOC (hard limit)
        timestep: Time step in hours
        degradation_cost: Battery degradation cost per cycle ($/cycle)
        horizon: Optimization horizon (if None, use full forecast)
        grid_available: Boolean array indicating grid availability (True = on)
        emergency_reserve_soc: Minimum SOC to maintain before outages
        battery_health_mode: If True, add penalties for unhealthy SoC ranges
        soc_healthy_min: Lower bound of healthy SoC range (soft constraint)
        soc_healthy_max: Upper bound of healthy SoC range (soft constraint)
        
    Returns:
        Tuple of (optimal_charge, optimal_discharge, optimization_info)
    """
    if horizon is None:
        horizon = len(solar_forecast)
    else:
        horizon = min(horizon, len(solar_forecast))
    
    T = horizon
    
    # Default grid availability: always available
    if grid_available is None:
        grid_available = np.ones(T, dtype=bool)
    else:
        grid_available = grid_available[:T]
    
    # Variables
    charge = cp.Variable(T, nonneg=True)
    discharge = cp.Variable(T, nonneg=True)
    soc = cp.Variable(T + 1)
    grid_import = cp.Variable(T, nonneg=True)
    grid_export = cp.Variable(T, nonneg=True)
    
    # Slack variables for unmet load during outages (infeasibility prevention)
    unmet_load = cp.Variable(T, nonneg=True)
    
    # Objective components
    # 1. Grid cost
    cost_import = cp.sum(cp.multiply(prices[:T], grid_import * timestep))
    revenue_export = cp.sum(cp.multiply(prices[:T] * 0.7, grid_export * timestep))
    
    # 2. Battery degradation cost
    degradation = degradation_cost * cp.sum(charge + discharge) * timestep / capacity
    
    # 3. Unmet load penalty (very high to avoid unless necessary)
    unmet_load_penalty = 10.0 * cp.sum(unmet_load)
    
    # 4. Battery health penalties (soft constraints)
    health_penalty = 0
    if battery_health_mode:
        # Penalty for SOC below healthy minimum (deep discharge)
        soc_below_healthy = cp.Variable(T + 1, nonneg=True)
        # Penalty for SOC above healthy maximum (high SoC stress)
        soc_above_healthy = cp.Variable(T + 1, nonneg=True)
        
        health_penalty = 0.05 * (cp.sum(soc_below_healthy) + cp.sum(soc_above_healthy))
    
    objective = cp.Minimize(
        cost_import - revenue_export + degradation + unmet_load_penalty + health_penalty
    )
    
    # Constraints
    constraints = []
    
    # Initial SOC
    constraints.append(soc[0] == soc_init)
    
    # SOC dynamics
    for t in range(T):
        energy_in = charge[t] * eff_charge * timestep
        energy_out = discharge[t] / eff_discharge * timestep
        constraints.append(soc[t + 1] == soc[t] + (energy_in - energy_out) / capacity)
    
    # SOC hard limits
    constraints.append(soc >= soc_min)
    constraints.append(soc <= soc_max)
    
    constraints.append(charge <= max_power)
    constraints.append(discharge <= max_power)
    
    # Energy balance with grid availability and unmet load
    for t in range(T):
        if grid_available[t]:
            # Grid is available - normal energy balance
            constraints.append(
                solar_forecast[t] + discharge[t] + grid_import[t] == 
                load_forecast[t] + charge[t] + grid_export[t]
            )
            constraints.append(unmet_load[t] == 0)
        else:
            # Grid is NOT available (outage) - no grid import/export
            constraints.append(grid_import[t] == 0)
            constraints.append(grid_export[t] == 0)
            # Energy balance with possible unmet load
            constraints.append(
                solar_forecast[t] + discharge[t] + unmet_load[t] == 
                load_forecast[t] + charge[t]
            )
    
    # Emergency reserve constraint: ensure adequate SOC before outages
    if emergency_reserve_soc > 0:
        for t in range(T):
            if not grid_available[t]:
                # During outage, SOC should be at least the emergency reserve
                # (applied to the SOC at the START of the outage hour)
                constraints.append(soc[t] >= emergency_reserve_soc)
    
    # Battery health soft constraints
    if battery_health_mode:
        for t in range(T + 1):
            # soc_below_healthy >= soc_healthy_min - soc (how much below healthy min)
            constraints.append(soc_below_healthy[t] >= soc_healthy_min - soc[t])
            # soc_above_healthy >= soc - soc_healthy_max (how much above healthy max)
            constraints.append(soc_above_healthy[t] >= soc[t] - soc_healthy_max)
    
    # Solve
    problem = cp.Problem(objective, constraints)
    
    try:
        # Try available solvers in order of preference
        problem.solve(solver=cp.OSQP, verbose=False)
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            try:
                problem.solve(solver=cp.SCS, verbose=False, max_iters=2500)
            except:
                pass
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            try:
                problem.solve(solver=cp.CLARABEL, verbose=False)
            except:
                pass
        
        if problem.status in ["optimal", "optimal_inaccurate"]:
            optimal_charge = float(charge.value[0]) if charge.value is not None else 0.0
            optimal_discharge = float(discharge.value[0]) if discharge.value is not None else 0.0
            
            info = {
                'status': problem.status,
                'optimal_value': problem.value,
                'charge_schedule': charge.value,
                'discharge_schedule': discharge.value,
                'soc_schedule': soc.value,
                'grid_import_schedule': grid_import.value,
                'grid_export_schedule': grid_export.value,
                'unmet_load_schedule': unmet_load.value if unmet_load.value is not None else np.zeros(T)
            }
            
            return optimal_charge, optimal_discharge, info
        else:
            info = {
                'status': problem.status,
                'optimal_value': None,
                'error': 'Optimization failed'
            }
            return 0.0, 0.0, info
            
    except Exception as e:
        info = {
            'status': 'error',
            'optimal_value': None,
            'error': str(e)
        }
        return 0.0, 0.0, info


def simulate_mpc(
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
    degradation_cost: float = 0.01,
    horizon: int = 12,
    grid_available: Optional[np.ndarray] = None,
    emergency_reserve_soc: float = 0.0,
    battery_health_mode: bool = False,
    soc_healthy_min: float = 0.2,
    soc_healthy_max: float = 0.8
) -> dict:
    """
    Run full MPC simulation with rolling horizon
    
    Enhanced for India-specific scenarios with outage handling, battery health.
    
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
        degradation_cost: Battery degradation cost
        horizon: MPC optimization horizon
        grid_available: Boolean array indicating grid availability
        emergency_reserve_soc: Minimum SOC before outages
        battery_health_mode: Enable battery health optimization
        soc_healthy_min: Healthy SoC lower bound
        soc_healthy_max: Healthy SoC upper bound
        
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
    optimization_status = []
    

    
    # Rolling horizon MPC
    for t in range(n_steps):
        # Get forecast window
        t_end = min(t + horizon, n_steps)
        solar_fc = solar[t:t_end]
        load_fc = load[t:t_end]
        prices_fc = prices[t:t_end]
        grid_fc = grid_available[t:t_end]
        
        # Solve MPC with India-specific parameters
        c, d, info = mpc_optimize(
            solar_fc, load_fc, soc[t], prices_fc,
            capacity, max_power, eff_charge, eff_discharge,
            soc_min, soc_max, timestep, degradation_cost, horizon,
            grid_available=grid_fc,
            emergency_reserve_soc=emergency_reserve_soc,
            battery_health_mode=battery_health_mode,
            soc_healthy_min=soc_healthy_min,
            soc_healthy_max=soc_healthy_max
        )
        
        charge[t] = c
        discharge[t] = d
        optimization_status.append(info.get('status', 'unknown'))
        
        
        # Calculate grid flows based on actual grid availability
        net_battery = charge[t] - discharge[t]
        net_power = solar[t] - load[t] - net_battery
        
        if grid_available[t]:
            # Grid is available
            if net_power > 0:
                grid_export[t] = net_power
                grid_import[t] = 0
            else:
                grid_import[t] = abs(net_power)
                grid_export[t] = 0
            unmet_load[t] = 0
        else:
            # Grid is NOT available (outage)
            grid_import[t] = 0
            grid_export[t] = 0
            # Check if we can meet load with solar + battery
            available_power = solar[t] + discharge[t]
            required_power = load[t] + charge[t]
            if available_power < required_power:
                unmet_load[t] = required_power - available_power
        
        # Update SOC
        energy_in = charge[t] * eff_charge * timestep
        energy_out = discharge[t] / eff_discharge * timestep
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
        'unmet_load': unmet_load,
        'optimization_status': optimization_status
    }
    
    return results
