import pandas as pd

df = pd.read_csv(r'd:\environmentEL\opsd-household_data-2020-04-15\household_data_60min_singleindex.csv')

pv_cols = [c for c in df.columns if '_pv' in c]
grid_cols = [c for c in df.columns if 'grid_import' in c]

print("=" * 60)
print("MAX VALUES IN OPSD DATASET")
print("=" * 60)

print("\nPV (Solar) Columns:")
for col in pv_cols[:8]:
    vals = df[col].dropna()
    if len(vals) > 0:
        print(f"  {col:45} max: {vals.max():8.2f} kWh")

print("\nGrid Import (Load) Columns:")
for col in grid_cols[:8]:
    vals = df[col].dropna()
    if len(vals) > 0:
        print(f"  {col:45} max: {vals.max():8.2f} kWh")

print("\n" + "=" * 60)
print("Overall max solar:", max([df[c].max() for c in pv_cols if df[c].notna().any()]))
print("Overall max load:", max([df[c].max() for c in grid_cols if df[c].notna().any()]))
