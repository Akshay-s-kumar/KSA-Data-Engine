from zenml import step
import pandas as pd
from typing import Dict, List, Optional

@step
def transform_data(
    raw_data: Dict[str, pd.DataFrame], 
    target_years: Optional[List[int]] = None
) -> pd.DataFrame:
    """
    Step 2: Normalizes, Filters by Year, Merges, and Pivots.
    """
    print("⚙️  Transforming Data...")
    normalized_frames = []

    for key, df in raw_data.items():
        clean_df = pd.DataFrame()
        
        # 1. Normalize 'Year'
        year_col = next((col for col in df.columns if 'year' in col.lower() or 'date' in col.lower()), None)
        if year_col:
            # Force year to numeric so we can filter (coerces errors to NaN)
            clean_df['Year'] = pd.to_numeric(df[year_col], errors='coerce')
        else:
            clean_df['Year'] = None

        # 2. Normalize 'Value'
        val_col = next((col for col in df.columns if 'value' in col.lower() or 'gdp' in col.lower() or 'rate' in col.lower()), None)
        if val_col:
            clean_df['Value'] = pd.to_numeric(df[val_col], errors='coerce')
        else:
            continue 

        # 3. KPI Name & Metadata
        if 'Indicator' in df.columns:
            clean_df['KPI_Name'] = df['Indicator']
        else:
            clean_df['KPI_Name'] = key

        # 4. Normalize Region
        region_col = next((col for col in df.columns if any(x in col.lower() for x in ['region', 'city', 'admin'])), None)
        clean_df['Region'] = df[region_col] if region_col else 'Kingdom of Saudi Arabia'
        clean_df['Source'] = df.get('Source', 'Unknown')

        normalized_frames.append(clean_df)

    if not normalized_frames:
        print("⚠️ No valid data frames to merge.")
        return pd.DataFrame()

    # 5. Merge
    long_df = pd.concat(normalized_frames, ignore_index=True)
    long_df.dropna(subset=['Value', 'Year'], inplace=True)
    
    # 6. FILTER YEARS (The New Logic)
    if target_years and len(target_years) > 0:
        print(f"   🔍 Filtering for years: {target_years}")
        # Keep rows where Year is in our target list
        long_df = long_df[long_df['Year'].isin(target_years)]
        
        if long_df.empty:
            print("⚠️ Warning: Data was found, but the year filter removed everything.")
            return pd.DataFrame()

    print(f"   Merged {len(long_df)} records matching criteria. Pivoting...")

    # 7. Pivot
    wide_df = long_df.pivot_table(
        index=['Region', 'Year', 'Source'], 
        columns='KPI_Name', 
        values='Value',
        aggfunc='first'
    ).reset_index()

    print(f"✅ Transformation complete. Final Shape: {wide_df.shape}")
    return wide_df