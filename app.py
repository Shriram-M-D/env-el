"""
Solar Battery Optimizer
Main Streamlit Dashboard Application

Enhanced for India-specific scenarios:
- Power outage simulation and resilience
- Emergency reserve for load shedding
- Battery health optimization
"""

import streamlit as st
import pandas as pd
import numpy as np
import yaml
import json
from datetime import datetime
import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))


def convert_to_json_serializable(obj):
    """Convert numpy types to native Python types for JSON serialization"""
    if isinstance(obj, dict):
        return {key: convert_to_json_serializable(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_json_serializable(item) for item in obj]
    elif isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    else:
        return obj

from src.data_loader import load_data, generate_synthetic_24h, validate_data, resample_hourly, generate_outage_schedule, get_outage_stats
from src.simulation import SolarBatterySim, create_price_array
from src.metrics import compare_metrics, calculate_kpis, calculate_roi_metrics, get_mpc_advantages_summary
from src.viz import (
    plot_data_preview,
    plot_soc_and_flows,
    plot_energy_flows,
    plot_cost_comparison,
    plot_metrics_comparison,
    plot_cumulative_cost
)

# Page configuration
st.set_page_config(
    page_title="Solar Battery Optimizer",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #2c3e50;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #7f8c8d;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3498db;
    }
    .improvement {
        color: #27ae60;
        font-weight: bold;
    }
    .degradation {
        color: #e74c3c;
        font-weight: bold;
    }
    .india-section {
        background-color: #fff3cd;
        padding: 0.5rem;
        border-radius: 0.5rem;
        margin-bottom: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

# Title
st.markdown('<div class="main-header">⚡ Solar Battery Optimizer</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Optimized Solar Energy Management Through Predictive Control</div>', unsafe_allow_html=True)

# Load configuration
@st.cache_data
def load_config():
    config_path = os.path.join(os.path.dirname(__file__), 'configs', 'default.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

config = load_config()

# Sidebar
st.sidebar.header("⚙️ Configuration")

# Data source
data_source = st.sidebar.radio(
    "Data Source",
    ["Generate Synthetic", "Upload CSV"],
    index=0
)

uploaded_file = None
max_hours = None
if data_source == "Upload CSV":
    uploaded_file = st.sidebar.file_uploader(
        "Upload CSV file",
        type=['csv'],
        help="CSV with columns: timestamp, solar_kwh, load_kwh"
    )
    
    if uploaded_file is not None:
        max_hours = st.sidebar.number_input(
            "Limit hours (for faster simulation)",
            min_value=24,
            max_value=10000,
            value=168,
            step=24,
            help="Use fewer hours for faster MPC (168 hours = 1 week)"
        )

# Weather condition for synthetic data
weather = st.sidebar.selectbox(
    "Weather Condition",
    ["Clear", "Cloudy", "Mixed"],
    index=0,
    help="Affects solar generation in synthetic data"
)

# Simulation days
n_days = st.sidebar.slider(
    "Simulation Days",
    min_value=1,
    max_value=30,
    value=7,
    help="Number of days to simulate"
)

# Battery configuration
st.sidebar.subheader("🔋 Battery Settings")

battery_capacity = st.sidebar.slider(
    "Capacity (kWh)",
    min_value=5.0,
    max_value=20.0,
    value=10.0,
    step=1.0
)

max_power = st.sidebar.slider(
    "Max Power (kW)",
    min_value=2.0,
    max_value=10.0,
    value=5.0,
    step=0.5
)

# Grid pricing
st.sidebar.subheader("💰 Grid Pricing")

tou_enabled = st.sidebar.checkbox("Time-of-Use Pricing", value=False)

if not tou_enabled:
    grid_price = st.sidebar.slider(
        "Grid Price ($/kWh)",
        min_value=0.05,
        max_value=0.30,
        value=0.12,
        step=0.01
    )
else:
    grid_price = 0.12  # Base price for TOU

# MPC Settings
st.sidebar.subheader("🧠 MPC Settings")

mpc_horizon = st.sidebar.slider(
    "Forecast Horizon (hours)",
    min_value=12,
    max_value=48,
    value=24,
    step=6,
    help="Longer horizon helps MPC optimize better but slower computation"
)

# =====================================================
# INDIA-SPECIFIC SETTINGS
# =====================================================
st.sidebar.subheader("🇮🇳 India Settings")

outage_enabled = st.sidebar.checkbox(
    "Power Outage Simulation",
    value=False,
    help="Enable to simulate power cuts (load shedding)"
)

outage_hours = []
outage_random = False
outage_probability = 0.05
emergency_reserve = 0.0
battery_health_mode = False

if outage_enabled:
    outage_type = st.sidebar.radio(
        "Outage Type",
        ["Scheduled", "Random"],
        index=0,
        help="Scheduled = fixed hours daily, Random = probabilistic"
    )
    
    if outage_type == "Scheduled":
        outage_start = st.sidebar.slider(
            "Outage Start Hour",
            min_value=0,
            max_value=23,
            value=14,
            help="Hour when daily outage starts (24h format)"
        )
        outage_duration = st.sidebar.slider(
            "Outage Duration (hours)",
            min_value=1,
            max_value=6,
            value=2,
            help="Duration of daily scheduled outage"
        )
        outage_hours = list(range(outage_start, min(outage_start + outage_duration, 24)))
    else:
        outage_random = True
        outage_probability = st.sidebar.slider(
            "Outage Probability (%)",
            min_value=1,
            max_value=20,
            value=5,
            help="Chance of outage starting in any hour"
        ) / 100.0
    
    emergency_reserve = st.sidebar.slider(
        "Emergency Reserve (%)",
        min_value=0,
        max_value=50,
        value=30,
        help="Minimum battery charge to maintain for outages"
    ) / 100.0

battery_health_mode = st.sidebar.checkbox(
    "Battery Health Mode",
    value=False,
    help="Optimize for battery longevity (keep SoC 20-80%)"
)



# Run button
run_simulation = st.sidebar.button("▶️ Run Simulation", type="primary", use_container_width=True)

# Initialize session state
if 'simulation_run' not in st.session_state:
    st.session_state.simulation_run = False
    st.session_state.data = None
    st.session_state.rule_output = None
    st.session_state.mpc_output = None
    st.session_state.grid_available = None

# Main content
if run_simulation or st.session_state.simulation_run:
    
    with st.spinner("Loading data..."):
        # Load or generate data
        if data_source == "Upload CSV" and uploaded_file is not None:
            try:
                df = load_data(uploaded_file)
                validate_data(df)
                df = resample_hourly(df)
                
                # Limit data if requested
                if max_hours and len(df) > max_hours:
                    df = df.iloc[:max_hours].copy()
                    st.sidebar.warning(f"⚠️ Limited to {max_hours} hours (from {len(df)} total)")
                
                st.sidebar.success(f"✅ Loaded {len(df)} hours of data")
            except Exception as e:
                st.sidebar.error(f"❌ Error loading file: {str(e)}")
                st.stop()
        else:
            df = generate_synthetic_24h(weather=weather, n_days=n_days)
            st.sidebar.success(f"✅ Generated {n_days} days of synthetic data")
        
        st.session_state.data = df
    
    # Prepare simulation inputs
    solar = df['solar_kwh'].values
    load = df['load_kwh'].values
    timestamps = pd.to_datetime(df['timestamp'])
    n_steps = len(solar)
    
    # Create price array
    prices = create_price_array(
        n_steps=n_steps,
        base_price=grid_price,
        tou_enabled=tou_enabled,
        config=config
    )
    
    # Generate outage schedule if enabled
    grid_available = None
    if outage_enabled:
        grid_available = generate_outage_schedule(
            n_steps=n_steps,
            outage_hours=outage_hours if not outage_random else None,
            random_outages=outage_random,
            outage_probability=outage_probability
        )
        st.session_state.grid_available = grid_available
        
        # Show outage statistics
        outage_stats = get_outage_stats(grid_available)
        st.sidebar.info(
            f"⚡ Outages: {outage_stats['outage_hours']} hours "
            f"({outage_stats['outage_pct']:.1f}%) across {outage_stats['outage_events']} events"
        )
    
    # Run simulations
    with st.spinner("Running simulations..."):
        
        # Initialize simulator with India-specific settings
        sim = SolarBatterySim(
            capacity=battery_capacity,
            max_power=max_power,
            eff_charge=0.95,
            eff_discharge=0.95,
            initial_soc=0.5,
            soc_min=0.1,
            soc_max=0.9,
            timestep=1.0,
            degradation_cost=0.01,
            # India-specific
            emergency_reserve_soc=emergency_reserve,
            battery_health_mode=battery_health_mode,
            soc_healthy_min=0.2,
            soc_healthy_max=0.8
        )
        
        # Run both methods with grid availability
        rule_output = sim.run_rule_based(
            solar, load, prices, grid_available
        )
        mpc_output = sim.run_mpc(
            solar, load, prices, horizon=mpc_horizon,
            grid_available=grid_available
        )
        
        st.session_state.rule_output = rule_output
        st.session_state.mpc_output = mpc_output
        st.session_state.simulation_run = True
    
    st.success("✅ Simulation completed successfully!")
    
    # Tabs for results
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 Data Preview",
        "⚖️ Rule-Based Control",
        "🧠 Model Predictive Control",
        "⚡ Comparison",
        "🏆 MPC Advantages"
    ])
    
    with tab1:
        st.header("📊 Data Preview")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Solar", f"{np.sum(solar):.1f} kWh")
        with col2:
            st.metric("Total Load", f"{np.sum(load):.1f} kWh")
        with col3:
            st.metric("Data Points", len(solar))
        
        # Show outage info if enabled
        if outage_enabled and grid_available is not None:
            outage_stats = get_outage_stats(grid_available)
            st.info(
                f"⚡ **Power Outage Simulation Active**: "
                f"{outage_stats['outage_hours']} hours of outages "
                f"({outage_stats['outage_pct']:.1f}% of simulation)"
            )
        
        # Plot raw data
        fig_preview = plot_data_preview(df)
        st.plotly_chart(fig_preview, use_container_width=True)
        
        # Data table
        with st.expander("📋 View Raw Data"):
            st.dataframe(df.head(50), use_container_width=True)
        
        # Download data
        csv = df.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Data CSV",
            data=csv,
            file_name=f"solar_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    with tab2:
        st.header("⚖️ Rule-Based Control Results")
        
        rule_results = st.session_state.rule_output['results']
        rule_metrics = st.session_state.rule_output['metrics']
        
        # KPIs
        st.subheader("Key Performance Indicators")
        kpis = calculate_kpis(rule_metrics)
        
        cols = st.columns(3)
        for i, (key, value) in enumerate(kpis.items()):
            with cols[i % 3]:
                st.metric(key, value)
        
        # India-specific KPIs
        if outage_enabled:
            st.subheader("🇮🇳 Outage Resilience")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Outage Survival", f"{rule_metrics.get('outage_survival_pct', 100):.1f}%")
            with col2:
                st.metric("Unmet Load", f"{rule_metrics.get('total_unmet_load_kwh', 0):.2f} kWh")
            with col3:
                st.metric("Deep Discharge Events", rule_metrics.get('deep_discharge_events', 0))
        
        # SOC and flows
        st.subheader("Battery State and Power Flows")
        fig_soc = plot_soc_and_flows(rule_results, timestamps, "Rule-Based")
        st.plotly_chart(fig_soc, use_container_width=True)
        
        # Energy flows
        st.subheader("Energy Flow Distribution")
        fig_flows = plot_energy_flows(rule_results, timestamps, "Rule-Based")
        st.plotly_chart(fig_flows, use_container_width=True)
        
        # Detailed metrics
        with st.expander("📊 Detailed Metrics"):
            metrics_df = pd.DataFrame([rule_metrics]).T
            metrics_df.columns = ['Value']
            st.dataframe(metrics_df, use_container_width=True)
    
    with tab3:
        st.header("🧠 Model Predictive Control Results")
        
        mpc_results = st.session_state.mpc_output['results']
        mpc_metrics = st.session_state.mpc_output['metrics']
        
        # Optimization status
        status_counts = pd.Series(mpc_results.get('optimization_status', [])).value_counts()
        if len(status_counts) > 0:
            st.info(f"✅ Optimization Status: {status_counts.to_dict()}")
        
        # KPIs
        st.subheader("Key Performance Indicators")
        kpis = calculate_kpis(mpc_metrics)
        
        cols = st.columns(3)
        for i, (key, value) in enumerate(kpis.items()):
            with cols[i % 3]:
                st.metric(key, value)
        
        # India-specific KPIs
        if outage_enabled:
            st.subheader("🇮🇳 Outage Resilience")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Outage Survival", f"{mpc_metrics.get('outage_survival_pct', 100):.1f}%")
            with col2:
                st.metric("Unmet Load", f"{mpc_metrics.get('total_unmet_load_kwh', 0):.2f} kWh")
            with col3:
                st.metric("Deep Discharge Events", mpc_metrics.get('deep_discharge_events', 0))
        
        # Battery health metrics
        if battery_health_mode:
            st.subheader("🔋 Battery Health")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Time in Healthy Range", f"{mpc_metrics.get('healthy_time_pct', 0):.1f}%")
            with col2:
                st.metric("Est. Degradation", f"{mpc_metrics.get('estimated_degradation_pct', 0):.3f}%")
        
        # SOC and flows
        st.subheader("Battery State and Power Flows")
        fig_soc = plot_soc_and_flows(mpc_results, timestamps, "MPC")
        st.plotly_chart(fig_soc, use_container_width=True)
        
        # Energy flows
        st.subheader("Energy Flow Distribution")
        fig_flows = plot_energy_flows(mpc_results, timestamps, "MPC")
        st.plotly_chart(fig_flows, use_container_width=True)
        
        # Detailed metrics
        with st.expander("📊 Detailed Metrics"):
            metrics_df = pd.DataFrame([mpc_metrics]).T
            metrics_df.columns = ['Value']
            st.dataframe(metrics_df, use_container_width=True)
    
    with tab4:
        st.header("⚡ Performance Comparison")
        
        rule_metrics = st.session_state.rule_output['metrics']
        mpc_metrics = st.session_state.mpc_output['metrics']
        
        # Calculate comparison
        comparison = compare_metrics(rule_metrics, mpc_metrics)
        
        # Summary
        st.subheader("💡 Summary")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            savings = comparison['summary']['cost_savings_usd']
            savings_pct = comparison['summary']['cost_savings_pct']
            delta_color = "normal" if savings >= 0 else "inverse"
            st.metric(
                "Cost Savings (MPC vs Rule)",
                f"${savings:.2f}",
                f"{savings_pct:.1f}%",
                delta_color=delta_color
            )
        
        with col2:
            grid_improvement = rule_metrics['grid_dependence_pct'] - mpc_metrics['grid_dependence_pct']
            st.metric(
                "Grid Dependence Reduction",
                f"{mpc_metrics['grid_dependence_pct']:.1f}%",
                f"{-grid_improvement:.1f}%"
            )
        
        with col3:
            util_improvement = mpc_metrics['solar_utilization_pct'] - rule_metrics['solar_utilization_pct']
            st.metric(
                "Solar Utilization Improvement",
                f"{mpc_metrics['solar_utilization_pct']:.1f}%",
                f"{util_improvement:.1f}%"
            )
        
        # India-specific comparison
        if outage_enabled:
            st.subheader("🇮🇳 Outage Resilience Comparison")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                outage_improvement = comparison['summary'].get('outage_survival_improvement_pct', 0)
                st.metric(
                    "MPC Outage Survival Improvement",
                    f"{mpc_metrics.get('outage_survival_pct', 100):.1f}%",
                    f"+{outage_improvement:.1f}%"
                )
            
            with col2:
                rule_unmet = rule_metrics.get('total_unmet_load_kwh', 0)
                mpc_unmet = mpc_metrics.get('total_unmet_load_kwh', 0)
                unmet_reduction = rule_unmet - mpc_unmet
                st.metric(
                    "Unmet Load Reduction",
                    f"{mpc_unmet:.2f} kWh",
                    f"-{unmet_reduction:.2f} kWh"
                )
            
            with col3:
                degradation_reduction = comparison['summary'].get('degradation_reduction_pct', 0)
                st.metric(
                    "Battery Degradation Reduction",
                    f"{mpc_metrics.get('estimated_degradation_pct', 0):.3f}%",
                    f"-{degradation_reduction:.3f}%"
                )
        
        # Cost comparison
        st.subheader("💰 Cost Analysis")
        fig_cost = plot_cost_comparison(rule_metrics, mpc_metrics)
        st.plotly_chart(fig_cost, use_container_width=True)
        
        # Metrics comparison
        st.subheader("📈 Performance Metrics")
        col1, col2 = st.columns(2)
        
        with col1:
            fig_metrics = plot_metrics_comparison(rule_metrics, mpc_metrics)
            st.plotly_chart(fig_metrics, use_container_width=True)
        
        with col2:
            fig_cumcost = plot_cumulative_cost(
                st.session_state.rule_output['results'],
                st.session_state.mpc_output['results'],
                timestamps
            )
            st.plotly_chart(fig_cumcost, use_container_width=True)
        
        # Comparison table
        st.subheader("📊 Detailed Comparison")
        
        comparison_data = []
        comparison_keys = ['total_solar_kwh', 'total_load_kwh', 'total_grid_import_kwh',
                    'solar_utilization_pct', 'grid_dependence_pct', 'self_sufficiency_pct',
                    'battery_cycles', 'net_cost_usd']
        
        # Add India-specific keys if applicable
        if outage_enabled:
            comparison_keys.extend(['outage_survival_pct', 'total_unmet_load_kwh', 'deep_discharge_events'])
        if battery_health_mode:
            comparison_keys.extend(['healthy_time_pct', 'estimated_degradation_pct'])
        
        for key in comparison_keys:
            if key in comparison:
                comp = comparison[key]
                comparison_data.append({
                    'Metric': key.replace('_', ' ').title(),
                    'Rule-Based': comp['rule_based'],
                    'MPC': comp['mpc'],
                    'Difference': comp['difference'],
                    'Change (%)': comp['pct_change']
                })
        
        comparison_df = pd.DataFrame(comparison_data)
        st.dataframe(comparison_df, use_container_width=True)
        
        # Download comparison
        comparison_serializable = convert_to_json_serializable(comparison)
        comparison_json = json.dumps(comparison_serializable, indent=2)
        st.download_button(
            label="⬇️ Download Comparison JSON",
            data=comparison_json,
            file_name=f"comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
        
        # Download results CSV
        results_combined = pd.DataFrame({
            'timestamp': timestamps,
            'solar_kw': solar,
            'load_kw': load,
            'price_usd_kwh': prices,
            'rule_soc': st.session_state.rule_output['results']['soc'][:-1],
            'rule_charge': st.session_state.rule_output['results']['charge'],
            'rule_discharge': st.session_state.rule_output['results']['discharge'],
            'rule_grid_import': st.session_state.rule_output['results']['grid_import'],
            'mpc_soc': st.session_state.mpc_output['results']['soc'][:-1],
            'mpc_charge': st.session_state.mpc_output['results']['charge'],
            'mpc_discharge': st.session_state.mpc_output['results']['discharge'],
            'mpc_grid_import': st.session_state.mpc_output['results']['grid_import'],
        })
        
        # Add outage info if available
        if grid_available is not None:
            results_combined['grid_available'] = grid_available
            results_combined['rule_unmet_load'] = st.session_state.rule_output['results'].get('unmet_load', np.zeros(len(solar)))
            results_combined['mpc_unmet_load'] = st.session_state.mpc_output['results'].get('unmet_load', np.zeros(len(solar)))
        
        results_csv = results_combined.to_csv(index=False)
        st.download_button(
            label="⬇️ Download Results CSV",
            data=results_csv,
            file_name=f"results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    with tab5:
        st.header("🏆 MPC Advantages Over Rule-Based Control")
        
        st.markdown("""
        This section demonstrates **why MPC is superior** to simple rule-based control,
        especially for Indian scenarios with fixed electricity pricing and power outages.
        """)
        
        rule_metrics = st.session_state.rule_output['metrics']
        mpc_metrics = st.session_state.mpc_output['metrics']
        comparison = compare_metrics(rule_metrics, mpc_metrics)
        
        # Get config values for ROI calculation
        battery_cost = config.get('battery', {}).get('cost_inr', 60000)
        warranty_cycles = config.get('battery', {}).get('warranty_cycles', 4000)
        electricity_rate = config.get('grid', {}).get('base_price_inr', 6.50)
        usd_to_inr = config.get('india', {}).get('usd_to_inr', 84.0)
        
        # Calculate ROI metrics
        roi_metrics = calculate_roi_metrics(
            rule_metrics, mpc_metrics,
            simulation_days=n_days,
            battery_cost_inr=battery_cost,
            battery_warranty_cycles=warranty_cycles,
            electricity_rate_inr=electricity_rate,
            usd_to_inr=usd_to_inr
        )
        
        # Get advantages summary
        advantages = get_mpc_advantages_summary(roi_metrics, comparison, rule_metrics, mpc_metrics)
        
        # =====================================================
        # BATTERY LIFE EXTENSION (Key Metric)
        # =====================================================
        st.subheader("🔋 Battery Life Extension")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Rule-Based Battery Life",
                f"{roi_metrics['battery_life_rule_years']:.1f} years",
                help="Projected battery life with rule-based control"
            )
        
        with col2:
            st.metric(
                "MPC Battery Life",
                f"{roi_metrics['battery_life_mpc_years']:.1f} years",
                f"+{roi_metrics['life_extension_years']:.1f} years",
                delta_color="normal"
            )
        
        with col3:
            st.metric(
                "Life Extension",
                f"{roi_metrics['life_extension_pct']:.1f}%",
                help="How much longer the battery lasts with MPC"
            )
        
        st.info(f"""
        💡 **Why MPC extends battery life**: MPC keeps the battery in the healthy 20-80% SoC range,
        reducing stress on the cells. This translates to **{roi_metrics['life_extension_years']:.1f} extra years**
        of battery life worth approximately **₹{battery_cost * roi_metrics['life_extension_years'] / roi_metrics['battery_life_rule_years']:,.0f}**.
        """)
        
        # =====================================================
        # 10-YEAR TOTAL COST OF OWNERSHIP
        # =====================================================
        st.subheader("📊 10-Year Total Cost of Ownership (TCO)")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Rule-Based 10-Year TCO",
                f"₹{roi_metrics['tco_10yr_rule_inr']:,.0f}",
                help="Total electricity + battery replacement costs over 10 years"
            )
        
        with col2:
            st.metric(
                "MPC 10-Year TCO",
                f"₹{roi_metrics['tco_10yr_mpc_inr']:,.0f}",
                f"-₹{roi_metrics['tco_savings_10yr_inr']:,.0f}",
                delta_color="inverse"
            )
        
        with col3:
            tco_savings_pct = (roi_metrics['tco_savings_10yr_inr'] / roi_metrics['tco_10yr_rule_inr'] * 100) if roi_metrics['tco_10yr_rule_inr'] > 0 else 0
            st.metric(
                "TCO Savings",
                f"{tco_savings_pct:.1f}%",
                help="Percentage savings over 10 years"
            )
        
        # Battery replacements comparison
        col1, col2 = st.columns(2)
        with col1:
            st.warning(f"⚠️ **Rule-Based**: Requires **{roi_metrics['battery_replacements_rule']}** battery replacement(s) in 10 years")
        with col2:
            st.success(f"✅ **MPC**: Requires **{roi_metrics['battery_replacements_mpc']}** battery replacement(s) in 10 years")
        
        # =====================================================
        # ANNUAL ROI
        # =====================================================
        st.subheader("💰 Annual Return on Investment")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Daily Savings",
                f"₹{roi_metrics['daily_savings_inr']:.2f}/day",
                help="Daily cost savings with MPC"
            )
        
        with col2:
            st.metric(
                "Annual Savings",
                f"₹{roi_metrics['annual_savings_inr']:,.0f}/year",
                help="Projected annual cost savings"
            )
        
        with col3:
            # ROI calculation assuming software cost is negligible
            simple_roi = (roi_metrics['annual_savings_inr'] / battery_cost * 100) if battery_cost > 0 else 0
            st.metric(
                "Annual ROI on Battery",
                f"{simple_roi:.1f}%",
                help="Annual savings as percentage of battery cost"
            )
        
        # =====================================================
        # ALL MPC ADVANTAGES SUMMARY
        # =====================================================
        st.subheader("🎯 All MPC Advantages Summary")
        
        # Display each advantage as a card
        for key, adv in advantages.items():
            if adv['is_positive']:
                color = "✅"
            else:
                color = "⚠️"
            
            with st.expander(f"{color} {adv['title']}: {adv['metric']}", expanded=True):
                st.write(adv['detail'])
                if adv['improvement_pct'] != 0:
                    st.progress(min(abs(adv['improvement_pct']) / 100, 1.0))
        
        # =====================================================
        # INDIA-SPECIFIC PRICING INFO
        # =====================================================
        st.subheader("🇮🇳 India Electricity Pricing Used")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Electricity Rate", f"₹{electricity_rate:.2f}/kWh")
        with col2:
            st.metric("Battery Cost (10 kWh)", f"₹{battery_cost:,.0f}")
        with col3:
            st.metric("Warranty Cycles", f"{warranty_cycles:,}")
        
        st.caption("*Pricing based on average Indian residential electricity rates (June 2025). Actual savings may vary based on your state's tariff.*")



