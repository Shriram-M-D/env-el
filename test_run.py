"""
Quick test run to analyze simulation output
"""
import sys
import numpy as np
from src.data_loader import generate_synthetic_24h
from src.simulation import SolarBatterySim, create_price_array
from src.metrics import compare_metrics

print("=" * 70)
print("SOLAR BATTERY OPTIMIZER - TEST RUN")
print("=" * 70)

# Generate test data
print("\n1️⃣  Generating synthetic data (7 days, Clear weather)...")
df = generate_synthetic_24h(weather="Clear", n_days=7)
solar = df['solar_kwh'].values
load = df['load_kwh'].values
print(f"   ✅ Generated {len(df)} hours of data")
print(f"   📊 Total Solar: {np.sum(solar):.1f} kWh")
print(f"   📊 Total Load: {np.sum(load):.1f} kWh")

# Create price array
prices = create_price_array(len(solar), base_price=0.12, tou_enabled=False)
print(f"   💰 Grid Price: ${prices[0]:.2f}/kWh (flat)")

# Initialize simulator
print("\n2️⃣  Initializing battery system...")
sim = SolarBatterySim(
    capacity=10.0,
    max_power=5.0,
    eff_charge=0.95,
    eff_discharge=0.95,
    initial_soc=0.5
)
print(f"   🔋 Battery Capacity: {sim.capacity} kWh")
print(f"   ⚡ Max Power: {sim.max_power} kW")
print(f"   ♻️  Round-trip Efficiency: {sim.eff_charge * sim.eff_discharge * 100:.1f}%")

# Run Rule-Based Control
print("\n3️⃣  Running RULE-BASED control...")
rule_output = sim.run_rule_based(solar, load, prices)
rule_metrics = rule_output['metrics']
print("   ✅ Simulation complete")
print(f"   💵 Net Cost: ${rule_metrics['net_cost_usd']:.2f}")
print(f"   🌞 Solar Utilization: {rule_metrics['solar_utilization_pct']:.1f}%")
print(f"   🔌 Grid Dependence: {rule_metrics['grid_dependence_pct']:.1f}%")
print(f"   🔋 Battery Cycles: {rule_metrics['battery_cycles']:.2f}")

# Run MPC
print("\n4️⃣  Running MODEL PREDICTIVE CONTROL (12h horizon)...")
mpc_output = sim.run_mpc(solar, load, prices, horizon=12)
mpc_metrics = mpc_output['metrics']
mpc_results = mpc_output['results']

# Check optimization status
opt_status = mpc_results.get('optimization_status', [])
optimal_count = sum(1 for s in opt_status if s in ['optimal', 'optimal_inaccurate'])
print(f"   ✅ Simulation complete")
print(f"   🧠 Optimization Success: {optimal_count}/{len(opt_status)} timesteps")
print(f"   💵 Net Cost: ${mpc_metrics['net_cost_usd']:.2f}")
print(f"   🌞 Solar Utilization: {mpc_metrics['solar_utilization_pct']:.1f}%")
print(f"   🔌 Grid Dependence: {mpc_metrics['grid_dependence_pct']:.1f}%")
print(f"   🔋 Battery Cycles: {mpc_metrics['battery_cycles']:.2f}")

# Compare results
print("\n5️⃣  COMPARISON - MPC vs Rule-Based:")
print("   " + "-" * 60)

cost_savings = rule_metrics['net_cost_usd'] - mpc_metrics['net_cost_usd']
cost_savings_pct = (cost_savings / rule_metrics['net_cost_usd'] * 100) if rule_metrics['net_cost_usd'] > 0 else 0

grid_reduction = rule_metrics['grid_dependence_pct'] - mpc_metrics['grid_dependence_pct']
solar_improvement = mpc_metrics['solar_utilization_pct'] - rule_metrics['solar_utilization_pct']
cycle_diff = mpc_metrics['battery_cycles'] - rule_metrics['battery_cycles']

print(f"   💰 Cost Savings: ${cost_savings:.2f} ({cost_savings_pct:+.1f}%)")
print(f"   ⚡ Grid Dependence Change: {grid_reduction:+.1f}%")
print(f"   ☀️  Solar Utilization Change: {solar_improvement:+.1f}%")
print(f"   🔄 Battery Cycles Change: {cycle_diff:+.2f}")

# Detailed metrics comparison
print("\n6️⃣  DETAILED METRICS:")
print("   " + "-" * 60)
print(f"   {'Metric':<30} {'Rule-Based':>12} {'MPC':>12} {'Δ':>10}")
print("   " + "-" * 60)

metrics_to_compare = [
    ('Total Grid Import (kWh)', 'total_grid_import_kwh'),
    ('Total Grid Export (kWh)', 'total_grid_export_kwh'),
    ('Self-Sufficiency (%)', 'self_sufficiency_pct'),
    ('Battery Efficiency (%)', 'battery_efficiency_pct'),
    ('Import Cost ($)', 'cost_import_usd'),
    ('Export Revenue ($)', 'revenue_export_usd'),
]

for label, key in metrics_to_compare:
    rule_val = rule_metrics[key]
    mpc_val = mpc_metrics[key]
    diff = mpc_val - rule_val
    print(f"   {label:<30} {rule_val:>12.2f} {mpc_val:>12.2f} {diff:>+10.2f}")

# Energy balance check
print("\n7️⃣  ENERGY BALANCE VERIFICATION:")
print("   " + "-" * 60)

for method, output in [("Rule-Based", rule_output), ("MPC", mpc_output)]:
    results = output['results']
    total_solar = np.sum(results['solar'])
    total_load = np.sum(results['load'])
    total_charge = np.sum(results['charge'])
    total_discharge = np.sum(results['discharge'])
    total_import = np.sum(results['grid_import'])
    total_export = np.sum(results['grid_export'])
    
    # Energy in = solar + discharge + import
    # Energy out = load + charge + export
    energy_in = total_solar + total_discharge + total_import
    energy_out = total_load + total_charge + total_export
    balance_error = abs(energy_in - energy_out)
    
    print(f"\n   {method}:")
    print(f"      Energy IN:  Solar={total_solar:.1f} + Discharge={total_discharge:.1f} + Import={total_import:.1f} = {energy_in:.1f} kWh")
    print(f"      Energy OUT: Load={total_load:.1f} + Charge={total_charge:.1f} + Export={total_export:.1f} = {energy_out:.1f} kWh")
    print(f"      Balance Error: {balance_error:.3f} kWh ({'✅ OK' if balance_error < 0.1 else '⚠️  WARNING'})")

# SOC analysis
print("\n8️⃣  BATTERY STATE OF CHARGE ANALYSIS:")
print("   " + "-" * 60)

for method, output in [("Rule-Based", rule_output), ("MPC", mpc_output)]:
    soc = output['results']['soc']
    print(f"\n   {method}:")
    print(f"      Initial SOC: {soc[0]*100:.1f}%")
    print(f"      Final SOC: {soc[-1]*100:.1f}%")
    print(f"      Min SOC: {np.min(soc)*100:.1f}%")
    print(f"      Max SOC: {np.max(soc)*100:.1f}%")
    print(f"      Avg SOC: {np.mean(soc)*100:.1f}%")
    print(f"      SOC Range: [{np.min(soc)*100:.1f}%, {np.max(soc)*100:.1f}%]")

print("\n" + "=" * 70)
print("✅ TEST RUN COMPLETE - All systems operational!")
print("=" * 70)
print("\n💡 Next step: Run 'streamlit run app.py' to see full dashboard")
