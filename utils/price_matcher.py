"""
Price Matcher Module
Fuzzy matching between procurement and marketplace items
"""

import pandas as pd
from fuzzywuzzy import fuzz
from fuzzywuzzy import process


class FuzzyMatcher:
    """Match procurement items to marketplace items using fuzzy matching"""
    
    def __init__(self, threshold=70):
        """
        Initialize matcher
        Args:
            threshold: Similarity threshold (0-100)
        """
        self.threshold = threshold
    
    def get_similarity_score(self, string1, string2, method='token_set_ratio'):
        """
        Calculate similarity between two strings
        Args:
            string1: First string
            string2: Second string
            method: Matching method ('token_set_ratio', 'ratio', 'partial_ratio')
        Returns:
            Similarity score (0-100)
        """
        string1 = str(string1).lower().strip()
        string2 = str(string2).lower().strip()
        
        if method == 'token_set_ratio':
            return fuzz.token_set_ratio(string1, string2)
        elif method == 'ratio':
            return fuzz.ratio(string1, string2)
        elif method == 'partial_ratio':
            return fuzz.partial_ratio(string1, string2)
        else:
            return fuzz.token_set_ratio(string1, string2)
    
    def find_best_match(self, procurement_item, marketplace_items, top_n=1):
        """
        Find best match for procurement item in marketplace
        Args:
            procurement_item: Item name from procurement
            marketplace_items: List of marketplace item names
            top_n: Number of top matches to return
        Returns:
            List of tuples (marketplace_item, similarity_score)
        """
        if not marketplace_items:
            return []
        
        # Use process.extract for multiple matches
        matches = process.extract(
            procurement_item,
            marketplace_items,
            scorer=fuzz.token_set_ratio,
            limit=top_n
        )
        
        # Filter by threshold
        return [(item, score) for item, score in matches if score >= self.threshold]
    
    def match_dataframes(self, procurement_df, marketplace_df, 
                         procurement_col='item_name', 
                         marketplace_col='tokopedia_item_name'):
        """
        Match two dataframes using fuzzy matching
        Args:
            procurement_df: DataFrame with procurement items
            marketplace_df: DataFrame with marketplace items
            procurement_col: Column name in procurement_df
            marketplace_col: Column name in marketplace_df
        Returns:
            Merged DataFrame with matches
        """
        results = []
        
        for idx, proc_row in procurement_df.iterrows():
            proc_item = proc_row[procurement_col]
            
            # Find best matches
            marketplace_list = marketplace_df[marketplace_col].tolist()
            matches = self.find_best_match(proc_item, marketplace_list, top_n=1)
            
            if matches:
                best_match, score = matches[0]
                # Find the matching row in marketplace_df
                match_row = marketplace_df[marketplace_df[marketplace_col] == best_match].iloc[0]
                
                # Create merged record
                merged = {**proc_row.to_dict(), **match_row.to_dict()}
                merged['similarity_score'] = score
                results.append(merged)
        
        return pd.DataFrame(results)
    
    def match_with_fallback(self, procurement_df, marketplace_df,
                           procurement_col='item_name',
                           marketplace_col='tokopedia_item_name',
                           fallback_df=None):
        """
        Match with fallback for unmatched items
        Args:
            procurement_df: DataFrame with procurement items
            marketplace_df: DataFrame with marketplace items
            procurement_col: Column name in procurement_df
            marketplace_col: Column name in marketplace_df
            fallback_df: Optional fallback data for unmatched items
        Returns:
            Merged DataFrame with matches and unmatched items
        """
        matched = self.match_dataframes(
            procurement_df, marketplace_df,
            procurement_col, marketplace_col
        )
        
        # Find unmatched items
        matched_items = set(matched[procurement_col].unique())
        unmatched_df = procurement_df[~procurement_df[procurement_col].isin(matched_items)]
        
        if len(unmatched_df) > 0 and fallback_df is not None:
            # Try to match unmatched with fallback
            fallback_matched = self.match_dataframes(
                unmatched_df, fallback_df,
                procurement_col, marketplace_col
            )
            matched = pd.concat([matched, fallback_matched], ignore_index=True)
        
        return matched


class CategoryInferencer:
    """Infer product category from item name"""
    
    # Mapping of keywords to categories
    CATEGORY_KEYWORDS = {
        'buku': ['buku', 'kitab', 'pelajaran', 'tulis'],
        'alat tulis': ['pen', 'pensil', 'penggaris', 'penghapus', 'kertas', 'ballpoint', 'spidol'],
        'elektronik': ['webcam', 'printer', 'keyboard', 'mouse', 'monitor', 'komputer', 'laptop'],
        'furniture': ['meja', 'kursi', 'rak', 'lemari'],
        'perlengkapan': ['papan', 'whiteboard', 'blackboard', 'atlas'],
        'kalkulator': ['kalkulator', 'calculator'],
        'lainnya': []
    }
    
    @classmethod
    def infer_category(cls, item_name):
        """
        Infer category from item name
        Args:
            item_name: Product name
        Returns:
            Category string
        """
        item_lower = str(item_name).lower()
        
        for category, keywords in cls.CATEGORY_KEYWORDS.items():
            if category == 'lainnya':
                continue
            for keyword in keywords:
                if keyword in item_lower:
                    return category
        
        return 'lainnya'
    
    @classmethod
    def infer_batch(cls, item_names):
        """
        Infer categories for multiple items
        Args:
            item_names: List of product names
        Returns:
            List of categories
        """
        return [cls.infer_category(name) for name in item_names]


if __name__ == "__main__":
    # Example usage
    matcher = FuzzyMatcher(threshold=70)
    
    # Sample data
    procurement_items = ['Buku Pelajaran Matematika', 'Webcam USB', 'Penggaris 30cm']
    marketplace_items = ['Buku Pelajaran MTK', 'Webcam HD 1080p', 'Penggaris Plastik']
    
    # Find matches
    for proc_item in procurement_items:
        matches = matcher.find_best_match(proc_item, marketplace_items, top_n=1)
        print(f"{proc_item} -> {matches}")
    
    # Infer categories
    print("\nCategories:")
    for item in procurement_items:
        cat = CategoryInferencer.infer_category(item)
        print(f"{item} -> {cat}")
