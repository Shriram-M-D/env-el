"""
Visualization utilities for Streamlit dashboard
"""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Dict, Optional


def plot_data_preview(df: pd.DataFrame) -> go.Figure:
    """
    Plot raw data preview
    
    Args:
        df: DataFrame with timestamp, solar_kwh, load_kwh
        
    Returns:
        Plotly figure
    """
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['solar_kwh'],
        name='Solar Generation',
        mode='lines',
        line=dict(color='#FFD700', width=2),
        fill='tozeroy',
        fillcolor='rgba(255, 215, 0, 0.3)'
    ))
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['load_kwh'],
        name='Load Demand',
        mode='lines',
        line=dict(color='#1f77b4', width=2),
        fill='tozeroy',
        fillcolor='rgba(31, 119, 180, 0.3)'
    ))
    
    fig.update_layout(
        title='Solar Generation and Load Demand',
        xaxis_title='Time',
        yaxis_title='Power (kW)',
        hovermode='x unified',
        template='plotly_white',
        height=400
    )
    
    return fig


def plot_soc_and_flows(results: dict, timestamps: pd.DatetimeIndex, method: str = "") -> go.Figure:
    """
    Plot SOC with charge/discharge flows
    
    Args:
        results: Simulation results dictionary
        timestamps: Timestamp array
        method: Method name for title
        
    Returns:
        Plotly figure
    """
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=(f'State of Charge ({method})', 'Battery Power Flows'),
        vertical_spacing=0.15,
        row_heights=[0.5, 0.5]
    )
    
    # SOC plot
    soc_pct = results['soc'] * 100
    timestamps_soc = pd.date_range(
        start=timestamps[0],
        periods=len(soc_pct),
        freq='H'
    )
    
    fig.add_trace(
        go.Scatter(
            x=timestamps_soc,
            y=soc_pct,
            name='SOC',
            mode='lines',
            line=dict(color='#2ecc71', width=3),
            fill='tozeroy',
            fillcolor='rgba(46, 204, 113, 0.3)'
        ),
        row=1, col=1
    )
    
    # Add SOC limit lines
    fig.add_hline(y=90, line_dash="dash", line_color="red", 
                  annotation_text="Max SOC", row=1, col=1)
    fig.add_hline(y=10, line_dash="dash", line_color="orange",
                  annotation_text="Min SOC", row=1, col=1)
    
    # Charge/discharge bars
    fig.add_trace(
        go.Bar(
            x=timestamps,
            y=results['charge'],
            name='Charging',
            marker_color='#3498db',
            opacity=0.7
        ),
        row=2, col=1
    )
    
    fig.add_trace(
        go.Bar(
            x=timestamps,
            y=-results['discharge'],
            name='Discharging',
            marker_color='#e74c3c',
            opacity=0.7
        ),
        row=2, col=1
    )
    
    fig.update_xaxes(title_text="Time", row=2, col=1)
    fig.update_yaxes(title_text="SOC (%)", row=1, col=1)
    fig.update_yaxes(title_text="Power (kW)", row=2, col=1)
    
    fig.update_layout(
        height=700,
        hovermode='x unified',
        template='plotly_white',
        showlegend=True
    )
    
    return fig


def plot_energy_flows(results: dict, timestamps: pd.DatetimeIndex, method: str = "") -> go.Figure:
    """
    Plot stacked area chart of energy flows
    
    Args:
        results: Simulation results dictionary
        timestamps: Timestamp array
        method: Method name for title
        
    Returns:
        Plotly figure
    """
    fig = go.Figure()
    
    # Solar to load (direct use)
    solar_to_load = np.minimum(results['solar'], results['load'])
    
    # Solar to battery
    solar_to_battery = results['charge']
    
    # Solar to grid (export)
    solar_to_grid = results['grid_export']
    
    # Battery to load
    battery_to_load = results['discharge']
    
    # Grid to load
    grid_to_load = results['grid_import']
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=solar_to_load,
        name='Solar → Load',
        mode='lines',
        stackgroup='one',
        fillcolor='rgba(255, 215, 0, 0.7)',
        line=dict(width=0.5, color='#FFD700')
    ))
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=solar_to_battery,
        name='Solar → Battery',
        mode='lines',
        stackgroup='one',
        fillcolor='rgba(52, 152, 219, 0.7)',
        line=dict(width=0.5, color='#3498db')
    ))
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=battery_to_load,
        name='Battery → Load',
        mode='lines',
        stackgroup='two',
        fillcolor='rgba(46, 204, 113, 0.7)',
        line=dict(width=0.5, color='#2ecc71')
    ))
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=grid_to_load,
        name='Grid → Load',
        mode='lines',
        stackgroup='two',
        fillcolor='rgba(231, 76, 60, 0.7)',
        line=dict(width=0.5, color='#e74c3c')
    ))
    
    fig.update_layout(
        title=f'Energy Flows ({method})',
        xaxis_title='Time',
        yaxis_title='Power (kW)',
        hovermode='x unified',
        template='plotly_white',
        height=500
    )
    
    return fig


