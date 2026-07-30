import requests
import json
import time
import math
import os
import concurrent.futures

API_URL = "https://prod-inquiryservice-srem.moj.gov.sa/api/v1/SremRealEstates/ShamilTransactions"

HEADERS = {
    'Content-Type': 'application/json',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

PAGE_SIZE_IN_PAYLOAD = 50 
INITIAL_PRICE_STEP = 100000
CONSECUTIVE_EMPTY_RANGES_LIMIT = 20
HITS_LIMIT = 500
MAX_WORKERS = 10

def get_transactions(price_from, price_to, page=1):
    """
    Fetches a single page of transactions from the API.
    This function is now designed to be called from multiple threads.
    """
    payload = {
        "page": page, "pageSize": PAGE_SIZE_IN_PAYLOAD, "sortType": 1, "sortField": 0,
        "cityId": None, "districtId": None, "areaFrom": None, "areaTo": None,
        "priceFrom": price_from, "priceTo": price_to, "meterPriceFrom": None,
        "meterPriceTo": None, "planId": None, "landNumber": None, "isAgricalture": False,
        "dateFrom": "2020-08-28", "dateTo": "2025-08-28", "regionid": None,
        "transactionFormatFilter": [3]
    }
    try:
        response = requests.post(API_URL, headers=HEADERS, data=json.dumps(payload), timeout=30)
        response.raise_for_status()
        # Return the page number along with the response for sorting
        return {"page": page, "data": response.json()}
    except requests.exceptions.RequestException as e:
        print(f"  - An error occurred while fetching page {page}: {e}")
        return {"page": page, "data": None}

def scrape_all_data():
    """
    Iteratively scrapes transaction data by adjusting price ranges and using a thread pool
    to fetch pages concurrently for speed.
    """
    all_transactions = []
    price_from = 1
    price_to = price_from + INITIAL_PRICE_STEP - 1
    consecutive_empty_ranges = 0
    
    # --- The main loop for finding price ranges remains sequential ---
    while consecutive_empty_ranges < CONSECUTIVE_EMPTY_RANGES_LIMIT and len(all_transactions) < HITS_LIMIT:
        print(f"--- Checking price range: {price_from} - {price_to} ---")
        
        # We always fetch page 1 first to determine the scope of work
        response = get_transactions(price_from, price_to, page=1)
        page_1_response = response["data"]
        
        if not page_1_response or not page_1_response.get("IsSuccess"):
            print("Failed to fetch initial data. Retrying after a delay.")
            time.sleep(10)
            continue
            
        data = page_1_response.get("Data", {})
        total_hits = data.get("TotalHits", 0)
        print(f"Found {total_hits} hits in this range.")

        # If range is too large, split it
        if total_hits >= 100:
            consecutive_empty_ranges = 0
            if price_from < price_to:
                mid_point = price_from + (price_to - price_from) // 2
                price_to = mid_point
            else:
                price_from = price_to + 1
                price_to = price_from + INITIAL_PRICE_STEP - 1
            time.sleep(0.5)
            continue

        # If hits are manageable, scrape all pages CONCURRENTLY
        if 0 < total_hits < 100:
            consecutive_empty_ranges = 0
            transactions_on_page_1 = data.get("Transactions", [])
            items_per_page = len(transactions_on_page_1)
            
            if items_per_page > 0:
                num_pages = math.ceil(total_hits / items_per_page)
                print(f"Scraping {total_hits} items across {num_pages} pages using up to {MAX_WORKERS} threads...")

                page_results = []
                with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                    # Submit all page requests (from page 2 onwards) to the thread pool
                    future_to_page = {executor.submit(get_transactions, price_from, price_to, page_num): page_num for page_num in range(2, num_pages + 1)}
                    
                    # Add the already-completed page 1 to our results
                    page_results.append({"page": 1, "transactions": transactions_on_page_1})

                    # Process the results as they complete
                    for future in concurrent.futures.as_completed(future_to_page):
                        result = future.result()
                        if result and result["data"] and result["data"].get("IsSuccess"):
                            page_results.append({
                                "page": result["page"], 
                                "transactions": result["data"].get("Data", {}).get("Transactions", [])
                            })

                # Sort results by page number to maintain order and add to the main list
                page_results.sort(key=lambda x: x["page"])
                for result in page_results:
                    if len(all_transactions) >= HITS_LIMIT: break
                    space_left = HITS_LIMIT - len(all_transactions)
                    all_transactions.extend(result["transactions"][:space_left])
                
                print(f"  - Finished scraping range. Total collected: {len(all_transactions)}")

        # If range is empty
        if total_hits == 0:
            consecutive_empty_ranges += 1
            
        # Move to the next price range
        price_from = price_to + 1
        price_to = price_from + INITIAL_PRICE_STEP - 1
        time.sleep(0.5)
        
    print(f"\n--- Scraping finished. Reached the limit or ran out of ranges. ---")
    return all_transactions[:HITS_LIMIT]

def save_to_json(transactions, filename="C:\\Users\\ASUS\\Desktop\\Backend\\Scripts\\transactions.json"):
    if not transactions:
        print("No transactions to save.")
        return
    fields_to_keep = ["Amount", "RequestTypeName", "CreatedOn", "City", "District", "TransactionArea", "PricePerMeter", "LandNumber", "PlanNumber", "SremRealestateDescription", "IsHalted", "IsPawned"]
    filtered_transactions = []
    for transaction in transactions:
        filtered_transaction = {field: transaction.get(field) for field in fields_to_keep}
        filtered_transactions.append(filtered_transaction)
    desktop_path = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop')
    full_path = os.path.join(desktop_path, filename)
    print(f"Saving {len(filtered_transactions)} filtered records to {full_path}...")
    try:
        with open(full_path, 'w', encoding='utf-8') as f:
            json.dump(filtered_transactions, f, ensure_ascii=False, indent=4)
        print(f"Successfully saved data to {full_path}.")
    except IOError as e:
        print(f"An error occurred while writing to the file: {e}")

if __name__ == "__main__":
    start_time = time.time()
    scraped_transactions = scrape_all_data()
    save_to_json(scraped_transactions)
    end_time = time.time()
    print(f"\nTotal execution time: {end_time - start_time:.2f} seconds.")