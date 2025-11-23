from pipelines import ksa_granular_pipeline
from typing import List, Union
import sys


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


def print_banner():
    """Prints an attractive startup banner"""
    banner = """
╔════════════════════════════════════════════════════════════════════╗
║                                                                    ║
║          🇸🇦 KSA HYPER-GRANULAR DATA PIPELINE 🇸🇦                     ║
║                                                                    ║
║  Multi-Level Geographic Intelligence Extraction System             ║
║  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━    ║
║  🗺️  National → Provincial → City Level Analysis                  ║
║  🔍 Deep Search: World Bank + KAPSARC + GASTAT                    ║
║  🤖 Intelligent Geo-Detection & Frequency Analysis                ║
║                                                                    ║
╚════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


if __name__ == "__main__":
    print_banner()
    
    # ═══════════════════════════════════════════════════════════════
    # USER CONFIGURATION SECTION
    # ═══════════════════════════════════════════════════════════════
    
    # 1. TARGET REGION
    # Options: "Kingdom of Saudi Arabia", "Makkah", "Riyadh", "Eastern Province", etc.
    
    TARGET_REGION = "Makkah"

    TARGET_KPI_LIST = [
        "Population",
        "Age Distribution",
        "Gender Ratio"
    ]
    
    # 3. TIME RANGE FILTER
    # Options:
    #   - "2015-2025" (range)
    #   - [2020, 2021, 2022] (specific years)
    #   - 2023 (single year)
    #   - None (all available years)
    YEAR_FILTER = "2015-2020"
    
    # ═══════════════════════════════════════════════════════════════
    # EXECUTION LOGIC (DO NOT MODIFY)
    # ═══════════════════════════════════════════════════════════════
    
    years_processed = parse_years(YEAR_FILTER)
    year_msg = f"Years {min(years_processed)}-{max(years_processed)}" if years_processed else "All Available Years"
    
    print(f"\n📋 PIPELINE CONFIGURATION")
    print(f"{'─'*70}")
    print(f"🎯 Target Region:  {TARGET_REGION}")
    print(f"📊 KPI Keywords:   {', '.join(TARGET_KPI_LIST)}")
    print(f"📅 Date Filter:    {year_msg}")
    print(f"{'─'*70}\n")
    
    confirmation = input("🚀 Ready to launch pipeline? (y/n): ").strip().lower()
    
    if confirmation != 'y':
        print("\n❌ Pipeline execution cancelled by user")
        sys.exit(0)
    
    print("\n🚀 Launching pipeline...\n")
    
    try:
        # Execute the ZenML pipeline
        result = ksa_granular_pipeline(
            region=TARGET_REGION, 
            kpi_list=TARGET_KPI_LIST,
            target_years=years_processed
        )
        
        print("\n✅ Pipeline execution completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Pipeline execution failed: {e}")
        sys.exit(1)