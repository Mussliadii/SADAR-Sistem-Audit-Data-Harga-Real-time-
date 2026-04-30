"""
Tokopedia Web Scraper Module
Scrapes product prices from Tokopedia and matches with procurement items
"""

import requests
from bs4 import BeautifulSoup
import time
from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import pandas as pd
from pathlib import Path
import json
from urllib.parse import quote


class TokopediaScraper:
    """Scrape Tokopedia for product prices"""
    
    def __init__(self, cache_file=None):
        """
        Initialize scraper
        Args:
            cache_file: Path to cache file for storing scraped results
        """
        self.base_url = "https://tokopedia.com/search"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        self.cache = {}
        self.cache_file = cache_file
        if cache_file and Path(cache_file).exists():
            try:
                with open(cache_file, 'r') as f:
                    self.cache = json.load(f)
            except:
                self.cache = {}
    
    def save_cache(self):
        """Save cache to file"""
        if self.cache_file:
            with open(self.cache_file, 'w') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
    
    def search_product(self, product_name, max_retries=3):
        """
        Search for product on Tokopedia
        Args:
            product_name: Name of product to search
            max_retries: Number of retry attempts
        Returns:
            List of results or empty list on failure
        """
        # Check cache first
        if product_name in self.cache:
            return self.cache[product_name]
        
        results = []
        for attempt in range(max_retries):
            try:
                # Tokopedia search (note: actual scraping may vary due to JavaScript)
                search_url = f"{self.base_url}?q={quote(product_name)}"
                
                response = self.session.get(search_url, timeout=10)
                response.raise_for_status()
                
                # Parse response
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract product listings (simplified - real Tokopedia uses JavaScript)
                products = soup.find_all('div', {'class': 'css-54z7l6'})[:5]
                
                for product in products:
                    try:
                        # Extract product info
                        name_elem = product.find('span', {'class': 'css-3um8oz'})
                        price_elem = product.find('span', {'class': 'css-o5uqvq'})
                        
                        if name_elem and price_elem:
                            name = name_elem.get_text(strip=True)
                            price_text = price_elem.get_text(strip=True)
                            
                            # Parse price (remove 'Rp' and convert to number)
                            price = self._parse_price(price_text)
                            
                            if price > 0:
                                results.append({
                                    'name': name,
                                    'price': price,
                                    'price_text': price_text,
                                    'url': search_url
                                })
                    except:
                        continue
                
                if results:
                    self.cache[product_name] = results
                    self.save_cache()
                    return results
                
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"Retry {attempt + 1}/{max_retries} after {wait_time}s: {str(e)}")
                    time.sleep(wait_time)
                else:
                    print(f"Failed to search '{product_name}' after {max_retries} attempts")
        
        return []
    
    def _parse_price(self, price_text):
        """
        Parse price from text
        Args:
            price_text: Price text (e.g., "Rp12.500")
        Returns:
            Integer price or 0
        """
        try:
            # Remove 'Rp', spaces, and dots used as thousands separator
            price_str = price_text.replace('Rp', '').strip()
            price_str = price_str.replace('.', '').replace(',', '.')
            price = int(float(price_str))
            return price
        except:
            return 0
    
    def fuzzy_match_product(self, procurement_item, tokopedia_results, threshold=70):
        """
        Match procurement item to Tokopedia result using fuzzy matching
        Args:
            procurement_item: Name from procurement document
            tokopedia_results: List of results from Tokopedia
            threshold: Similarity threshold (0-100)
        Returns:
            Best match result or None
        """
        if not tokopedia_results:
            return None
        
        # Get best match using token_set_ratio (more flexible)
        best_match = None
        best_score = 0
        
        for result in tokopedia_results:
            score = fuzz.token_set_ratio(procurement_item.lower(), result['name'].lower())
            if score > best_score:
                best_score = score
                best_match = result
        
        if best_score >= threshold:
            best_match['similarity_score'] = best_score
            return best_match
        
        return None
    
    def scrape_procurement_items(self, procurement_items_df, delay=2, cache_file=None):
        """
        Scrape Tokopedia prices for procurement items
        Args:
            procurement_items_df: DataFrame with item names
            delay: Delay between requests (seconds)
            cache_file: Cache file path
        Returns:
            DataFrame with Tokopedia matches
        """
        results = []
        
        for idx, row in procurement_items_df.iterrows():
            item_name = row.get('item_name', '')
            
            if not item_name:
                continue
            
            print(f"[{idx + 1}/{len(procurement_items_df)}] Searching: {item_name}")
            
            try:
                # Search Tokopedia
                search_results = self.search_product(item_name)
                
                # Fuzzy match
                if search_results:
                    match = self.fuzzy_match_product(item_name, search_results, threshold=70)
                    if match:
                        results.append({
                            'procurement_item': item_name,
                            'tokopedia_item_name': match['name'],
                            'tokopedia_price': match['price'],
                            'price_text': match['price_text'],
                            'similarity_score': match.get('similarity_score', 0),
                            'search_url': match.get('url', '')
                        })
                    else:
                        print(f"  → No good match found (best: {search_results[0]['name']})")
                else:
                    print(f"  → No search results")
            
            except Exception as e:
                print(f"  → Error: {e}")
            
            # Rate limiting
            time.sleep(delay)
        
        return pd.DataFrame(results)


# Fallback: Mock data generator for testing/fallback
def generate_mock_tokopedia_prices(procurement_df, output_file=None):
    """
    Generate mock Tokopedia prices for testing when scraping unavailable
    Args:
        procurement_df: DataFrame with procurement items
        output_file: Optional file to save mock data
    Returns:
        DataFrame with mock prices
    """
    mock_prices = {
        'buku': (8000, 25000),
        'alat tulis': (2000, 15000),
        'webcam': (800000, 1500000),
        'printer': (1500000, 5000000),
        'pen': (2000, 10000),
        'kertas': (3000, 8000),
        'penggaris': (5000, 20000),
        'kalkulator': (15000, 50000),
        'monitor': (1000000, 3000000),
        'keyboard': (150000, 500000),
    }
    
    results = []
    for idx, row in procurement_df.iterrows():
        item_name = row.get('item_name', '').lower()
        
        # Find matching category
        category_price = (50000, 500000)  # Default range
        for keyword, price_range in mock_prices.items():
            if keyword in item_name:
                category_price = price_range
                break
        
        # Use average of range
        mock_price = (category_price[0] + category_price[1]) // 2
        
        results.append({
            'procurement_item': row['item_name'],
            'tokopedia_item_name': f"[Mock] {row['item_name']}",
            'tokopedia_price': mock_price,
            'price_text': f"Rp{mock_price:,}",
            'similarity_score': 100,
            'search_url': 'mock://tokopedia'
        })
    
    df = pd.DataFrame(results)
    
    if output_file:
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"Mock data saved to: {output_file}")
    
    return df


if __name__ == "__main__":
    # Example usage
    scraper = TokopediaScraper(cache_file='cache.json')
    
    # Search single item
    results = scraper.search_product("Buku Pelajaran")
    print(f"Found {len(results)} results")
    
    # Match
    if results:
        match = scraper.fuzzy_match_product("Buku Pelajaran Matematika", results)
        print(f"Best match: {match}")
