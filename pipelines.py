from zenml import pipeline
from typing import List, Optional
from steps.extract import extract_data
from steps.transform import transform_data
from steps.download import download_data

@pipeline
def ksa_realtime_pipeline(
    region: str, 
    kpi_list: List[str], 
    target_years: Optional[List[int]] = None
):
    # 1. Extract (Get everything)
    raw_data_dict = extract_data(region=region, kpi_keywords=kpi_list)
    
    # 2. Transform (Filter by Year here)
    clean_dataframe = transform_data(
        raw_data=raw_data_dict, 
        target_years=target_years
    )
    
    # 3. Download
    status = download_data(df=clean_dataframe)