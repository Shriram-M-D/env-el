"""Check which residential household has both PV and load data"""
import pandas as pd

df = pd.read_csv(r'd:\environmentEL\opsd-household_data-2020-04-15\household_data_60min_singleindex.csv')

print("=" * 80)
print("HOUSEHOLD PAIRING ANALYSIS")
print("=" * 80)

# Find all residential households
households = set()
for col in df.columns:
    if 'residential' in col.lower():
        parts = col.split('_')
        if len(parts) >= 3:
            hh = '_'.join(parts[:3])
            households.add(hh)

print(f"\nFound {len(households)} residential households\n")

# For each household, check if it has both PV and load data
results = []
for hh in sorted(households):
    pv_col = f"{hh}_pv"
    load_col = f"{hh}_grid_import"
    
    has_pv = pv_col in df.columns
    has_load = load_col in df.columns
    
    if has_pv and has_load:
        pv_count = df[pv_col].notna().sum()
        load_count = df[load_col].notna().sum()
        
        # Find rows where BOTH are non-null and non-zero
        both_valid = df[(df[pv_col].notna() & (df[pv_col] > 0)) & 
                        (df[load_col].notna() & (df[load_col] > 0))]
        both_count = len(both_valid)
        
        pv_mean = df[pv_col].mean()
        load_mean = df[load_col].mean()
        
        results.append({
            'household': hh,
            'pv_rows': pv_count,
            'load_rows': load_count,
            'both_rows': both_count,
            'pv_mean': pv_mean,
            'load_mean': load_mean,
            'score': both_count  # Prioritize by rows with both
        })

# Sort by score
results.sort(key=lambda x: x['score'], reverse=True)

print(f"{'Household':<25} {'PV Rows':<10} {'Load Rows':<10} {'Both Valid':<12} {'PV Mean':<10} {'Load Mean':<10}")
print("-" * 90)
for r in results:
    print(f"{r['household']:<25} {r['pv_rows']:<10} {r['load_rows']:<10} {r['both_rows']:<12} {r['pv_mean']:<10.2f} {r['load_mean']:<10.2f}")

print("\n" + "=" * 80)
print(f"🏆 BEST HOUSEHOLD: {results[0]['household']}")
print(f"   Rows with both PV and load: {results[0]['both_rows']}")
print("=" * 80)