def plot_cost_comparison(rule_metrics: dict, mpc_metrics: dict) -> go.Figure:
    """
    Plot cost comparison bar chart
    
    Args:
        rule_metrics: Rule-based metrics
        mpc_metrics: MPC metrics
        
    Returns:
        Plotly figure
    """
    categories = ['Import Cost', 'Export Revenue', 'Net Cost']
    
    rule_values = [
        rule_metrics['cost_import_usd'],
        -rule_metrics['revenue_export_usd'],
        rule_metrics['net_cost_usd']
    ]
    
    mpc_values = [
        mpc_metrics['cost_import_usd'],
        -mpc_metrics['revenue_export_usd'],
        mpc_metrics['net_cost_usd']
    ]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Rule-Based',
        x=categories,
        y=rule_values,
        marker_color='#e74c3c',
        text=[f'${v:.2f}' for v in rule_values],
        textposition='auto'
    ))
    
    fig.add_trace(go.Bar(
        name='MPC',
        x=categories,
        y=mpc_values,
        marker_color='#3498db',
        text=[f'${v:.2f}' for v in mpc_values],
        textposition='auto'
    ))
    
    fig.update_layout(
        title='Cost Comparison',
        yaxis_title='Cost ($)',
        barmode='group',
        template='plotly_white',
        height=400
    )
    
    return fig


def plot_metrics_comparison(rule_metrics: dict, mpc_metrics: dict) -> go.Figure:
    """
    Plot metrics comparison radar chart
    
    Args:
        rule_metrics: Rule-based metrics
        mpc_metrics: MPC metrics
        
    Returns:
        Plotly figure
    """
    categories = [
        'Solar Utilization',
        'Self-Sufficiency',
        'Battery Efficiency'
    ]
    
    rule_values = [
        rule_metrics['solar_utilization_pct'],
        rule_metrics['self_sufficiency_pct'],
        rule_metrics['battery_efficiency_pct']
    ]
    
    mpc_values = [
        mpc_metrics['solar_utilization_pct'],
        mpc_metrics['self_sufficiency_pct'],
        mpc_metrics['battery_efficiency_pct']
    ]
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Rule-Based',
        x=categories,
        y=rule_values,
        marker_color='#e74c3c',
        text=[f'{v:.1f}%' for v in rule_values],
        textposition='auto'
    ))
    
    fig.add_trace(go.Bar(
        name='MPC',
        x=categories,
        y=mpc_values,
        marker_color='#3498db',
        text=[f'{v:.1f}%' for v in mpc_values],
        textposition='auto'
    ))
    
    fig.update_layout(
        title='Performance Metrics Comparison',
        yaxis_title='Percentage (%)',
        barmode='group',
        template='plotly_white',
        height=400
    )
    
    return fig


def plot_cumulative_cost(results_rule: dict, results_mpc: dict, timestamps: pd.DatetimeIndex) -> go.Figure:
    """
    Plot cumulative cost curves
    
    Args:
        results_rule: Rule-based results
        results_mpc: MPC results
        timestamps: Timestamp array
        
    Returns:
        Plotly figure
    """
    # Calculate cumulative costs
    cost_rule = results_rule['grid_import'] * results_rule['prices']
    cost_mpc = results_mpc['grid_import'] * results_mpc['prices']
    
    cum_cost_rule = np.cumsum(cost_rule)
    cum_cost_mpc = np.cumsum(cost_mpc)
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=cum_cost_rule,
        name='Rule-Based',
        mode='lines',
        line=dict(color='#e74c3c', width=3)
    ))
    
    fig.add_trace(go.Scatter(
        x=timestamps,
        y=cum_cost_mpc,
        name='MPC',
        mode='lines',
        line=dict(color='#3498db', width=3)
    ))
    
    fig.update_layout(
        title='Cumulative Cost Over Time',
        xaxis_title='Time',
        yaxis_title='Cumulative Cost ($)',
        hovermode='x unified',
        template='plotly_white',
        height=400
    )
    
    return fig
