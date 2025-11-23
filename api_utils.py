import requests
import pandas as pd
import time
from typing import List, Dict

# --- World Bank Functions ---
def search_worldbank_indicators(keyword: str) -> List[str]:
    """
    Searches World Bank indicators for the keyword.
    Returns a list of ALL matching indicator codes.
    """
    base_url = "http://api.worldbank.org/v2/indicator"
    params = {"format": "json", "per_page": 20000}
    
    try:
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        if len(data) < 2:
            return []

        indicators = data[1]
        matches = []
        
        print(f"   🌍 Scanning World Bank (All Indicators) for '{keyword}'...")
        for ind in indicators:
            if keyword.lower() in ind['name'].lower():
                matches.append(ind['id'])
        
        print(f"      Found {len(matches)} World Bank indicators")
        return matches
    except Exception as e:
        print(f"      ⚠️ Error searching World Bank: {e}")
        return []


def fetch_worldbank_data(indicator_code: str) -> pd.DataFrame:
    """
    Fetches ALL historical data for a specific indicator for Saudi Arabia.
    Implements pagination to get every single year available.
    """
    url = f"http://api.worldbank.org/v2/country/SA/indicator/{indicator_code}"
    all_records = []
    page = 1
    
    while True:
        params = {
            "format": "json", 
            "per_page": 10000,
            "page": page
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            data = response.json()
            
            if len(data) < 2 or not data[1]:
                break
                
            page_data = data[1]
            
            for item in page_data:
                all_records.append({
                    "Year": item['date'],
                    "Value": item['value'],
                    "Indicator": item['indicator']['value'],
                    "Source": "World Bank",
                    "Region": "Kingdom of Saudi Arabia",
                    "Geo_Level": "National"
                })
            
            meta = data[0]
            if page >= meta['pages']:
                break
            
            page += 1
            time.sleep(0.1)  # Rate limiting
            
        except Exception as e:
            print(f"      ⚠️ Error fetching page {page} for {indicator_code}: {e}")
            break

    return pd.DataFrame(all_records)


# --- KAPSARC/GASTAT Functions (Deep Search Engine) ---
def search_kapsarc_datasets(keyword: str) -> List[str]:
    """
    Performs DEEP SEARCH for KAPSARC datasets using geographic permutations.
    This ensures we find city-level, province-level, and national-level data.
    
    Search Strategy:
    1. Base keyword
    2. Keyword + Region
    3. Keyword + City
    4. Keyword + Governorate
    5. Keyword + Municipality
    6. Keyword + Province
    """
    base_url = "https://datasource.kapsarc.org/api/explore/v2.1/catalog/datasets"
    
    # Deep Search Permutations
    search_variants = [
        keyword,
        f"{keyword} Region",
        f"{keyword} City",
        f"{keyword} Governorate",
        f"{keyword} Municipality",
        f"{keyword} Province",
        f"{keyword} Administrative"
    ]
    
    all_dataset_ids = set()  # Use set to avoid duplicates
    
    print(f"   🛢️ DEEP SEARCH in KAPSARC for '{keyword}'...")
    
    for variant in search_variants:
        params = {
            "q": variant,
            "limit": 100,
            "refine": "country:Saudi Arabia"
        }
        
        try:
            response = requests.get(base_url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            results = data.get('results', [])
            variant_ids = [item['dataset_id'] for item in results]
            
            if variant_ids:
                print(f"      ✓ Variant '{variant}': Found {len(variant_ids)} datasets")
                all_dataset_ids.update(variant_ids)
            
            time.sleep(0.2)  # Polite delay between searches
            
        except Exception as e:
            print(f"      ⚠️ Error searching variant '{variant}': {e}")
            continue
    
    print(f"      📦 Total unique datasets found: {len(all_dataset_ids)}")
    return list(all_dataset_ids)


def fetch_kapsarc_data(dataset_id: str) -> pd.DataFrame:
    """
    Fetches ALL records from a KAPSARC dataset using pagination.
    Handles large datasets robustly.
    """
    base_url = f"https://datasource.kapsarc.org/api/explore/v2.1/catalog/datasets/{dataset_id}/records"
    all_records = []
    offset = 0
    limit = 100
    
    while True:
        params = {
            "limit": limit, 
            "offset": offset
        }
        
        try:
            response = requests.get(base_url, params=params, timeout=30)
            if response.status_code != 200:
                break
                
            data = response.json()
            results = data.get('results', [])
            
            if not results:
                break
                
            all_records.extend(results)
            
            if len(results) < limit:
                break
                
            offset += limit
            time.sleep(0.15)  # Rate limiting
            
        except Exception as e:
            print(f"      ⚠️ Error fetching data from {dataset_id} at offset {offset}: {e}")
            break

    if not all_records:
        return pd.DataFrame()
    
    try:
        df = pd.json_normalize(all_records)
        df['Source'] = "KAPSARC"
        df['Dataset_ID'] = dataset_id
        return df
    except Exception as e:
        print(f"      ⚠️ Error normalizing data from {dataset_id}: {e}")
        return pd.DataFrame()


# --- GASTAT Search Function (Optional Extension) ---
def search_gastat_datasets(keyword: str) -> List[str]:
    """
    Placeholder for GASTAT API integration.
    GASTAT often requires authentication or uses SDMX format.
    This is a template for future implementation.
    """
    print(f"   📊 GASTAT Search for '{keyword}' - Not yet implemented")
    # TODO: Implement GASTAT API calls when endpoint is available
    return []


def fetch_gastat_data(dataset_id: str) -> pd.DataFrame:
    """
    Placeholder for GASTAT data fetching.
    """
    print(f"   📊 GASTAT Fetch for '{dataset_id}' - Not yet implemented")
    return pd.DataFrame()