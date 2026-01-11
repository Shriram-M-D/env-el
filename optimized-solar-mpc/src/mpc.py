"""
Model Predictive Control (MPC) for battery optimization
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
    horizon: Optional[int] = None
) -> Tuple[float, float, Dict]:
    """
    MPC optimization for battery control
    
    Args:
        solar_forecast: Forecasted solar generation (kW)
        load_forecast: Forecasted load demand (kW)
        soc_init: Initial state of charge
        prices: Grid prices ($/kWh)
        capacity: Battery capacity (kWh)
        max_power: Maximum charge/discharge power (kW)
        eff_charge: Charging efficiency
        eff_discharge: Discharging efficiency
        soc_min: Minimum SOC
        soc_max: Maximum SOC
        timestep: Time step in hours
        degradation_cost: Battery degradation cost per cycle ($/cycle)
        horizon: Optimization horizon (if None, use full forecast)
        
    Returns:
        Tuple of (optimal_charge, optimal_discharge, optimization_info)
    """
    if horizon is None:
        horizon = len(solar_forecast)
    else:
        horizon = min(horizon, len(solar_forecast))
    
    T = horizon
    
    # Variables
    charge = cp.Variable(T, nonneg=True)
    discharge = cp.Variable(T, nonneg=True)
    soc = cp.Variable(T + 1)
    grid_import = cp.Variable(T, nonneg=True)
    grid_export = cp.Variable(T, nonneg=True)
    
    # Objective: minimize cost + degradation
    cost_import = cp.sum(cp.multiply(prices[:T], grid_import * timestep))
    revenue_export = cp.sum(cp.multiply(prices[:T] * 0.7, grid_export * timestep))  # Export at 70% of import price
    
    # Battery degradation cost (very low to encourage utilization)
    degradation = degradation_cost * cp.sum(charge + discharge) * timestep / capacity
    
    objective = cp.Minimize(cost_import - revenue_export + degradation)
    
    # Constraints
    constraints = []
    
    # Initial SOC
    constraints.append(soc[0] == soc_init)
    
    # SOC dynamics
    for t in range(T):
        energy_in = charge[t] * eff_charge * timestep
        energy_out = discharge[t] / eff_discharge * timestep
        constraints.append(soc[t + 1] == soc[t] + (energy_in - energy_out) / capacity)
    
    # SOC limits
    constraints.append(soc >= soc_min)
    constraints.append(soc <= soc_max)
    
    # Power limits
    constraints.append(charge <= max_power)
    constraints.append(discharge <= max_power)
    
    # Energy balance
    for t in range(T):
        constraints.append(
            solar_forecast[t] + discharge[t] + grid_import[t] == 
            load_forecast[t] + charge[t] + grid_export[t]
        )
    
    # Solve
    problem = cp.Problem(objective, constraints)
    
    try:
        # Try available solvers in order of preference
        problem.solve(solver=cp.OSQP, verbose=False)
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            # Fallback to SCS
            try:
                problem.solve(solver=cp.SCS, verbose=False, max_iters=2500)
            except:
                pass
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            # Fallback to CLARABEL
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
                'grid_export_schedule': grid_export.value
            }
            
            return optimal_charge, optimal_discharge, info
        else:
            # Optimization failed - return zero control
            info = {
                'status': problem.status,
                'optimal_value': None,
                'error': 'Optimization failed'
            }
            return 0.0, 0.0, info
            
    except Exception as e:
        # Solver error - return zero control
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
    horizon: int = 12
) -> dict:
    """
    Run full MPC simulation with rolling horizon
    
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
    optimization_status = []
    
    # Rolling horizon MPC
    for t in range(n_steps):
        # Get forecast window
        t_end = min(t + horizon, n_steps)
        solar_fc = solar[t:t_end]
        load_fc = load[t:t_end]
        prices_fc = prices[t:t_end]
        
        # Solve MPC
        c, d, info = mpc_optimize(
            solar_fc, load_fc, soc[t], prices_fc,
            capacity, max_power, eff_charge, eff_discharge,
            soc_min, soc_max, timestep, degradation_cost, horizon
        )
        
        charge[t] = c
        discharge[t] = d
        optimization_status.append(info.get('status', 'unknown'))
        
        # Calculate grid flows from energy balance
        net_battery = charge[t] - discharge[t]
        net_power = solar[t] - load[t] - net_battery
        
        if net_power > 0:
            grid_export[t] = net_power
            grid_import[t] = 0
        else:
            grid_import[t] = abs(net_power)
            grid_export[t] = 0
        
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
        'optimization_status': optimization_status
    }
    
    return results
