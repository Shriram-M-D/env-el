"""
Main simulation orchestrator

Enhanced for India-specific scenarios:
- Power outage handling
- Emergency reserve
- Battery health optimization
"""

import numpy as np
from typing import Dict, Optional
import yaml
import os

from .rule_based import simulate_rule_based
from .mpc import simulate_mpc
from .metrics import compute_metrics


class SolarBatterySim:
    """
    Solar battery simulation orchestrator
    
    Enhanced for India-specific scenarios with outage handling and battery health.
    """
    
    def __init__(
        self,
        capacity: float = 10.0,
        max_power: float = 5.0,
        eff_charge: float = 0.95,
        eff_discharge: float = 0.95,
        initial_soc: float = 0.5,
        soc_min: float = 0.1,
        soc_max: float = 0.9,
        timestep: float = 1.0,
        degradation_cost: float = 0.01,
        # India-specific settings
        emergency_reserve_soc: float = 0.0,
        battery_health_mode: bool = False,
        soc_healthy_min: float = 0.2,
        soc_healthy_max: float = 0.8
    ):
        """
        Initialize simulator
        
        Args:
            capacity: Battery capacity (kWh)
            max_power: Maximum charge/discharge power (kW)
            eff_charge: Charging efficiency
            eff_discharge: Discharging efficiency
            initial_soc: Initial state of charge
            soc_min: Minimum SOC
            soc_max: Maximum SOC
            timestep: Time step in hours
            degradation_cost: Battery degradation cost per cycle
            emergency_reserve_soc: Minimum SOC to maintain before outages
            battery_health_mode: Enable battery health optimization
            soc_healthy_min: Healthy SoC lower bound
            soc_healthy_max: Healthy SoC upper bound
        """
        self.capacity = capacity
        self.max_power = max_power
        self.eff_charge = eff_charge
        self.eff_discharge = eff_discharge
        self.initial_soc = initial_soc
        self.soc_min = soc_min
        self.soc_max = soc_max
        self.timestep = timestep
        self.degradation_cost = degradation_cost
        
        # India-specific
        self.emergency_reserve_soc = emergency_reserve_soc
        self.battery_health_mode = battery_health_mode
        self.soc_healthy_min = soc_healthy_min
        self.soc_healthy_max = soc_healthy_max
    
    @classmethod
    def from_config(cls, config_path: Optional[str] = None):
        """
        Create simulator from configuration file
        
        Args:
            config_path: Path to YAML config file
            
        Returns:
            SolarBatterySim instance
        """
        if config_path is None:
            config_path = os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                'configs', 'default.yaml'
            )
        
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        battery_config = config.get('battery', {})
        india_config = config.get('india', {})
        
        return cls(
            capacity=battery_config.get('capacity_kwh', 10.0),
            max_power=battery_config.get('max_power_kw', 5.0),
            eff_charge=battery_config.get('eff_charge', 0.95),
            eff_discharge=battery_config.get('eff_discharge', 0.95),
            initial_soc=battery_config.get('initial_soc', 0.5),
            soc_min=battery_config.get('soc_min', 0.1),
            soc_max=battery_config.get('soc_max', 0.9),
            timestep=config.get('simulation', {}).get('timestep_hours', 1.0),
            degradation_cost=battery_config.get('degradation_cost_per_cycle', 0.01),
            # India-specific
            emergency_reserve_soc=india_config.get('emergency_reserve_soc', 0.0),
            battery_health_mode=india_config.get('battery_health_mode', False),
            soc_healthy_min=battery_config.get('soc_optimal_min', 0.2),
            soc_healthy_max=battery_config.get('soc_optimal_max', 0.8)
        )
    
    def run_rule_based(
        self,
        solar: np.ndarray,
        load: np.ndarray,
        prices: np.ndarray,
        grid_available: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Run rule-based control simulation
        
        Args:
            solar: Solar generation array (kW)
            load: Load demand array (kW)
            prices: Grid price array ($/kWh)
            grid_available: Boolean array indicating grid availability
            
        Returns:
            Dictionary with simulation results and metrics
        """
        results = simulate_rule_based(
            solar, load, prices,
            capacity=self.capacity,
            max_power=self.max_power,
            eff_charge=self.eff_charge,
            eff_discharge=self.eff_discharge,
            initial_soc=self.initial_soc,
            soc_min=self.soc_min,
            soc_max=self.soc_max,
            timestep=self.timestep,
            grid_available=grid_available
        )
        
        metrics = compute_metrics(
            results, self.timestep, self.capacity,
            self.soc_healthy_min, self.soc_healthy_max
        )
        
        return {
            'results': results,
            'metrics': metrics,
            'method': 'Rule-Based'
        }
    
    def run_mpc(
        self,
        solar: np.ndarray,
        load: np.ndarray,
        prices: np.ndarray,
        horizon: int = 12,
        grid_available: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Run MPC control simulation
        
        Args:
            solar: Solar generation array (kW)
            load: Load demand array (kW)
            prices: Grid price array ($/kWh)
            horizon: MPC optimization horizon
            grid_available: Boolean array indicating grid availability
            
        Returns:
            Dictionary with simulation results and metrics
        """
        results = simulate_mpc(
            solar, load, prices,
            capacity=self.capacity,
            max_power=self.max_power,
            eff_charge=self.eff_charge,
            eff_discharge=self.eff_discharge,
            initial_soc=self.initial_soc,
            soc_min=self.soc_min,
            soc_max=self.soc_max,
            timestep=self.timestep,
            degradation_cost=self.degradation_cost,
            horizon=horizon,
            # India-specific
            grid_available=grid_available,
            emergency_reserve_soc=self.emergency_reserve_soc,
            battery_health_mode=self.battery_health_mode,
            soc_healthy_min=self.soc_healthy_min,
            soc_healthy_max=self.soc_healthy_max
        )
        
        metrics = compute_metrics(
            results, self.timestep, self.capacity,
            self.soc_healthy_min, self.soc_healthy_max
        )
        
        return {
            'results': results,
            'metrics': metrics,
            'method': 'MPC'
        }
    
    def run_both(
        self,
        solar: np.ndarray,
        load: np.ndarray,
        prices: np.ndarray,
        mpc_horizon: int = 12,
        grid_available: Optional[np.ndarray] = None
    ) -> Dict:
        """
        Run both control strategies and compare
        
        Args:
            solar: Solar generation array (kW)
            load: Load demand array (kW)
            prices: Grid price array ($/kWh)
            mpc_horizon: MPC optimization horizon
            grid_available: Boolean array indicating grid availability
            
        Returns:
            Dictionary with both results and comparison
        """
        rule_output = self.run_rule_based(solar, load, prices, grid_available)
        mpc_output = self.run_mpc(solar, load, prices, mpc_horizon, grid_available)
        
        return {
            'rule_based': rule_output,
            'mpc': mpc_output
        }


def create_price_array(
    n_steps: int,
    base_price: float = 0.12,
    tou_enabled: bool = False,
    config: Optional[dict] = None
) -> np.ndarray:
    """
    Create price array for simulation
    
    Args:
        n_steps: Number of time steps
        base_price: Base grid price ($/kWh)
        tou_enabled: Whether to use time-of-use pricing
        config: Configuration dictionary
        
    Returns:
        Array of prices
    """
    if not tou_enabled:
        return np.full(n_steps, base_price)
    
    # Default TOU schedule
    if config is None:
        off_peak_hours = [0, 1, 2, 3, 4, 5, 6, 22, 23]
        peak_hours = [7, 8, 9, 17, 18, 19, 20, 21]
        prices_tou = {
            'off_peak': 0.08,
            'peak': 0.20,
            'base': 0.12
        }
    else:
        grid_config = config.get('grid', {})
        tou_schedule = grid_config.get('tou_schedule', {})
        off_peak_hours = tou_schedule.get('off_peak', [0, 1, 2, 3, 4, 5, 6, 22, 23])
        peak_hours = tou_schedule.get('peak', [7, 8, 9, 17, 18, 19, 20, 21])
        prices_tou = grid_config.get('tou_prices', {
            'off_peak': 0.08,
            'peak': 0.20,
            'base': 0.12
        })
    
    prices = np.zeros(n_steps)
    for i in range(n_steps):
        hour = i % 24
        if hour in off_peak_hours:
            prices[i] = prices_tou['off_peak']
        elif hour in peak_hours:
            prices[i] = prices_tou['peak']
        else:
            prices[i] = prices_tou['base']
    
    return prices
