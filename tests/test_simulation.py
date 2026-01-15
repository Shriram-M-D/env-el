"""
Unit tests for simulation components
"""

import pytest
import numpy as np
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from src.simulation import SolarBatterySim, create_price_array
from src.data_loader import generate_synthetic_24h, validate_data
from src.metrics import compute_metrics


def test_synthetic_data_generation():
    """Test synthetic data generation"""
    df = generate_synthetic_24h(weather="Clear", n_days=1)
    
    assert len(df) == 24, "Should generate 24 hours of data"
    assert 'timestamp' in df.columns
    assert 'solar_kwh' in df.columns
    assert 'load_kwh' in df.columns
    
    # Check non-negative values
    assert (df['solar_kwh'] >= 0).all(), "Solar should be non-negative"
    assert (df['load_kwh'] >= 0).all(), "Load should be non-negative"
    
    # Validate data
    validate_data(df)
    
    print("✅ Test passed: Synthetic data generation")


def test_rule_based_simulation():
    """Test rule-based control simulation"""
    # Generate test data
    df = generate_synthetic_24h(weather="Clear", n_days=1)
    solar = df['solar_kwh'].values
    load = df['load_kwh'].values
    prices = create_price_array(len(solar), base_price=0.12)
    
    # Run simulation
    sim = SolarBatterySim(
        capacity=10.0,
        max_power=5.0,
        initial_soc=0.5
    )
    
    output = sim.run_rule_based(solar, load, prices)
    
    assert 'results' in output
    assert 'metrics' in output
    
    results = output['results']
    assert len(results['soc']) == len(solar) + 1
    assert len(results['charge']) == len(solar)
    assert len(results['discharge']) == len(solar)
    
    # Check SOC bounds
    assert (results['soc'] >= 0.1).all(), "SOC should be >= min (0.1)"
    assert (results['soc'] <= 0.9).all(), "SOC should be <= max (0.9)"
    
    # Check power limits
    assert (results['charge'] <= 5.0).all(), "Charge power should be <= max"
    assert (results['discharge'] <= 5.0).all(), "Discharge power should be <= max"
    
    # Check metrics
    metrics = output['metrics']
    assert metrics['total_solar_kwh'] > 0
    assert metrics['total_load_kwh'] > 0
    assert 0 <= metrics['solar_utilization_pct'] <= 100
    assert 0 <= metrics['grid_dependence_pct'] <= 100
    
    print("✅ Test passed: Rule-based simulation")


def test_mpc_simulation():
    """Test MPC control simulation"""
    # Generate test data
    df = generate_synthetic_24h(weather="Clear", n_days=1)
    solar = df['solar_kwh'].values
    load = df['load_kwh'].values
    prices = create_price_array(len(solar), base_price=0.12)
    
    # Run simulation
    sim = SolarBatterySim(
        capacity=10.0,
        max_power=5.0,
        initial_soc=0.5
    )
    
    output = sim.run_mpc(solar, load, prices, horizon=12)
    
    assert 'results' in output
    assert 'metrics' in output
    
    results = output['results']
    assert len(results['soc']) == len(solar) + 1
    assert len(results['charge']) == len(solar)
    assert len(results['discharge']) == len(solar)
    
    # Check SOC bounds
    assert (results['soc'] >= 0.1).all(), "SOC should be >= min (0.1)"
    assert (results['soc'] <= 0.9).all(), "SOC should be <= max (0.9)"
    
    # Check power limits
    assert (results['charge'] <= 5.0).all(), "Charge power should be <= max"
    assert (results['discharge'] <= 5.0).all(), "Discharge power should be <= max"
    
    # Check metrics
    metrics = output['metrics']
    assert metrics['total_solar_kwh'] > 0
    assert metrics['total_load_kwh'] > 0
    assert 0 <= metrics['solar_utilization_pct'] <= 100
    assert 0 <= metrics['grid_dependence_pct'] <= 100
    
    print("✅ Test passed: MPC simulation")


def test_price_array_creation():
    """Test price array creation"""
    # Flat pricing
    prices = create_price_array(24, base_price=0.12, tou_enabled=False)
    assert len(prices) == 24
    assert (prices == 0.12).all()
    
    # TOU pricing
    prices_tou = create_price_array(24, base_price=0.12, tou_enabled=True)
    assert len(prices_tou) == 24
    assert not (prices_tou == 0.12).all()  # Should have variation
    
    # Check price ranges
    assert (prices_tou >= 0.08).all()
    assert (prices_tou <= 0.20).all()
    
    print("✅ Test passed: Price array creation")


def test_metrics_computation():
    """Test metrics computation"""
    # Create dummy results
    n_steps = 24
    results = {
        'solar': np.random.rand(n_steps) * 10,
        'load': np.random.rand(n_steps) * 5 + 2,
        'charge': np.random.rand(n_steps) * 3,
        'discharge': np.random.rand(n_steps) * 3,
        'grid_import': np.random.rand(n_steps) * 2,
        'grid_export': np.random.rand(n_steps),
        'soc': np.random.rand(n_steps + 1) * 0.8 + 0.1,
        'prices': np.full(n_steps, 0.12),
        'battery_energy': np.random.rand(n_steps)
    }
    
    metrics = compute_metrics(results, timestep=1.0, capacity=10.0)
    
    # Check all required metrics exist
    required_metrics = [
        'total_solar_kwh', 'total_load_kwh', 'solar_utilization_pct',
        'grid_dependence_pct', 'battery_cycles', 'net_cost_usd'
    ]
    
    for metric in required_metrics:
        assert metric in metrics, f"Missing metric: {metric}"
    
    # Check metric ranges
    assert metrics['solar_utilization_pct'] >= 0
    assert metrics['grid_dependence_pct'] >= 0
    assert metrics['battery_cycles'] >= 0
    
    print("✅ Test passed: Metrics computation")


if __name__ == "__main__":
    # Run all tests
    test_synthetic_data_generation()
    test_price_array_creation()
    test_metrics_computation()
    test_rule_based_simulation()
    test_mpc_simulation()
    
    print("\n🎉 All tests passed!")
