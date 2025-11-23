import requests
import pandas as pd
import time

# --- World Bank Functions ---
def search_worldbank_indicators(keyword):
    """
    Searches World Bank indicators for the keyword.
    Returns a list of ALL matching indicator codes.
    """
    base_url = "http://api.worldbank.org/v2/indicator"
    # Fetch a large list to ensure we don't miss anything (WB has ~17k total)
    params = {"format": "json", "per_page": 20000} 
    
    try:
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if len(data) < 2:
            return []

        indicators = data[1]
        matches = []
        
        print(f"   🌐 Scanning World Bank (All Indicators) for '{keyword}'...")
        for ind in indicators:
            # Case-insensitive match
            if keyword.lower() in ind['name'].lower():
                matches.append(ind['id'])
        
        return matches
    except Exception as e:
        print(f"Error searching World Bank: {e}")
        return []

def fetch_worldbank_data(indicator_code):
    """
    Fetches ALL historical data for a specific indicator for Saudi Arabia.
    Implements pagination to get every single year available.
    """
    url = f"http://api.worldbank.org/v2/country/SA/indicator/{indicator_code}"
    all_records = []
    page = 1
    
    while True:
        # No date limits, fetch everything
        params = {
            "format": "json", 
            "per_page": 10000, # Maximize page size
            "page": page
        }
        
        try:
            response = requests.get(url, params=params)
            data = response.json()
            
            # Check if data exists in the response
            if len(data) < 2 or not data[1]:
                break # Stop looping if no data
                
            page_data = data[1]
            
            for item in page_data:
                all_records.append({
                    "Year": item['date'],
                    "Value": item['value'],
                    "Indicator": item['indicator']['value'],
                    "Source": "World Bank",
                    "Region": "Kingdom of Saudi Arabia" # WB is always National level for 'SA'
                })
            
            # Check pagination metadata to see if we need another loop
            meta = data[0]
            if page >= meta['pages']:
                break
            
            page += 1
            
        except Exception as e:
            print(f"    ⚠️ Error fetching page {page} for {indicator_code}: {e}")
            break

    return pd.DataFrame(all_records)

# --- KAPSARC Functions ---
def search_kapsarc_datasets(keyword):
    """
    Searches KAPSARC's catalog for ALL matching datasets.
    """
    base_url = "https://datasource.kapsarc.org/api/explore/v2.1/catalog/datasets"
    params = {
        "q": keyword,
        "limit": 100, # Increase search limit
        "refine": "country:Saudi Arabia"
    }
    
    try:
        print(f"   🛢️  Scanning KAPSARC for '{keyword}'...")
        response = requests.get(base_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Get all dataset IDs found
        dataset_ids = [item['dataset_id'] for item in data.get('results', [])]
        return dataset_ids
    except Exception as e:
        print(f"Error searching KAPSARC: {e}")
        return []

def fetch_kapsarc_data(dataset_id):
    """
    Fetches ALL records from a KAPSARC dataset using pagination loops.
    Warning: Large datasets make take time to download.
    """
    base_url = f"https://datasource.kapsarc.org/api/explore/v2.1/catalog/datasets/{dataset_id}/records"
    all_records = []
    offset = 0
    limit = 100 # Max limit per call allowed by API
    
    while True:
        params = {
            "limit": limit, 
            "offset": offset
        }
        
        try:
            response = requests.get(base_url, params=params)
            if response.status_code != 200:
                break
                
            data = response.json()
            results = data.get('results', [])
            
            if not results:
                break
                
            all_records.extend(results)
            
            # If we got fewer records than the limit, we reached the end
            if len(results) < limit:
                break
                
            offset += limit
            # Polite delay to avoid rate limits
            time.sleep(0.1)
            
        except Exception:
            break

    if not all_records:
        return pd.DataFrame()
            
    # Flatten JSON to DataFrame
    df = pd.json_normalize(all_records)
    df['Source'] = "KAPSARC"
    df['Dataset_ID'] = dataset_id
    return df