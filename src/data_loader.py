"""
Data loader module for solar energy data processing
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Tuple


def load_data(file_path: str) -> pd.DataFrame:
    """
    Load data from CSV file
    
    Args:
        file_path: Path to CSV file
        
    Returns:
        DataFrame with columns: timestamp, solar_kwh, load_kwh
    """
    try:
        df = pd.read_csv(file_path)
        
        # Ensure timestamp column exists
        if 'timestamp' not in df.columns:
            if 'utc_timestamp' in df.columns:
                df['timestamp'] = df['utc_timestamp']
            elif df.index.name == 'utc_timestamp' or 'utc_timestamp' in str(df.index):
                df = df.reset_index()
                df['timestamp'] = df['utc_timestamp']
        
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Find households with BOTH solar (PV) and load (grid_import) columns
        # This ensures we select paired data from the same household
        households = {}
        for col in df.columns:
            col_lower = col.lower()
            # Extract household identifier (e.g., "DE_KN_residential3")
            if 'residential' in col_lower or 'industrial' in col_lower:
                parts = col.split('_')
                if len(parts) >= 3:
                    hh_id = '_'.join(parts[:3])
                    if hh_id not in households:
                        households[hh_id] = {'pv': None, 'load': None}
                    
                    if 'pv' in col_lower and households[hh_id]['pv'] is None:
                        households[hh_id]['pv'] = col
                    elif 'grid_import' in col_lower and households[hh_id]['load'] is None:
                        households[hh_id]['load'] = col
        
        # Score each household by data completeness (prefer residential, count valid rows)
        best_household = None
        best_score = 0
        solar_col = None
        load_col = None
        
        for hh_id, cols in households.items():
            if cols['pv'] and cols['load']:
                # Count rows where BOTH columns have data
                pv_valid = df[cols['pv']].notna().sum()
                load_valid = df[cols['load']].notna().sum()
                both_valid = ((df[cols['pv']].notna()) & (df[cols['load']].notna())).sum()
                
                # Score: prioritize residential, then by data completeness
                score = both_valid
                if 'residential' in hh_id.lower():
                    score += 1000000  # Strong preference for residential
                
                if score > best_score:
                    best_score = score
                    best_household = hh_id
                    solar_col = cols['pv']
                    load_col = cols['load']
        
        # Create result dataframe with standard column names
        result_df = pd.DataFrame()
        result_df['timestamp'] = df['timestamp']
        result_df['solar_kwh'] = df[solar_col].copy() if solar_col else 0.0
        result_df['load_kwh'] = df[load_col].copy() if load_col else 0.0
        
        df = result_df
        
        # Keep only rows where both solar and load have non-null values
        df = df.dropna(subset=['solar_kwh', 'load_kwh'])
        df = df.reset_index(drop=True)
        
        # Check if data appears to be cumulative (monotonically increasing and large values)
        is_solar_cumulative = (df['solar_kwh'].max() > 1000) and (df['solar_kwh'].diff().dropna() >= -0.1).all()
        is_load_cumulative = (df['load_kwh'].max() > 1000) and (df['load_kwh'].diff().dropna() >= -0.1).all()
        
        if is_solar_cumulative:
            # Convert cumulative to hourly differences
            df['solar_kwh'] = df['solar_kwh'].diff().clip(lower=0)
            # Remove first row (NaN from diff)
            df = df.iloc[1:].reset_index(drop=True)
        
        if is_load_cumulative:
            # Convert cumulative to hourly differences  
            df['load_kwh'] = df['load_kwh'].diff().clip(lower=0)
            # Remove first row if not already removed
            if not is_solar_cumulative:
                df = df.iloc[1:].reset_index(drop=True)
        
        # Fill any remaining NaN
        df = df.fillna(0.0)
        
        # Skip initial rows that are all zeros (common in datasets with delayed recording start)
        # Find first row where either solar or load is non-zero
        first_nonzero = ((df['solar_kwh'] > 0) | (df['load_kwh'] > 0)).idxmax()
        if first_nonzero > 0:
            df = df.iloc[first_nonzero:].reset_index(drop=True)
        
        return df
        
    except Exception as e:
        raise ValueError(f"Error loading data from {file_path}: {str(e)}")


def validate_data(df: pd.DataFrame) -> bool:
    """
    Validate data format and content
    
    Args:
        df: DataFrame to validate
        
    Returns:
        True if valid, raises ValueError otherwise
    """
    # Check required columns
    required_cols = ['timestamp', 'solar_kwh', 'load_kwh']
    for col in required_cols:
        if col not in df.columns:
            raise ValueError(f"Missing required column: {col}")
    
    # Check for negative values (allow small negative values from noise)
    if (df['solar_kwh'] < -0.1).any():
        raise ValueError("Solar power has significant negative values")
    if (df['load_kwh'] < -0.1).any():
        raise ValueError("Load power has significant negative values")
    
    # Clip small negative values to zero
    df['solar_kwh'] = df['solar_kwh'].clip(lower=0)
    df['load_kwh'] = df['load_kwh'].clip(lower=0)
    
    # Check timestamp order
    if not df['timestamp'].is_monotonic_increasing:
        raise ValueError("Timestamps must be in increasing order")
    
    return True


def resample_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """
    Resample data to hourly intervals
    
    Args:
        df: DataFrame with timestamp index
        
    Returns:
        Hourly resampled DataFrame
    """
    df = df.copy()
    df.set_index('timestamp', inplace=True)
    
    # Resample to hourly, taking mean for power values
    df_hourly = df.resample('H').mean()
    
    # Fill any missing values with interpolation
    df_hourly = df_hourly.interpolate(method='linear')
    df_hourly = df_hourly.fillna(0)
    
    df_hourly = df_hourly.reset_index()
    
    return df_hourly


def generate_synthetic_24h(
    weather: str = "Clear",
    n_days: int = 7,
    start_date: Optional[datetime] = None
) -> pd.DataFrame:
    """
    Generate synthetic 24-hour solar and load data
    
    Args:
        weather: Weather condition ("Clear", "Cloudy", "Mixed")
        n_days: Number of days to generate
        start_date: Starting date (default: 2026-01-11)
        
    Returns:
        DataFrame with synthetic data
    """
    if start_date is None:
        start_date = datetime(2026, 1, 11, 0, 0, 0)
    
    hours = n_days * 24
    timestamps = [start_date + timedelta(hours=h) for h in range(hours)]
    
    solar_kwh = []
    load_kwh = []
    
    # Weather multipliers
    weather_factors = {
        "Clear": 1.0,
        "Cloudy": 0.6,
        "Mixed": 0.8
    }
    weather_factor = weather_factors.get(weather, 1.0)
    
    for i, ts in enumerate(timestamps):
        hour = ts.hour
        
        # Solar generation (bell curve during day)
        if 6 <= hour <= 18:
            # Peak at noon (hour 12)
            solar_base = 12 * np.exp(-0.15 * (hour - 12)**2)
            # Add some randomness
            solar_noise = np.random.normal(0, 0.5)
            solar = max(0, solar_base * weather_factor + solar_noise)
        else:
            solar = 0.0
        
        # Load profile (peaks in morning and evening)
        if 7 <= hour <= 9:  # Morning peak
            load_base = 4.5 + np.random.normal(0, 0.3)
        elif 18 <= hour <= 22:  # Evening peak
            load_base = 5.0 + np.random.normal(0, 0.4)
        elif 12 <= hour <= 14:  # Midday
            load_base = 3.0 + np.random.normal(0, 0.2)
        elif 0 <= hour <= 6:  # Night
            load_base = 1.0 + np.random.normal(0, 0.1)
        else:  # Other times
            load_base = 2.5 + np.random.normal(0, 0.2)
        
        load = max(0.5, load_base)
        
        solar_kwh.append(round(solar, 2))
        load_kwh.append(round(load, 2))
    
    df = pd.DataFrame({
        'timestamp': timestamps,
        'solar_kwh': solar_kwh,
        'load_kwh': load_kwh,
        'irradiance_whm2': [s * 100 for s in solar_kwh],
        'temperature_c': [18 + np.random.normal(0, 2) for _ in range(hours)]
    })
    
    return df


def prepare_data_for_simulation(
    df: pd.DataFrame,
    max_hours: Optional[int] = None
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Prepare data arrays for simulation
    
    Args:
        df: Input DataFrame
        max_hours: Maximum number of hours to use
        
    Returns:
        Tuple of (solar_array, load_array, timestamps_array)
    """
    if max_hours:
        df = df.head(max_hours)
    
    solar = df['solar_kwh'].values
    load = df['load_kwh'].values
    timestamps = df['timestamp'].values
    
    return solar, load, timestamps