else:
    # Initial state - show instructions
    st.info("👈 Configure settings in the sidebar and click '▶️ Run Simulation' to begin")
    
    st.markdown("""
    ## 🎯 About This Project
    
    This dashboard demonstrates **Optimized Solar Energy Management Through Predictive Control**,
    comparing traditional rule-based battery control with advanced Model Predictive Control (MPC).
    
    ### Features:
    - 📊 **Real-time simulation** of solar battery systems
    - ⚖️ **Rule-based control**: Simple threshold-based battery management
    - 🧠 **Model Predictive Control**: Advanced optimization with forecasting
    - 📈 **Comprehensive metrics**: Cost, efficiency, and sustainability indicators
    - 🔄 **Interactive configuration**: Adjust battery capacity, pricing, and weather
    
    ### 🇮🇳 India-Specific Features:
    - ⚡ **Power Outage Simulation**: Model scheduled or random power cuts
    - 🔋 **Emergency Reserve**: Pre-charge battery before expected outages
    - 💚 **Battery Health Mode**: Optimize for battery longevity (20-80% SoC)
    - 📊 **Resilience Metrics**: Outage survival rate, unmet load tracking
    
    ### How to Use:
    1. Choose data source (synthetic or upload CSV)
    2. Configure battery and grid settings
    3. Enable India-specific features (outages, health mode)
    4. Click "Run Simulation"
    5. Explore results in different tabs
    
    ### Project Team: RVCE 2025-26
    """)
    
    # Show sample configuration
    with st.expander("📋 View Default Configuration"):
        st.json(config)

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #7f8c8d;'>Solar Battery Optimizer | "
    "Built with Streamlit & CVXPY | 🇮🇳 India-Optimized</div>",
    unsafe_allow_html=True
)
