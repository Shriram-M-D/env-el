"""
Metrics calculation for battery simulation results
"""

import numpy as np
from typing import Dict


def compute_metrics(
    results: dict,
    timestep: float = 1.0,
    capacity: float = 10.0
) -> Dict[str, float]:
    """
    Compute performance metrics from simulation results
    
    Args:
        results: Dictionary with simulation results
        timestep: Time step in hours
        capacity: Battery capacity (kWh)
        
    Returns:
        Dictionary of metrics
    """
    solar = results['solar']
    load = results['load']
    charge = results['charge']
    discharge = results['discharge']
    grid_import = results['grid_import']
    grid_export = results['grid_export']
    soc = results['soc']
    prices = results['prices']
    
    # Total energies (kWh)
    total_solar = np.sum(solar) * timestep
    total_load = np.sum(load) * timestep
    total_charge = np.sum(charge) * timestep
    total_discharge = np.sum(discharge) * timestep
    total_grid_import = np.sum(grid_import) * timestep
    total_grid_export = np.sum(grid_export) * timestep
    
    # Solar utilization: (solar used for battery + load) / total solar * 100
    solar_to_battery = total_charge
    solar_to_load = total_solar - solar_to_battery - total_grid_export
    solar_utilization = (solar_to_battery + solar_to_load) / total_solar * 100 if total_solar > 0 else 0
    
    # Grid dependence: grid import / total load * 100
    grid_dependence = total_grid_import / total_load * 100 if total_load > 0 else 0
    
    # Self-sufficiency: (load - grid import) / load * 100
    self_sufficiency = (total_load - total_grid_import) / total_load * 100 if total_load > 0 else 0
    
    # Battery cycles: sum of absolute SOC changes / 2
    soc_changes = np.abs(np.diff(soc))
    battery_cycles = np.sum(soc_changes) / 2
    
    # Costs ($)
    cost_import = np.sum(grid_import * prices * timestep)
    revenue_export = np.sum(grid_export * prices * 0.5 * timestep)  # Export at 50% price
    net_cost = cost_import - revenue_export
    
    # Battery efficiency
    battery_efficiency = total_discharge / total_charge * 100 if total_charge > 0 else 0
    
    # Peak metrics
    peak_solar = np.max(solar)
    peak_load = np.max(load)
    peak_grid_import = np.max(grid_import)
    
    # Average SOC
    avg_soc = np.mean(soc) * 100
    min_soc = np.min(soc) * 100
    max_soc = np.max(soc) * 100
    
    metrics = {
        # Energy totals
        'total_solar_kwh': round(total_solar, 2),
        'total_load_kwh': round(total_load, 2),
        'total_charge_kwh': round(total_charge, 2),
        'total_discharge_kwh': round(total_discharge, 2),
        'total_grid_import_kwh': round(total_grid_import, 2),
        'total_grid_export_kwh': round(total_grid_export, 2),
        
        # Performance metrics
        'solar_utilization_pct': round(solar_utilization, 2),
        'grid_dependence_pct': round(grid_dependence, 2),
        'self_sufficiency_pct': round(self_sufficiency, 2),
        'battery_efficiency_pct': round(battery_efficiency, 2),
        
        # Battery metrics
        'battery_cycles': round(battery_cycles, 3),
        'avg_soc_pct': round(avg_soc, 2),
        'min_soc_pct': round(min_soc, 2),
        'max_soc_pct': round(max_soc, 2),
        
        # Cost metrics
        'cost_import_usd': round(cost_import, 2),
        'revenue_export_usd': round(revenue_export, 2),
        'net_cost_usd': round(net_cost, 2),
        
        # Peak metrics
        'peak_solar_kw': round(peak_solar, 2),
        'peak_load_kw': round(peak_load, 2),
        'peak_grid_import_kw': round(peak_grid_import, 2),
    }
    
    return metrics


def compare_metrics(
    rule_metrics: Dict[str, float],
    mpc_metrics: Dict[str, float]
) -> Dict[str, Dict]:
    """
    Compare metrics between rule-based and MPC approaches
    
    Args:
        rule_metrics: Metrics from rule-based control
        mpc_metrics: Metrics from MPC control
        
    Returns:
        Dictionary with comparison results
    """
    comparison = {}
    
    # Calculate improvements (negative means MPC is better for costs)
    for key in rule_metrics.keys():
        rule_val = rule_metrics[key]
        mpc_val = mpc_metrics[key]
        
        # Calculate difference and percentage change
        diff = mpc_val - rule_val
        
        # For costs, negative diff is improvement
        # For efficiency metrics, positive diff is improvement
        if 'cost' in key.lower() or 'dependence' in key.lower():
            pct_change = -(diff / rule_val * 100) if rule_val != 0 else 0
            improvement = diff < 0
        else:
            pct_change = (diff / rule_val * 100) if rule_val != 0 else 0
            improvement = diff > 0
        
        comparison[key] = {
            'rule_based': rule_val,
            'mpc': mpc_val,
            'difference': round(diff, 2),
            'pct_change': round(pct_change, 2),
            'improvement': improvement
        }
    
    # Calculate overall cost savings
    cost_savings = rule_metrics['net_cost_usd'] - mpc_metrics['net_cost_usd']
    cost_savings_pct = (cost_savings / rule_metrics['net_cost_usd'] * 100) if rule_metrics['net_cost_usd'] != 0 else 0
    
    comparison['summary'] = {
        'cost_savings_usd': round(cost_savings, 2),
        'cost_savings_pct': round(cost_savings_pct, 2),
        'mpc_better': cost_savings > 0
    }
    
    return comparison


def calculate_kpis(metrics: Dict[str, float]) -> Dict[str, str]:
    """
    Calculate key performance indicators for dashboard display
    
    Args:
        metrics: Metrics dictionary
        
    Returns:
        Dictionary of formatted KPI strings
    """
    kpis = {
        'Solar Utilization': f"{metrics['solar_utilization_pct']:.1f}%",
        'Grid Dependence': f"{metrics['grid_dependence_pct']:.1f}%",
        'Self-Sufficiency': f"{metrics['self_sufficiency_pct']:.1f}%",
        'Battery Cycles': f"{metrics['battery_cycles']:.2f}",
        'Net Cost': f"${metrics['net_cost_usd']:.2f}",
        'Battery Efficiency': f"{metrics['battery_efficiency_pct']:.1f}%",
    }
    
    return kpis