def save_synthetic_sample():
    """
    Save a sample synthetic dataset to data/synthetic/
    """
    import os
    
    df = generate_synthetic_24h(weather="Clear", n_days=7)
    
    output_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'data', 'synthetic', 'sample_24h.csv'
    )
    
    df.to_csv(output_path, index=False)
    print(f"Saved synthetic sample to {output_path}")
    
    return output_path


if __name__ == "__main__":
    # Generate and save sample data
    save_synthetic_sample()


def generate_outage_schedule(
    n_steps: int,
    outage_hours: list = None,
    random_outages: bool = False,
    outage_probability: float = 0.1,
    min_outage_duration: int = 1,
    max_outage_duration: int = 4
) -> np.ndarray:
    """
    Generate a grid availability schedule for simulating power outages.
    
    This is designed for Indian scenarios where power cuts are common.
    
    Args:
        n_steps: Number of time steps (hours) in simulation
        outage_hours: List of hours when scheduled outages occur (0-23).
                      e.g., [14, 15, 16] for 2 PM - 4 PM daily outage.
                      If None and random_outages is False, no outages.
        random_outages: If True, generate random outages based on probability
        outage_probability: Probability of outage starting in any given hour
                           (only used if random_outages is True)
        min_outage_duration: Minimum duration of random outage (hours)
        max_outage_duration: Maximum duration of random outage (hours)
        
    Returns:
        numpy array of booleans where True = grid available, False = outage
    """
    grid_available = np.ones(n_steps, dtype=bool)
    
    # Apply scheduled outages (repeating daily pattern)
    if outage_hours:
        for i in range(n_steps):
            hour_of_day = i % 24
            if hour_of_day in outage_hours:
                grid_available[i] = False
    
    # Apply random outages
    if random_outages:
        i = 0
        while i < n_steps:
            # Check if outage starts at this hour
            if np.random.random() < outage_probability and grid_available[i]:
                # Determine outage duration
                duration = np.random.randint(min_outage_duration, max_outage_duration + 1)
                for j in range(i, min(i + duration, n_steps)):
                    grid_available[j] = False
                i += duration
            else:
                i += 1
    
    return grid_available


def get_outage_stats(grid_available: np.ndarray) -> dict:
    """
    Calculate statistics about the outage schedule.
    
    Args:
        grid_available: Boolean array (True = grid on, False = outage)
        
    Returns:
        Dictionary with outage statistics
    """
    total_hours = len(grid_available)
    outage_hours = np.sum(~grid_available)
    outage_pct = (outage_hours / total_hours) * 100 if total_hours > 0 else 0
    
    # Count number of separate outage events
    outage_events = 0
    in_outage = False
    for available in grid_available:
        if not available and not in_outage:
            outage_events += 1
            in_outage = True
        elif available:
            in_outage = False
    
    # Calculate average outage duration
    avg_duration = outage_hours / outage_events if outage_events > 0 else 0
    
    return {
        'total_hours': total_hours,
        'outage_hours': int(outage_hours),
        'outage_pct': round(outage_pct, 1),
        'outage_events': outage_events,
        'avg_duration_hours': round(avg_duration, 1)
    }


