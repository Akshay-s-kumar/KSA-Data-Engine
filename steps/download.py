from zenml import step
import pandas as pd
import os
from datetime import datetime


@step(enable_cache=False)
def download_data(df: pd.DataFrame) -> str:
    """
    Step 3: Saves the final DataFrame to a local CSV file with timestamp.
    
    Features:
    - Timestamped filenames for version control
    - Absolute path reporting
    - Data validation before saving
    
    Args:
        df: Final processed DataFrame
    
    Returns:
        Status message with file path
    """
    print(f"\n{'='*70}")
    print(f"💾 DOWNLOAD PHASE INITIATED")
    print(f"{'='*70}")
    
    if df.empty:
        print("❌ No data to save - DataFrame is empty")
        return "No Data"
    
    # Generate timestamped filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ksa_granular_data_{timestamp}.csv"
    
    # Save to current working directory
    try:
        df.to_csv(filename, index=False, encoding='utf-8-sig')  # utf-8-sig for Arabic support
        
        file_size = os.path.getsize(filename)
        file_size_mb = file_size / (1024 * 1024)
        
        success_msg = f"""
{'='*70}
✅ SUCCESS! Data Export Complete
{'='*70}
📄 Filename: {filename}
📍 Location: {os.path.abspath(filename)}
📊 Records: {len(df):,}
📏 Columns: {len(df.columns)}
💽 File Size: {file_size_mb:.2f} MB
{'='*70}

Summary Statistics:
-------------------
Regions: {df['Region'].nunique()}
KPIs: {df['KPI_Name'].nunique()}
Date Range: {df['Date'].min()} to {df['Date'].max()}

Geographic Breakdown:
"""
        
        # Add geographic breakdown
        geo_counts = df['Geo_Type'].value_counts()
        for geo_type, count in geo_counts.items():
            success_msg += f"  - {geo_type}: {count:,} records\n"
        
        success_msg += f"\nFrequency Breakdown:\n"
        freq_counts = df['Frequency'].value_counts()
        for freq, count in freq_counts.items():
            success_msg += f"  - {freq}: {count:,} records\n"
        
        success_msg += f"{'='*70}"
        
        print(success_msg)
        return success_msg
        
    except Exception as e:
        error_msg = f"❌ Error saving file: {e}"
        print(error_msg)
        return error_msg