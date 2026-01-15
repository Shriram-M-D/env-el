"""
Analyze OPSD household data files to determine best file for upload
"""
import pandas as pd
import os

data_dir = r"d:\environmentEL\opsd-household_data-2020-04-15"

print("=" * 80)
print("OPSD HOUSEHOLD DATA ANALYSIS")
print("=" * 80)

# Check all CSV files
files = {
    "1-minute": "household_data_1min_singleindex.csv",
    "15-minute": "household_data_15min_singleindex.csv",
    "60-minute (HOURLY)": "household_data_60min_singleindex.csv"
}

print("\n📊 FILE OVERVIEW:\n")
for name, filename in files.items():
    filepath = os.path.join(data_dir, filename)
    filesize_mb = os.path.getsize(filepath) / (1024 * 1024)
    
    # Quick peek
    df = pd.read_csv(filepath, nrows=5)
    print(f"{name:25} | Size: {filesize_mb:6.1f} MB | Columns: {len(df.columns):3}")

print("\n" + "=" * 80)
print("RECOMMENDED FILE: household_data_60min_singleindex.csv")
print("=" * 80)

# Analyze the 60-minute file in detail
print("\n🔍 DETAILED ANALYSIS OF 60-MINUTE FILE:\n")

df_60min = pd.read_csv(os.path.join(data_dir, "household_data_60min_singleindex.csv"))

print(f"Total rows: {len(df_60min):,}")
print(f"Total columns: {len(df_60min.columns)}")
print(f"Date range: {df_60min['utc_timestamp'].iloc[0]} to {df_60min['utc_timestamp'].iloc[-1]}")
print(f"Duration: ~{len(df_60min) / 24 / 365:.1f} years of hourly data\n")

# Find columns with most data (potential solar/load candidates)
print("📈 TOP 20 COLUMNS BY DATA AVAILABILITY:\n")
data_coverage = df_60min.notna().sum().sort_values(ascending=False)
for i, (col, count) in enumerate(data_coverage.head(20).items(), 1):
    pct = count / len(df_60min) * 100
    print(f"{i:2}. {col:50} | {count:6,} rows ({pct:5.1f}%)")

# Identify PV (solar) and grid_import (load) columns
print("\n⚡ POTENTIAL SOLAR GENERATION COLUMNS (PV):\n")
pv_cols = [col for col in df_60min.columns if '_pv' in col.lower()]
for col in pv_cols[:10]:
    count = df_60min[col].notna().sum()
    pct = count / len(df_60min) * 100
    print(f"   {col:50} | {count:6,} rows ({pct:5.1f}%)")

print("\n🏠 POTENTIAL LOAD CONSUMPTION COLUMNS (GRID_IMPORT):\n")
load_cols = [col for col in df_60min.columns if 'grid_import' in col.lower()]
for col in load_cols[:10]:
    count = df_60min[col].notna().sum()
    pct = count / len(df_60min) * 100
    print(f"   {col:50} | {count:6,} rows ({pct:5.1f}%)")

# Find best household with both PV and load data
print("\n🏆 BEST HOUSEHOLDS WITH BOTH SOLAR & LOAD DATA:\n")

households = {}
for col in df_60min.columns:
    if 'residential' in col.lower():
        # Extract household ID
        parts = col.split('_')
        if len(parts) >= 3:
            hh_id = '_'.join(parts[:3])  # e.g., DE_KN_residential3
            if hh_id not in households:
                households[hh_id] = {'pv': None, 'load': None}
            
            if '_pv' in col:
                households[hh_id]['pv'] = col
            elif 'grid_import' in col:
                households[hh_id]['load'] = col

for hh_id, cols in households.items():
    if cols['pv'] and cols['load']:
        pv_data = df_60min[cols['pv']].notna().sum()
        load_data = df_60min[cols['load']].notna().sum()
        pv_pct = pv_data / len(df_60min) * 100
        load_pct = load_data / len(df_60min) * 100
        
        print(f"\n   {hh_id}:")
        print(f"      Solar (PV):     {cols['pv']:45} | {pv_data:6,} rows ({pv_pct:5.1f}%)")
        print(f"      Load (Import):  {cols['load']:45} | {load_data:6,} rows ({load_pct:5.1f}%)")

# Sample data from best household
print("\n" + "=" * 80)
print("📝 RECOMMENDED COLUMNS TO USE:")
print("=" * 80)

# residential3 has good PV data
best_household = "DE_KN_residential3"
timestamp_col = "utc_timestamp"
pv_col = f"{best_household}_pv"
load_col = f"{best_household}_grid_import"

print(f"\nHousehold: {best_household}")
print(f"Timestamp: {timestamp_col}")
print(f"Solar:     {pv_col}")
print(f"Load:      {load_col}\n")

# Show sample data
sample = df_60min[[timestamp_col, pv_col, load_col]].dropna().head(20)
print("Sample data (first 20 rows with both PV and load):\n")
print(sample.to_string(index=False))

print("\n" + "=" * 80)
print("🎯 INSTRUCTIONS FOR STREAMLIT APP:")
print("=" * 80)
print("""
1. Upload file: household_data_60min_singleindex.csv
2. The app will automatically detect:
   - timestamp column (utc_timestamp or cet_cest_timestamp)
   - solar columns (any with 'pv' in name)
   - load columns (any with 'grid_import' in name)
3. The data_loader.py already handles column mapping automatically!
4. Expected to work without modification!
""")

print("\n✅ Analysis complete! Use household_data_60min_singleindex.csv in the app.")
