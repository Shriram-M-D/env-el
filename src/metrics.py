"""
Metrics calculation for battery simulation results

Enhanced for India-specific scenarios:
- Outage resilience metrics (unmet load, outage survival)
- Battery health metrics (deep discharge events, estimated degradation)
"""

import numpy as np
from typing import Dict


def compute_metrics(
    results: dict,
    timestep: float = 1.0,
    capacity: float = 10.0,
    soc_healthy_min: float = 0.2,
    soc_healthy_max: float = 0.8
) -> Dict[str, float]:
    """
    Compute performance metrics from simulation results
    
    Args:
        results: Dictionary with simulation results
        timestep: Time step in hours
        capacity: Battery capacity (kWh)
        soc_healthy_min: Lower bound of healthy SoC range
        soc_healthy_max: Upper bound of healthy SoC range
        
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
    
    # Get optional India-specific arrays
    grid_available = results.get('grid_available', np.ones(len(solar), dtype=bool))
    unmet_load = results.get('unmet_load', np.zeros(len(solar)))
    
    # Total energies (kWh)
    total_solar = np.sum(solar) * timestep
    total_load = np.sum(load) * timestep
    total_charge = np.sum(charge) * timestep
    total_discharge = np.sum(discharge) * timestep
    total_grid_import = np.sum(grid_import) * timestep
    total_grid_export = np.sum(grid_export) * timestep
    total_unmet_load = np.sum(unmet_load) * timestep
    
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
    
    # ========== INDIA-SPECIFIC METRICS ==========
    
    # Outage resilience metrics
    outage_hours = np.sum(~grid_available)
    if outage_hours > 0:
        # Calculate outage survival rate (% of outage hours with full load met)
        outage_mask = ~grid_available
        unmet_during_outage = unmet_load[outage_mask]
        load_during_outage = load[outage_mask]
        
        # Hours where load was fully met during outage
        fully_met_hours = np.sum(unmet_during_outage == 0)
        outage_survival_pct = (fully_met_hours / outage_hours) * 100
        
        # Average load coverage during outages
        total_load_outage = np.sum(load_during_outage) * timestep
        total_unmet_outage = np.sum(unmet_during_outage) * timestep
        load_coverage_pct = ((total_load_outage - total_unmet_outage) / total_load_outage * 100) if total_load_outage > 0 else 100
    else:
        outage_survival_pct = 100.0
        load_coverage_pct = 100.0
    
    # Battery health metrics
    # Count deep discharge events (SOC went below healthy minimum)
    deep_discharge_events = 0
    in_deep_discharge = False
    for s in soc:
        if s < soc_healthy_min and not in_deep_discharge:
            deep_discharge_events += 1
            in_deep_discharge = True
        elif s >= soc_healthy_min:
            in_deep_discharge = False
    
    # Count high SoC events (SOC stayed above healthy maximum)
    high_soc_events = 0
    in_high_soc = False
    for s in soc:
        if s > soc_healthy_max and not in_high_soc:
            high_soc_events += 1
            in_high_soc = True
        elif s <= soc_healthy_max:
            in_high_soc = False
    
    # Time spent in healthy SoC range
    healthy_hours = np.sum((soc >= soc_healthy_min) & (soc <= soc_healthy_max))
    healthy_time_pct = (healthy_hours / len(soc)) * 100
    
    # Estimated battery degradation (simplified model)
    # Based on cycle count and depth of discharge
    # Assumes Li-ion: ~80% degradation after 500 full cycles at 100% DoD
    # Degradation is less for partial cycles
    avg_dod = np.mean(soc_changes) if len(soc_changes) > 0 else 0
    equivalent_full_cycles = battery_cycles * avg_dod  # Adjust for partial cycles
    estimated_degradation_pct = (equivalent_full_cycles / 500) * 20  # 20% degradation per 500 cycles
    
    # ========== ADDITIONAL REAL-WORLD METRICS ==========
    
    # 1. Peak Demand Reduction (important for demand charges in commercial settings)
    # Lower peak grid import = lower demand charges
    peak_grid_import = np.max(grid_import)
    
    # 2. Charge/Discharge Smoothness (fewer abrupt changes = less inverter stress)
    # Calculate standard deviation of power changes
    charge_changes = np.abs(np.diff(charge))
    discharge_changes = np.abs(np.diff(discharge))
    smoothness_score = 100 - min(100, (np.std(charge_changes) + np.std(discharge_changes)) * 10)
    
    # 3. Carbon Footprint (solar utilization directly reduces emissions)
    # India grid emission factor: ~0.82 kg CO2/kWh (2023-24)
    grid_emission_factor = 0.82  # kg CO2 per kWh
    carbon_from_grid = total_grid_import * grid_emission_factor
    carbon_avoided = (total_load - total_grid_import) * grid_emission_factor  # Load met by solar/battery
    
    # 4. SoC Volatility (lower = more stable operation)
    soc_volatility = np.std(soc) * 100  # Standard deviation as percentage
    
    # 5. Average Power Exchange Rate (lower = gentler on battery and inverter)
    avg_power_rate = (np.mean(charge) + np.mean(discharge)) / 2
    
    metrics = {
        # Energy totals
        'total_solar_kwh': round(total_solar, 2),
        'total_load_kwh': round(total_load, 2),
        'total_charge_kwh': round(total_charge, 2),
        'total_discharge_kwh': round(total_discharge, 2),
        'total_grid_import_kwh': round(total_grid_import, 2),
        'total_grid_export_kwh': round(total_grid_export, 2),
        'total_unmet_load_kwh': round(total_unmet_load, 2),
        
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
        
        # India-specific: Outage resilience
        'outage_hours': int(outage_hours),
        'outage_survival_pct': round(outage_survival_pct, 1),
        'load_coverage_pct': round(load_coverage_pct, 1),
        
        # India-specific: Battery health
        'deep_discharge_events': deep_discharge_events,
        'high_soc_events': high_soc_events,
        'healthy_time_pct': round(healthy_time_pct, 1),
        'equivalent_full_cycles': round(equivalent_full_cycles, 3),
        'estimated_degradation_pct': round(estimated_degradation_pct, 3),
        
        # Additional real-world metrics
        'smoothness_score': round(smoothness_score, 1),
        'carbon_from_grid_kg': round(carbon_from_grid, 2),
        'carbon_avoided_kg': round(carbon_avoided, 2),
        'soc_volatility': round(soc_volatility, 2),
        'avg_power_rate_kw': round(avg_power_rate, 2),
        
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
        if key not in mpc_metrics:
            continue
            
        rule_val = rule_metrics[key]
        mpc_val = mpc_metrics[key]
        
        # Calculate difference and percentage change
        diff = mpc_val - rule_val
        
        # For costs/degradation/events, negative diff is improvement
        # For efficiency/survival metrics, positive diff is improvement
        cost_like = 'cost' in key.lower() or 'dependence' in key.lower() or 'degradation' in key.lower() or 'events' in key.lower() or 'unmet' in key.lower()
        
        if cost_like:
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
    
    # Calculate outage survival improvement (if applicable)
    outage_improvement = mpc_metrics.get('outage_survival_pct', 100) - rule_metrics.get('outage_survival_pct', 100)
    
    # Calculate battery health improvement
    degradation_reduction = rule_metrics.get('estimated_degradation_pct', 0) - mpc_metrics.get('estimated_degradation_pct', 0)
    
    comparison['summary'] = {
        'cost_savings_usd': round(cost_savings, 2),
        'cost_savings_pct': round(cost_savings_pct, 2),
        'mpc_better': cost_savings > 0,
        'outage_survival_improvement_pct': round(outage_improvement, 1),
        'degradation_reduction_pct': round(degradation_reduction, 3),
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
    
    # Add India-specific KPIs if available
    if 'outage_survival_pct' in metrics and metrics.get('outage_hours', 0) > 0:
        kpis['Outage Survival'] = f"{metrics['outage_survival_pct']:.1f}%"
    
    if 'healthy_time_pct' in metrics:
        kpis['Battery Health Time'] = f"{metrics['healthy_time_pct']:.1f}%"
    
    return kpis


def calculate_roi_metrics(
    rule_metrics: Dict[str, float],
    mpc_metrics: Dict[str, float],
    simulation_days: int = 7,
    battery_cost_inr: float = 60000,
    battery_warranty_cycles: int = 4000,
    electricity_rate_inr: float = 6.50,
    usd_to_inr: float = 84.0
) -> Dict[str, float]:
    """
    Calculate comprehensive ROI metrics comparing MPC vs Rule-Based control.
    
    This demonstrates the financial benefits of MPC over battery lifetime.
    
    Args:
        rule_metrics: Metrics from rule-based simulation
        mpc_metrics: Metrics from MPC simulation
        simulation_days: Number of days in simulation
        battery_cost_inr: Battery cost in INR
        battery_warranty_cycles: Battery warranty cycles (typically 4000 for Li-ion)
        electricity_rate_inr: Electricity rate in INR/kWh
        usd_to_inr: USD to INR exchange rate
        
    Returns:
        Dictionary with ROI comparison metrics
    """
    # Convert USD costs to INR
    rule_cost_inr = rule_metrics['net_cost_usd'] * usd_to_inr
    mpc_cost_inr = mpc_metrics['net_cost_usd'] * usd_to_inr
    
    # Daily savings
    daily_savings_inr = (rule_cost_inr - mpc_cost_inr) / simulation_days
    
    # Annual projections
    annual_savings_inr = daily_savings_inr * 365
    
    # Battery cycles comparison
    rule_cycles = rule_metrics['battery_cycles']
    mpc_cycles = mpc_metrics['battery_cycles']
    cycles_saved_per_period = rule_cycles - mpc_cycles
    
    # Daily cycles
    rule_daily_cycles = rule_cycles / simulation_days
    mpc_daily_cycles = mpc_cycles / simulation_days
    
    # === BATTERY LIFE CALCULATION (Enhanced) ===
    # Battery degradation is NOT just about cycle count, but also:
    # 1. Depth of Discharge (DoD) - deeper cycles wear battery faster
    # 2. Time spent outside healthy SoC range (20-80%)
    # 3. Deep discharge events (dropping below 20%)
    
    # Get health metrics
    rule_healthy_time = rule_metrics.get('healthy_time_pct', 50) / 100
    mpc_healthy_time = mpc_metrics.get('healthy_time_pct', 50) / 100
    
    rule_deep_discharge = rule_metrics.get('deep_discharge_events', 0)
    mpc_deep_discharge = mpc_metrics.get('deep_discharge_events', 0)
    
    # Calculate stress factor based on SoC range usage
    # Operating outside 20-80% causes ~2x faster degradation
    rule_stress_factor = 1.0 + (1.0 - rule_healthy_time) * 1.0  # 1.0 to 2.0
    mpc_stress_factor = 1.0 + (1.0 - mpc_healthy_time) * 1.0
    
    # Add penalty for deep discharge events (each deep discharge = 10 extra cycles of wear)
    rule_effective_daily_cycles = rule_daily_cycles * rule_stress_factor + (rule_deep_discharge / simulation_days) * 10 / 365
    mpc_effective_daily_cycles = mpc_daily_cycles * mpc_stress_factor + (mpc_deep_discharge / simulation_days) * 10 / 365
    
    # Calculate battery life based on effective (stress-adjusted) cycles
    rule_battery_life_years = battery_warranty_cycles / (rule_effective_daily_cycles * 365) if rule_effective_daily_cycles > 0 else 20
    mpc_battery_life_years = battery_warranty_cycles / (mpc_effective_daily_cycles * 365) if mpc_effective_daily_cycles > 0 else 20
    
    # Cap at reasonable values
    rule_battery_life_years = min(rule_battery_life_years, 20)
    mpc_battery_life_years = min(mpc_battery_life_years, 20)
    
    life_extension_years = mpc_battery_life_years - rule_battery_life_years
    life_extension_pct = (life_extension_years / rule_battery_life_years * 100) if rule_battery_life_years > 0 else 0
    
    # 10-year TCO (Total Cost of Ownership) analysis
    years_analysis = 10
    
    # Battery replacements needed: ceil(years / battery_life) - 1 (initial battery doesn't count)
    # Example: 7-year battery over 10 years = ceil(10/7) - 1 = 2 - 1 = 1 replacement
    import math
    rule_replacements = max(0, math.ceil(years_analysis / rule_battery_life_years) - 1)
    rule_10yr_electricity = rule_cost_inr / simulation_days * 365 * years_analysis
    rule_10yr_battery = battery_cost_inr * (1 + rule_replacements)
    rule_10yr_tco = rule_10yr_electricity + rule_10yr_battery
    
    # MPC: Electricity cost + battery replacements
    mpc_replacements = max(0, math.ceil(years_analysis / mpc_battery_life_years) - 1)
    mpc_10yr_electricity = mpc_cost_inr / simulation_days * 365 * years_analysis
    mpc_10yr_battery = battery_cost_inr * (1 + mpc_replacements)
    mpc_10yr_tco = mpc_10yr_electricity + mpc_10yr_battery
    
    # 10-year savings
    tco_savings_10yr = rule_10yr_tco - mpc_10yr_tco
    
    # Degradation comparison
    rule_degradation = rule_metrics.get('estimated_degradation_pct', 0)
    mpc_degradation = mpc_metrics.get('estimated_degradation_pct', 0)
    degradation_reduction = rule_degradation - mpc_degradation
    
    # Annual degradation projection
    rule_annual_degradation = rule_degradation * (365 / simulation_days)
    mpc_annual_degradation = mpc_degradation * (365 / simulation_days)
    
    # Self-sufficiency improvement
    self_sufficiency_improvement = mpc_metrics['self_sufficiency_pct'] - rule_metrics['self_sufficiency_pct']
    
    # Grid independence improvement
    grid_import_reduction = rule_metrics['total_grid_import_kwh'] - mpc_metrics['total_grid_import_kwh']
    grid_import_reduction_pct = (grid_import_reduction / rule_metrics['total_grid_import_kwh'] * 100) if rule_metrics['total_grid_import_kwh'] > 0 else 0
    
    return {
        # Daily metrics
        'daily_savings_inr': round(daily_savings_inr, 2),
        'daily_cycles_rule': round(rule_daily_cycles, 4),
        'daily_cycles_mpc': round(mpc_daily_cycles, 4),
        
        # Annual projections
        'annual_savings_inr': round(annual_savings_inr, 2),
        'annual_degradation_rule_pct': round(rule_annual_degradation, 3),
        'annual_degradation_mpc_pct': round(mpc_annual_degradation, 3),
        
        # Battery life
        'battery_life_rule_years': round(rule_battery_life_years, 1),
        'battery_life_mpc_years': round(mpc_battery_life_years, 1),
        'life_extension_years': round(life_extension_years, 1),
        'life_extension_pct': round(life_extension_pct, 1),
        
        # 10-year TCO
        'tco_10yr_rule_inr': round(rule_10yr_tco, 0),
        'tco_10yr_mpc_inr': round(mpc_10yr_tco, 0),
        'tco_savings_10yr_inr': round(tco_savings_10yr, 0),
        'battery_replacements_rule': rule_replacements,
        'battery_replacements_mpc': mpc_replacements,
        
        # Other improvements
        'self_sufficiency_improvement_pct': round(self_sufficiency_improvement, 2),
        'grid_import_reduction_pct': round(grid_import_reduction_pct, 2),
        'degradation_reduction_pct': round(degradation_reduction * (365 / simulation_days), 3),
    }


def get_mpc_advantages_summary(roi_metrics: Dict, comparison: Dict, rule_metrics: Dict = None, mpc_metrics: Dict = None) -> Dict[str, Dict]:
    """
    Generate a summary of all MPC advantages over rule-based control.
    
    Args:
        roi_metrics: ROI comparison metrics
        comparison: Standard comparison metrics
        rule_metrics: Raw metrics from rule-based simulation
        mpc_metrics: Raw metrics from MPC simulation
        
    Returns:
        Dictionary with categorized advantages
    """
    advantages = {
        'battery_life': {
            'title': '🔋 Battery Life Extension',
            'metric': f"+{roi_metrics['life_extension_years']:.1f} years",
            'detail': f"MPC extends battery life from {roi_metrics['battery_life_rule_years']:.1f} to {roi_metrics['battery_life_mpc_years']:.1f} years",
            'improvement_pct': roi_metrics['life_extension_pct'],
            'is_positive': roi_metrics['life_extension_years'] > 0
        },
        'cost_savings': {
            'title': '💰 Annual Cost Savings',
            'metric': f"₹{roi_metrics['annual_savings_inr']:,.0f}/year",
            'detail': f"Daily savings of ₹{roi_metrics['daily_savings_inr']:.2f}",
            'improvement_pct': comparison['summary']['cost_savings_pct'],
            'is_positive': roi_metrics['annual_savings_inr'] > 0
        },
        'tco_10yr': {
            'title': '📊 10-Year TCO Savings',
            'metric': f"₹{roi_metrics['tco_savings_10yr_inr']:,.0f}",
            'detail': f"Rule-based: ₹{roi_metrics['tco_10yr_rule_inr']:,.0f} vs MPC: ₹{roi_metrics['tco_10yr_mpc_inr']:,.0f}",
            'improvement_pct': (roi_metrics['tco_savings_10yr_inr'] / roi_metrics['tco_10yr_rule_inr'] * 100) if roi_metrics['tco_10yr_rule_inr'] > 0 else 0,
            'is_positive': roi_metrics['tco_savings_10yr_inr'] > 0
        },
        'battery_health': {
            'title': '💚 Battery Health',
            'metric': f"-{roi_metrics['degradation_reduction_pct']:.2f}%/year",
            'detail': f"Lower annual degradation preserves battery capacity",
            'improvement_pct': roi_metrics['degradation_reduction_pct'],
            'is_positive': roi_metrics['degradation_reduction_pct'] > 0
        },
        'grid_independence': {
            'title': '🔌 Grid Independence',
            # Handle negative values properly - if MPC uses MORE grid, show it honestly
            'metric': f"{roi_metrics['grid_import_reduction_pct']:.1f}% less grid" if roi_metrics['grid_import_reduction_pct'] > 0 else f"{abs(roi_metrics['grid_import_reduction_pct']):.1f}% more grid (for outage prep)",
            'detail': f"Self-sufficiency: {roi_metrics['self_sufficiency_improvement_pct']:+.1f}% vs rule-based",
            'improvement_pct': roi_metrics['grid_import_reduction_pct'],
            'is_positive': roi_metrics['grid_import_reduction_pct'] > 0
        },
        'outage_resilience': {
            'title': '⚡ Outage Resilience',
            'metric': f"+{comparison['summary'].get('outage_survival_improvement_pct', 0):.1f}%",
            'detail': "MPC pre-charges before outages, ensuring power availability",
            'improvement_pct': comparison['summary'].get('outage_survival_improvement_pct', 0),
            'is_positive': comparison['summary'].get('outage_survival_improvement_pct', 0) > 0
        },
    }
    
    # Add additional real-world advantages if metrics are provided
    if rule_metrics and mpc_metrics:
        # Carbon footprint reduction
        rule_carbon = rule_metrics.get('carbon_from_grid_kg', 0)
        mpc_carbon = mpc_metrics.get('carbon_from_grid_kg', 0)
        carbon_reduction = rule_carbon - mpc_carbon
        carbon_reduction_pct = (carbon_reduction / rule_carbon * 100) if rule_carbon > 0 else 0
        
        advantages['carbon_footprint'] = {
            'title': '🌍 Carbon Footprint',
            'metric': f"{carbon_reduction:.1f} kg CO₂ saved" if carbon_reduction > 0 else f"{abs(carbon_reduction):.1f} kg CO₂ extra (for outage prep)",
            'detail': f"{'Lower' if carbon_reduction > 0 else 'Slightly higher'} grid dependency = {abs(carbon_reduction_pct):.1f}% {'lower' if carbon_reduction > 0 else 'higher'} emissions",
            'improvement_pct': carbon_reduction_pct,
            'is_positive': carbon_reduction > 0
        }
        
        # Smoothness score (inverter/battery longevity)
        rule_smoothness = rule_metrics.get('smoothness_score', 50)
        mpc_smoothness = mpc_metrics.get('smoothness_score', 50)
        smoothness_improvement = mpc_smoothness - rule_smoothness
        
        advantages['smoothness'] = {
            'title': '🔄 Operation Smoothness',
            'metric': f"{mpc_smoothness:.0f}/100",
            'detail': f"Smoother charging/discharging reduces inverter stress (+{smoothness_improvement:.1f} vs rule-based)",
            'improvement_pct': smoothness_improvement,
            'is_positive': smoothness_improvement > 0
        }
        
        # Peak demand reduction
        rule_peak = rule_metrics.get('peak_grid_import_kw', 0)
        mpc_peak = mpc_metrics.get('peak_grid_import_kw', 0)
        peak_reduction = rule_peak - mpc_peak
        peak_reduction_pct = (peak_reduction / rule_peak * 100) if rule_peak > 0 else 0
        
        advantages['peak_demand'] = {
            'title': '📉 Peak Demand Reduction',
            'metric': f"-{peak_reduction:.1f} kW",
            'detail': f"Lower peak grid import reduces demand charges (if applicable)",
            'improvement_pct': peak_reduction_pct,
            'is_positive': peak_reduction > 0
        }
        
        # SoC stability
        rule_volatility = rule_metrics.get('soc_volatility', 10)
        mpc_volatility = mpc_metrics.get('soc_volatility', 10)
        volatility_reduction = rule_volatility - mpc_volatility
        
        advantages['stability'] = {
            'title': '📈 Battery SoC Stability',
            'metric': f"{mpc_volatility:.1f}% std dev",
            'detail': f"More predictable operation ({volatility_reduction:.1f}% less volatile than rule-based)",
            'improvement_pct': volatility_reduction,
            'is_positive': volatility_reduction > 0
        }
        

    
    return advantages

