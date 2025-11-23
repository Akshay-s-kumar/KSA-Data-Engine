from zenml import step
import pandas as pd
from typing import Dict, List
import sys
import os

# Add parent directory to path to import api_utils
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api_utils import (
    search_worldbank_indicators, 
    fetch_worldbank_data, 
    search_kapsarc_datasets, 
    fetch_kapsarc_data
)


@step(enable_cache=False)
def extract_data(region: str, kpi_keywords: List[str]) -> Dict[str, pd.DataFrame]:
    """
    Step 1: Orchestrates extraction from multiple sources for each KPI keyword.
    
    Features:
    - Dynamic keyword processing (no hardcoding)
    - Deep search across World Bank and KAPSARC
    - Returns raw data dictionary with source-tagged keys
    
    Args:
        region: Target region (e.g., "Makkah", "Kingdom of Saudi Arabia")
        kpi_keywords: List of KPI search terms (e.g., ["Population", "GDP"])
    
    Returns:
        Dictionary mapping unique keys to raw DataFrames
    """
    raw_data_store = {}
    
    print(f"\n{'='*70}")
    print(f"🚀 EXTRACTION PHASE INITIATED")
    print(f"{'='*70}")
    print(f"📍 Target Region: {region}")
    print(f"🎯 KPI Keywords: {kpi_keywords}")
    print(f"{'='*70}\n")
    
    for idx, kpi in enumerate(kpi_keywords, 1):
        print(f"\n[{idx}/{len(kpi_keywords)}] Processing KPI: '{kpi}'")
        print(f"{'-'*70}")
        
        # --- 1. World Bank Extraction ---
        print(f"\n🌍 World Bank Search...")
        wb_codes = search_worldbank_indicators(kpi)
        
        if wb_codes:
            print(f"   Found {len(wb_codes)} indicators. Fetching data...")
            for code_idx, code in enumerate(wb_codes[:5], 1):  # Limit to top 5 to avoid overload
                print(f"   [{code_idx}] Fetching: {code}")
                df = fetch_worldbank_data(code)
                if not df.empty:
                    key = f"WB_{kpi.replace(' ', '_')}_{code}"
                    raw_data_store[key] = df
                    print(f"      ✅ Retrieved {len(df)} records")
                else:
                    print(f"      ⚠️ No data returned")
        else:
            print(f"   ℹ️ No World Bank indicators found")

        # --- 2. KAPSARC Deep Search Extraction ---
        print(f"\n🛢️ KAPSARC Deep Search...")
        kapsarc_ids = search_kapsarc_datasets(kpi)
        
        if kapsarc_ids:
            print(f"   Found {len(kapsarc_ids)} datasets. Fetching data...")
            for ds_idx, ds_id in enumerate(kapsarc_ids[:10], 1):  # Limit to top 10
                print(f"   [{ds_idx}] Fetching: {ds_id}")
                df = fetch_kapsarc_data(ds_id)
                if not df.empty:
                    key = f"KAPSARC_{kpi.replace(' ', '_')}_{ds_id}"
                    raw_data_store[key] = df
                    print(f"      ✅ Retrieved {len(df)} records")
                else:
                    print(f"      ⚠️ No data returned")
        else:
            print(f"   ℹ️ No KAPSARC datasets found")
        
        print(f"\n{'─'*70}")
    
    # --- Final Summary ---
    print(f"\n{'='*70}")
    if not raw_data_store:
        print("⚠️ EXTRACTION COMPLETE - No data found from any source")
    else:
        print(f"✅ EXTRACTION COMPLETE")
        print(f"📦 Total Datasets Collected: {len(raw_data_store)}")
        print(f"\nDataset Breakdown:")
        wb_count = sum(1 for k in raw_data_store.keys() if k.startswith('WB_'))
        kapsarc_count = sum(1 for k in raw_data_store.keys() if k.startswith('KAPSARC_'))
        print(f"   - World Bank: {wb_count}")
        print(f"   - KAPSARC: {kapsarc_count}")
    print(f"{'='*70}\n")
    
    return raw_data_store