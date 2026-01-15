# 🔧 Setup Guide - Optimized Solar Energy Management

Complete installation and configuration guide for the solar battery optimization system.

---

## 📋 Prerequisites

### System Requirements

- **Operating System**: Windows 10/11, macOS, Linux
- **Python**: 3.8 or higher (tested on 3.12)
- **RAM**: 4 GB minimum, 8 GB recommended
- **Storage**: 500 MB for dependencies + data

### Required Software

- Python 3.8+ with pip
- Git (optional, for cloning)
- Web browser (Chrome, Firefox, Edge, Safari)

---

## 🚀 Installation

### Method 1: Standard Installation

```bash
# 1. Clone or download the repository
git clone https://github.com/Shriram-M-D/optimized-solar-mpc.git
cd optimized-solar-mpc

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the application
streamlit run app.py

# 4. Open browser to http://localhost:8501
```

### Method 2: Virtual Environment (Recommended)

```bash
# 1. Create virtual environment
python -m venv venv

# 2. Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run application
streamlit run app.py
```

### Method 3: Conda Environment

```bash
# 1. Create conda environment
conda create -n solar-mpc python=3.12

# 2. Activate environment
conda activate solar-mpc

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run application
streamlit run app.py
```

---

## 📦 Dependencies

### Core Libraries

```txt
streamlit==1.38.0          # Web dashboard framework
numpy<2.0                  # Numerical computing (must be <2.0 for scipy compatibility)
pandas==2.2.2              # Data manipulation
cvxpy==1.5.3               # Convex optimization
scipy==1.13.1              # Scientific computing
plotly==5.24.1             # Interactive visualizations
pyyaml==6.0.2              # YAML configuration
pytest==8.3.3              # Testing framework
qpsolvers[open_source_solvers]  # Additional optimization solvers
```

### Installation Command

```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### 1. Streamlit Configuration

Located at `.streamlit/config.toml`:

```toml
[server]
headless = true
port = 8501
enableCORS = false
enableXsrfProtection = true

[browser]
gatherUsageStats = false

[theme]
base = "dark"
```

### 2. Battery Parameters

Located at `configs/default.yaml`:

```yaml
battery:
  capacity_kwh: 10.0
  max_power_kw: 5.0
  charge_efficiency: 0.95
  discharge_efficiency: 0.95
  soc_min: 0.1
  soc_max: 0.9

grid:
  price_flat: 0.157
  price_peak: 0.25
  price_offpeak: 0.10

mpc:
  horizon_hours: 24
  degradation_cost: 0.001
  export_price_ratio: 0.7
```

### 3. Runtime Configuration (Sidebar)

All parameters adjustable in the Streamlit sidebar:

- Battery capacity, power, efficiency
- Grid pricing (flat/time-of-use)
- MPC horizon and costs
- Data source and limits

---

## 🧪 Testing

### Run Unit Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Expected output:
# test_simulation.py::test_data_generation PASSED
# test_simulation.py::test_rule_based_simulation PASSED
# test_simulation.py::test_mpc_simulation PASSED
# test_simulation.py::test_metrics_calculation PASSED
# test_simulation.py::test_price_array PASSED
# ========================= 5 passed in 3.21s =========================
```

### Test Integration

```bash
# Quick integration test
python test_run.py

# Expected: Successful simulation with output metrics
```

---

## 📊 Data Setup

### Using Synthetic Data (Default)

1. Open http://localhost:8501
2. Select "Generate Synthetic" in sidebar
3. Choose weather condition (Clear/Cloudy/Mixed)
4. Set number of days (1-30)
5. Click "Run Simulation"

### Using Real Data (OPSD Dataset)

#### Download OPSD Household Data

1. Visit: https://data.open-power-system-data.org/household_data/
2. Download: `household_data_60min_singleindex.csv`
3. Place in a folder accessible to the app

#### Upload to Dashboard

