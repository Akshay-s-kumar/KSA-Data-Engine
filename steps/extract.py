from zenml import step
import pandas as pd
from typing import Dict, List
# Importing from the root api_utils file
from api_utils import (
    search_worldbank_indicators, 
    fetch_worldbank_data, 
    search_kapsarc_datasets, 
    fetch_kapsarc_data
)

@step
def extract_data(region: str, kpi_keywords: List[str]) -> Dict[str, pd.DataFrame]:
    """
    Step 1: Searches APIs for a LIST of keywords and downloads ALL matching data.
    """
    raw_data_store = {}
    
    for kpi in kpi_keywords:
        print(f"\n🚀 Starting Extraction for Keyword: '{kpi}' in Region: '{region}'")

        # --- 1. World Bank Extraction ---
        wb_codes = search_worldbank_indicators(kpi)
        for code in wb_codes:
            print(f"   -> Fetching World Bank Indicator: {code}")
            df = fetch_worldbank_data(code)
            if not df.empty:
                # Use a unique key combining KPI and Code to avoid overwrites
                key = f"WB_{kpi}_{code}"
                raw_data_store[key] = df

        # --- 2. KAPSARC Extraction ---
        kapsarc_ids = search_kapsarc_datasets(kpi)
        for ds_id in kapsarc_ids:
            print(f"   -> Fetching KAPSARC Dataset: {ds_id}")
            df = fetch_kapsarc_data(ds_id)
            if not df.empty:
                key = f"KAPSARC_{kpi}_{ds_id}"
                raw_data_store[key] = df
            
    if not raw_data_store:
        print("⚠️ No data found from any source for any KPI.")
    else:
        print(f"📦 Extraction Complete. Collected {len(raw_data_store)} datasets.")
    
    return raw_data_store