from zenml import step
import pandas as pd
import os
from datetime import datetime

@step
def download_data(df: pd.DataFrame) -> str:
    """
    Step 3: Saves the final DataFrame to a local CSV file.
    """
    if df.empty:
        print("❌ No data to save.")
        return "No Data"
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"ksa_kpi_data_{timestamp}.csv"
    
    # Save to current working directory
    df.to_csv(filename, index=False)
    
    success_msg = f"✅ Success! Data saved to: {os.path.abspath(filename)}"
    print(success_msg)
    return success_msg