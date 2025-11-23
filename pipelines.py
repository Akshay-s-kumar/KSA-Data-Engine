from zenml import pipeline
from typing import List, Optional
from steps.extract import extract_data
from steps.transform import transform_data
from steps.download import download_data


@pipeline
def ksa_granular_pipeline(
    region: str, 
    kpi_list: List[str], 
    target_years: Optional[List[int]] = None
):
    """
    KSA Hyper-Granular Data Pipeline
    
    This pipeline extracts demographic and economic data at three levels:
    1. National (Kingdom-wide)
    2. Provincial (Region-level, e.g., Makkah, Riyadh)
    3. City (Municipality/Governorate-level, e.g., Jeddah, Riyadh City)
    
    Pipeline Flow:
    --------------
    1. EXTRACT: Deep search across World Bank and KAPSARC for all KPI keywords
    2. TRANSFORM: Detect geographic granularity, normalize dates, handle Arabic text
    3. DOWNLOAD: Save final dataset with metadata
    
    Args:
        region: Target geographic area (e.g., "Makkah", "Riyadh", "Kingdom of Saudi Arabia")
        kpi_list: List of KPI keywords to search (e.g., ["Population", "GDP", "Health"])
        target_years: Optional list of specific years to filter (e.g., [2020, 2021, 2022])
    
    Returns:
        Status message from download step
    """
    # Step 1: Extract raw data from all sources
    raw_data_dict = extract_data(
        region=region, 
        kpi_keywords=kpi_list
    )
    
    # Step 2: Transform and normalize data
    clean_dataframe = transform_data(
        raw_data=raw_data_dict, 
        target_years=target_years
    )
    
    # Step 3: Download to CSV
    status = download_data(df=clean_dataframe)
    
    return status