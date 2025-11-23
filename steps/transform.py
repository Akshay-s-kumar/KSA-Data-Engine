from zenml import step
import pandas as pd
from typing import Dict, Optional, List
import re
from datetime import datetime


# Arabic-to-English Header Mapping (Safety Dictionary)
ARABIC_HEADER_MAP = {
    'المنطقة': 'Region',
    'منطقة': 'Region',
    'الإدارية': 'Administrative',
    'المدينة': 'City',
    'مدينة': 'City',
    'المحافظة': 'Governorate',
    'محافظة': 'Governorate',
    'السنة': 'Year',
    'سنة': 'Year',
    'التاريخ': 'Date',
    'تاريخ': 'Date',
    'القيمة': 'Value',
    'قيمة': 'Value',
    'العدد': 'Count',
    'عدد': 'Count',
    'الشهر': 'Month',
    'شهر': 'Month',
    'البلدية': 'Municipality',
    'بلدية': 'Municipality',
    'الجنس': 'Gender',
    'جنس': 'Gender',
    'العمر': 'Age',
    'عمر': 'Age'
}


def translate_arabic_headers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Translates Arabic column names to English using the safety dictionary.
    """
    new_columns = {}
    for col in df.columns:
        for arabic_term, english_term in ARABIC_HEADER_MAP.items():
            if arabic_term in str(col):
                new_columns[col] = english_term
                break
    
    if new_columns:
        df = df.rename(columns=new_columns)
        print(f"      🔤 Translated {len(new_columns)} Arabic headers")
    
    return df


def detect_geo_type(df: pd.DataFrame) -> str:
    """
    THE DETECTIVE: Determines geographic granularity by scanning column headers.
    """
    columns_lower = [str(col).lower() for col in df.columns]
    all_headers = ' '.join(columns_lower)
    
    city_keywords = ['city', 'municipality', 'governorate', 'مدينة', 'محافظة', 'بلدية']
    if any(keyword in all_headers for keyword in city_keywords):
        return "City"
    
    province_keywords = ['region', 'province', 'administrative area', 'منطقة', 'إدارية']
    if any(keyword in all_headers for keyword in province_keywords):
        return "Province"
    
    return "National"


def find_region_column(df: pd.DataFrame) -> tuple:
    """
    Finds the actual geographic region column, excluding frequency/temporal columns.
    
    Returns: (column_name, default_value)
    """
    # Keywords that indicate TEMPORAL data (not geographic)
    temporal_keywords = ['annually', 'quarterly', 'monthly', 'weekly', 'frequency', 'period']
    
    # Keywords that indicate GEOGRAPHIC data
    geo_keywords = ['region', 'city', 'admin', 'municipality', 'governorate', 'area', 'province', 'منطقة', 'مدينة', 'محافظة']
    
    for col in df.columns:
        col_lower = str(col).lower()
        
        # Skip if it's a temporal column
        if any(temp in col_lower for temp in temporal_keywords):
            continue
        
        # Check if it's a geographic column
        if any(geo in col_lower for geo in geo_keywords):
            # Verify the column has actual location names (not time periods)
            sample_values = df[col].astype(str).str.lower().unique()[:5]
            if not any(temporal in str(val) for val in sample_values for temporal in temporal_keywords):
                return col, df[col].iloc[0] if not df[col].empty else 'Kingdom of Saudi Arabia'
    
    return None, 'Kingdom of Saudi Arabia'


def find_date_components(df: pd.DataFrame) -> dict:
    """
    Finds year, month, day columns in the dataset.
    
    Returns: dict with 'year', 'month', 'day' keys
    """
    components = {'year': None, 'month': None, 'day': None}
    
    for col in df.columns:
        col_lower = str(col).lower()
        
        # Year column
        if 'year' in col_lower or 'سنة' in col_lower:
            components['year'] = col
        
        # Month column (check multiple patterns)
        elif any(term in col_lower for term in ['month', 'شهر', 'mm', 'mon']):
            components['month'] = col
        
        # Day column
        elif 'day' in col_lower or 'يوم' in col_lower:
            components['day'] = col
    
    # Sometimes date components are in fields like "fields.year", "fields.month"
    if not components['month']:
        for col in df.columns:
            if 'fields' in str(col).lower() and 'month' in str(col).lower():
                components['month'] = col
    
    return components


def parse_date_from_row(row, date_components: dict) -> pd.Timestamp:
    """
    Constructs a proper date from year/month/day components.
    """
    year = row.get(date_components['year']) if date_components['year'] else None
    month = row.get(date_components['month']) if date_components['month'] else 1
    day = row.get(date_components['day']) if date_components['day'] else 1
    
    try:
        # Convert to integers
        year = int(float(str(year))) if year and str(year) != 'nan' else None
        month = int(float(str(month))) if month and str(month) != 'nan' else 1
        day = int(float(str(day))) if day and str(day) != 'nan' else 1
        
        if year:
            return pd.Timestamp(year=year, month=month, day=day)
    except (ValueError, TypeError):
        pass
    
    return pd.NaT


def detect_frequency(df: pd.DataFrame, year_col: str, region_col: Optional[str]) -> str:
    """
    THE HYBRID ENGINE: Detects if data is Annual or Monthly.
    """
    if region_col and year_col in df.columns and region_col in df.columns:
        grouped = df.groupby([region_col, year_col]).size()
        max_rows = grouped.max() if not grouped.empty else 1
        
        if max_rows > 1:
            return "Monthly"
    
    return "Annual"


def extract_kpi_from_key(key: str) -> str:
    """
    Extracts the KPI name from the dataset key.
    Example: "KAPSARC_Population_xyz123" → "Population"
    """
    parts = key.split('_')
    if len(parts) >= 2:
        return parts[1].replace('_', ' ')
    return key


def is_categorical_column(df: pd.DataFrame, col: str) -> bool:
    """
    Determines if a column contains categorical data (Age groups, Gender, etc.)
    """
    col_lower = str(col).lower()
    
    # Check column name
    categorical_keywords = ['age', 'gender', 'sex', 'category', 'type', 'group', 'class', 'عمر', 'جنس']
    if any(keyword in col_lower for keyword in categorical_keywords):
        return True
    
    # Check if values look categorical (low cardinality with repeated values)
    unique_count = df[col].nunique()
    total_count = len(df[col])
    
    if unique_count < 20 and unique_count < total_count * 0.1:  # Less than 10% unique values
        return True
    
    return False


@step
def transform_data(
    raw_data: Dict[str, pd.DataFrame], 
    target_years: Optional[List[int]] = None
) -> pd.DataFrame:
    """
    Step 2: The Detective & Hybrid Engine (FIXED VERSION)
    
    Improvements:
    - Distinguishes geographic vs temporal columns
    - Properly parses year/month/day into dates
    - Detects categorical vs numeric columns
    - Handles Age groups and Gender categories
    """
    print(f"\n{'='*70}")
    print(f"⚙️ TRANSFORMATION PHASE INITIATED")
    print(f"{'='*70}")
    
    normalized_frames = []
    processing_stats = {
        'City': 0,
        'Province': 0,
        'National': 0,
        'Monthly': 0,
        'Annual': 0
    }

    for idx, (key, df) in enumerate(raw_data.items(), 1):
        print(f"\n[{idx}/{len(raw_data)}] Processing: {key}")
        print(f"{'-'*70}")
        
        if df.empty:
            print("   ⚠️ Empty DataFrame, skipping")
            continue
        
        try:
            # Extract KPI name from key
            kpi_name = extract_kpi_from_key(key)
            
            # Step 1: Translate Arabic headers
            df = translate_arabic_headers(df)
            
            # Step 2: Detect Geographic Type
            geo_type = detect_geo_type(df)
            print(f"   🗺️ Geographic Type: {geo_type}")
            processing_stats[geo_type] += 1
            
            # Step 3: Find date components (IMPROVED)
            date_components = find_date_components(df)
            year_col = date_components['year']
            month_col = date_components['month']
            
            if not year_col:
                print("   ⚠️ No year column found, skipping")
                continue
            
            print(f"   📅 Date components - Year: {year_col}, Month: {month_col}")
            
            # Step 4: Find Region column (FIXED)
            region_col, default_region = find_region_column(df)
            print(f"   🗺️ Region column: {region_col if region_col else 'None (using default)'}")
            
            # Step 5: Detect Frequency
            frequency = detect_frequency(df, year_col, region_col)
            print(f"   📊 Frequency: {frequency}")
            processing_stats[frequency] += 1
            
            # Step 6: Find Value column(s) - IMPROVED
            value_cols = []
            categorical_cols = {}
            metadata_keywords = ['source', 'dataset', 'note', 'id', 'code', 'indicator', 'fields', 'timestamp']
            
            for col in df.columns:
                col_lower = str(col).lower()
                
                # Skip date, region, metadata columns
                if col in [year_col, region_col, month_col, date_components['day']]:
                    continue
                
                if any(meta in col_lower for meta in metadata_keywords):
                    continue
                
                # Check if categorical (Age, Gender, etc.)
                if is_categorical_column(df, col):
                    categorical_cols[col] = df[col].copy()
                    print(f"   🏷️ Detected categorical column: {col}")
                    continue
                
                # Check for value columns
                value_keywords = ['value', 'count', 'rate', 'gdp', 'population', 'amount', 'total', 'قيمة', 'عدد']
                
                if any(term in col_lower for term in value_keywords):
                    value_cols.append(col)
                elif pd.api.types.is_numeric_dtype(df[col]):
                    if not col_lower.startswith('year') and not col_lower.endswith('id'):
                        value_cols.append(col)
            
            if not value_cols:
                print("   ⚠️ No value columns found, skipping")
                continue
            
            print(f"   📈 Found {len(value_cols)} value columns")
            
            # Step 7: Create normalized records
            for value_col in value_cols:
                clean_df = pd.DataFrame()
                
                # Normalize Year
                clean_df['Year'] = pd.to_numeric(df[year_col], errors='coerce')
                
                # FIXED: Create proper dates with month granularity
                if month_col:
                    clean_df['Date'] = df.apply(
                        lambda row: parse_date_from_row(row, date_components), 
                        axis=1
                    )
                else:
                    clean_df['Date'] = pd.to_datetime(df[year_col].astype(str) + '-01-01', errors='coerce')
                
                print(f"   📅 Date range: {clean_df['Date'].min()} to {clean_df['Date'].max()}")
                
                # Value column
                clean_df['Value'] = pd.to_numeric(df[value_col], errors='coerce')
                
                # KPI Name (Priority logic)
                if 'Indicator' in df.columns:
                    clean_df['KPI_Name'] = df['Indicator']
                elif value_col.lower() != 'value':
                    clean_df['KPI_Name'] = value_col
                else:
                    clean_df['KPI_Name'] = kpi_name
                
                # Add categorical columns as additional context
                for cat_col, cat_data in categorical_cols.items():
                    clean_df[cat_col] = cat_data
                
                # Metadata
                clean_df['Geo_Type'] = geo_type
                clean_df['Frequency'] = frequency
                
                # FIXED: Use actual region values
                if region_col:
                    clean_df['Region'] = df[region_col]
                else:
                    clean_df['Region'] = default_region
                
                clean_df['Source'] = key.split('_')[0]
                clean_df['Notes'] = f"Dataset: {key}"
                
                normalized_frames.append(clean_df)
            
            print(f"   ✅ Normalized successfully")
            
        except Exception as e:
            print(f"   ❌ Error processing {key}: {e}")
            import traceback
            traceback.print_exc()
            continue

    # Step 8: Merge all normalized frames
    if not normalized_frames:
        print("\n⚠️ No valid data frames to merge")
        return pd.DataFrame()

    print(f"\n{'='*70}")
    print(f"🔗 MERGING {len(normalized_frames)} NORMALIZED FRAMES")
    print(f"{'='*70}")
    
    merged_df = pd.concat(normalized_frames, ignore_index=True)
    
    # Drop rows with null values in critical columns
    merged_df.dropna(subset=['Value', 'Year'], inplace=True)
    
    # Step 9: Apply year filter
    if target_years and len(target_years) > 0:
        print(f"\n🔍 Filtering for years: {target_years}")
        initial_rows = len(merged_df)
        merged_df = merged_df[merged_df['Year'].isin(target_years)]
        filtered_rows = len(merged_df)
        print(f"   Rows before filter: {initial_rows}")
        print(f"   Rows after filter: {filtered_rows}")
        
        if merged_df.empty:
            print("   ⚠️ Warning: Year filter removed all data")
            return pd.DataFrame()
    
    # Step 10: Final column ordering (dynamic based on what we have)
    base_columns = ['Region', 'Geo_Type', 'Date', 'Frequency', 'KPI_Name', 'Value', 'Source', 'Notes']
    
    # Add any categorical columns (Age, Gender, etc.) before Source
    categorical_columns = [col for col in merged_df.columns if col not in base_columns]
    final_columns = base_columns[:5] + categorical_columns + base_columns[5:]
    
    # Only use columns that actually exist
    final_columns = [col for col in final_columns if col in merged_df.columns]
    merged_df = merged_df[final_columns]
    
    # Step 11: Summary statistics
    print(f"\n{'='*70}")
    print(f"✅ TRANSFORMATION COMPLETE")
    print(f"{'='*70}")
    print(f"📊 Final Dataset Shape: {merged_df.shape}")
    print(f"\nGeographic Distribution:")
    print(f"   - City-level datasets: {processing_stats['City']}")
    print(f"   - Province-level datasets: {processing_stats['Province']}")
    print(f"   - National-level datasets: {processing_stats['National']}")
    print(f"\nFrequency Distribution:")
    print(f"   - Monthly datasets: {processing_stats['Monthly']}")
    print(f"   - Annual datasets: {processing_stats['Annual']}")
    
    if not merged_df.empty:
        print(f"\nDate Range: {merged_df['Date'].min()} to {merged_df['Date'].max()}")
        print(f"Unique Regions: {merged_df['Region'].nunique()}")
        print(f"Unique KPIs: {merged_df['KPI_Name'].nunique()}")
        print(f"\nKPI Breakdown:")
        for kpi, count in merged_df['KPI_Name'].value_counts().head(10).items():
            print(f"   - {kpi}: {count} records")
    
    print(f"{'='*70}\n")
    
    return merged_df