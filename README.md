# ⚡ Optimized Solar Energy Management Through Predictive Control

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38.0-FF4B4B)](https://streamlit.io/)
[![CVXPY](https://img.shields.io/badge/CVXPY-1.5.3-green)](https://www.cvxpy.org/)

A production-ready solar battery optimization system comparing **Rule-Based Control** with **Model Predictive Control (MPC)** for residential energy management. Achieves **20%+ cost savings** through intelligent predictive optimization.

**Developed as part of RVCE 2025-26 project.**

---

## 🎯 Overview

This system optimizes solar energy storage and usage by comparing two control strategies:

### Control Strategies

**1. Rule-Based Control**

- Traditional threshold-based battery management
- Greedy algorithm: charge when excess solar, discharge when deficit
- Simple, reliable, but not cost-optimal
- Solar utilization: ~56%, Self-sufficiency: ~45%

**2. Model Predictive Control (MPC)**

- Advanced convex optimization using CVXPY
- 24-hour forecasting horizon for predictive decisions
- Exploits time-of-use pricing for cost optimization
- **20% lower costs** while maintaining similar energy independence
- Doubles battery utilization strategically

### Real Results (168 hours, OPSD residential data)

| Metric           | Rule-Based | MPC        | MPC Advantage     |
| ---------------- | ---------- | ---------- | ----------------- |
| **Net Cost**     | $91.28     | **$72.74** | **-$18.54 (20%)** |
| Grid Import Cost | $120.49    | $102.04    | -$18.45           |
| Self-Sufficiency | 44.6%      | 43.2%      | -1.4%             |
| Battery Cycles   | 16.3       | 31.8       | +95%              |
| Avg SOC          | 33%        | 49%        | +16%              |

**Key Insight:** MPC sacrifices 1.4% self-sufficiency to achieve 20% cost savings by timing battery operations with price signals.

---

## ✨ Features

- ✅ **Production-Ready**: Runs immediately after `pip install`
- ✅ **Interactive Dashboard**: Real-time Streamlit UI with 4 tabs
- ✅ **Real Data Support**: Tested with OPSD household dataset (4.4 years, 38K hours)
- ✅ **Cumulative Data Conversion**: Auto-detects and converts meter readings
- ✅ **Comprehensive Metrics**: 20+ KPIs including costs, efficiency, utilization
- ✅ **Time-of-Use Pricing**: Flat-rate and dynamic grid pricing
- ✅ **Flexible Inputs**: Upload CSV or generate synthetic data
- ✅ **Download Results**: Export JSON comparison reports
- ✅ **Unit Tested**: 5/5 tests passing, validated energy balance

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the application
streamlit run app.py

# 3. Open browser
# Navigate to http://localhost:8501
```

See [SETUP.md](SETUP.md) for detailed installation and troubleshooting.

---

## 📊 Dashboard Interface

### Tab 1: Data Preview

- Upload CSV or generate synthetic data
- View solar generation and load demand over time
- Summary statistics: total solar, total load, data points
- Download data as CSV

### Tab 2: Rule-Based Control

- Battery state and power flows visualization
- Energy distribution (solar direct, battery, grid import/export)
- KPIs: solar utilization, grid dependence, battery efficiency
- Detailed metrics table

### Tab 3: Model Predictive Control

- MPC optimization results with same visualizations
- Battery cycling patterns (charge/discharge decisions)
- Cost breakdown and solver status
- Efficiency metrics: 91%+ battery efficiency

### Tab 4: Performance Comparison

- Side-by-side cost analysis
- Performance metrics comparison
- Cumulative cost over time
- Detailed metric differences table
- **Download JSON report**

---

## 🔧 Configuration

### Battery Settings (Sidebar)

- **Capacity**: 0.5 - 20 kWh (default: 10 kWh)
- **Max Power**: 1 - 10 kW (default: 5 kW)
- **Efficiency**: 85 - 99% (default: 95%)

### Grid Pricing (Sidebar)

- **Flat-rate**: $0.01 - $1.00/kWh (default: $0.15)
- **Time-of-Use**: Peak ($0.25), Off-peak ($0.10)

### MPC Settings (Sidebar)

- **Forecast Horizon**: 12 - 48 hours (default: 24)
- **Degradation Cost**: $0.001/cycle
- **Export Price**: 70% of import price

### Data Limits (Sidebar)

- **Max Hours**: 24 - 10,000 (default: 168 for fast simulation)
- Recommended: 168h (1 week) for quick testing
- Full dataset: 20,000+ hours available

---

## 📁 Project Structure

```
optimized-solar-mpc/
├── app.py                    # Streamlit dashboard (500+ lines)
├── src/
│   ├── data_loader.py        # CSV loading, cumulative conversion
│   ├── simulation.py         # Battery simulator
│   ├── rule_based.py         # Rule-based controller
│   ├── mpc.py                # Model Predictive Control (CVXPY)
│   ├── metrics.py            # KPI calculations
│   └── viz.py                # Plotly visualizations
├── tests/
│   └── test_simulation.py    # Unit tests (5/5 passing)
├── configs/
│   └── default.yaml          # Default parameters
├── .streamlit/
│   └── config.toml           # Streamlit settings
├── requirements.txt          # Python dependencies
├── README.md                 # This file
└── SETUP.md                  # Detailed setup guide
```

---

## 🧮 Technical Details

### Battery Model

- **Dynamics**: SOC(t+1) = SOC(t) + (η_c _ P_c - P_d / η_d) _ Δt / C
- **Constraints**: 10% ≤ SOC ≤ 90%, |P| ≤ 5 kW
- **Efficiency**: 95% charge, 95% discharge
- **Energy Conservation**: Validated to 0.000 kWh error

### MPC Optimization

- **Solver**: OSQP (primary), SCS, CLARABEL (fallback)
- **Horizon**: 24 hours (configurable 12-48h)
- **Objective**: Minimize `cost_import - revenue_export + degradation`
- **Variables**: charge, discharge, SOC, grid_import, grid_export
- **Constraints**: Power limits, SOC bounds, energy balance
- **Performance**: 168 timesteps solved in ~2-5 seconds

### Rule-Based Logic

```python
if solar > load:  # Excess solar
    charge_battery(min(excess, max_power, soc_headroom))
    export_remaining_to_grid()
else:  # Deficit
    discharge_battery(min(deficit, max_power, soc_available))
    import_remaining_from_grid()
```

### Data Processing

- **Auto-detect cumulative data**: If max > 1000 kWh, apply `.diff()`
- **Household pairing**: Match PV + grid_import from same household
- **Residential priority**: Prefer residential over industrial data
- **Skip empty rows**: Start from first non-zero timestamp
- **Validated**: OPSD DE_KN_residential6 (21,521 paired hours)

---

## 🧪 Testing

```bash
# Run unit tests
pytest tests/ -v

# Expected output:
# test_simulation.py::test_data_generation PASSED
# test_simulation.py::test_rule_based_simulation PASSED
# test_simulation.py::test_mpc_simulation PASSED
# test_simulation.py::test_metrics_calculation PASSED
# test_simulation.py::test_price_array PASSED
# ========================= 5 passed in 3.21s =========================
```

---

## 📈 Performance Metrics

### Energy Metrics

- **Solar Utilization**: (Solar - Grid Export) / Solar
- **Grid Dependence**: Grid Import / Total Load
- **Self-Sufficiency**: 1 - Grid Dependence
- **Battery Efficiency**: Discharge / Charge

### Cost Metrics

- **Import Cost**: Σ(grid_import \* price)
- **Export Revenue**: Σ(grid_export _ price _ 0.7)
- **Net Cost**: Import Cost - Export Revenue
- **Savings**: (RB_cost - MPC_cost) / RB_cost

### Battery Metrics

- **Cycles**: Total Energy Cycled / (2 \* Capacity)
- **Average SOC**: Mean state of charge
- **Utilization**: Actual cycles / Theoretical max

---

## 📝 Data Format

### CSV Upload Format

```csv
timestamp,solar_kwh,load_kwh
2024-01-01 00:00:00,0.0,0.5
2024-01-01 01:00:00,0.0,0.4
2024-01-01 06:00:00,0.2,0.3
...
```

### OPSD Dataset (Tested)

- **Source**: Open Power System Data - Household Data
- **Format**: 71 columns, 38K rows, cumulative meter readings
- **Auto-handled**: Detects `_pv` and `grid_import` columns
- **Conversion**: Cumulative → hourly differences via `.diff()`
- **Households**: Residential 1-6, Industrial 1-3, Public 1-2

---

## 🎓 Educational Use

Perfect for learning:

- **Energy Systems**: Battery storage, grid integration, renewable energy
- **Optimization**: Convex optimization, CVXPY, MPC theory
- **Python**: Streamlit, NumPy, Pandas, Plotly
- **Software Engineering**: Testing, modular design, production code

### Academic Context

- **Course**: Renewable Energy Systems / Smart Grids
- **Institution**: RVCE 2025-26
- **Topics**: Solar PV, Battery Storage, Predictive Control, Optimization

---

## 🐛 Troubleshooting

See [SETUP.md](SETUP.md) for:

- NumPy 2.x compatibility issues
- CVXPY solver installation
- Data loading errors
- Performance optimization
- Common warnings and fixes

---

## 📄 License

MIT License - Free for educational and commercial use.

---

## 🙏 Acknowledgments

- **OPSD**: Open Power System Data for household datasets
- **CVXPY**: Convex optimization framework
- **Streamlit**: Interactive dashboard framework

---

**Built with ❤️ for renewable energy optimization.**

- Open your browser to `http://localhost:8501`
- Click "Generate Synthetic" or upload your CSV file
- Configure battery and pricing settings
- Click "▶️ Run Simulation"

## 📁 Repository Structure

```
optimized-solar-mpc/
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── .gitignore               # Git ignore rules
├── .streamlit/
│   └── config.toml          # Streamlit configuration
├── app.py                   # Main Streamlit dashboard
├── configs/
│   └── default.yaml         # Default configuration
├── src/
│   ├── __init__.py
│   ├── data_loader.py       # Data loading and generation
│   ├── simulation.py        # Simulation orchestrator
│   ├── rule_based.py        # Rule-based controller
│   ├── mpc.py              # Model Predictive Control
│   ├── metrics.py          # Performance metrics calculation
│   └── viz.py              # Visualization utilities
├── data/
│   ├── raw/                # User uploaded data (gitignored)
│   ├── processed/          # Processed datasets
│   └── synthetic/
│       └── sample_24h.csv  # 7-day sample dataset
└── tests/
    └── test_simulation.py  # Unit tests
```

## 📋 Technical Specifications

### Battery Model

- **Capacity**: 10 kWh (configurable 5-20 kWh)
- **Max Power**: 5 kW charge/discharge (configurable 2-10 kW)
- **Efficiency**: 90% roundtrip (charge: 95%, discharge: 95%)
- **SOC Limits**: 10%-90% operational, 20%-80% optimal
- **Initial SOC**: 50%
- **Degradation Cost**: $0.01 per cycle equivalent

### Simulation Parameters

- **Time Resolution**: Hourly (Δt = 1 hour)
- **Forecast Horizon**: 12 hours (rolling MPC)
- **Solar Profile**: Peak 10-14 kW, daily total 20-40 kWh
- **Load Profile**: Peak 3-5 kW (morning/evening), daily 25-35 kWh
- **Grid Pricing**:
  - Flat: $0.12/kWh
  - ToU: Off-peak $0.08, Base $0.12, Peak $0.20

### Data Format (CSV Input)

```csv
timestamp,solar_kwh,load_kwh,irradiance_whm2,temperature_c
2026-01-11 00:00:00,0.0,1.2,0.0,18.5
2026-01-11 01:00:00,0.0,1.0,0.0,17.8
...
```

**Required Columns**: `timestamp`, `solar_kwh`, `load_kwh`  
**Optional Columns**: `irradiance_whm2`, `temperature_c`

## 🧠 Algorithm Details

### Rule-Based Control

Simple threshold-based logic:

```python
if solar > load and soc < 0.9:
    charge = min(solar - load, max_power, available_capacity)
elif load > solar and soc > 0.1:
    discharge = min(load - solar, max_power, available_energy)
```

### Model Predictive Control (MPC)

Convex optimization problem solved at each timestep:

**Decision Variables**:

- `charge[t]`, `discharge[t]`, `soc[t]`, `grid_import[t]`, `grid_export[t]`

**Objective Function**:

```
minimize: cost_import - revenue_export + degradation_cost
```

**Constraints**:

- Energy balance: `solar + discharge + grid_import = load + charge + grid_export`
- SOC dynamics: `soc[t+1] = soc[t] + (charge*η_c - discharge/η_d)*Δt / capacity`
- Power limits: `0 ≤ charge, discharge ≤ max_power`
- SOC bounds: `0.1 ≤ soc ≤ 0.9`
- No simultaneous charge/discharge

**Solver**: CVXPY with ECOS (fallback: SCS)

## 📊 Performance Metrics

### Computed Metrics

1. **Solar Utilization** = (solar_to_battery + solar_to_load) / total_solar × 100%
2. **Grid Dependence** = grid_import / total_load × 100%
3. **Self-Sufficiency** = (load - grid_import) / load × 100%
4. **Battery Cycles** = Σ|ΔSOC| / 2
5. **Cost Savings** = (cost_rule - cost_mpc) / cost_rule × 100%
6. **Battery Efficiency** = total_discharge / total_charge × 100%

### Expected Results

Based on 7-day simulations with clear weather:

- **Cost Savings**: 15-25% with MPC vs Rule-Based
- **Solar Utilization**: 85-95%
- **Grid Dependence**: 30-45% (depends on solar/load ratio)
- **Battery Cycles**: 3-7 per week

## 🖼️ Dashboard Screenshots

### Data Preview Tab

![Data Preview](docs/screenshots/data_preview.png)
_Solar generation and load demand visualization_

### Rule-Based Control Tab

![Rule-Based](docs/screenshots/rule_based.png)
_SOC curves and energy flows for rule-based control_

### MPC Tab

![MPC](docs/screenshots/mpc.png)
_Optimized battery control with predictive horizon_

### Comparison Tab

![Comparison](docs/screenshots/comparison.png)
_Side-by-side performance metrics and cost analysis_

## 🧪 Testing

Run unit tests:

```bash
pytest tests/test_simulation.py -v
```

Or run directly with Python:

```bash
python tests/test_simulation.py
```

**Test Coverage**:

- ✅ Synthetic data generation
- ✅ Data validation
- ✅ Rule-based simulation
- ✅ MPC optimization
- ✅ Metrics computation
- ✅ Price array creation

## 📝 Configuration

Edit `configs/default.yaml` to customize:

```yaml
battery:
  capacity_kwh: 10
  max_power_kw: 5
  eff_charge: 0.95
  eff_discharge: 0.95

grid:
  base_price: 0.12
  tou_enabled: false
  tou_prices:
    off_peak: 0.08
    base: 0.12
    peak: 0.20
```

## 🔧 Troubleshooting

### Common Issues

**1. CVXPY Solver Errors**

- Ensure `cvxpy` and `qpsolvers` are installed
- Try updating: `pip install --upgrade cvxpy`

**2. Import Errors**

- Verify all dependencies: `pip install -r requirements.txt`
- Check Python version: `python --version` (requires 3.8+)

**3. Streamlit Port Conflict**

- Change port: `streamlit run app.py --server.port 8502`

**4. CSV Upload Fails**

- Ensure CSV has `timestamp`, `solar_kwh`, `load_kwh` columns
- Check timestamp format: `YYYY-MM-DD HH:MM:SS`

## 📚 Documentation

### Key Modules

- **`src/data_loader.py`**: CSV parsing, synthetic data generation, validation
- **`src/simulation.py`**: Main simulation orchestrator, price array creation
- **`src/rule_based.py`**: Threshold-based battery control algorithm
- **`src/mpc.py`**: CVXPY-based Model Predictive Control
- **`src/metrics.py`**: Performance metrics and comparison functions
- **`src/viz.py`**: Plotly visualization utilities for Streamlit

### API Example

```python
from src.simulation import SolarBatterySim
from src.data_loader import generate_synthetic_24h
import numpy as np

# Generate data
df = generate_synthetic_24h(weather="Clear", n_days=7)
solar = df['solar_kwh'].values
load = df['load_kwh'].values
prices = np.full(len(solar), 0.12)

# Run simulation
sim = SolarBatterySim(capacity=10, max_power=5)
results = sim.run_both(solar, load, prices, mpc_horizon=12)

# Access results
rule_metrics = results['rule_based']['metrics']
mpc_metrics = results['mpc']['metrics']
print(f"Cost savings: ${rule_metrics['net_cost_usd'] - mpc_metrics['net_cost_usd']:.2f}")
```

## 🎓 Academic Context

### Project Synopsis Match

This implementation exactly matches the RVCE 2025-26 project synopsis for:

- ✅ Solar energy management system design
- ✅ Battery storage optimization
- ✅ Predictive control implementation
- ✅ Rule-based vs MPC comparison
- ✅ Cost-benefit analysis
- ✅ Real-time data visualization

### References

1. Camacho, E. F., & Alba, C. B. (2013). _Model Predictive Control_. Springer.
2. Parisio, A., et al. (2014). "A Model Predictive Control Approach to Microgrid Operation Optimization." _IEEE Transactions on Control Systems Technology_.
3. Parra, D., et al. (2015). "An interdisciplinary review of energy storage for communities." _Renewable and Sustainable Energy Reviews_.

## 👥 Contributors

**RVCE 2025-26 Team**

- Project Guide: [Name]
- Team Members: [Names]

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- **RVCE Department of Electrical Engineering** for project support
- **CVXPY Team** for the optimization framework
- **Streamlit** for the interactive dashboard framework
- **Open Power System Data** for dataset inspiration

## 📧 Contact

For questions or collaboration:

- Email: [your.email@rvce.edu.in]
- Project Repository: [GitHub URL]
- Documentation: [Docs URL]

---

**Built with ❤️ by RVCE 2025-26 | Powered by Python, Streamlit & CVXPY**

## 🚦 Project Status

- ✅ **Phase 1**: Data collection and preprocessing - COMPLETE
- ✅ **Phase 2**: Algorithm development (Rule-based & MPC) - COMPLETE
- ✅ **Phase 3**: Dashboard implementation - COMPLETE
- ✅ **Phase 4**: Testing and validation - COMPLETE
- 🔄 **Phase 5**: Real-world deployment - IN PROGRESS
- ⏳ **Phase 6**: Performance optimization - PLANNED

## 📈 Future Enhancements

- [ ] Machine learning-based solar forecasting
- [ ] Multi-battery support
- [ ] Grid ancillary services (frequency regulation)
- [ ] Electric vehicle charging integration
- [ ] Real-time weather API integration
- [ ] Historical performance analytics
- [ ] Mobile app for monitoring
- [ ] IoT device integration (MQTT)

## 🔗 Related Projects

- [PySAM](https://github.com/NREL/pysam) - Solar energy simulation
- [pvlib-python](https://github.com/pvlib/pvlib-python) - PV system modeling
- [OpenEMS](https://github.com/OpenEMS/openems) - Energy management system

---

_Last Updated: January 2026_
