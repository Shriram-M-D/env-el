"""Debug script to test data loading"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from data_loader import load_data
import pandas as pd

print("=" * 80)
print("DEBUGGING DATA LOAD")
print("=" * 80)

file_path = r'd:\environmentEL\opsd-household_data-2020-04-15\household_data_60min_singleindex.csv'

try:
    print("\n1. Loading data...")
    df = load_data(file_path)
    
    print(f"\n2. Loaded DataFrame shape: {df.shape}")
    print(f"   Columns: {list(df.columns)}")
    
    print(f"\n3. Data summary:")
    print(f"   Solar - min: {df['solar_kwh'].min():.4f}, max: {df['solar_kwh'].max():.4f}, mean: {df['solar_kwh'].mean():.4f}")
    print(f"   Load  - min: {df['load_kwh'].min():.4f}, max: {df['load_kwh'].max():.4f}, mean: {df['load_kwh'].mean():.4f}")
    
    print(f"\n4. Non-zero counts:")
    print(f"   Solar non-zero: {(df['solar_kwh'] > 0).sum()} out of {len(df)}")
    print(f"   Load non-zero:  {(df['load_kwh'] > 0).sum()} out of {len(df)}")
    
    print(f"\n5. First 20 rows:")
    print(df.head(20).to_string())
    
    print(f"\n6. Rows with both solar and load > 0:")
    both = df[(df['solar_kwh'] > 0) & (df['load_kwh'] > 0)]
    print(f"   Count: {len(both)}")
    if len(both) > 0:
        print(both.head(10).to_string())
    
    print("\n" + "=" * 80)
    print("✅ Data loaded successfully!")
    
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