1. Open http://localhost:8501
2. Select "Upload CSV" in sidebar
3. Click file uploader
4. Select `household_data_60min_singleindex.csv`
5. Set "Limit hours" to 168 (1 week) for fast testing
6. Click "Run Simulation"

#### Data Processing

The app automatically:

- Detects residential households with both PV and load data
- Prioritizes DE_KN_residential6 (best pairing: 21,521 hours)
- Converts cumulative meter readings to hourly differences
- Skips empty initial rows
- Validates data quality

### Custom CSV Format

```csv
timestamp,solar_kwh,load_kwh
2024-01-01 00:00:00,0.0,0.5
2024-01-01 01:00:00,0.0,0.4
2024-01-01 06:00:00,0.2,0.3
2024-01-01 07:00:00,0.8,0.4
...
```

**Requirements:**

- Hourly timestamps (or will be resampled)
- `solar_kwh`: Solar generation per hour
- `load_kwh`: Load consumption per hour
- Non-negative values
- Chronological order

---

## 🐛 Troubleshooting

### Issue 1: NumPy 2.x Compatibility Error

**Error:**

```
ImportError: numpy.core.multiarray failed to import
```

**Solution:**

```bash
pip uninstall numpy
pip install "numpy<2.0"
```

**Explanation:** NumPy 2.x breaks compatibility with scipy/cvxpy. Must use 1.x.

---

### Issue 2: CVXPY Solver Not Found

**Error:**

```
cvxpy.error.SolverError: The solver ECOS is not installed.
```

**Solution:**

```bash
pip install cvxpy[OSQP,SCS,CLARABEL]
# or
pip install qpsolvers[open_source_solvers]
```

**Explanation:** CVXPY requires external solvers. App uses OSQP → SCS → CLARABEL fallback.

---

### Issue 3: Data Upload Error - "Series is ambiguous"

**Error:**

```
ValueError: The truth value of a Series is ambiguous
```

**Solution:** Fixed in latest version. If persists:

- Ensure CSV has unique column names
- Check for duplicate timestamp entries
- Update to latest code version

**Explanation:** Multiple columns with same name caused pandas Series ambiguity. Fixed by household pairing logic.

---

### Issue 4: All Zero Solar/Load Data

**Symptoms:** Data Preview shows 0.0 kWh for solar or load

**Causes & Solutions:**

1. **Empty starting rows:** Fixed automatically - app skips to first non-zero row
2. **Wrong columns selected:** App now prioritizes residential households with both PV + grid_import
3. **All NaN values:** App filters rows where both solar and load have data
4. **Data limit too small:** Increase "Limit hours" slider beyond empty data range

**Verification:**

```python
# Debug script already provided: debug_load.py
python debug_load.py
```

---

### Issue 5: Slow MPC Simulation

**Symptoms:** MPC takes >30 seconds for 168 hours

**Solutions:**

1. **Reduce horizon:**

   - Sidebar: Set "Forecast Horizon" to 12-18 hours
   - Default 24h is optimal balance

2. **Limit data:**

   - Sidebar: Set "Limit hours" to 168 (1 week)
   - Don't use full 38K hours for testing

3. **Check solver:**
   - Terminal shows solver used (OSQP fastest)
   - Warnings "Solution may be inaccurate" are normal

**Expected Performance:**

- 168 hours @ 24h horizon: 3-5 seconds
- 720 hours @ 24h horizon: 15-20 seconds
- 8760 hours @ 24h horizon: 3-5 minutes

---

### Issue 6: FutureWarning - 'H' deprecated

**Warning:**

```
FutureWarning: 'H' is deprecated and will be removed in a future version, please use 'h' instead.
```

**Status:** Cosmetic warning, doesn't affect functionality

**Fix (optional):**

- Will be addressed in pandas 3.0 update
- Change `freq='H'` to `freq='h'` in viz.py and data_loader.py

---

### Issue 7: Streamlit CORS Warning

**Warning:**

```
Warning: the config option 'server.enableCORS=false' is not compatible with 'server.enableXsrfProtection=true'
```

**Status:** Informational, doesn't affect local usage

