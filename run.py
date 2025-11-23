from pipelines import ksa_realtime_pipeline
from typing import List, Union

def parse_years(year_input: Union[int, List[int], str, None]) -> List[int]:
    """
    Helper to convert user input into a list of integers.
    Examples:
      2023 -> [2023]
      "2020-2022" -> [2020, 2021, 2022]
      [2019, 2023] -> [2019, 2023]
      None -> [] (Means 'All Years')
    """
    if year_input is None:
        return []
    
    if isinstance(year_input, int):
        return [year_input]
    
    if isinstance(year_input, list):
        return year_input
    
    if isinstance(year_input, str) and "-" in year_input:
        try:
            start, end = map(int, year_input.split("-"))
            return list(range(start, end + 1))
        except ValueError:
            print(f"⚠️ Warning: Could not parse year range '{year_input}'. Ignoring filter.")
            return []
            
    return []

if __name__ == "__main__":
    # --- USER INPUT ---
    TARGET_REGION = "Kingdom of Saudi Arabia"
    
    # 1. TARGET SPECIFIC SECTORS
    # These keywords are chosen to hit specific World Bank/GASTAT indicators
    TARGET_KPI_LIST = [
        "Non-oil GDP",        # Targets "Non-oil activities"
        "Oil GDP",            # Targets "Oil activities"
        "Private Sector",     # Targets "Private sector share", "Credit to private sector"
        "Government Expenditure", # To compare Public vs Private
        "Diversification"     # Sometimes hits "Economic Diversification Index"
    ]

    # 2. TIME RANGE (Vision 2030 Era)
    # We capture data from slightly before Vision 2030 (2015) to present
    YEAR_FILTER = "2015-2025"

    # --- Execution Logic ---
    years_processed = parse_years(YEAR_FILTER)
    year_msg = f"Filtering for {len(years_processed)} specific years" if years_processed else "Fetching ALL years"

    print(f"--- Starting Vision 2030 Analysis Pipeline ---")
    print(f"📍 Region: {TARGET_REGION}")
    print(f"📊 KPIs: {TARGET_KPI_LIST}")
    print(f"📅 Years: {YEAR_FILTER} ({year_msg})")
    
    # Run the pipeline
    ksa_realtime_pipeline(
        region=TARGET_REGION, 
        kpi_list=TARGET_KPI_LIST,
        target_years=years_processed
    )