**Explanation:** Streamlit enforces CSRF protection. Warning can be ignored for local development.

---

### Issue 8: Port Already in Use

**Error:**

```
OSError: [Errno 48] Address already in use
```

**Solution:**

```bash
# Find process using port 8501
# Windows:
netstat -ano | findstr :8501
taskkill /PID <PID> /F

# macOS/Linux:
lsof -ti:8501 | xargs kill -9

# Or use different port:
streamlit run app.py --server.port 8502
```

---

## 🔍 Verification

### Post-Installation Checklist

- [ ] Dependencies installed without errors
- [ ] `pytest tests/ -v` shows 5/5 passing
- [ ] `streamlit run app.py` starts without errors
- [ ] Browser opens to http://localhost:8501
- [ ] Synthetic data generates and simulates successfully
- [ ] Rule-based and MPC tabs show results
- [ ] Comparison tab displays cost savings
- [ ] Download JSON works without errors

### Expected First Run

1. **Data Preview Tab:**

   - 24 hours of synthetic data (Clear weather, 1 day default)
   - Solar peaks around 6-8 kW during midday
   - Load varies 0.5-3 kW

2. **Rule-Based Tab:**

   - Battery charges during solar peak
   - Discharges during evening load
   - SOC oscillates between 10-90%
   - Metrics show ~55% grid dependence

3. **MPC Tab:**

   - Similar pattern but optimized timing
   - Higher battery utilization
   - Strategic grid import during low prices
   - Warnings "Solution may be inaccurate" are normal

4. **Comparison Tab:**
   - MPC shows 15-25% cost savings
   - Similar solar utilization
   - Download JSON produces valid file

---

## 📁 File Structure Reference

```
optimized-solar-mpc/
├── app.py                          # Main Streamlit dashboard
├── src/
│   ├── __init__.py
│   ├── data_loader.py              # CSV loading, data processing
│   ├── simulation.py               # Battery simulation engine
│   ├── rule_based.py               # Rule-based controller
│   ├── mpc.py                      # MPC optimization (CVXPY)
│   ├── metrics.py                  # KPI calculations
│   └── viz.py                      # Plotly visualizations
├── tests/
│   ├── __init__.py
│   └── test_simulation.py          # Unit tests
├── configs/
│   └── default.yaml                # Default parameters
├── .streamlit/
│   └── config.toml                 # Streamlit configuration
├── requirements.txt                # Python dependencies
├── README.md                       # Project overview
├── SETUP.md                        # This file
├── .gitignore                      # Git ignore rules
└── test_run.py                     # Quick integration test
```

---

## 🌐 Deployment (Optional)

### Streamlit Cloud

1. Push repository to GitHub
2. Visit https://streamlit.io/cloud
3. Connect GitHub repository
4. Deploy with one click
5. Share public URL

### Local Network Access

```bash
streamlit run app.py --server.address 0.0.0.0
```

Access from other devices: `http://<your-ip>:8501`

---

## 🆘 Getting Help

### Common Issues

- Check this guide's Troubleshooting section
- Review error messages carefully
- Ensure all dependencies installed correctly
- Try with synthetic data before uploading CSV

### Debug Mode

```bash
# Enable debug logging
streamlit run app.py --logger.level debug
```

### Testing Components

```python
# Test data loading
python -c "from src.data_loader import generate_synthetic_24h; print(generate_synthetic_24h())"

# Test MPC
python -c "from src.mpc import mpc_optimize; import numpy as np; print(mpc_optimize(np.ones(24), np.ones(24), 0.5, np.ones(24)))"
```

---

## ✅ Ready to Use!

After completing setup:

1. ✅ Run `streamlit run app.py`
2. ✅ Open http://localhost:8501
3. ✅ Generate synthetic data or upload CSV
4. ✅ Click "Run Simulation"
5. ✅ Explore all 4 tabs
6. ✅ Compare Rule-Based vs MPC performance
7. ✅ Download JSON comparison report

**Enjoy optimizing solar energy! ⚡**
